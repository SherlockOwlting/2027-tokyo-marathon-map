"""產生 2027 東京馬拉松五日行程「直式・純白底省墨高對比」交通軌道與確切景點地圖（SVG -> PNG）。

專為「橫式 A4 中央欄」設計（900 x 1500 px）：
1. 100% 純白底 (#FFFFFF)，零塗滿色塊，極致省墨。
2. 參照 GitHub HTML 離線圖資與實際搭乘軌道（tools/doc_map_geo.json），呈現：
   - 黑虛線：東京 23 區行政分區界線（去重拼接）
   - 黑實線：東京灣真實海岸線與主要公園地理輪廓
   - 實際用到之四大軌道系統（取代水文）：JR線（黑白枕木鐵軌）、電車線（單軌／臨海／百合海鷗雙軌）、地鐵線（Metro／都營藍實線）、私鐵線（京急／京王／小田急湖青線）
3. 五日採用高區辨代表色搭配五種不同實心幾何形狀（● 圓形 / ■ 正方形 / ▲ 三角形 / ◆ 菱形 / ⬟ 五邊形）標記確切景點。
"""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
GEO_JSON = PROJECT_ROOT / "tools" / "doc_map_geo.json"
SVG_PATH = PROJECT_ROOT / "2027_tokyo_route_map_portrait.svg"
PNG_PATH = PROJECT_ROOT / "2027_tokyo_route_map_portrait.png"

# 畫布字級常數（配合加寬加高畫布再放大一級，使紙上實測與兩側內文同級清晰）
TITLE_FONT_SIZE = 26.5
COMPASS_FONT_SIZE = 22.0
HUB_LABEL_FONT_SIZE = 23.0
STOP_LABEL_FONT_SIZE = 21.5
STOP_LABEL_STROKE_W = 6.8
WARD_LABEL_FONT_SIZE = 18.0
BAY_LABEL_FONT_SIZE = 20.5
PARK_LABEL_FONT_SIZE = 16.5
RAIL_TAG_FONT_SIZE = 16.0
SCALE_FONT_SIZE = 17.5
LEGEND_DAY_FONT_SIZE = 20.5
LEGEND_LINE_R2_FONT_SIZE = 19.0
LEGEND_LINE_R3_FONT_SIZE = 19.5
LEGEND_FOOTNOTE_FONT_SIZE = 19.0
BADGE_SCALE = 1.12

# 直式加寬畫布尺寸（精準對應橫式 A4 中央欄 386 x 540 pt，寬高比 0.714）
W = 1050
H = 1470

# 真實緯度餘弦比例投影（涵蓋南至羽田 T3、西至世田谷羽根木、北至淺草上野、東至晴空塔）
LON_MIN, LON_MAX = 139.626, 139.840
LAT_MIN, LAT_MAX = 35.524, 35.734

MAP_X0, MAP_X1 = 20, 1030
MAP_W = MAP_X1 - MAP_X0  # 1010
COS_LAT = math.cos(math.radians((LAT_MIN + LAT_MAX) / 2.0))
MAP_H = round(MAP_W * (LAT_MAX - LAT_MIN) / ((LON_MAX - LON_MIN) * COS_LAT))
MAP_Y0 = 64
MAP_Y1 = MAP_Y0 + MAP_H


def proj(lon: float, lat: float) -> tuple[float, float]:
    """將經緯度轉換為等比例畫布座標。"""
    x = MAP_X0 + (lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W
    y = MAP_Y1 - (lat - LAT_MIN) / (LAT_MAX - LAT_MIN) * MAP_H
    return round(x, 1), round(y, 1)


# 五日高對比代表色＋專屬實心形狀（徹底拉開 D3 紅▲ 與 D4 金橘◆、D1 寶藍● 與 D5 濃紫⬟ 辨識度）
DAYS: dict[str, dict[str, str]] = {
    "D1": {"label": "D1 3/4(四)", "color": "#1D4ED8", "shape": "circle", "num_fill": "#FFFFFF"},
    "D2": {"label": "D2 3/5(五)", "color": "#15803D", "shape": "square", "num_fill": "#FFFFFF"},
    "D3": {"label": "D3 3/6(六)", "color": "#DC2626", "shape": "triangle", "num_fill": "#FFFFFF"},
    "D4": {"label": "D4 3/7(日)", "color": "#D97706", "shape": "diamond", "num_fill": "#FFFFFF"},
    "D5": {"label": "D5 3/8(一)", "color": "#7E22CE", "shape": "pentagon", "num_fill": "#FFFFFF"},
}

# 確切景點標記清單（座標與 GitHub HTML 行程一致）
STOPS: list[dict[str, object]] = [
    # --- 共宿基地 ---
    {
        "day": "HUB", "num": "★", "name": "淺草橋飯店(基地)",
        "lat": 35.6974, "lng": 139.7860,
        "b_dx": 0, "b_dy": 0, "l_dx": 10, "l_dy": 26, "anchor": "start", "leader": True,
    },
    # --- Day 1 (#1D4ED8 實心圓形 ●) ---
    {
        "day": "D1", "num": "1", "name": "羽田機場 T3 (D1抵/D5離)",
        "lat": 35.5446, "lng": 139.7676,
        "b_dx": -13, "b_dy": -7, "l_dx": -28, "l_dy": -26, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "2a", "name": "台場 DiverCity(鋼彈/哆啦)",
        "lat": 35.6251, "lng": 139.7756,
        "b_dx": 0, "b_dy": 0, "l_dx": -18, "l_dy": -4, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "2b", "name": "Big Sight(EXPO)",
        "lat": 35.6300, "lng": 139.7945,
        "b_dx": 0, "b_dy": 0, "l_dx": -14, "l_dy": -26, "anchor": "middle", "leader": True,
    },
    {
        "day": "D1", "num": "3", "name": "本鄉 STEP SPORTS",
        "lat": 35.7042, "lng": 139.7568,
        "b_dx": 0, "b_dy": 0, "l_dx": -24, "l_dy": -32, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "4", "name": "上野 LA COCORICO",
        "lat": 35.7138, "lng": 139.7773,
        "b_dx": 8, "b_dy": -8, "l_dx": -92, "l_dy": -68, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "5", "name": "御徒町泳具・Seria丸井",
        "lat": 35.7074, "lng": 139.7747,
        "b_dx": 0, "b_dy": 4, "l_dx": -106, "l_dy": 16, "anchor": "end", "leader": True,
    },
    # --- Day 2 (#15803D 實心正方形 ■) ---
    {
        "day": "D2", "num": "1", "name": "淺草寺・雷門",
        "lat": 35.7148, "lng": 139.7967,
        "b_dx": 7, "b_dy": -9, "l_dx": 26, "l_dy": -52, "anchor": "start", "leader": True,
    },
    {
        "day": "D2", "num": "2", "name": "龜十銅鑼燒",
        "lat": 35.7111, "lng": 139.7960,
        "b_dx": 8, "b_dy": 9, "l_dx": 30, "l_dy": -10, "anchor": "start", "leader": True,
    },
    {
        "day": "D2", "num": "3", "name": "晴空塔・Solamachi・千房",
        "lat": 35.7101, "lng": 139.8107,
        "b_dx": 0, "b_dy": 0, "l_dx": 42, "l_dy": 48, "anchor": "end", "leader": True,
    },
    {
        "day": "D2", "num": "4", "name": "國立新美術館",
        "lat": 35.6653, "lng": 139.7263,
        "b_dx": 0, "b_dy": 0, "l_dx": 14, "l_dy": -24, "anchor": "start", "leader": True,
    },
    {
        "day": "D2", "num": "5", "name": "六本木之丘・森美・茶泡飯",
        "lat": 35.6608, "lng": 139.7299,
        "b_dx": 0, "b_dy": 0, "l_dx": 16, "l_dy": 22, "anchor": "start", "leader": True,
    },
    # --- Day 3 (#DC2626 實心正三角形 ▲) ---
    {
        "day": "D3", "num": "1", "name": "皇居 5K 試跑",
        "lat": 35.6852, "lng": 139.7528,
        "b_dx": 0, "b_dy": 0, "l_dx": 14, "l_dy": -28, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "2", "name": "外苑＆國立競技場",
        "lat": 35.6779, "lng": 139.7145,
        "b_dx": 0, "b_dy": 0, "l_dx": 16, "l_dy": -12, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "3", "name": "澀谷 Miraflores",
        "lat": 35.6562, "lng": 139.7016,
        "b_dx": 0, "b_dy": 0, "l_dx": 16, "l_dy": 22, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "4a", "name": "澀谷 PARCO EVA",
        "lat": 35.6620, "lng": 139.6987,
        "b_dx": 0, "b_dy": 0, "l_dx": -18, "l_dy": 10, "anchor": "end", "leader": True,
    },
    {
        "day": "D3", "num": "4b", "name": "原宿運動三店(宮下/Oakley/PUMA)",
        "lat": 35.6666, "lng": 139.7068,
        "b_dx": 0, "b_dy": 0, "l_dx": -296, "l_dy": -26, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "5", "name": "羽根木公園賞梅",
        "lat": 35.6578, "lng": 139.6552,
        "b_dx": 0, "b_dy": 0, "l_dx": -6, "l_dy": 36, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "6", "name": "新宿希爾頓",
        "lat": 35.6924, "lng": 139.6911,
        "b_dx": -6, "b_dy": -11, "l_dx": -24, "l_dy": -28, "anchor": "end", "leader": True,
    },
    {
        "day": "D3", "num": "7", "name": "東京都廳 45F / 東馬起點",
        "lat": 35.6896, "lng": 139.6917,
        "b_dx": -13, "b_dy": 11, "l_dx": -228, "l_dy": 38, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "8", "name": "三國一烏龍麵",
        "lat": 35.6901, "lng": 139.6976,
        "b_dx": 0, "b_dy": -11, "l_dx": 12, "l_dy": -46, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "9", "name": "新宿 Alpen・Kiddy・Seria",
        "lat": 35.6908, "lng": 139.7024,
        "b_dx": 11, "b_dy": 6, "l_dx": 22, "l_dy": 22, "anchor": "start", "leader": True,
    },
    # --- Day 4 (#D97706 實心菱形 ◆) ---
    {
        "day": "D4", "num": "1", "name": "",  # 與 D3⑦ 都廳同址共用標籤
        "lat": 35.6896, "lng": 139.6917,
        "b_dx": 11, "b_dy": 14, "l_dx": 0, "l_dy": 0, "anchor": "start", "leader": False,
    },
    {
        "day": "D4", "num": "2", "name": "東京站・大丸・Kiddy・3COINS",
        "lat": 35.6812, "lng": 139.7671,
        "b_dx": 0, "b_dy": 0, "l_dx": 22, "l_dy": 22, "anchor": "start", "leader": True,
    },
    {
        "day": "D4", "num": "3", "name": "新橋 Y's Road 三鐵館",
        "lat": 35.6664, "lng": 139.7575,
        "b_dx": 0, "b_dy": 0, "l_dx": 18, "l_dy": 6, "anchor": "start", "leader": True,
    },
    {
        "day": "D4", "num": "4", "name": "NEWoMan 高輪",
        "lat": 35.6364, "lng": 139.7401,
        "b_dx": 0, "b_dy": 0, "l_dx": -18, "l_dy": 4, "anchor": "end", "leader": True,
    },
    {
        "day": "D4", "num": "5", "name": "秋葉原 Bic・唐吉・Animate",
        "lat": 35.6984, "lng": 139.7731,
        "b_dx": 0, "b_dy": 0, "l_dx": -18, "l_dy": 20, "anchor": "end", "leader": True,
    },
    {
        "day": "D4", "num": "6", "name": "上野 鳥光國",
        "lat": 35.7124, "lng": 139.7745,
        "b_dx": -9, "b_dy": 6, "l_dx": -34, "l_dy": -26, "anchor": "end", "leader": True,
    },
    {
        "day": "D4", "num": "7", "name": "淺草 ROCKZA",
        "lat": 35.7135, "lng": 139.7932,
        "b_dx": -12, "b_dy": 0, "l_dx": -6, "l_dy": -52, "anchor": "end", "leader": True,
    },
    # --- Day 5 (#7E22CE 實心正五邊形 ⬟) ---
    {
        "day": "D5", "num": "1", "name": "",  # 與 D1① 羽田 T3 同址共用標籤
        "lat": 35.5446, "lng": 139.7676,
        "b_dx": 13, "b_dy": -7, "l_dx": 0, "l_dy": 0, "anchor": "start", "leader": False,
    },
    {
        "day": "D5", "num": "2", "name": "五代目花山烏龍麵",
        "lat": 35.5432, "lng": 139.7644,
        "b_dx": -7, "b_dy": 14, "l_dx": -28, "l_dy": 30, "anchor": "end", "leader": True,
    },
]


def pts_str(coords: list[list[float]]) -> str:
    return " ".join(f"{x},{y}" for x, y in (proj(c[1], c[0]) for c in coords))


def shape_svg(
    shape: str,
    cx: float,
    cy: float,
    fill: str,
    num: str,
    num_fill: str = "#FFFFFF",
    scale: float = 1.0,
) -> str:
    """繪製五種獨立實心幾何形狀徽章並居中顯示數字。"""
    wide = len(num) > 1
    f_size = (10.5 if wide else 12.8) * scale
    sw = 2.0 if scale >= 0.9 else 1.5

    if shape == "circle":
        r = (12.0 if wide else 11.0) * scale
        geom = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{fill}" stroke="#FFFFFF" stroke-width="{sw}"/>'
        ty = cy + 4.3 * scale
    elif shape == "square":
        s = (11.5 if wide else 10.5) * scale
        geom = (
            f'<rect x="{cx-s:.1f}" y="{cy-s:.1f}" width="{2*s:.1f}" height="{2*s:.1f}" rx="{2.5*scale:.1f}" '
            f'fill="{fill}" stroke="#FFFFFF" stroke-width="{sw}"/>'
        )
        ty = cy + 4.3 * scale
    elif shape == "triangle":
        top = (16.5 if wide else 15.0) * scale
        half_w = (17.5 if wide else 15.5) * scale
        bot = (12.0 if wide else 11.0) * scale
        pts = f"{cx:.1f},{cy-top:.1f} {cx+half_w:.1f},{cy+bot:.1f} {cx-half_w:.1f},{cy+bot:.1f}"
        geom = f'<polygon points="{pts}" fill="{fill}" stroke="#FFFFFF" stroke-width="{sw}" stroke-linejoin="round"/>'
        f_size = (9.6 if wide else 11.8) * scale
        ty = cy + 7.2 * scale
    elif shape == "diamond":
        hw = (15.5 if wide else 14.5) * scale
        hh = (15.5 if wide else 14.5) * scale
        pts = f"{cx:.1f},{cy-hh:.1f} {cx+hw:.1f},{cy:.1f} {cx:.1f},{cy+hh:.1f} {cx-hw:.1f},{cy:.1f}"
        geom = f'<polygon points="{pts}" fill="{fill}" stroke="#FFFFFF" stroke-width="{sw}" stroke-linejoin="round"/>'
        f_size = (10.0 if wide else 12.2) * scale
        ty = cy + 4.3 * scale
    elif shape == "pentagon":
        r = 14.0 * scale
        verts = []
        for k in range(5):
            ang = math.radians(-90 + k * 72)
            verts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
        geom = f'<polygon points="{" ".join(verts)}" fill="{fill}" stroke="#FFFFFF" stroke-width="{sw}" stroke-linejoin="round"/>'
        f_size = 12.2 * scale
        ty = cy + 4.6 * scale
    else:
        geom = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{11*scale:.1f}" fill="{fill}" stroke="#FFFFFF" stroke-width="{sw}"/>'
        ty = cy + 4.3 * scale

    if num:
        return (
            geom
            + f'<text x="{cx:.1f}" y="{ty:.1f}" text-anchor="middle" font-size="{f_size:.1f}" '
              f'font-weight="700" fill="{num_fill}">{num}</text>'
        )
    return geom


def build_svg() -> str:
    geo = json.loads(GEO_JSON.read_text(encoding="utf-8"))
    rails = geo.get("rails", {})

    # 1. 黑虛線：行政分區（東京 23 區區界）
    ward_elems: list[str] = []
    for line in geo.get("ward_borders", []):
        ward_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#4B5563" '
            f'stroke-width="1.15" stroke-dasharray="5,4" stroke-linejoin="round" opacity="0.65"/>'
        )

    # 2. 黑實線：地理（海岸線與公園輪廓，純白零填色）
    geo_elems: list[str] = []
    for poly in geo.get("parks", []):
        geo_elems.append(
            f'<polygon points="{pts_str(poly)}" fill="none" stroke="#374151" '
            f'stroke-width="1.0" stroke-linejoin="round" opacity="0.68"/>'
        )
    for line in geo.get("coastlines", []):
        geo_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#111111" '
            f'stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round"/>'
        )

    # 3. 實際用到之四大軌道系統（取代藍線水文）
    rail_elems: list[str] = []
    # (a) 電車線（東京單軌／臨海線／百合海鷗號）：雙軌高架天藍線
    for line in rails.get("tram", []):
        ps = pts_str(line)
        rail_elems.append(
            f'<polyline points="{ps}" fill="none" stroke="#0369A1" stroke-width="4.2" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<polyline points="{ps}" fill="none" stroke="#BAE6FD" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>'
        )
    # (b) 私鐵線（京急線／京王井之頭線／小田急線）：青碧湖綠實線（帶細白襯邊防混淆）
    for line in rails.get("private", []):
        ps = pts_str(line)
        rail_elems.append(
            f'<polyline points="{ps}" fill="none" stroke="#FFFFFF" stroke-width="4.2" stroke-linejoin="round" stroke-linecap="round" opacity="0.85"/>'
            f'<polyline points="{ps}" fill="none" stroke="#0D9488" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round"/>'
        )
    # (c) 地鐵線（東京Metro／都營地下鐵）：清澈天藍實線
    for line in rails.get("subway", []):
        ps = pts_str(line)
        rail_elems.append(
            f'<polyline points="{ps}" fill="none" stroke="#FFFFFF" stroke-width="4.0" stroke-linejoin="round" stroke-linecap="round" opacity="0.82"/>'
            f'<polyline points="{ps}" fill="none" stroke="#0284C7" stroke-width="2.5" stroke-linejoin="round" stroke-linecap="round"/>'
        )
    # (d) JR線（山手／京濱東北／中央・總武）：經典日本地圖黑白格枕木線
    for line in rails.get("jr", []):
        ps = pts_str(line)
        rail_elems.append(
            f'<polyline points="{ps}" fill="none" stroke="#1F2937" stroke-width="4.0" stroke-linejoin="round" stroke-linecap="round"/>'
            f'<polyline points="{ps}" fill="none" stroke="#FFFFFF" stroke-width="2.0" stroke-dasharray="6,6" stroke-linejoin="round"/>'
        )

    # 4. 行政區名與重要地理地名標籤（低調輔助層）
    bg_label_elems: list[str] = []
    ward_label_coords = [
        ("台東区", 139.7845, 35.7225),
        ("墨田区", 139.8115, 35.6985),
        ("文京区", 139.7365, 35.7165),
        ("新宿区", 139.7120, 35.7060),
        ("千代田区", 139.7540, 35.6930),
        ("中央区", 139.7765, 35.6695),
        ("渋谷区", 139.6870, 35.6765),
        ("世田谷区", 139.6600, 35.6430),
        ("目黒区", 139.6920, 35.6355),
        ("港区", 139.7180, 35.6490),
        ("江東区", 139.8045, 35.6560),
        ("品川区", 139.7335, 35.6115),
        ("大田区", 139.7260, 35.5680),
    ]
    for wname, lon, lat in ward_label_coords:
        wx, wy = proj(lon, lat)
        bg_label_elems.append(
            f'<text x="{wx}" y="{wy}" text-anchor="middle" font-size="{WARD_LABEL_FONT_SIZE}" font-weight="600" '
            f'fill="#7A828C" stroke="#FFFFFF" stroke-width="3.8" paint-order="stroke" opacity="0.88">'
            f'{wname}</text>'
        )

    bx, by_sea = proj(139.7980, 35.5880)
    bg_label_elems.append(
        f'<text x="{bx}" y="{by_sea}" text-anchor="middle" font-size="{BAY_LABEL_FONT_SIZE}" font-weight="700" '
        f'fill="#64748B" stroke="#FFFFFF" stroke-width="4.2" paint-order="stroke" opacity="0.85">東京灣</text>'
    )

    park_labels = [
        ("皇居", 139.7535, 35.6808),
        ("代々木公園", 139.6948, 35.6672),
        ("新宿御苑", 139.7100, 35.6820),
    ]
    for txt, lon, lat in park_labels:
        px, py = proj(lon, lat)
        bg_label_elems.append(
            f'<text x="{px}" y="{py}" text-anchor="middle" font-size="{PARK_LABEL_FONT_SIZE}" font-weight="600" '
            f'fill="#4B5563" stroke="#FFFFFF" stroke-width="3.8" paint-order="stroke" opacity="0.88">{txt}</text>'
        )

    # 4b. 實際搭乘各路線名稱小標牌（空心白底色框，與實心形狀景點清楚區分）
    rail_label_elems: list[str] = []
    # (名稱, 文字lon, 文字lat, 顏色, 對齊, 可選導線終點(lon, lat))
    rail_tags = [
        ("JR中央・總武線", 139.6900, 35.7155, "#1F2937", "middle", (139.7230, 35.6935)),
        ("JR山手・京濱東北線", 139.7425, 35.6415, "#1F2937", "end", (139.7505, 35.6465)),
        ("東京單軌電車", 139.7660, 35.5760, "#0369A1", "start", (139.7495, 35.5735)),
        ("臨海線", 139.7590, 35.6165, "#0369A1", "middle", (139.7580, 35.6238)),
        ("百合海鷗號", 139.7720, 35.6410, "#0369A1", "start", (139.7585, 35.6425)),
        ("京急線", 139.7180, 35.5840, "#0D9488", "end", (139.7305, 35.5830)),
        ("京王井之頭線", 139.6860, 35.6475, "#0D9488", "middle", (139.6860, 35.6585)),
        ("小田急線", 139.6690, 35.6655, "#0D9488", "middle", (139.6745, 35.6645)),
        ("都營淺草線", 139.7765, 35.6490, "#0284C7", "start", (139.7575, 35.6565)),
        ("都營大江戶線", 139.7555, 35.6468, "#0284C7", "end", (139.7455, 35.6552)),
        ("半藏門線", 139.8050, 35.6845, "#0284C7", "middle", (139.7995, 35.6860)),
        ("千代田線", 139.7145, 35.6582, "#0284C7", "middle", (139.7190, 35.6638)),
        ("銀座線", 139.7850, 35.7082, "#0284C7", "middle", (139.7820, 35.7108)),
    ]
    for rname, rlon, rlat, rcol, ranchor, target_ll in rail_tags:
        rx_pt, ry_pt = proj(rlon, rlat)
        if target_ll is not None:
            tx, ty = proj(target_ll[0], target_ll[1])
            rail_label_elems.append(
                f'<line x1="{rx_pt}" y1="{ry_pt-3}" x2="{tx}" y2="{ty}" stroke="{rcol}" stroke-width="0.95" opacity="0.72"/>'
            )
        # 計算白底膠囊寬度（中文全形約 16.4px，英數半形約 10.0px）
        est_w = sum(16.4 if ord(ch) > 127 else 10.0 for ch in rname) + 14
        box_h = 24.5
        if ranchor == "start":
            bx0 = rx_pt - 5
        elif ranchor == "end":
            bx0 = rx_pt - est_w + 5
        else:
            bx0 = rx_pt - est_w / 2.0
        by0 = ry_pt - 17.5
        rail_label_elems.append(
            f'<rect x="{bx0:.1f}" y="{by0:.1f}" width="{est_w:.1f}" height="{box_h}" rx="4.5" '
            f'fill="#FFFFFF" stroke="{rcol}" stroke-width="1.3" opacity="0.95"/>'
            f'<text x="{rx_pt}" y="{ry_pt}" text-anchor="{ranchor}" font-size="{RAIL_TAG_FONT_SIZE}" font-weight="700" '
            f'fill="{rcol}">{rname}</text>'
        )

    # 5. 確切景點標記層（純座標點 + 導引線 + 五日專屬實心形狀徽章 + 標籤）
    pin_elems: list[str] = []
    leader_elems: list[str] = []
    badge_elems: list[str] = []
    label_elems: list[str] = []

    for stop in STOPS:
        day = str(stop["day"])
        num = str(stop["num"])
        name = str(stop["name"])
        x, y = proj(float(stop["lng"]), float(stop["lat"]))
        bx = x + float(stop["b_dx"])
        by = y + float(stop["b_dy"])
        lx = x + float(stop["l_dx"])
        ly = y + float(stop["l_dy"])
        anchor = str(stop["anchor"])

        is_hub = day == "HUB"
        if is_hub:
            color = "#0F2C59"
        else:
            color = DAYS[day]["color"]

        if bx != x or by != y:
            pin_elems.append(
                f'<circle cx="{x}" cy="{y}" r="2.8" fill="{color}" stroke="#FFFFFF" stroke-width="1"/>'
                f'<line x1="{x}" y1="{y}" x2="{bx}" y2="{by}" stroke="#555555" stroke-width="1"/>'
            )

        if is_hub:
            badge_elems.append(
                f'<circle cx="{bx}" cy="{by}" r="14.0" fill="#0F2C59" stroke="#FFFFFF" stroke-width="2.5"/>'
                f'<circle cx="{bx}" cy="{by}" r="14.0" fill="none" stroke="#111111" stroke-width="1.2"/>'
                f'<text x="{bx}" y="{by+5.5}" text-anchor="middle" font-size="17" font-weight="700" fill="#FDE047">★</text>'
            )
            txt_size = HUB_LABEL_FONT_SIZE
            txt_col = "#0F2C59"
        else:
            dcfg = DAYS[day]
            badge_elems.append(shape_svg(dcfg["shape"], bx, by, color, num, dcfg["num_fill"], scale=BADGE_SCALE))
            txt_size = STOP_LABEL_FONT_SIZE
            txt_col = color

        if anchor == "start":
            lx = min(lx, MAP_X1 - 8)
        elif anchor == "end":
            lx = max(lx, MAP_X0 + 8)

        if name:
            if stop.get("leader"):
                tx_end = lx + (-4 if anchor == "start" else (4 if anchor == "end" else 0))
                ty_end = ly - 5
                leader_elems.append(
                    f'<line x1="{bx}" y1="{by}" x2="{tx_end}" y2="{ty_end}" stroke="{color}" '
                    f'stroke-width="1.1" opacity="0.68"/>'
                )
            label_elems.append(
                f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="{txt_size}" font-weight="700" '
                f'fill="{txt_col}" stroke="#FFFFFF" stroke-width="{STOP_LABEL_STROKE_W}" stroke-linejoin="round" '
                f'paint-order="stroke">{name}</text>'
            )

    # 6. 底部圖例列（第 1 列：五日形狀與代表色｜第 2 列：底圖與 JR／電車｜第 3 列：地鐵／私鐵）
    legend_items: list[str] = []
    day_legend = [
        ("HUB", "住宿基地", 24, 1330),
        ("D1", "D1 3/4(四)", 182, 1330),
        ("D2", "D2 3/5(五)", 356, 1330),
        ("D3", "D3 3/6(六)", 530, 1330),
        ("D4", "D4 3/7(日)", 704, 1330),
        ("D5", "D5 3/8(一)", 878, 1330),
    ]
    for dk, lbl, x0, y0 in day_legend:
        if dk == "HUB":
            legend_items.append(
                f'<circle cx="{x0+12}" cy="{y0-7}" r="11.5" fill="#0F2C59"/>'
                f'<text x="{x0+12}" y="{y0-1.5}" text-anchor="middle" font-size="14.5" font-weight="700" fill="#FDE047">★</text>'
                f'<text x="{x0+30}" y="{y0}" font-size="{LEGEND_DAY_FONT_SIZE}" font-weight="700" fill="#0F2C59">{lbl}</text>'
            )
        else:
            dcfg = DAYS[dk]
            legend_items.append(shape_svg(dcfg["shape"], x0 + 12, y0 - 7, dcfg["color"], "", scale=0.92))
            legend_items.append(
                f'<text x="{x0+30}" y="{y0}" font-size="{LEGEND_DAY_FONT_SIZE}" font-weight="700" fill="{dcfg["color"]}">{lbl}</text>'
            )

    # 第 2 列：行政區界 ＋ 地理海岸/公園 ＋ JR線 ＋ 電車線
    y_r2 = 1374
    legend_items.append(
        f'<line x1="24" y1="{y_r2-6}" x2="58" y2="{y_r2-6}" stroke="#4B5563" stroke-width="1.6" stroke-dasharray="5,4"/>'
        f'<text x="65" y="{y_r2}" font-size="{LEGEND_LINE_R2_FONT_SIZE}" font-weight="700" fill="#222222">行政分區</text>'
        f'<line x1="164" y1="{y_r2-6}" x2="198" y2="{y_r2-6}" stroke="#111111" stroke-width="2.2"/>'
        f'<text x="205" y="{y_r2}" font-size="{LEGEND_LINE_R2_FONT_SIZE}" font-weight="700" fill="#222222">地理海岸／公園</text>'
        f'<line x1="364" y1="{y_r2-6}" x2="400" y2="{y_r2-6}" stroke="#1F2937" stroke-width="4.4"/>'
        f'<line x1="364" y1="{y_r2-6}" x2="400" y2="{y_r2-6}" stroke="#FFFFFF" stroke-width="2.0" stroke-dasharray="6,6"/>'
        f'<text x="407" y="{y_r2}" font-size="{LEGEND_LINE_R2_FONT_SIZE}" font-weight="700" fill="#1F2937">JR線 (山手/京濱/總武)</text>'
        f'<line x1="664" y1="{y_r2-6}" x2="700" y2="{y_r2-6}" stroke="#0369A1" stroke-width="4.4"/>'
        f'<line x1="664" y1="{y_r2-6}" x2="700" y2="{y_r2-6}" stroke="#BAE6FD" stroke-width="1.8"/>'
        f'<text x="707" y="{y_r2}" font-size="{LEGEND_LINE_R2_FONT_SIZE}" font-weight="700" fill="#0369A1">電車線 (單軌/臨海/海鷗)</text>'
    )

    # 第 3 列：地鐵線 ＋ 私鐵線
    y_r3 = 1412
    legend_items.append(
        f'<line x1="24" y1="{y_r3-6}" x2="60" y2="{y_r3-6}" stroke="#0284C7" stroke-width="3.0"/>'
        f'<text x="67" y="{y_r3}" font-size="{LEGEND_LINE_R3_FONT_SIZE}" font-weight="700" fill="#0284C7">地鐵線 (淺草/大江戶/半藏門/千代田/銀座)</text>'
        f'<line x1="556" y1="{y_r3-6}" x2="592" y2="{y_r3-6}" stroke="#0D9488" stroke-width="3.0"/>'
        f'<text x="599" y="{y_r3}" font-size="{LEGEND_LINE_R3_FONT_SIZE}" font-weight="700" fill="#0D9488">私鐵線 (京急/京王井之頭/小田急)</text>'
    )

    legend_items.append(
        f'<text x="{W/2:.0f}" y="1448" text-anchor="middle" font-size="{LEGEND_FOOTNOTE_FONT_SIZE}" font-weight="600" fill="#4B5563">'
        '各日實心形狀內數字＝造訪順序｜軌道僅顯示本行程實際搭乘段（尚未疊加跨站箭頭）</text>'
    )

    km3_deg_lon = 3.0 / (111.32 * COS_LAT)
    km3_px = round(km3_deg_lon / (LON_MAX - LON_MIN) * MAP_W, 1)
    sx0, sy0 = MAP_X0 + 18, MAP_Y1 - 18
    scale_bar = (
        f'<rect x="{sx0-6}" y="{sy0-26}" width="{km3_px+72}" height="32" rx="4" fill="#FFFFFF" opacity="0.88"/>'
        f'<line x1="{sx0}" y1="{sy0}" x2="{sx0+km3_px}" y2="{sy0}" stroke="#111111" stroke-width="2.4"/>'
        f'<line x1="{sx0}" y1="{sy0-6}" x2="{sx0}" y2="{sy0+2}" stroke="#111111" stroke-width="2.2"/>'
        f'<line x1="{sx0+km3_px}" y1="{sy0-6}" x2="{sx0+km3_px}" y2="{sy0+2}" stroke="#111111" stroke-width="2.2"/>'
        f'<text x="{sx0+km3_px+8}" y="{sy0+3}" font-size="{SCALE_FONT_SIZE}" font-weight="700" fill="#111111">3 km</text>'
    )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
  <defs>
    <clipPath id="map-clip">
      <rect x="{MAP_X0}" y="{MAP_Y0}" width="{MAP_W}" height="{MAP_H}"/>
    </clipPath>
  </defs>
  <style>
    text {{ font-family: "PingFang TC", "Hiragino Sans CNS", "Noto Sans TC", "Microsoft JhengHei", sans-serif; }}
  </style>

  <!-- 100% 純白底零塗滿 -->
  <rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>

  <!-- 外框與標題列 -->
  <rect x="10" y="10" width="{W-20}" height="{H-20}" rx="8" fill="#FFFFFF" stroke="#222222" stroke-width="2.2"/>
  <text x="26" y="46" font-size="{TITLE_FONT_SIZE}" font-weight="700" fill="#0F2C59">五天四夜東京鐵道與確切景點分布圖</text>
  <text x="{W-26}" y="46" text-anchor="end" font-size="{COMPASS_FONT_SIZE}" font-weight="700" fill="#333333">N ↑ 北</text>

  <!-- 地圖框線與裁切區 -->
  <rect x="{MAP_X0}" y="{MAP_Y0}" width="{MAP_W}" height="{MAP_H}" fill="#FFFFFF" stroke="#444444" stroke-width="1.3"/>
  <g clip-path="url(#map-clip)">
    <!-- 1. 黑虛線：行政分區 -->
    {''.join(ward_elems)}
    <!-- 2. 黑實線：海岸線與地理輪廓 -->
    {''.join(geo_elems)}
    <!-- 3. 四大實搭鐵道網（JR / 電車 / 地鐵 / 私鐵） -->
    {''.join(rail_elems)}
    <!-- 輔助區名與地名 -->
    {''.join(bg_label_elems)}
    <!-- 各鐵路線名稱標牌 -->
    {''.join(rail_label_elems)}
    <!-- 導引線與五種形狀景點標記 -->
    {''.join(leader_elems)}
    {''.join(pin_elems)}
    {''.join(badge_elems)}
    {''.join(label_elems)}
    {scale_bar}
  </g>

  <!-- 底部圖例 -->
  <line x1="20" y1="1296" x2="{W-20}" y2="1296" stroke="#555555" stroke-width="1.3"/>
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
    try:
        cmd = ["playwright", "screenshot"]
        if Path("/Applications/Google Chrome.app").exists():
            cmd.extend(["--channel", "chrome"])
        cmd.extend(["--viewport-size", f"{W},{H}", f"file://{html_path}", str(png_path)])
        subprocess.run(cmd, check=True)
    finally:
        html_path.unlink(missing_ok=True)


def main() -> None:
    SVG_PATH.write_text(build_svg(), encoding="utf-8")
    render_png(SVG_PATH, PNG_PATH)
    print(f"✅ 已產生直式軌道景點地圖：{PNG_PATH} ({PNG_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
