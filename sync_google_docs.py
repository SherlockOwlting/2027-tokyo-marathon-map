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
SIDE_TITLE_FONT_SIZE = 10.0
SIDE_BODY_FONT_SIZE = 8.5
SIDE_GAP_FONT_SIZE = 4
# 第 1 頁（橫式 A4：841.89 x 595.28 pt）三欄配置
P1_COL_WIDTHS_PT = [232, 350, 234]
P1_MAP_WIDTH_PT = 330
P1_MAP_HEIGHT_PT = 516
# 第 2 頁（直式 A4：595.28 x 841.89 pt）兩欄配置（左地圖｜右五天行程）
P2_COL_WIDTHS_PT = [336, 234]
P2_MAP_WIDTH_PT = 328
P2_MAP_HEIGHT_PT = 513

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
    """建置單日標題(粗體10pt)＋直式「形狀編號＋時間＋行程」條列(8.5pt)。

    items: list of (badge_str, time_str, main_place, desc_suffix)
    """
    runs: list[dict[str, object]] = []
    if leading_newline:
        runs.append(run("\n", font_size=SIDE_GAP_FONT_SIZE, color=C_TEXT))
    append_badge_runs(runs, title + "\n", bold=True, underline=True, font_size=SIDE_TITLE_FONT_SIZE, color=day_color)
    for idx, (badge, t_str, place, desc) in enumerate(items):
        suffix = "\n" if idx < len(items) - 1 else ""
        badge_col = "#0F2C59" if badge == "★" else day_color
        append_badge_runs(runs, f"{badge} ", bold=True, font_size=SIDE_BODY_FONT_SIZE, color=badge_col)
        runs.append(run(f"{t_str} ", bold=True, font_size=SIDE_BODY_FONT_SIZE, color=day_color))
        runs.append(run(place, bold=True, font_size=SIDE_BODY_FONT_SIZE, color=C_TEXT))
        if desc:
            is_open_warn = "嚴守" in desc
            runs.append(run(desc + suffix, bold=is_open_warn, font_size=SIDE_BODY_FONT_SIZE, color=C_WARN if is_open_warn else C_TEXT))
        elif suffix:
            runs.append(run(suffix, bold=False, font_size=SIDE_BODY_FONT_SIZE, color=C_TEXT))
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

    # 中欄：第 1 頁地圖定位錨點
    center_runs = [run("[[MAP_ANCHOR_1]]", font_size=11, color=C_TEXT)]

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

    # 第 2 頁直式右欄：完整五天行程（Day 1–5 垂直串接）
    all_five_days_runs: list[dict[str, object]] = []
    all_five_days_runs.extend(left_runs)
    all_five_days_runs.append(run("\n", font_size=SIDE_GAP_FONT_SIZE, color=C_TEXT))
    all_five_days_runs.extend(right_runs)

    p2_left_runs = [run("[[MAP_ANCHOR_2]]", font_size=11, color=C_TEXT)]

    p1_ops: list[dict[str, object]] = [
        # 1. 設定橫式 A4 頁面尺寸（841.89 x 595.28 pt）、純白底與緊湊邊距（移除頂部大標題）
        {
            "op": "raw",
            "raw_request": {
                "updateDocumentStyle": {
                    "documentStyle": {
                        "pageSize": {
                            "width": {"magnitude": 841.89, "unit": "PT"},
                            "height": {"magnitude": 595.28, "unit": "PT"},
                        },
                        "marginTop": {"magnitude": 8, "unit": "PT"},
                        "marginBottom": {"magnitude": 8, "unit": "PT"},
                        "marginLeft": {"magnitude": 12, "unit": "PT"},
                        "marginRight": {"magnitude": 12, "unit": "PT"},
                        "background": {
                            "color": {"color": {"rgbColor": {"red": 1.0, "green": 1.0, "blue": 1.0}}}
                        },
                    },
                    "fields": "pageSize,marginTop,marginBottom,marginLeft,marginRight,background",
                }
            },
        },
        # 2. 第 1 頁（橫式 A4）：1x3 無底色三欄排版表（左欄2天｜中欄裁切後大字地圖｜右欄3天）
        {
            "op": "insert-table",
            "rows": 1,
            "cols": 3,
            "table_rich_data": [[left_runs, center_runs, right_runs]],
            "table_col_widths": P1_COL_WIDTHS_PT,
            "table_cell_colors": [["#FFFFFF", "#FFFFFF", "#FFFFFF"]],
            "table_cell_alignments": [["START", "CENTER", "START"]],
            "table_border_color": "#FFFFFF",
            "table_border_width": 0.5,
            "table_font_family": FONT_FAMILY,
            "table_font_size": SIDE_BODY_FONT_SIZE,
        },
    ]

    p2_table_op: dict[str, object] = {
        "op": "insert-table",
        "rows": 1,
        "cols": 2,
        "table_rich_data": [[p2_left_runs, all_five_days_runs]],
        "table_col_widths": P2_COL_WIDTHS_PT,
        "table_cell_colors": [["#FFFFFF", "#FFFFFF"]],
        "table_cell_alignments": [["CENTER", "START"]],
        "table_border_color": "#FFFFFF",
        "table_border_width": 0.5,
        "table_font_family": FONT_FAMILY,
        "table_font_size": SIDE_BODY_FONT_SIZE,
    }
    return p1_ops, p2_table_op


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


def get_body_end_index(doc_id: str) -> int:
    """回傳文件 body 最後一個元素的 endIndex。"""
    proc = subprocess.run(
        ["gdocs", "readonly", "dump-body", doc_id],
        capture_output=True,
        text=True,
        check=True,
    )
    body = json.loads(proc.stdout)
    content = body.get("body", {}).get("content", []) if isinstance(body, dict) else []
    if not content and isinstance(body, dict):
        content = body.get("content", [])
    if not content:
        raise RuntimeError(f"無法解析文件 body content: {str(body)[:200]}")
    return int(content[-1]["endIndex"])


def run_batch(ops: list[dict[str, object]], tmp_name: str, *, replace_all: bool = False) -> None:
    tmp_path = PROJECT_ROOT / tmp_name
    tmp_path.write_text(json.dumps(ops, ensure_ascii=False, indent=2), encoding="utf-8")
    cmd = ["gdocs", "mutate", "batch", DOC_ID]
    if replace_all:
        cmd.append("--replace-all")
    cmd.extend(["-f", str(tmp_path)])
    try:
        subprocess.run(cmd, check=True)
    finally:
        if tmp_path != BATCH_JSON:
            tmp_path.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-url", default="", help="直接插入指定公開圖片 URL（可略過 Drive 暫存上傳）")
    args = parser.parse_args()

    p1_ops, p2_table_op = build_batch_ops()

    # 準備嵌入用圖片
    with Image.open(MAP_PNG) as im:
        im.save(MAP_EMBED_PNG, dpi=(235, 235))

    # 1. 寫入第 1 頁（橫式 A4 三欄結構）
    run_batch(p1_ops, BATCH_JSON.name, replace_all=True)

    # 2. 在第 1 頁尾端插入 NEXT_PAGE 分節符，切換第 2 頁為直式 A4（flipPageOrientation=true）並寫入兩欄表
    end_idx = get_body_end_index(DOC_ID)
    break_idx = end_idx - 1
    run_batch(
        [
            {
                "op": "raw",
                "raw_request": {
                    "insertSectionBreak": {
                        "sectionType": "NEXT_PAGE",
                        "location": {"index": break_idx},
                    }
                },
            }
        ],
        "google_docs_sec_break.json",
    )

    p2_ops: list[dict[str, object]] = [
        p2_table_op,
    ]
    run_batch(p2_ops, "google_docs_p2_table.json")

    end_idx_after = get_body_end_index(DOC_ID)
    run_batch(
        [
            {
                "op": "raw",
                "raw_request": {
                    "updateSectionStyle": {
                        "range": {"startIndex": break_idx + 1, "endIndex": end_idx_after - 1},
                        "sectionStyle": {
                            "flipPageOrientation": True,
                            "marginTop": {"magnitude": 8, "unit": "PT"},
                            "marginBottom": {"magnitude": 8, "unit": "PT"},
                            "marginLeft": {"magnitude": 12, "unit": "PT"},
                            "marginRight": {"magnitude": 12, "unit": "PT"},
                        },
                        "fields": "flipPageOrientation,marginTop,marginBottom,marginLeft,marginRight",
                    }
                },
            }
        ],
        "google_docs_p2_orient.json",
    )

    # 3. 取得地圖圖片 contentUri（若未傳 --image-url，先於錨點 1 上傳一次取得 URI）
    a1_start, a1_end = find_anchor_range(DOC_ID, "[[MAP_ANCHOR_1]]")
    if args.image_url:
        content_uri = args.image_url
        run_batch(
            [{"op": "delete-range", "start": a1_start, "end": a1_end}],
            "google_docs_del_a1.json",
        )
    else:
        run_batch(
            [{"op": "delete-range", "start": a1_start, "end": a1_end}],
            "google_docs_del_a1.json",
        )
        subprocess.run(
            [
                "gdocs",
                "mutate",
                "insert-image-from-file",
                DOC_ID,
                str(MAP_EMBED_PNG),
                "--index",
                str(a1_start),
            ],
            check=True,
        )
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
        # 刪除剛剛暫時插入的未縮放圖片，改由下一步統一精準尺寸插入
        run_batch(
            [{"op": "delete-range", "start": a1_start, "end": a1_start + 1}],
            "google_docs_del_tmp_img.json",
        )

    # 4. 找出第 2 頁錨點並從後往前精準插入兩張指定尺寸的地圖（避免索引偏移）
    a2_start, a2_end = find_anchor_range(DOC_ID, "[[MAP_ANCHOR_2]]")
    insert_imgs_ops = [
        {"op": "delete-range", "start": a2_start, "end": a2_end},
        {
            "op": "raw",
            "raw_request": {
                "insertInlineImage": {
                    "uri": content_uri,
                    "location": {"index": a2_start},
                    "objectSize": {
                        "width": {"magnitude": P2_MAP_WIDTH_PT, "unit": "PT"},
                        "height": {"magnitude": P2_MAP_HEIGHT_PT, "unit": "PT"},
                    },
                }
            },
        },
        {
            "op": "raw",
            "raw_request": {
                "insertInlineImage": {
                    "uri": content_uri,
                    "location": {"index": a1_start},
                    "objectSize": {
                        "width": {"magnitude": P1_MAP_WIDTH_PT, "unit": "PT"},
                        "height": {"magnitude": P1_MAP_HEIGHT_PT, "unit": "PT"},
                    },
                }
            },
        },
    ]
    run_batch(insert_imgs_ops, "google_docs_insert_both_imgs.json")

    print(f"✅ 已同步雙頁文件（P1橫式三欄＋P2直式兩欄）：https://docs.google.com/document/d/{DOC_ID}/edit")


if __name__ == "__main__":
    main()
