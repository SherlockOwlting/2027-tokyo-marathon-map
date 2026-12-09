"""Compile simplified vector basemap (ward borders, coastlines, parks, and used transit rail lines) for generate_tokyo_route_map.py."""

from __future__ import annotations

import heapq
import json
import math
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ADMIN_RAW_FILE = TOOLS_DIR / "tokyo_admin_geo.json"
BASEMAP_FILE = TOOLS_DIR / "offline_basemap.json"
ROUTES_BUNDLE_FILE = TOOLS_DIR / "routes_bundle.json"
RINKAI_CACHE_FILE = TOOLS_DIR / "tracks_cache" / "rinkai_3304256.json"
STATIONS_FILE = TOOLS_DIR / "osm_stations.json"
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
    """Merge connected polylines endpoint-to-endpoint into smooth continuous chains."""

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


def deduplicate_edges_and_stitch(lines: list[list[list[float]]]) -> list[list[list[float]]]:
    """Deduplicate shared undirected segments across multi-day legs and stitch continuous chains."""
    seen_edges: set[tuple[tuple[float, float], tuple[float, float]]] = set()
    unique_segs: list[list[list[float]]] = []
    for line in lines:
        cur_run: list[list[float]] = []
        for i in range(len(line) - 1):
            p1, p2 = line[i], line[i + 1]
            k1 = (round(p1[0], 4), round(p1[1], 4))
            k2 = (round(p2[0], 4), round(p2[1], 4))
            if k1 == k2:
                continue
            ekey = (k1, k2) if k1 < k2 else (k2, k1)
            if ekey in seen_edges:
                if len(cur_run) >= 2:
                    unique_segs.append(cur_run)
                cur_run = []
            else:
                seen_edges.add(ekey)
                if not cur_run:
                    cur_run = [p1, p2]
                else:
                    cur_run.append(p2)
        if len(cur_run) >= 2:
            unique_segs.append(cur_run)
    return [round_pts(c) for c in stitch_ways(unique_segs) if len(c) >= 2]


def rinkai_teleport_to_expo_pts() -> list[list[float]]:
    """Compute Tokyo Teleport -> Kokusai-Tenjijo (Big Sight EXPO) track segment from cached OSM Rinkai data."""
    if not RINKAI_CACHE_FILE.exists() or not STATIONS_FILE.exists():
        return []
    raw = json.loads(RINKAI_CACHE_FILE.read_text(encoding="utf-8"))
    st_els = json.loads(STATIONS_FILE.read_text(encoding="utf-8")).get("elements", [])

    def find_st(name: str) -> tuple[float, float] | None:
        for e in st_els:
            t = e.get("tags", {})
            if t.get("name") == name and "臨海" in t.get("operator", ""):
                return (e["lat"], e["lon"])
        return None

    s_tp = find_st("東京テレポート")
    s_ex = find_st("国際展示場")
    if not s_tp or not s_ex:
        return []

    adj: dict[tuple[float, float], list[tuple[tuple[float, float], float]]] = {}
    pts: dict[tuple[float, float], tuple[float, float]] = {}

    def key(lat: float, lon: float) -> tuple[float, float]:
        return (round(lat, 5), round(lon, 5))

    for el in raw.get("elements", []):
        if el.get("type") != "way":
            continue
        geom = el.get("geometry", [])
        prev_k = None
        for p in geom:
            k = key(p["lat"], p["lon"])
            pts[k] = (p["lat"], p["lon"])
            if prev_k is not None and prev_k != k:
                d = math.hypot(pts[k][0] - pts[prev_k][0], pts[k][1] - pts[prev_k][1])
                adj.setdefault(prev_k, []).append((k, d))
                adj.setdefault(k, []).append((prev_k, d))
            prev_k = k

    if not pts:
        return []

    def snap(lat: float, lon: float) -> tuple[float, float]:
        return min(pts.keys(), key=lambda pk: (pts[pk][0] - lat) ** 2 + (pts[pk][1] - lon) ** 2)

    s = snap(*s_tp)
    t = snap(*s_ex)
    dist = {s: 0.0}
    prev: dict[tuple[float, float], tuple[float, float]] = {}
    pq: list[tuple[float, tuple[float, float]]] = [(0.0, s)]
    while pq:
        cd, u = heapq.heappop(pq)
        if u == t:
            break
        if cd > dist.get(u, 1e18):
            continue
        for v, w in adj.get(u, ()):
            nd = cd + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    if t not in prev:
        return []
    out: list[list[float]] = []
    cur: tuple[float, float] | None = t
    while cur is not None:
        out.append([pts[cur][0], pts[cur][1]])
        cur = prev.get(cur)
    out.reverse()
    return round_pts(douglas_peucker(out, 0.00012))


def extract_used_rails() -> dict[str, list[list[list[float]]]]:
    """Extract and categorize actual used transit segments into JR / 地鐵 / 私鐵 / 電車(單軌臨海海鷗)."""
    rb = json.loads(ROUTES_BUNDLE_FILE.read_text(encoding="utf-8"))
    raw_cats: dict[str, list[list[list[float]]]] = {"jr": [], "subway": [], "private": [], "tram": []}

    for legs in rb.values():
        for leg in legs:
            for seg in leg.get("segments", []):
                if seg.get("kind") != "rail":
                    continue
                lbl = str(seg.get("label", ""))
                pts = seg.get("pts", [])
                if "京急" in lbl:
                    # 泉岳寺(lat ~35.6388) 以北為都營淺草線（地鐵），以南為京急線（私鐵）
                    sengakuji = [35.6388, 139.7405]
                    north = [p for p in pts if p[0] >= 35.6388]
                    south = [p for p in pts if p[0] <= 35.6388]
                    if north:
                        north.append(sengakuji)
                        raw_cats["subway"].append(north)
                    if south:
                        south.insert(0, sengakuji)
                        raw_cats["private"].append(south)
                elif lbl.startswith("JR"):
                    raw_cats["jr"].append(pts)
                elif "井之頭" in lbl or "小田急" in lbl:
                    raw_cats["private"].append(pts)
                elif "單軌" in lbl or "臨海線" in lbl or "海鷗" in lbl:
                    raw_cats["tram"].append(pts)
                else:
                    raw_cats["subway"].append(pts)

    # 臨海線補齊 東京電訊港 -> 國際展示場 (Big Sight EXPO) 段
    rk_ext = rinkai_teleport_to_expo_pts()
    if len(rk_ext) >= 2:
        raw_cats["tram"].append(rk_ext)

    return {k: deduplicate_edges_and_stitch(v) for k, v in raw_cats.items()}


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

    # 3. Iconic parks / palace outlines
    parks = [
        round_pts(p)
        for p in basemap.get("parks", [])
        if any(in_box(pt) for pt in p)
    ]

    # 4. Used rail categories (JR / Subway / Private / Tram-Monorail)
    rails = extract_used_rails()

    out = {
        "ward_borders": ward_borders,
        "coastlines": coastlines,
        "parks": parks,
        "rails": rails,
    }
    OUT_GEO_FILE.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(
        f"Wrote {OUT_GEO_FILE} ({OUT_GEO_FILE.stat().st_size:,} bytes): "
        f"wards={len(ward_borders)}, coast={len(coastlines)}, parks={len(parks)}, "
        f"rails={{jr:{len(rails['jr'])}, subway:{len(rails['subway'])}, "
        f"private:{len(rails['private'])}, tram:{len(rails['tram'])}}}"
    )


if __name__ == "__main__":
    main()
