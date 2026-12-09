"""Compile simplified vector basemap (ward boundaries, coastlines, waterways, parks) for generate_tokyo_route_map.py."""

from __future__ import annotations

import json
import math
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ADMIN_RAW_FILE = TOOLS_DIR / "tokyo_admin_geo.json"
BASEMAP_FILE = TOOLS_DIR / "offline_basemap.json"
OUT_GEO_FILE = TOOLS_DIR / "doc_map_geo.json"

LON_MIN, LON_MAX = 139.642, 139.822
LAT_MIN, LAT_MAX = 35.524, 35.734


def in_box(pt: list[float], pad: float = 0.015) -> bool:
    return (LAT_MIN - pad <= pt[0] <= LAT_MAX + pad) and (LON_MIN - pad <= pt[1] <= LON_MAX + pad)


def douglas_peucker(coords: list[list[float]], eps_deg: float = 0.0003) -> list[list[float]]:
    if len(coords) <= 2:
        return coords

    def perp_dist(p: list[float], a: list[float], b: list[float]) -> float:
        if a == b:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        dx, dy = b[0] - a[0], b[1] - a[1]
        num = abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0])
        return num / math.hypot(dx, dy)

    max_d, idx = 0.0, 0
    for i in range(1, len(coords) - 1):
        d = perp_dist(coords[i], coords[0], coords[-1])
        if d > max_d:
            max_d, idx = d, i
    if max_d > eps_deg:
        left = douglas_peucker(coords[: idx + 1], eps_deg)
        right = douglas_peucker(coords[idx:], eps_deg)
        return left[:-1] + right
    return [coords[0], coords[-1]]


def round_pts(coords: list[list[float]], digits: int = 4) -> list[list[float]]:
    return [[round(c[0], digits), round(c[1], digits)] for c in coords]


def stitch_ways(way_list: list[list[list[float]]]) -> list[list[list[float]]]:
    """Merge connected OpenStreetMap ways endpoint-to-endpoint into smooth continuous polylines."""

    def k(pt: list[float]) -> tuple[float, float]:
        return (round(pt[0], 5), round(pt[1], 5))

    unused = [list(w) for w in way_list if len(w) >= 2]
    chains: list[list[list[float]]] = []
    while unused:
        cur = list(unused.pop(0))
        changed = True
        while changed:
            changed = False
            head, tail = k(cur[0]), k(cur[-1])
            for i, w in enumerate(unused):
                wh, wt = k(w[0]), k(w[-1])
                if tail == wh:
                    cur.extend(w[1:])
                    unused.pop(i)
                    changed = True
                    break
                if tail == wt:
                    cur.extend(list(reversed(w))[1:])
                    unused.pop(i)
                    changed = True
                    break
                if head == wt:
                    cur = w[:-1] + cur
                    unused.pop(i)
                    changed = True
                    break
                if head == wh:
                    cur = list(reversed(w))[:-1] + cur
                    unused.pop(i)
                    changed = True
                    break
        chains.append(cur)
    return chains


def main() -> None:
    raw = json.loads(ADMIN_RAW_FILE.read_text(encoding="utf-8"))
    basemap = json.loads(BASEMAP_FILE.read_text(encoding="utf-8"))

    # 1. Deduplicated land/river/near-shore Tokyo ward boundaries (black dashed)
    rels = [
        e for e in raw.get("elements", [])
        if e.get("type") == "relation" and e.get("tags", {}).get("boundary") == "administrative"
    ]
    way_map: dict[int, dict[str, object]] = {}
    for r in rels:
        wname = str(r.get("tags", {}).get("name", ""))
        for m in r.get("members", []):
            if m.get("type") == "way" and m.get("geometry"):
                ref = int(m["ref"])
                pts = [[p["lat"], p["lon"]] for p in m["geometry"]]
                if not any(in_box(pt) for pt in pts):
                    continue
                if ref not in way_map:
                    way_map[ref] = {"pts": pts, "wards": set()}
                way_map[ref]["wards"].add(wname)  # type: ignore[union-attr]

    land_admin_ways: list[list[list[float]]] = []
    for info in way_map.values():
        wards: set[str] = info["wards"]  # type: ignore[assignment]
        if len(wards) < 2:
            continue
        pts: list[list[float]] = info["pts"]  # type: ignore[assignment]
        mid = pts[len(pts) // 2]
        # Skip far open-bay maritime borders in Tokyo Bay (keep Tama River Ota-Kawasaki border)
        if mid[0] < 35.605 and mid[1] > 139.768 and "川崎市" not in wards:
            continue
        if wards & {"大田区"} and wards & {"江東区", "江戸川区"}:
            continue
        if wards & {"品川区"} and wards & {"江東区"} and mid[0] < 35.635:
            continue
        land_admin_ways.append(pts)

    ward_borders = [
        round_pts(douglas_peucker(c, 0.00035))
        for c in stitch_ways(land_admin_ways)
        if len(c) >= 2
    ]

    # 2. Coastlines (black solid geography)
    coasts_raw = [
        [[p["lat"], p["lon"]] for p in e["geometry"]]
        for e in raw.get("elements", [])
        if e.get("type") == "way"
        and e.get("tags", {}).get("natural") == "coastline"
        and e.get("geometry")
        and any(in_box([p["lat"], p["lon"]]) for p in e["geometry"])
    ]
    coastlines = [
        round_pts(douglas_peucker(c, 0.00028))
        for c in stitch_ways(coasts_raw)
        if len(c) >= 2
    ]

    # 3. Waterways: major rivers + minor canals & Imperial Palace moats (blue hydrology)
    MAJOR_RIVERS = {"隅田川", "荒川", "多摩川", "中川", "神田川", "目黒川"}
    major_raw: list[list[list[float]]] = []
    minor_raw: list[list[list[float]]] = []
    moats_raw: list[list[list[float]]] = []
    seen_ids: set[int] = set()

    for e in raw.get("elements", []):
        tags = e.get("tags", {})
        if e.get("type") == "way" and e.get("geometry"):
            eid = int(e["id"])
            if eid in seen_ids:
                continue
            ww = tags.get("waterway", "")
            nat = tags.get("natural", "")
            wat = tags.get("water", "")
            pts = [[p["lat"], p["lon"]] for p in e["geometry"]]
            if not any(in_box(pt) for pt in pts):
                continue
            if ww in ("river", "canal"):
                seen_ids.add(eid)
                if tags.get("name", "") in MAJOR_RIVERS:
                    major_raw.append(pts)
                else:
                    minor_raw.append(pts)
            elif nat == "water" and wat in ("moat", "river", "canal"):
                seen_ids.add(eid)
                moats_raw.append(pts)
        elif e.get("type") == "relation":
            tags = e.get("tags", {})
            if tags.get("natural") == "water" and tags.get("water") in ("moat", "river", "canal"):
                for m in e.get("members", []):
                    if m.get("type") == "way" and m.get("geometry"):
                        mid_id = int(m["ref"])
                        if mid_id in seen_ids:
                            continue
                        pts = [[p["lat"], p["lon"]] for p in m["geometry"]]
                        if any(in_box(pt) for pt in pts):
                            seen_ids.add(mid_id)
                            moats_raw.append(pts)

    major_rivers = [
        round_pts(douglas_peucker(c, 0.00030))
        for c in stitch_ways(major_raw)
        if len(c) >= 2
    ]
    minor_water = [
        round_pts(douglas_peucker(c, 0.00032))
        for c in stitch_ways(minor_raw)
        if len(c) >= 2
    ]
    moats = [
        round_pts(douglas_peucker(c, 0.00025))
        for c in stitch_ways(moats_raw)
        if len(c) >= 2
    ]

    # 4. Iconic parks / palace outlines from existing offline_basemap.json
    parks = [
        round_pts(p)
        for p in basemap.get("parks", [])
        if any(in_box(pt) for pt in p)
    ]

    # Curated ward label positions inside the map frame
    ward_labels = [
        {"name": "台東区", "lat": 35.7165, "lng": 139.7845},
        {"name": "墨田区", "lat": 35.7165, "lng": 139.8125},
        {"name": "文京区", "lat": 35.7160, "lng": 139.7495},
        {"name": "新宿区", "lat": 35.7025, "lng": 139.7080},
        {"name": "千代田区", "lat": 35.6915, "lng": 139.7545},
        {"name": "中央区", "lat": 35.6705, "lng": 139.7765},
        {"name": "渋谷区", "lat": 35.6700, "lng": 139.6920},
        {"name": "世田谷区", "lat": 35.6430, "lng": 139.6600},
        {"name": "目黒区", "lat": 35.6355, "lng": 139.6920},
        {"name": "港区", "lat": 35.6495, "lng": 139.7445},
        {"name": "江東区", "lat": 35.6560, "lng": 139.8045},
        {"name": "品川区", "lat": 35.6115, "lng": 139.7335},
        {"name": "大田区", "lat": 35.5680, "lng": 139.7260},
    ]

    out = {
        "ward_borders": ward_borders,
        "coastlines": coastlines,
        "major_rivers": major_rivers,
        "minor_water": minor_water,
        "moats": moats,
        "parks": parks,
        "ward_labels": ward_labels,
    }
    OUT_GEO_FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"Wrote {OUT_GEO_FILE} ({OUT_GEO_FILE.stat().st_size:,} bytes): "
        f"wards={len(ward_borders)}, coast={len(coastlines)}, "
        f"major_rivers={len(major_rivers)}, minor_water={len(minor_water)}, "
        f"moats={len(moats)}, parks={len(parks)}"
    )


if __name__ == "__main__":
    main()
