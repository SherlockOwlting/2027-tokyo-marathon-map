"""產生 2027 東京馬拉松五日行程「直式・純白底省墨高對比」地理與確切景點地圖（SVG -> PNG）。

專為「橫式 A4 中央欄」設計（900 x 1500 px）：
1. 100% 純白底 (#FFFFFF)，零塗滿色塊，極致省墨。
2. 參照 GitHub HTML 離線向量圖資（tools/doc_map_geo.json），呈現：
   - 黑虛線：東京 23 區行政分區界線（去重拼接）
   - 黑實線：東京灣真實海岸線（含台場／晴海／品川／羽田輪廓）與主要公園地理輪廓
   - 藍實線：隅田川、多摩川、神田川、目黑川、運河與皇居護城河水文
3. 依五日專屬高對比代表色標註確切景點與順序編號（本版先行檢視景點分布，不繪製箭頭路線）。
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

# 直式畫布尺寸（適配橫式 A4 中央欄 282 x 470 pt）
W = 900
H = 1500

# 真實緯度餘弦比例投影（涵蓋南至羽田 T3、西至世田谷羽根木、北至淺草上野、東至晴空塔）
LON_MIN, LON_MAX = 139.642, 139.822
LAT_MIN, LAT_MAX = 35.524, 35.734

MAP_X0, MAP_X1 = 20, 880
MAP_W = MAP_X1 - MAP_X0  # 860
COS_LAT = math.cos(math.radians((LAT_MIN + LAT_MAX) / 2.0))
MAP_H = round(MAP_W * (LAT_MAX - LAT_MIN) / ((LON_MAX - LON_MIN) * COS_LAT))
MAP_Y0 = 64
MAP_Y1 = MAP_Y0 + MAP_H


def proj(lon: float, lat: float) -> tuple[float, float]:
    """將經緯度轉換為等比例畫布座標。"""
    x = MAP_X0 + (lon - LON_MIN) / (LON_MAX - LON_MIN) * MAP_W
    y = MAP_Y1 - (lat - LAT_MIN) / (LAT_MAX - LAT_MIN) * MAP_H
    return round(x, 1), round(y, 1)


DAYS: dict[str, dict[str, str]] = {
    "D1": {"label": "D1 3/4(四)", "color": "#0F2C59"},
    "D2": {"label": "D2 3/5(五)", "color": "#145A32"},
    "D3": {"label": "D3 3/6(六)", "color": "#8B1E24"},
    "D4": {"label": "D4 3/7(日)", "color": "#8A4300"},
    "D5": {"label": "D5 3/8(一)", "color": "#5B2C6F"},
}

# 確切景點標記清單（座標與 GitHub HTML 行程一致；b_dx/b_dy 為徽章微避讓，l_dx/l_dy 為文字放置）
STOPS: list[dict[str, object]] = [
    # --- 共宿基地 ---
    {
        "day": "HUB", "num": "★", "name": "淺草橋飯店(基地)",
        "lat": 35.6974, "lng": 139.7860,
        "b_dx": 0, "b_dy": 0, "l_dx": 14, "l_dy": 20, "anchor": "start", "leader": True,
    },
    # --- Day 1 (#0F2C59) ---
    {
        "day": "D1", "num": "1", "name": "羽田機場 T3 (D1抵/D5離)",
        "lat": 35.5446, "lng": 139.7676,
        "b_dx": -11, "b_dy": -6, "l_dx": -26, "l_dy": -24, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "2a", "name": "台場 DiverCity(鋼彈)",
        "lat": 35.6251, "lng": 139.7756,
        "b_dx": 0, "b_dy": 0, "l_dx": -16, "l_dy": -4, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "2b", "name": "Big Sight(EXPO)",
        "lat": 35.6300, "lng": 139.7945,
        "b_dx": 0, "b_dy": 0, "l_dx": -14, "l_dy": -26, "anchor": "middle", "leader": True,
    },
    {
        "day": "D1", "num": "3", "name": "本鄉 STEP SPORTS",
        "lat": 35.7042, "lng": 139.7568,
        "b_dx": 0, "b_dy": 0, "l_dx": -18, "l_dy": -24, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "4", "name": "上野 LA COCORICO",
        "lat": 35.7138, "lng": 139.7773,
        "b_dx": 6, "b_dy": -7, "l_dx": -34, "l_dy": -64, "anchor": "end", "leader": True,
    },
    {
        "day": "D1", "num": "5", "name": "御徒町泳具・Seria丸井",
        "lat": 35.7074, "lng": 139.7747,
        "b_dx": 0, "b_dy": 3, "l_dx": -98, "l_dy": 22, "anchor": "end", "leader": True,
    },
    # --- Day 2 (#145A32) ---
    {
        "day": "D2", "num": "1", "name": "淺草寺・雷門",
        "lat": 35.7148, "lng": 139.7967,
        "b_dx": 6, "b_dy": -8, "l_dx": 22, "l_dy": -52, "anchor": "start", "leader": True,
    },
    {
        "day": "D2", "num": "2", "name": "龜十銅鑼燒",
        "lat": 35.7111, "lng": 139.7960,
        "b_dx": 6, "b_dy": 8, "l_dx": 32, "l_dy": -18, "anchor": "start", "leader": True,
    },
    {
        "day": "D2", "num": "3", "name": "晴空塔・Solamachi・千房",
        "lat": 35.7101, "lng": 139.8107,
        "b_dx": 0, "b_dy": 0, "l_dx": 42, "l_dy": 36, "anchor": "end", "leader": True,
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
    # --- Day 3 (#8B1E24) ---
    {
        "day": "D3", "num": "1", "name": "皇居 5K 試跑",
        "lat": 35.6852, "lng": 139.7528,
        "b_dx": 0, "b_dy": 0, "l_dx": 14, "l_dy": -24, "anchor": "start", "leader": True,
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
        "b_dx": 0, "b_dy": 0, "l_dx": -12, "l_dy": -26, "anchor": "end", "leader": True,
    },
    {
        "day": "D3", "num": "5", "name": "羽根木公園賞梅",
        "lat": 35.6578, "lng": 139.6552,
        "b_dx": 0, "b_dy": 0, "l_dx": -6, "l_dy": 34, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "6", "name": "新宿希爾頓",
        "lat": 35.6924, "lng": 139.6911,
        "b_dx": -4, "b_dy": -8, "l_dx": -22, "l_dy": -26, "anchor": "end", "leader": True,
    },
    {
        "day": "D3", "num": "7", "name": "東京都廳 45F / 東馬起點",
        "lat": 35.6896, "lng": 139.6917,
        "b_dx": -10, "b_dy": 8, "l_dx": -24, "l_dy": 32, "anchor": "end", "leader": True,
    },
    {
        "day": "D3", "num": "8", "name": "三國一烏龍麵",
        "lat": 35.6901, "lng": 139.6976,
        "b_dx": 0, "b_dy": -9, "l_dx": 14, "l_dy": -40, "anchor": "start", "leader": True,
    },
    {
        "day": "D3", "num": "9", "name": "新宿 Alpen・adidas・Seria",
        "lat": 35.6908, "lng": 139.7024,
        "b_dx": 8, "b_dy": 5, "l_dx": 22, "l_dy": 22, "anchor": "start", "leader": True,
    },
    # --- Day 4 (#8A4300) ---
    {
        "day": "D4", "num": "1", "name": "",  # 與 D3⑦ 都廳同址共用標籤
        "lat": 35.6896, "lng": 139.6917,
        "b_dx": 8, "b_dy": 11, "l_dx": 0, "l_dy": 0, "anchor": "start", "leader": False,
    },
    {
        "day": "D4", "num": "2", "name": "東京站・大丸・3COINS・丸之內",
        "lat": 35.6812, "lng": 139.7671,
        "b_dx": 0, "b_dy": 0, "l_dx": 18, "l_dy": 14, "anchor": "start", "leader": True,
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
        "b_dx": 0, "b_dy": 0, "l_dx": -24, "l_dy": 14, "anchor": "end", "leader": True,
    },
    {
        "day": "D4", "num": "6", "name": "上野 鳥光國",
        "lat": 35.7124, "lng": 139.7745,
        "b_dx": -7, "b_dy": 4, "l_dx": -34, "l_dy": -26, "anchor": "end", "leader": True,
    },
    {
        "day": "D4", "num": "7", "name": "淺草 ROCKZA",
        "lat": 35.7135, "lng": 139.7932,
        "b_dx": -10, "b_dy": 0, "l_dx": -14, "l_dy": -52, "anchor": "end", "leader": True,
    },
    # --- Day 5 (#5B2C6F) ---
    {
        "day": "D5", "num": "1", "name": "",  # 與 D1① 羽田 T3 同址共用標籤
        "lat": 35.5446, "lng": 139.7676,
        "b_dx": 11, "b_dy": -6, "l_dx": 0, "l_dy": 0, "anchor": "start", "leader": False,
    },
    {
        "day": "D5", "num": "2", "name": "五代目花山烏龍麵",
        "lat": 35.5432, "lng": 139.7644,
        "b_dx": -6, "b_dy": 12, "l_dx": -26, "l_dy": 28, "anchor": "end", "leader": True,
    },
]


def pts_str(coords: list[list[float]]) -> str:
    return " ".join(f"{x},{y}" for x, y in (proj(c[1], c[0]) for c in coords))


def build_svg() -> str:
    geo = json.loads(GEO_JSON.read_text(encoding="utf-8"))

    # 1. 水文層（藍實線）：主幹河川、中小河川運河、皇居護城河
    water_elems: list[str] = []
    for line in geo.get("moats", []):
        water_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#3B82F6" '
            f'stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round" opacity="0.88"/>'
        )
    for line in geo.get("minor_water", []):
        water_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#3B82F6" '
            f'stroke-width="1.45" stroke-linejoin="round" stroke-linecap="round" opacity="0.85"/>'
        )
    for line in geo.get("major_rivers", []):
        water_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#1D4ED8" '
            f'stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round" opacity="0.88"/>'
        )

    # 2. 地理層（黑實線）：東京灣海岸線與大型公園綠地輪廓（純白零填色）
    geo_elems: list[str] = []
    for poly in geo.get("parks", []):
        geo_elems.append(
            f'<polygon points="{pts_str(poly)}" fill="none" stroke="#222222" '
            f'stroke-width="1.05" stroke-linejoin="round" opacity="0.72"/>'
        )
    for line in geo.get("coastlines", []):
        geo_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#111111" '
            f'stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"/>'
        )

    # 3. 行政分區層（黑虛線）：東京各區界線（去重拼接）
    ward_elems: list[str] = []
    for line in geo.get("ward_borders", []):
        ward_elems.append(
            f'<polyline points="{pts_str(line)}" fill="none" stroke="#222222" '
            f'stroke-width="1.25" stroke-dasharray="6,4" stroke-linejoin="round" opacity="0.78"/>'
        )

    # 4. 行政區名與重要地理水文標籤（低調輔助層，避開密集景點）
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
        ("港区", 139.7445, 35.6495),
        ("江東区", 139.8045, 35.6560),
        ("品川区", 139.7335, 35.6115),
        ("大田区", 139.7260, 35.5680),
    ]
    for wname, lon, lat in ward_label_coords:
        wx, wy = proj(lon, lat)
        bg_label_elems.append(
            f'<text x="{wx}" y="{wy}" text-anchor="middle" font-size="14" font-weight="600" '
            f'fill="#7A828C" stroke="#FFFFFF" stroke-width="3.5" paint-order="stroke" opacity="0.88">'
            f'{wname}</text>'
        )

    water_labels = [
        ("隅田川", 139.7960, 35.6765, "#1D4ED8", 14.5),
        ("神田川", 139.7140, 35.7165, "#2563EB", 13.5),
        ("目黒川", 139.7105, 35.6400, "#2563EB", 13.0),
        ("多摩川", 139.7240, 35.5305, "#1D4ED8", 14.5),
        ("東京灣", 139.7980, 35.5880, "#1E40AF", 17.0),
    ]
    for txt, lon, lat, col, sz in water_labels:
        tx, ty = proj(lon, lat)
        bg_label_elems.append(
            f'<text x="{tx}" y="{ty}" text-anchor="middle" font-size="{sz}" font-weight="700" '
            f'fill="{col}" stroke="#FFFFFF" stroke-width="4" paint-order="stroke" opacity="0.90">{txt}</text>'
        )

    park_labels = [
        ("皇居", 139.7535, 35.6808),
        ("代々木公園", 139.6948, 35.6672),
        ("新宿御苑", 139.7100, 35.6820),
    ]
    for txt, lon, lat in park_labels:
        px, py = proj(lon, lat)
        bg_label_elems.append(
            f'<text x="{px}" y="{py}" text-anchor="middle" font-size="12.5" font-weight="600" '
            f'fill="#4B5563" stroke="#FFFFFF" stroke-width="3.5" paint-order="stroke" opacity="0.88">{txt}</text>'
        )

    # 5. 確切景點標記層（純座標點 + 導引線 + 編號色圓 + 標籤）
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
        color = "#0F2C59" if is_hub else DAYS[day]["color"]

        if bx != x or by != y:
            pin_elems.append(
                f'<circle cx="{x}" cy="{y}" r="2.8" fill="{color}" stroke="#FFFFFF" stroke-width="1"/>'
                f'<line x1="{x}" y1="{y}" x2="{bx}" y2="{by}" stroke="#555555" stroke-width="1"/>'
            )

        if is_hub:
            badge_elems.append(
                f'<circle cx="{bx}" cy="{by}" r="12.5" fill="#0F2C59" stroke="#FFFFFF" stroke-width="2.5"/>'
                f'<circle cx="{bx}" cy="{by}" r="12.5" fill="none" stroke="#111111" stroke-width="1.2"/>'
                f'<text x="{bx}" y="{by+5}" text-anchor="middle" font-size="15" font-weight="700" fill="#FDE047">★</text>'
            )
            txt_size = 16.0
            txt_col = "#0F2C59"
        else:
            r_badge = 10.5 if len(num) == 1 else 11.5
            f_num = 13.0 if len(num) == 1 else 11.2
            badge_elems.append(
                f'<circle cx="{bx}" cy="{by}" r="{r_badge}" fill="{color}" stroke="#FFFFFF" stroke-width="2"/>'
                f'<text x="{bx}" y="{by+4.2}" text-anchor="middle" font-size="{f_num}" font-weight="700" fill="#FFFFFF">{num}</text>'
            )
            txt_size = 14.5
            txt_col = color

        # 避免標籤超出左右地圖內框（保留 8px 邊界）
        if anchor == "start":
            lx = min(lx, MAP_X1 - 8)
        elif anchor == "end":
            lx = max(lx, MAP_X0 + 8)

        if name:
            if stop.get("leader"):
                tx_end = lx + (-4 if anchor == "start" else (4 if anchor == "end" else 0))
                ty_end = ly - 4
                leader_elems.append(
                    f'<line x1="{bx}" y1="{by}" x2="{tx_end}" y2="{ty_end}" stroke="{color}" '
                    f'stroke-width="1.05" opacity="0.68"/>'
                )
            label_elems.append(
                f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" font-size="{txt_size}" font-weight="700" '
                f'fill="{txt_col}" stroke="#FFFFFF" stroke-width="5.2" stroke-linejoin="round" '
                f'paint-order="stroke">{name}</text>'
            )

    # 6. 底部圖例列（日別代表色 + 三層底圖圖例）
    legend_items: list[str] = []
    day_legend = [
        ("住宿基地", "#0F2C59", 28, 1344, True),
        ("D1 3/4(四)", DAYS["D1"]["color"], 172, 1344, False),
        ("D2 3/5(五)", DAYS["D2"]["color"], 314, 1344, False),
        ("D3 3/6(六)", DAYS["D3"]["color"], 456, 1344, False),
        ("D4 3/7(日)", DAYS["D4"]["color"], 598, 1344, False),
        ("D5 3/8(一)", DAYS["D5"]["color"], 740, 1344, False),
    ]
    for lbl, col, x0, y0, star in day_legend:
        if star:
            legend_items.append(
                f'<circle cx="{x0+10}" cy="{y0-5}" r="10" fill="#0F2C59"/>'
                f'<text x="{x0+10}" y="{y0}" text-anchor="middle" font-size="13" font-weight="700" fill="#FDE047">★</text>'
                f'<text x="{x0+26}" y="{y0}" font-size="17" font-weight="700" fill="{col}">{lbl}</text>'
            )
        else:
            legend_items.append(
                f'<circle cx="{x0+10}" cy="{y0-5}" r="9" fill="{col}"/>'
                f'<text x="{x0+24}" y="{y0}" font-size="17" font-weight="700" fill="{col}">{lbl}</text>'
            )

    base_legend = [
        ("行政分區（區界）", "#222222", "6,4", 28, 1396, 1.5),
        ("地理輪廓（海岸線／公園）", "#111111", "none", 248, 1396, 2.2),
        ("水文（河川／運河／護城河）", "#1D4ED8", "none", 530, 1396, 2.8),
    ]
    for lbl, col, dash, x0, y0, sw in base_legend:
        dash_attr = f' stroke-dasharray="{dash}"' if dash != "none" else ""
        legend_items.append(
            f'<line x1="{x0}" y1="{y0-5}" x2="{x0+34}" y2="{y0-5}" stroke="{col}" stroke-width="{sw}"{dash_attr}/>'
            f'<text x="{x0+42}" y="{y0}" font-size="16" font-weight="700" fill="#222222">{lbl}</text>'
        )

    legend_items.append(
        '<text x="450" y="1442" text-anchor="middle" font-size="15.5" font-weight="600" fill="#4B5563">'
        '圓圈數字＝各日景點造訪順序｜本版僅標示確切景點與真實地理圖資（尚未疊加箭頭路線）</text>'
    )
    km3_deg_lon = 3.0 / (111.32 * COS_LAT)
    km3_px = round(km3_deg_lon / (LON_MAX - LON_MIN) * MAP_W, 1)
    sx0, sy0 = MAP_X0 + 18, MAP_Y1 - 18
    scale_bar = (
        f'<rect x="{sx0-6}" y="{sy0-22}" width="{km3_px+56}" height="28" rx="4" fill="#FFFFFF" opacity="0.88"/>'
        f'<line x1="{sx0}" y1="{sy0}" x2="{sx0+km3_px}" y2="{sy0}" stroke="#111111" stroke-width="2.2"/>'
        f'<line x1="{sx0}" y1="{sy0-5}" x2="{sx0}" y2="{sy0+2}" stroke="#111111" stroke-width="2"/>'
        f'<line x1="{sx0+km3_px}" y1="{sy0-5}" x2="{sx0+km3_px}" y2="{sy0+2}" stroke="#111111" stroke-width="2"/>'
        f'<text x="{sx0+km3_px+6}" y="{sy0+2}" font-size="13.5" font-weight="700" fill="#111111">3 km</text>'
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
  <text x="26" y="45" font-size="21.5" font-weight="700" fill="#0F2C59">五天四夜東京實測地理與確切景點分布圖</text>
  <text x="{W-26}" y="45" text-anchor="end" font-size="17.5" font-weight="700" fill="#333333">N ↑ 北</text>

  <!-- 地圖框線與裁切區 -->
  <rect x="{MAP_X0}" y="{MAP_Y0}" width="{MAP_W}" height="{MAP_H}" fill="#FFFFFF" stroke="#444444" stroke-width="1.3"/>
  <g clip-path="url(#map-clip)">
    <!-- 1. 藍線：水文 -->
    {''.join(water_elems)}
    <!-- 2. 黑實線：海岸線與地理輪廓 -->
    {''.join(geo_elems)}
    <!-- 3. 黑虛線：行政分區 -->
    {''.join(ward_elems)}
    <!-- 輔助區名與水文地名 -->
    {''.join(bg_label_elems)}
    <!-- 導引線與確切景點標記 -->
    {''.join(leader_elems)}
    {''.join(pin_elems)}
    {''.join(badge_elems)}
    {''.join(label_elems)}
    {scale_bar}
  </g>

  <!-- 底部圖例 -->
  <line x1="20" y1="1312" x2="{W-20}" y2="1312" stroke="#555555" stroke-width="1.3"/>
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
    print(f"✅ 已產生直式地理景點地圖：{PNG_PATH} ({PNG_PATH.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
