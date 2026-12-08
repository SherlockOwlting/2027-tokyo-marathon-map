"""產生 2027 東京馬拉松五日行程「直式・純白底省墨高對比」地點與路線地圖（SVG -> PNG）。

專為「橫式 A4 中央欄」設計（900 x 1500 px）：
1. 100% 純白底 (#FFFFFF)，零塗滿色塊，極致省墨。
2. 5 日路線使用 5 種高對比深色 (Y <= 0.30) + 5 種不同線型，彩色與黑白列印皆一目了然。
3. 涵蓋全部景點：含六本木雙館（國立新美術館＋森美術館）、NEWoMan 高輪 LUFTBAUM、3/6 池袋 EVA。
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
SVG_PATH = PROJECT_ROOT / "2027_tokyo_route_map_portrait.svg"
PNG_PATH = PROJECT_ROOT / "2027_tokyo_route_map_portrait.png"

# 直式畫布尺寸（適配橫式 A4 中央欄約 296 x 493 pt）
W = 900
H = 1500

# 東京核心地理邊界投影至地圖主區（涵蓋西側世田谷羽根木公園）
LON_MIN, LON_MAX = 139.644, 139.826
LAT_MIN, LAT_MAX = 35.610, 35.736

MAP_X0, MAP_X1 = 30, 870
MAP_Y0, MAP_Y1 = 68, 1348


def proj(lon: float, lat: float) -> tuple[float, float]:
    """將經緯度轉換為畫布像素座標。"""
    x = MAP_X0 + (lon - LON_MIN) / (LON_MAX - LON_MIN) * (MAP_X1 - MAP_X0)
    y = MAP_Y1 - (lat - LAT_MIN) / (LAT_MAX - LAT_MIN) * (MAP_Y1 - MAP_Y0)
    return round(x, 1), round(y, 1)


DAYS = {
    "D1": {"label": "D1 3/4(四) 實線", "color": "#0F2C59", "dash": "none", "width": 3.8},
    "D2": {"label": "D2 3/5(五) 長虛線", "color": "#145A32", "dash": "14,6", "width": 3.6},
    "D3": {"label": "D3 3/6(六) 點劃線", "color": "#8B1E24", "dash": "12,5,3,5", "width": 3.6},
    "D4": {"label": "D4 3/7(日) 短虛線", "color": "#8A4300", "dash": "6,5", "width": 3.6},
    "D5": {"label": "D5 3/8(一) 密集點線", "color": "#5B2C6F", "dash": "2.5,5", "width": 3.8},
}

# 所有景點座標與防重疊文字偏移
PLACES: dict[str, dict[str, object]] = {
    "hotel": {
        "lon": 139.7860, "lat": 35.6974,
        "name": "★ 淺草橋飯店(基地)",
        "dx": 10, "dy": 22, "anchor": "middle", "hub": True,
    },
    "haneda": {
        "lon": 139.8060, "lat": 35.6170,
        "name": "羽田T3・花山烏龍(D1/D5)",
        "dx": -12, "dy": 6, "anchor": "end", "airport": True,
    },
    "odaiba": {
        "lon": 139.7760, "lat": 35.6295,
        "name": "台場EXPO/鋼彈(D1)",
        "dx": -12, "dy": -10, "anchor": "end",
    },
    "ueno": {
        "lon": 139.7765, "lat": 35.7138,
        "name": "上野LA COCORICO(D1)/鳥光國(D4)",
        "dx": -10, "dy": -14, "anchor": "end",
    },
    "hongo": {
        "lon": 139.7568, "lat": 35.7042,
        "name": "本鄉STEP SPORTS(D1)",
        "dx": -12, "dy": 16, "anchor": "end",
    },
    "asakusa": {
        "lon": 139.7967, "lat": 35.7160,
        "name": "淺草寺龜十(D2)/ROCKZA(D4)",
        "dx": -12, "dy": -16, "anchor": "middle",
    },
    "skytree": {
        "lon": 139.8107, "lat": 35.7101,
        "name": "晴空塔/千房(D2)",
        "dx": 8, "dy": 22, "anchor": "end",
    },
    "nact": {
        "lon": 139.7263, "lat": 35.6653,
        "name": "國立新美術館(D2)",
        "dx": 14, "dy": 8, "anchor": "start",
    },
    "roppongi": {
        "lon": 139.7292, "lat": 35.6592,
        "name": "六本木之丘/森美/茶泡飯(D2)",
        "dx": 10, "dy": 18, "anchor": "start",
    },
    "takanawa": {
        "lon": 139.7401, "lat": 35.6364,
        "name": "NEWoMan高輪LUFTBAUM(D4)",
        "dx": -12, "dy": 16, "anchor": "middle",
    },
    "hanegi": {
        "lon": 139.6552, "lat": 35.6578,
        "name": "羽根木公園賞梅(D3)",
        "dx": 8, "dy": -14, "anchor": "start",
    },
    "imperial": {
        "lon": 139.7528, "lat": 35.6852,
        "name": "皇居試跑(D3)",
        "dx": -10, "dy": -10, "anchor": "end",
    },
    "stadium": {
        "lon": 139.7145, "lat": 35.6779,
        "name": "外苑/國立競技場(D3)",
        "dx": 10, "dy": -10, "anchor": "start",
    },
    "shibuya": {
        "lon": 139.7016, "lat": 35.6535,
        "name": "澀谷Miraflores/RADIO EVA(D3)",
        "dx": 10, "dy": 22, "anchor": "middle",
    },
    "harajuku": {
        "lon": 139.7068, "lat": 35.6665,
        "name": "原宿PUMA/Oakley/adidas(D3)",
        "dx": -16, "dy": -18, "anchor": "start",
    },
    "shinjuku_e": {
        "lon": 139.7024, "lat": 35.6915,
        "name": "新宿Alpen/adidas(D3)",
        "dx": 12, "dy": 18, "anchor": "start",
    },
    "tocho": {
        "lon": 139.6917, "lat": 35.6896,
        "name": "希爾頓/三國一/都廳(D3・D4起點)",
        "dx": -6, "dy": -18, "anchor": "start",
    },
    "tokyo_st": {
        "lon": 139.7671, "lat": 35.6812,
        "name": "東京站/大丸/終點(D4)",
        "dx": 10, "dy": 16, "anchor": "start",
    },
    "shimbashi": {
        "lon": 139.7575, "lat": 35.6664,
        "name": "新橋Y's Road(D4)",
        "dx": 12, "dy": 14, "anchor": "start",
    },
    "akiba": {
        "lon": 139.7731, "lat": 35.6984,
        "name": "秋葉原Bic/唐吉(D4)",
        "dx": -12, "dy": 14, "anchor": "end",
    },
    "okachimachi": {
        "lon": 139.7747, "lat": 35.7068,
        "name": "御徒町泳具藥妝(D1)",
        "dx": -12, "dy": -4, "anchor": "end",
    },
}

ROUTES: dict[str, list[tuple[str, str, float]]] = {
    "D1": [
        ("haneda", "odaiba", -14),
        ("odaiba", "hotel", 24),
        ("hotel", "hongo", 12),
        ("hongo", "ueno", -14),
        ("ueno", "okachimachi", -6),
        ("okachimachi", "hotel", 10),
    ],
    "D2": [
        ("hotel", "asakusa", 18),
        ("asakusa", "skytree", -10),
        ("skytree", "nact", 36),
        ("nact", "roppongi", -6),
        ("roppongi", "hotel", 26),
    ],
    "D3": [
        ("hotel", "imperial", -12),
        ("imperial", "stadium", -10),
        ("stadium", "shibuya", 14),
        ("shibuya", "harajuku", -8),
        ("harajuku", "hanegi", 18),
        ("hanegi", "tocho", -16),
        ("tocho", "shinjuku_e", -8),
        ("shinjuku_e", "tocho", 10),
        ("tocho", "hotel", -36),
    ],
    "D4": [
        ("tocho", "tokyo_st", 22),
        ("tokyo_st", "hotel", -14),
        ("hotel", "shimbashi", 20),
        ("shimbashi", "takanawa", 10),
        ("takanawa", "akiba", -26),
        ("akiba", "ueno", -8),
        ("ueno", "asakusa", -14),
    ],
    "D5": [
        ("hotel", "haneda", 42),
    ],
}


def quad_curve_path(p1: tuple[float, float], p2: tuple[float, float], offset: float) -> str:
    x1, y1 = p1
    x2, y2 = p2
    mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length, dx / length
    cx, cy = mx + nx * offset, my + ny * offset
    t_end = max(0.76, 1.0 - 11.0 / length)
    ex = (1 - t_end) ** 2 * x1 + 2 * (1 - t_end) * t_end * cx + t_end ** 2 * x2
    ey = (1 - t_end) ** 2 * y1 + 2 * (1 - t_end) * t_end * cy + t_end ** 2 * y2
    return f"M {x1:.1f},{y1:.1f} Q {cx:.1f},{cy:.1f} {ex:.1f},{ey:.1f}"


def build_svg() -> str:
    sumida_pts = [
        proj(139.804, 35.736),
        proj(139.802, 35.716),
        proj(139.795, 35.702),
        proj(139.791, 35.692),
        proj(139.787, 35.676),
        proj(139.776, 35.660),
        proj(139.768, 35.645),
    ]
    bay_coast_pts = [
        proj(139.742, 35.610),
        proj(139.754, 35.642),
        proj(139.768, 35.648),
        proj(139.782, 35.652),
        proj(139.798, 35.645),
        proj(139.822, 35.640),
    ]
    yamanote_pts = [
        proj(139.7109, 35.7295),
        proj(139.7005, 35.6909),
        proj(139.7016, 35.6580),
        proj(139.7388, 35.6284),
        proj(139.7582, 35.6664),
        proj(139.7671, 35.6812),
        proj(139.7731, 35.6984),
        proj(139.7773, 35.7138),
        proj(139.7540, 35.7320),
    ]

    def pts_str(pts: list[tuple[float, float]]) -> str:
        return " ".join(f"{x},{y}" for x, y in pts)

    markers = []
    for key, cfg in DAYS.items():
        markers.append(
            f'<marker id="arr-{key}" viewBox="0 0 10 10" refX="7" refY="5" '
            f'markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
            f'<path d="M 0 1.2 L 9 5 L 0 8.8 z" fill="{cfg["color"]}"/></marker>'
        )

    route_elems = []
    for day_key, segs in ROUTES.items():
        cfg = DAYS[day_key]
        dash_attr = f' stroke-dasharray="{cfg["dash"]}"' if cfg["dash"] != "none" else ""
        for src, dst, curve in segs:
            p1 = proj(float(PLACES[src]["lon"]), float(PLACES[src]["lat"]))
            p2 = proj(float(PLACES[dst]["lon"]), float(PLACES[dst]["lat"]))
            d_path = quad_curve_path(p1, p2, curve)
            route_elems.append(
                f'<path d="{d_path}" fill="none" stroke="{cfg["color"]}" '
                f'stroke-width="{cfg["width"]}"{dash_attr} '
                f'stroke-linecap="round" marker-end="url(#arr-{day_key})" opacity="0.93"/>'
            )

    node_elems = []
    label_elems = []
    for pid, info in PLACES.items():
        x, y = proj(float(info["lon"]), float(info["lat"]))
        is_hub = bool(info.get("hub"))
        is_air = bool(info.get("airport"))
        if is_hub:
            node_elems.append(
                f'<circle cx="{x}" cy="{y}" r="11" fill="#FFFFFF" stroke="#000000" stroke-width="3.5"/>'
                f'<circle cx="{x}" cy="{y}" r="5" fill="#0F2C59"/>'
            )
            font_size = 19.5
            txt_color = "#0F2C59"
        elif is_air:
            node_elems.append(
                f'<rect x="{x-9}" y="{y-9}" width="18" height="18" rx="3" fill="#FFFFFF" stroke="#5B2C6F" stroke-width="3"/>'
                f'<circle cx="{x}" cy="{y}" r="4" fill="#5B2C6F"/>'
            )
            font_size = 18
            txt_color = "#5B2C6F"
        else:
            name_str = str(info["name"])
            stroke_c = "#0F2C59"
            if "(D2)" in name_str:
                stroke_c = "#145A32"
            elif "(D3" in name_str:
                stroke_c = "#8B1E24"
            elif "(D4)" in name_str:
                stroke_c = "#8A4300"
            node_elems.append(
                f'<circle cx="{x}" cy="{y}" r="7.5" fill="#FFFFFF" stroke="{stroke_c}" stroke-width="3"/>'
            )
            font_size = 17.5
            txt_color = "#111111"

        lx = x + float(info["dx"])
        ly = y + float(info["dy"])
        anchor = str(info["anchor"])
        label_elems.append(
            f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="{font_size}" '
            f'font-weight="700" fill="{txt_color}" '
            f'stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round" paint-order="stroke">'
            f'{info["name"]}</text>'
        )

    # 底部圖例：2 行排佈（上行 3 筆，下行 2 筆），字大清晰
    legend_items = []
    positions = [
        ("D1", 40, 1406),
        ("D2", 325, 1406),
        ("D3", 610, 1406),
        ("D4", 150, 1452),
        ("D5", 465, 1452),
    ]
    for day_key, x0, y0 in positions:
        cfg = DAYS[day_key]
        dash_attr = f' stroke-dasharray="{cfg["dash"]}"' if cfg["dash"] != "none" else ""
        legend_items.append(
            f'<line x1="{x0}" y1="{y0}" x2="{x0+46}" y2="{y0}" stroke="{cfg["color"]}" '
            f'stroke-width="4"{dash_attr} marker-end="url(#arr-{day_key})"/>'
            f'<text x="{x0+56}" y="{y0+6}" font-size="18.5" font-weight="700" fill="{cfg["color"]}">'
            f'{cfg["label"]}</text>'
        )

    sx, sy = proj(139.796, 35.676)
    bx, by = proj(139.795, 35.636)
    wx, wy = proj(139.734, 35.724)

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    {''.join(markers)}
  </defs>
  <style>
    text {{ font-family: "PingFang TC", "Hiragino Sans CNS", "Noto Sans TC", "Microsoft JhengHei", sans-serif; }}
  </style>

  <!-- 100% 純白底零塗滿 -->
  <rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>

  <!-- 外框與標題列 -->
  <rect x="10" y="10" width="{W-20}" height="{H-20}" rx="8" fill="#FFFFFF" stroke="#222222" stroke-width="2.2"/>
  <text x="28" y="45" font-size="22" font-weight="700" fill="#0F2C59">五天四夜全景點與路線示意圖</text>
  <text x="{W-28}" y="45" text-anchor="end" font-size="18" font-weight="700" fill="#333333">N ↑ 北</text>
  <line x1="20" y1="58" x2="{W-20}" y2="58" stroke="#555555" stroke-width="1.4"/>

  <!-- 地理參考線 -->
  <polygon points="{pts_str(yamanote_pts)}" fill="none" stroke="#BBBBBB" stroke-width="2" stroke-dasharray="5,5"/>
  <polyline points="{pts_str(sumida_pts)}" fill="none" stroke="#8FA8C8" stroke-width="3.6" stroke-linecap="round"/>
  <polyline points="{pts_str(bay_coast_pts)}" fill="none" stroke="#8FA8C8" stroke-width="2.4" stroke-dasharray="8,4"/>

  <text x="{sx+6}" y="{sy}" font-size="15.5" fill="#5A7290" font-weight="600">隅田川</text>
  <text x="{bx}" y="{by}" font-size="16" fill="#5A7290" font-weight="600">東京灣</text>
  <text x="{wx}" y="{wy}" font-size="15" fill="#777777">山手線環狀</text>

  <!-- 五日路線層 -->
  {''.join(route_elems)}

  <!-- 地點節點層 -->
  {''.join(node_elems)}

  <!-- 地點文字標籤層 -->
  {''.join(label_elems)}

  <!-- 底部圖例列 -->
  <line x1="20" y1="1368" x2="{W-20}" y2="1368" stroke="#555555" stroke-width="1.4"/>
  {''.join(legend_items)}
</svg>
"""
    return svg


def render_png(svg_path: Path, png_path: Path) -> None:
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html, body {{ margin: 0; padding: 0; background: #FFFFFF; width: {W}px; height: {H}px; overflow: hidden; }}
</style></head><body>{svg_path.read_text(encoding='utf-8')}</body></html>"""
    html_path = svg_path.with_suffix(".html")
    html_path.write_text(html, encoding="utf-8")
    subprocess.run(
        [
            "playwright",
            "screenshot",
            "--viewport-size",
            f"{W},{H}",
            f"file://{html_path}",
            str(png_path),
        ],
        check=True,
    )
    html_path.unlink(missing_ok=True)


def main() -> None:
    SVG_PATH.write_text(build_svg(), encoding="utf-8")
    render_png(SVG_PATH, PNG_PATH)
    print(f"✅ 已產生直式省墨路線地圖：{PNG_PATH} ({PNG_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
