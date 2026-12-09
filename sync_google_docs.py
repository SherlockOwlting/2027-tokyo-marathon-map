"""建立並同步「2027 東京馬拉松五天四夜精華行程與路線總覽」單頁橫式 A4 三欄 Google Docs。

版面設計：
- 紙張：嚴格單頁橫式 A4（841.89 x 595.28 pt），100% 純白底零塗滿。
- 三欄架構：左欄 Day 1–2 ｜ 中欄直式路線地圖 ｜ 右欄 Day 3–5。
- 字級：主標題與每日標題為粗體 13pt；行程內文為標準 11pt 直式「時間＋行程」條列。
- 色彩：五日專屬高對比深色系（灰階亮度 Y <= 0.30），與中央直式地圖 100% 呼應。
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parent
DOC_ID = "1Jhe5JQnjOpyJPzxr92cugnfdNu6FwAicwsCQKFJeum8"
BATCH_JSON = PROJECT_ROOT / "google_docs_a4_batch.json"
MAP_PNG = PROJECT_ROOT / "2027_tokyo_route_map_portrait.png"
MAP_EMBED_PNG = PROJECT_ROOT / "2027_tokyo_route_map_embed.png"

FONT_FAMILY = "Noto Sans TC"

C_D1 = "#1D4ED8"     # 深寶藍（對應地圖 ●）
C_D2 = "#15803D"     # 濃森林綠（對應地圖 ■）
C_D3 = "#DC2626"     # 鮮赤紅（對應地圖 ▲）
C_D4 = "#D97706"     # 濃金琥珀（對應地圖 ◆）
C_D5 = "#7E22CE"     # 濃紫羅蘭（對應地圖 ⬟）
C_TEXT = "#111111"   # 純深灰黑
C_WARN = "#DC2626"   # 開門死線提醒色


def run(
    text: str,
    *,
    bold: bool = False,
    underline: bool = False,
    font_size: int = 11,
    color: str = C_TEXT,
    font_family: str = FONT_FAMILY,
) -> dict[str, object]:
    return {
        "text": text,
        "bold": bold,
        "italic": False,
        "underline": underline,
        "font_family": font_family,
        "font_size": font_size,
        "text_color": color,
    }


def append_badge_runs(
    runs: list[dict[str, object]],
    text: str,
    *,
    bold: bool = True,
    underline: bool = False,
    font_size: float | int = 10.5,
    color: str = C_TEXT,
) -> None:
    """拆分包含 U+2B1F (⬟) 的文字，為 ⬟ 套用 Noto Sans Symbols 2 以正確顯示指定紫色。"""
    if "⬟" not in text:
        runs.append(run(text, bold=bold, underline=underline, font_size=font_size, color=color))
        return
    parts = text.split("⬟")
    for idx, part in enumerate(parts):
        if part:
            runs.append(run(part, bold=bold, underline=underline, font_size=font_size, color=color))
        if idx < len(parts) - 1:
            runs.append(
                run(
                    "⬟",
                    bold=bold,
                    underline=underline,
                    font_size=font_size,
                    color=color,
                    font_family="Noto Sans Symbols 2",
                )
            )


def make_day_runs(
    title: str,
    day_color: str,
    items: list[tuple[str, str, str, str]],
    *,
    leading_newline: bool = False,
) -> list[dict[str, object]]:
    """建置單日標題(粗體12.5pt)＋直式「形狀編號＋時間＋行程」條列(10.5pt)。

    items: list of (badge_str, time_str, main_place, desc_suffix)
    """
    runs: list[dict[str, object]] = []
    if leading_newline:
        runs.append(run("\n", font_size=5, color=C_TEXT))
    append_badge_runs(runs, title + "\n", bold=True, underline=True, font_size=12.5, color=day_color)
    for idx, (badge, t_str, place, desc) in enumerate(items):
        suffix = "\n" if idx < len(items) - 1 else ""
        badge_col = "#0F2C59" if badge == "★" else day_color
        append_badge_runs(runs, f"{badge} ", bold=True, font_size=10.5, color=badge_col)
        runs.append(run(f"{t_str} ", bold=True, font_size=10.5, color=day_color))
        runs.append(run(place, bold=True, font_size=10.5, color=C_TEXT))
        if desc:
            is_open_warn = "嚴守" in desc
            runs.append(run(desc + suffix, bold=is_open_warn, font_size=10.5, color=C_WARN if is_open_warn else C_TEXT))
        elif suffix:
            runs.append(run(suffix, bold=False, font_size=10.5, color=C_TEXT))
    return runs


def build_batch_ops() -> list[dict[str, object]]:
    # 左欄：Day 1 + Day 2（每列冠上與中央地圖一致的形狀＋數字）
    left_runs: list[dict[str, object]] = []
    left_runs.extend(
        make_day_runs(
            "● Day 1｜3/4(四) 入住・搶跑鞋・烤雞御徒町",
            C_D1,
            [
                ("●1", "13:00", "羽田機場 T3", "（CI 220抵・13:45單軌）"),
                ("●2a/b", "14:20", "台場 EXPO・DiverCity", "（哆啦A夢・臨海線）"),
                ("★", "16:35", "淺草橋飯店", "（入住；計程車¥5.3–6.4k）"),
                ("●3", "17:05", "本鄉 STEP SPORTS", "（先搶跑鞋跑裝）"),
                ("●4", "18:00", "上野 LA COCORICO", "（預約法式烤雞）"),
                ("●5", "19:05", "御徒町＆Seria上野丸井", "（19:30關）"),
                ("★", "20:40", "柳橋全家補給", " → 20:50 返房"),
            ],
            leading_newline=False,
        )
    )
    left_runs.extend(
        make_day_runs(
            "■ Day 2｜3/5(五) 淺草晴空塔・六本木雙館",
            C_D2,
            [
                ("■1", "08:30", "淺草寺・雷門・隅田公園", ""),
                ("■2", "09:40", "龜十銅鑼燒", "（嚴守10:00開門）"),
                ("■3", "10:55", "千房大阪燒 7F", "（嚴守11:00開門）"),
                ("■3", "12:15", "晴空塔＆Solamachi", "（橡子・NK・3COINS）"),
                ("■4", "15:15", "國立新美術館", "（晚餐前賞建築）"),
                ("■5", "16:45", "だし茶漬け えん", "（早鳥茶泡飯免排）"),
                ("■5", "17:45", "六本木之丘＆森美術館 53F", "（夜景）"),
                ("★", "20:10", "柳橋超市", " → 20:35 返房"),
            ],
            leading_newline=True,
        )
    )

    # 中欄：地圖定位錨點
    center_runs = [run("[[MAP_ANCHOR]]", font_size=11, color=C_TEXT)]

    # 右欄：Day 3 (全9項完整條列) + Day 4 (全7項) + Day 5 (全2點3段)
    right_runs: list[dict[str, object]] = []
    right_runs.extend(
        make_day_runs(
            "▲ Day 3｜3/6(六) 競技場・賞梅・錯峰都廳",
            C_D3,
            [
                ("▲1", "07:00", "皇居 5K 試跑", "／太太飯店睡飽"),
                ("▲2", "09:00", "外苑＆國立競技場", "（09:15集合・預約）"),
                ("▲3", "11:20", "澀谷 Miraflores", "（預約秘魯烤雞飯）"),
                ("▲4a/b", "12:15", "澀谷 EVA・原宿運動三店", ""),
                ("▲5", "13:50", "羽根木公園賞梅", "（650棵紅白梅）"),
                ("▲6", "15:00", "新宿希爾頓活動", "（10:00–16:00內）"),
                ("▲7", "16:00", "東京都廳 45F", "（雙館錯峰看黃昏景）"),
                ("▲8", "16:55", "三國一烏龍麵", "（嚴守17:00開門）"),
                ("▲9", "17:50", "新宿 Alpen・Kiddy・Seria", " → 19:45返"),
            ],
            leading_newline=False,
        )
    )
    right_runs.extend(
        make_day_runs(
            "◆ Day 4｜3/7(日) 東馬正賽・高輪・秋葉原上野",
            C_D4,
            [
                ("◆1/2", "07:00", "都廳東馬正賽", "／太太東京站・Kiddy・3COINS"),
                ("◆2", "12:45", "丸之內會合喝一保堂", " → ★ 飯店午休"),
                ("◆3", "15:35", "新橋 Y's Road", "（226三鐵/車褲）"),
                ("◆4", "16:25", "NEWoMan高輪", "（排逾15分停損）"),
                ("◆5", "17:15", "秋葉原 BicCamera・唐吉・Animate", ""),
                ("◆6", "18:00", "上野 鳥光國", "（預約炭火燒鳥慶功）"),
                ("◆7", "19:35", "跑者20:00抵ROCKZA", "／太太早休 ★"),
            ],
            leading_newline=True,
        )
    )
    right_runs.extend(
        make_day_runs(
            "⬟ Day 5｜3/8(一) 羽田退稅・花山烏龍・返台",
            C_D5,
            [
                ("★→⬟1", "09:30", "退房直達羽田 T3", "（3F先刷退稅機）"),
                ("⬟2", "10:45", "五代目花山烏龍麵", "（嚴守11:00開門）"),
                ("⬟1", "11:45", "託運・TIAT 95折免稅", " → 14:15 返台"),
            ],
            leading_newline=True,
        )
    )

    ops: list[dict[str, object]] = [
        # 1. 設定橫式 A4 頁面尺寸（841.89 x 595.28 pt）、純白底與緊湊邊距
        {
            "op": "raw",
            "raw_request": {
                "updateDocumentStyle": {
                    "documentStyle": {
                        "pageSize": {
                            "width": {"magnitude": 841.89, "unit": "PT"},
                            "height": {"magnitude": 595.28, "unit": "PT"},
                        },
                        "marginTop": {"magnitude": 14, "unit": "PT"},
                        "marginBottom": {"magnitude": 12, "unit": "PT"},
                        "marginLeft": {"magnitude": 16, "unit": "PT"},
                        "marginRight": {"magnitude": 16, "unit": "PT"},
                        "background": {
                            "color": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}}
                        },
                    },
                    "fields": "pageSize,marginTop,marginBottom,marginLeft,marginRight,background",
                }
            },
        },
        # 2. 頂部主標題（粗體 13pt，純白底置中）
        {
            "op": "rich-text",
            "alignment": "CENTER",
            "space_above": 0,
            "space_below": 2,
            "line_spacing": 100,
            "runs": [
                run(
                    "2027 東京馬拉松五天四夜精華行程與路線總覽（3/4–3/8｜住宿：淺草橋 Belmont Hotel）",
                    bold=True,
                    underline=True,
                    font_size=13,
                    color=C_D1,
                ),
            ],
        },
        # 3. 1x3 無底色三欄排版表（左欄2天｜中欄直式地圖｜右欄3天）
        {
            "op": "insert-table",
            "rows": 1,
            "cols": 3,
            "table_rich_data": [[left_runs, center_runs, right_runs]],
            "table_col_widths": [254, 294, 260],
            "table_cell_colors": [["#FFFFFF", "#FFFFFF", "#FFFFFF"]],
            "table_cell_alignments": [["START", "CENTER", "START"]],
            "table_border_color": "#FFFFFF",
            "table_border_width": 0.5,
            "table_font_family": FONT_FAMILY,
            "table_font_size": 11,
        },
    ]
    return ops


def find_anchor_range(doc_id: str, anchor: str) -> tuple[int, int]:
    """透過 dump-body 精準找出表格內錨點字串的 UTF-16 起訖索引。"""
    proc = subprocess.run(
        ["gdocs", "readonly", "dump-body", doc_id],
        capture_output=True,
        text=True,
        check=True,
    )
    body = json.loads(proc.stdout)

    def walk(node: object) -> tuple[int, int] | None:
        if isinstance(node, dict):
            tr = node.get("textRun")
            if isinstance(tr, dict):
                content = tr.get("content", "")
                pos = content.find(anchor)
                if pos != -1:
                    s = int(node["startIndex"]) + pos
                    return s, s + len(anchor)
            for v in node.values():
                res = walk(v)
                if res is not None:
                    return res
        elif isinstance(node, list):
            for item in node:
                res = walk(item)
                if res is not None:
                    return res
        return None

    found = walk(body)
    if found is None:
        raise RuntimeError(f"找不到錨點 {anchor}")
    return found


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-url", default="", help="直接插入指定公開圖片 URL（可略過 Drive 暫存上傳）")
    args = parser.parse_args()

    ops = build_batch_ops()
    BATCH_JSON.write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")

    # 準備嵌入用圖片：保留高解析度並設定 235 DPI，使預設嵌入寬高精準為 ~276 x 460 pt
    with Image.open(MAP_PNG) as im:
        im.save(MAP_EMBED_PNG, dpi=(235, 235))

    # 1. 寫入橫式 A4 三欄結構
    subprocess.run(
        ["gdocs", "mutate", "batch", DOC_ID, "--replace-all", "-f", str(BATCH_JSON)],
        check=True,
    )

    # 2. 找出中欄 [[MAP_ANCHOR]] 的精準索引，先刪錨點再於該索引插入直式地圖
    a_start, a_end = find_anchor_range(DOC_ID, "[[MAP_ANCHOR]]")
    del_json = PROJECT_ROOT / "google_docs_del_anchor.json"
    del_json.write_text(
        json.dumps([{"op": "delete-range", "start": a_start, "end": a_end}], ensure_ascii=False),
        encoding="utf-8",
    )
    subprocess.run(["gdocs", "mutate", "batch", DOC_ID, "-f", str(del_json)], check=True)
    del_json.unlink(missing_ok=True)

    if args.image_url:
        direct_ops = [{
            "op": "raw",
            "raw_request": {
                "insertInlineImage": {
                    "uri": args.image_url,
                    "location": {"index": a_start},
                    "objectSize": {
                        "width": {"magnitude": 282, "unit": "PT"},
                        "height": {"magnitude": 470, "unit": "PT"},
                    },
                }
            },
        }]
        url_json = PROJECT_ROOT / "google_docs_resize_img.json"
        url_json.write_text(json.dumps(direct_ops, ensure_ascii=False), encoding="utf-8")
        subprocess.run(["gdocs", "mutate", "batch", DOC_ID, "-f", str(url_json)], check=True)
        url_json.unlink(missing_ok=True)
        print(f"✅ 已同步橫式 A4 三欄單頁文件與直式地圖（直連網址）：https://docs.google.com/document/d/{DOC_ID}/edit")
        return

    subprocess.run(
        [
            "gdocs",
            "mutate",
            "insert-image-from-file",
            DOC_ID,
            str(MAP_EMBED_PNG),
            "--index",
            str(a_start),
        ],
        check=True,
    )

    # 3. 取得剛剛插入圖片的 contentUri，改用 raw insertInlineImage 指定精準 objectSize (282 x 470 PT)
    #    保留 900x1500 高解析度並確保嚴格落在橫式 A4 單頁中央欄內
    imgs_proc = subprocess.run(
        ["gdocs", "readonly", "list-images", DOC_ID, "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    imgs_data = json.loads(imgs_proc.stdout)
    imgs_list = imgs_data if isinstance(imgs_data, list) else imgs_data.get("images", [])
    content_uri = imgs_list[-1].get("contentUri") or imgs_list[-1].get("uri")
    if not content_uri:
        raise RuntimeError(f"無法從 list-images 取得 contentUri: {imgs_data}")

    resize_ops = [
        {"op": "delete-range", "start": a_start, "end": a_start + 1},
        {
            "op": "raw",
            "raw_request": {
                "insertInlineImage": {
                    "uri": content_uri,
                    "location": {"index": a_start},
                    "objectSize": {
                        "width": {"magnitude": 282, "unit": "PT"},
                        "height": {"magnitude": 470, "unit": "PT"},
                    },
                }
            },
        },
    ]
    resize_json = PROJECT_ROOT / "google_docs_resize_img.json"
    resize_json.write_text(json.dumps(resize_ops, ensure_ascii=False), encoding="utf-8")
    subprocess.run(["gdocs", "mutate", "batch", DOC_ID, "-f", str(resize_json)], check=True)
    resize_json.unlink(missing_ok=True)

    print(f"✅ 已同步橫式 A4 三欄單頁文件與直式地圖：https://docs.google.com/document/d/{DOC_ID}/edit")


if __name__ == "__main__":
    main()
