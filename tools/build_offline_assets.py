"""Build lightweight offline Tokyo vector basemap, sanitized Leaflet CSS, and PWA PNG icons."""

import json
import math
import os
import struct
import zlib

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TOOLS_DIR)
RAW_GEO_FILE = os.path.join(TOOLS_DIR, "offline_geo_raw.json")
OUT_BASEMAP = os.path.join(TOOLS_DIR, "offline_basemap.json")
LEAFLET_CSS_RAW = os.path.join(TOOLS_DIR, "vendor/leaflet.css")
LEAFLET_CSS_CLEAN = os.path.join(TOOLS_DIR, "vendor/leaflet.inline.css")
TRACKS_CACHE_DIR = os.path.join(TOOLS_DIR, "tracks_cache")


def douglas_peucker(coords, eps_deg=0.0005):
    """Simplify [lat, lon] coordinate chain while preserving overall silhouette."""
    if len(coords) <= 2:
        return coords

    def perp_dist(p, a, b):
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


def round_pts(coords, digits=4):
    """Round coordinates to reduce embedded bundle size cleanly."""
    return [[round(c[0], digits), round(c[1], digits)] for c in coords]


def extract_basemap():
    """Compile simplified coastline, rivers, parks, faint background rail, and district labels."""
    raw = json.load(open(RAW_GEO_FILE, encoding="utf-8"))
    coastlines = []
    rivers = []
    parks = []

    def from_geom(geom):
        return [[p["lat"], p["lon"]] for p in geom]

    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        if el.get("type") == "way" and el.get("geometry"):
            pts = from_geom(el["geometry"])
            if len(pts) < 2:
                continue
            nat = tags.get("natural", "")
            ww = tags.get("waterway", "")
            ls = tags.get("leisure", "")
            if nat == "coastline":
                simp = round_pts(douglas_peucker(pts, 0.00045))
                if len(simp) >= 2:
                    coastlines.append(simp)
            elif ww == "river" or nat == "water":
                simp = round_pts(douglas_peucker(pts, 0.0005))
                if len(simp) >= 2:
                    rivers.append(simp)
            elif ls == "park":
                simp = round_pts(douglas_peucker(pts, 0.00045))
                if len(simp) >= 3:
                    parks.append(simp)
        elif el.get("type") == "relation":
            for m in el.get("members", []):
                if m.get("type") == "way" and m.get("geometry") and m.get("role") == "outer":
                    pts = from_geom(m["geometry"])
                    simp = round_pts(douglas_peucker(pts, 0.00045))
                    if len(simp) >= 3:
                        if tags.get("natural") == "water":
                            rivers.append(simp)
                        else:
                            parks.append(simp)

    # Background transit grid silhouette (only key core lines cached locally)
    bg_rails = []
    for fn in ["yamanote_1972920.json", "sobu_3351488.json", "asakusa_3302734.json", "monorail_9251462.json"]:
        p = os.path.join(TRACKS_CACHE_DIR, fn)
        if not os.path.exists(p):
            continue
        data = json.load(open(p, encoding="utf-8"))
        for el in data.get("elements", []):
            if el.get("type") == "way" and el.get("geometry"):
                pts = round_pts(douglas_peucker(from_geom(el["geometry"]), 0.0009))
                if len(pts) >= 2:
                    bg_rails.append(pts)

    labels = [
        {"name": "羽田機場 T3", "lat": 35.5446, "lng": 139.7676},
        {"name": "品川・高輪", "lat": 35.6305, "lng": 139.7405},
        {"name": "台場・有明", "lat": 35.6290, "lng": 139.7820},
        {"name": "東京灣", "lat": 35.5950, "lng": 139.8120, "sea": True},
        {"name": "新橋・銀座", "lat": 35.6685, "lng": 139.7615},
        {"name": "六本木", "lat": 35.6625, "lng": 139.7300},
        {"name": "東京車站", "lat": 35.6812, "lng": 139.7671},
        {"name": "皇居", "lat": 35.6852, "lng": 139.7528},
        {"name": "淺草橋", "lat": 35.6974, "lng": 139.7860},
        {"name": "秋葉原", "lat": 35.6984, "lng": 139.7731},
        {"name": "上野", "lat": 35.7134, "lng": 139.7765},
        {"name": "淺草", "lat": 35.7130, "lng": 139.7965},
        {"name": "晴空塔", "lat": 35.7101, "lng": 139.8107},
        {"name": "澀谷", "lat": 35.6580, "lng": 139.7016},
        {"name": "原宿", "lat": 35.6702, "lng": 139.7027},
        {"name": "新宿・都廳", "lat": 35.6900, "lng": 139.6960},
    ]

    bundle = {
        "coast": coastlines,
        "rivers": rivers,
        "parks": parks,
        "rails": bg_rails,
        "labels": labels,
    }
    open(OUT_BASEMAP, "w", encoding="utf-8").write(json.dumps(bundle, ensure_ascii=False, separators=(",", ":")))
    print(f"Wrote {OUT_BASEMAP}: {os.path.getsize(OUT_BASEMAP)} bytes "
          f"(coast={len(coastlines)}, rivers={len(rivers)}, parks={len(parks)}, rails={len(bg_rails)})")


def clean_leaflet_css():
    """Remove unused external PNG references from Leaflet CSS for zero-error offline mode."""
    css = open(LEAFLET_CSS_RAW, encoding="utf-8").read()
    css = css.replace("background-image: url(images/layers.png);", "background-image: none;")
    css = css.replace("background-image: url(images/layers-2x.png);", "background-image: none;")
    css = css.replace("background-image: url(images/marker-icon.png);", "background-image: none;")
    open(LEAFLET_CSS_CLEAN, "w", encoding="utf-8").write(css)
    print(f"Wrote {LEAFLET_CSS_CLEAN}: {os.path.getsize(LEAFLET_CSS_CLEAN)} bytes")


def write_png(path, size):
    """Render a crisp anti-aliased app icon PNG without external image libraries."""
    bg = (15, 44, 89)
    ring = (234, 88, 12)
    accent = (56, 189, 248)
    white = (255, 255, 255)

    cx, cy = size / 2.0, size / 2.0
    r_outer = size * 0.42
    r_inner = size * 0.31
    corner_r = size * 0.22

    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            px, py = x + 0.5, y + 0.5
            # Rounded square mask
            dx = max(abs(px - cx) - (size / 2.0 - corner_r), 0.0)
            dy = max(abs(py - cy) - (size / 2.0 - corner_r), 0.0)
            corner_d = math.hypot(dx, dy)
            if corner_d > corner_r:
                row.extend((bg[0], bg[1], bg[2], 0))
                continue

            d_center = math.hypot(px - cx, py - cy)
            col = list(bg)

            # Subtle dual-tone track arc
            if r_inner <= d_center <= r_outer:
                ang = math.atan2(py - cy, px - cx)
                if -2.3 <= ang <= 0.3:
                    col = list(accent)
                else:
                    col = list(ring)

            # White marathon pin dot & stylized M-crest inside center
            if d_center <= size * 0.14:
                col = list(white)
            elif abs(px - cx) < size * 0.18 and cy - size * 0.02 <= py <= cy + size * 0.16:
                # Simple geometric '27' / star pin base bar
                if abs((py - (cy + size * 0.14))) < size * 0.035 and abs(px - cx) < size * 0.15:
                    col = list(white)

            row.extend((col[0], col[1], col[2], 255))
        rows.append(bytes(row))

    raw_data = b"".join(rows)

    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack("!IIBBBBB", size, size, 8, 6, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw_data, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)
    print(f"Wrote {path}: {len(png)} bytes")


if __name__ == "__main__":
    extract_basemap()
    clean_leaflet_css()
    write_png(os.path.join(ROOT_DIR, "icon-192.png"), 192)
    write_png(os.path.join(ROOT_DIR, "icon-512.png"), 512)
