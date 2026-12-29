"""2027 東京馬拉松五日行程與預算 Google Sheets 官方同步腳本（單一真實來源 SSOT）。

設計原則（詳見 docs/SPEC.md）：
1. 「行程細流」（sheetId=1290602090，太太專屬）與「行程細流(跑者版)」（sheetId=0，跑者專屬）由同一份規格資料產生；
   除規格書明定的三處分流時段外，其餘所有列由 assert_dual_sheet_parity() 強制驗證逐列絕對同步。
2. 每次執行自動查詢線上各 sheetId 的即時工作表名稱，確保跨表公式永遠與線上分頁名稱完全一致。
3. 試算表內僅保留最終定案結果，禁止任何歷史更動敘述。
4. 全四張工作表一律採用 100% 純白底 (#FFFFFF) 極致省墨黑字、12pt–16pt 階層與條列排版。
"""

from __future__ import annotations

import json
import math
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

PROJECT_ROOT = Path(__file__).resolve().parent
RAW_BATCH_FILE = PROJECT_ROOT / "google_sheets_sync_batch.json"

SPREADSHEET_ID = "1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E"

SHEET_RUNNER = "行程細流(跑者版)"
SHEET_WIFE = "行程細流"
SHEET_BUDGET = "記帳與預算總覽"
SHEET_SHOPPING = "採購與訂位清單"

SID_RUNNER = 0
SID_WIFE = 1290602090
SID_BUDGET = 1
SID_SHOPPING = 2

DEFAULT_SHEET_TITLES: dict[int, str] = {
    SID_RUNNER: SHEET_RUNNER,
    SID_WIFE: SHEET_WIFE,
    SID_BUDGET: SHEET_BUDGET,
    SID_SHOPPING: SHEET_SHOPPING,
}


def quote_sheet_title(title: str) -> str:
    """回傳公式中可安全引用的工作表名稱。"""
    escaped = title.replace("'", "''")
    return f"'{escaped}'"


def resolve_live_sheet_meta(spreadsheet_id: str = SPREADSHEET_ID) -> tuple[dict[int, str], dict[int, int]]:
    """讀取線上 Google Sheets 即時 sheetId、分頁名稱與條件格式規則數，失敗時退回預設值。"""
    titles = dict(DEFAULT_SHEET_TITLES)
    cf_counts: dict[int, int] = {}
    try:
        proc = subprocess.run(
            ["gsheets", "readonly", "info", spreadsheet_id, "--json"],
            capture_output=True,
            text=True,
            check=True,
            timeout=20,
        )
        meta = json.loads(proc.stdout)
        for sheet in meta.get("sheets", []):
            props = sheet.get("properties", {})
            sid = int(props.get("sheetId", 0))
            title = props.get("title")
            if isinstance(title, str) and title:
                titles[sid] = title
            cf_counts[sid] = len(sheet.get("conditionalFormats", []))
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError, ValueError) as exc:
        print(f"⚠️ 無法即時查詢線上分頁名稱，改用預設對應 ({exc})")
    return titles, cf_counts

GMAPS_SEARCH = "https://www.google.com/maps/search/?api=1&query="
GMAPS_DIR = "https://www.google.com/maps/dir/?api=1"

# 官方與預約常用網址常數
URL_SKYTREE = "https://www.tokyo-skytree.jp/"
URL_STADIUM_TOUR = "https://jns-e.com/kokuritu-tours/"
URL_NACT = "https://www.nact.jp"
URL_MORI = "https://www.mori.art.museum"
URL_TIAT_PREORDER = "https://duty-free-japan.jp/haneda/jp/"

# 100% 純白底 (#FFFFFF) ＋ 護眼低刺眼／黑白列印高對比（灰階亮度 Y <= 0.27）多層字色系統
def rgb_hex(hex_str: str) -> dict[str, float]:
    """轉換 6 碼 HEX 色票為 Google Sheets RGB 字典（0.0–1.0）。"""
    h = hex_str.lstrip("#")
    return {
        "red": round(int(h[0:2], 16) / 255.0, 4),
        "green": round(int(h[2:4], 16) / 255.0, 4),
        "blue": round(int(h[4:6], 16) / 255.0, 4),
    }


C_WHITE = rgb_hex("#FFFFFF")
C_BLACK = rgb_hex("#000000")   # Y=0.000｜內文、時間與金額數字（100% 純黑最高對比）
C_NAVY = rgb_hex("#0F2C59")    # Y=0.159｜標題、日標題、表頭、地點首行、小標與小計總計標籤（深海軍藍）
C_SLATE = rgb_hex("#2B3A4A")   # Y=0.215｜副標題與交通類別（深石板灰藍）
C_WARN = rgb_hex("#8B1E24")    # Y=0.248｜時間死線、預約注意與退稅警告（沉穩深酒紅）
C_FOREST = rgb_hex("#145A32")  # Y=0.253｜飲食／抹茶標籤、退稅優惠與合規狀態（深松墨綠）
C_LINK = rgb_hex("#0B5394")    # Y=0.270｜全表統一超連結專用色（沉穩鈷藍＋粗體底線）
C_GRID = {"red": 0.38, "green": 0.38, "blue": 0.38}

FONT_FAMILY = "Roboto"
SIZE_BODY = 12
SIZE_SECTION = 14
SIZE_TITLE = 16

BULLET_LABEL_RE = re.compile(r"(?:^|\n)((?:•\s*[^：\n]{1,18}：)|(?:[①②③④]\s*[^：\n]{1,18}：))")
AUTO_URL_RE = re.compile(r"https?://[A-Za-z0-9\-._~:/?#\[\]@!$&'()*+,;=%]+")

SAVINGS_PHRASES = frozenset(
    {
        "0 元手續費",
        "退稅手續費 0 元",
        "全店免稅",
        "免稅＋95折",
        "免稅再 95 折",
        "South 2F 辦館內免稅",
        "預訂省 ¥500/人",
    }
)


def category_color(category: str) -> dict[str, float]:
    """依行程／預算類別回傳護眼且黑白列印深色可辨之強調色。"""
    if category.startswith("飲食"):
        return C_FOREST
    if category.startswith(("門票與體驗", "行程｜比賽")):
        return C_WARN
    if category.startswith("交通"):
        return C_SLATE
    return C_NAVY


def color_key(c: dict[str, float]) -> tuple[float, float, float]:
    """將 RGB 字典轉為可比較雜湊之精簡 Tuple。"""
    return (round(float(c.get("red", 0.0)), 4), round(float(c.get("green", 0.0)), 4), round(float(c.get("blue", 0.0)), 4))

# 嚴禁寫入試算表之行程更動敘述字眼
FORBIDDEN_CHANGE_NARRATION = (
    "移至",
    "移入",
    "移去",
    "調至",
    "調來",
    "免繞",
    "原本",
    "取代",
    "徹底擺脫",
    "實查",
    "不再",
    "改訂",
    "改為",
    "資訊備留",
    "排入",
    "差異",
)


def gmap_search_url(query: str) -> str:
    """回傳 Google Maps 地點搜尋連結。"""
    return f"{GMAPS_SEARCH}{quote_plus(query)}"


def gmap_dir_url(origin: str, dest: str, mode: str = "transit") -> str:
    """回傳 Google Maps 路線規劃連結。"""
    return f"{GMAPS_DIR}&origin={quote_plus(origin)}&destination={quote_plus(dest)}&travelmode={mode}"


def make_borders(
    top: str = "SOLID",
    bottom: str = "SOLID",
    left: str = "SOLID",
    right: str = "SOLID",
    top_color: dict[str, float] = C_GRID,
    bottom_color: dict[str, float] = C_GRID,
) -> dict[str, object]:
    """建立極致省墨邊框樣式。"""
    return {
        "top": {"style": top, "width": 2 if top == "SOLID_MEDIUM" else 1, "color": top_color},
        "bottom": {"style": bottom, "width": 2 if bottom == "SOLID_MEDIUM" else 1, "color": bottom_color},
        "left": {"style": left, "width": 1, "color": C_GRID},
        "right": {"style": right, "width": 1, "color": C_GRID},
    }


def make_cell_format(
    bold: bool = False,
    underline: bool = False,
    font_size: int = SIZE_BODY,
    h_align: str = "LEFT",
    v_align: str = "MIDDLE",
    fg_color: dict[str, float] = C_BLACK,
    num_fmt: dict[str, str] | None = None,
    borders: dict[str, object] | None = None,
) -> dict[str, object]:
    """統一建立純白底與指定強調字色的儲存格格式。"""
    fmt: dict[str, object] = {
        "backgroundColor": C_WHITE,
        "textFormat": {
            "fontFamily": FONT_FAMILY,
            "fontSize": font_size,
            "bold": bold,
            "underline": underline,
            "foregroundColor": fg_color,
            "foregroundColorStyle": {"rgbColor": fg_color},
        },
        "horizontalAlignment": h_align,
        "verticalAlignment": v_align,
        "wrapStrategy": "WRAP",
        "padding": {"top": 6, "bottom": 6, "left": 6, "right": 6},
        "borders": borders if borders is not None else make_borders(),
    }
    if num_fmt is not None:
        fmt["numberFormat"] = num_fmt
    return fmt


def make_rich_text_cell(
    text: str,
    fmt: dict[str, object],
    links: list[tuple[str, str]] | None = None,
    bold_first_line: bool = False,
    auto_bold_bullets: bool = False,
    bold_phrases: tuple[str, ...] = (),
    underline_phrases: tuple[str, ...] = (),
    first_line_color: dict[str, float] = C_NAVY,
    bullet_color: dict[str, float] = C_NAVY,
    bold_phrase_color: dict[str, float] = C_NAVY,
    auto_link_urls: bool = True,
) -> dict[str, object]:
    """建立支援多段局部粗體、重點色彩、底線與統一藍字超連結的儲存格（純白底）。"""
    for bad in FORBIDDEN_CHANGE_NARRATION:
        assert bad not in text, f"發現禁止之行程更動敘述 '{bad}' 於文字: {text}"

    cell: dict[str, object] = {
        "userEnteredValue": {"stringValue": text},
        "userEnteredFormat": fmt,
    }
    if not text:
        return cell

    base_fmt = fmt["textFormat"]
    base_bold = bool(base_fmt.get("bold", False))
    base_underline = bool(base_fmt.get("underline", False))
    base_size = int(base_fmt.get("fontSize", SIZE_BODY))
    base_color: dict[str, float] = dict(base_fmt.get("foregroundColor", C_BLACK))

    n = len(text)
    bold_arr = [base_bold] * n
    under_arr = [base_underline] * n
    link_arr: list[str | None] = [None] * n
    color_arr: list[dict[str, float]] = [base_color] * n

    if bold_first_line:
        newline_idx = text.find("\n")
        end_idx = newline_idx if newline_idx != -1 else n
        for i in range(end_idx):
            bold_arr[i] = True
            color_arr[i] = first_line_color

    if auto_bold_bullets:
        for match in BULLET_LABEL_RE.finditer(text):
            s, e = match.span(1)
            for i in range(s, e):
                bold_arr[i] = True
                color_arr[i] = bullet_color

    for phrase in bold_phrases:
        start = 0
        while phrase:
            idx = text.find(phrase, start)
            if idx == -1:
                break
            for i in range(idx, idx + len(phrase)):
                bold_arr[i] = True
                color_arr[i] = bold_phrase_color
            start = idx + len(phrase)

    for phrase in underline_phrases:
        p_color = C_FOREST if phrase in SAVINGS_PHRASES else C_WARN
        start = 0
        while phrase:
            idx = text.find(phrase, start)
            if idx == -1:
                break
            for i in range(idx, idx + len(phrase)):
                bold_arr[i] = True
                under_arr[i] = True
                color_arr[i] = p_color
            start = idx + len(phrase)

    if links:
        search_from = 0
        for label, uri in links:
            idx = text.find(label, search_from)
            if idx == -1:
                raise ValueError(f"找不到連結子字串 '{label}' 於 '{text}'")
            for i in range(idx, idx + len(label)):
                bold_arr[i] = True
                under_arr[i] = True
                link_arr[i] = uri
                color_arr[i] = C_LINK
            search_from = idx + len(label)

    if auto_link_urls:
        for match in AUTO_URL_RE.finditer(text):
            s, e = match.span()
            if any(link_arr[i] is not None for i in range(s, e)):
                continue
            url = match.group(0)
            for i in range(s, e):
                bold_arr[i] = True
                under_arr[i] = True
                link_arr[i] = url
                color_arr[i] = C_LINK

    base_ckey = color_key(base_color)
    has_override = any(
        bold_arr[i] != base_bold
        or under_arr[i] != base_underline
        or link_arr[i] is not None
        or color_key(color_arr[i]) != base_ckey
        for i in range(n)
    )
    if not has_override:
        return cell

    runs: list[dict[str, object]] = []
    prev_state: tuple[bool, bool, str | None, tuple[float, float, float]] | None = None
    for i in range(n):
        c_rgb = color_arr[i]
        state = (bold_arr[i], under_arr[i], link_arr[i], color_key(c_rgb))
        if state != prev_state:
            run_fmt: dict[str, object] = {
                "fontFamily": FONT_FAMILY,
                "fontSize": base_size,
                "bold": state[0],
                "underline": state[1],
                "foregroundColor": c_rgb,
                "foregroundColorStyle": {"rgbColor": c_rgb},
            }
            if state[2] is not None:
                run_fmt["link"] = {"uri": state[2]}
            runs.append({"startIndex": i, "format": run_fmt})
            prev_state = state

    cell["textFormatRuns"] = runs
    return cell


def make_num_cell(value: float | int, fmt: dict[str, object]) -> dict[str, object]:
    return {"userEnteredValue": {"numberValue": value}, "userEnteredFormat": fmt}


def make_formula_cell(formula: str, fmt: dict[str, object]) -> dict[str, object]:
    for bad in FORBIDDEN_CHANGE_NARRATION:
        assert bad not in formula, f"公式文字內含禁止字眼 '{bad}': {formula}"
    return {"userEnteredValue": {"formulaValue": formula}, "userEnteredFormat": fmt}


def estimate_pixel_height(
    texts: list[str],
    widths_px: list[int],
    min_px: int = 56,
    font_size: int = SIZE_BODY,
    extra_pad_px: int = 26,
) -> int:
    """保守估算自動換行後的舒適列高（預留上下呼吸留白避免文字擠壓）。"""
    max_lines = 1
    scale = font_size / 12.0
    cjk_w = 17.0 * scale
    ascii_w = 8.9 * scale
    line_h = round(21.5 * scale)

    for text, col_w in zip(texts, widths_px):
        if not text:
            continue
        effective_w = max(44.0, col_w - 16.0)
        lines_for_col = 0
        for para in text.split("\n"):
            if not para:
                lines_for_col += 1
                continue
            width_sum = sum(cjk_w if ord(ch) > 127 else ascii_w for ch in para)
            lines_for_col += max(1, math.ceil(width_sum / effective_w))
        max_lines = max(max_lines, lines_for_col)

    return max(min_px, max_lines * line_h + extra_pad_px)


def unmerge_all(sheet_id: int, end_row: int = 100, end_col: int = 16) -> dict[str, object]:
    return {
        "unmergeCells": {
            "range": {
                "sheetId": sheet_id,
                "startRowIndex": 0,
                "endRowIndex": end_row,
                "startColumnIndex": 0,
                "endColumnIndex": end_col,
            }
        }
    }


def make_merge(sheet_id: int, r1: int, r2: int, c1: int, c2: int) -> dict[str, object]:
    return {
        "mergeCells": {
            "range": {
                "sheetId": sheet_id,
                "startRowIndex": r1,
                "endRowIndex": r2,
                "startColumnIndex": c1,
                "endColumnIndex": c2,
            },
            "mergeType": "MERGE_ALL",
        }
    }


def set_col_widths(sheet_id: int, widths: list[int]) -> list[dict[str, object]]:
    return [
        {
            "updateDimensionProperties": {
                "range": {
                    "sheetId": sheet_id,
                    "dimension": "COLUMNS",
                    "startIndex": idx,
                    "endIndex": idx + 1,
                },
                "properties": {"pixelSize": w},
                "fields": "pixelSize",
            }
        }
        for idx, w in enumerate(widths)
    ]


def set_row_heights(sheet_id: int, heights: list[int], start_idx: int = 0) -> list[dict[str, object]]:
    return [
        {
            "updateDimensionProperties": {
                "range": {
                    "sheetId": sheet_id,
                    "dimension": "ROWS",
                    "startIndex": start_idx + idx,
                    "endIndex": start_idx + idx + 1,
                },
                "properties": {"pixelSize": h},
                "fields": "pixelSize",
            }
        }
        for idx, h in enumerate(heights)
    ]


@dataclass(frozen=True)
class ItineraryRowSpec:
    kind: str  # "day_banner" | "item" | "subtotal"
    date_label: str
    time_range: str = ""
    category: str = ""
    location_text: str = ""
    location_links: tuple[tuple[str, str], ...] = ()
    details: str = ""
    notes: str = ""
    matcha_anime: str = ""
    jpy: int = 0
    meal_check: tuple[str, str, int] | None = None
    bold_phrases: tuple[str, ...] = ()
    underline_phrases: tuple[str, ...] = ()
    shared_key: str = ""


def build_itinerary_specs(for_wife: bool = False) -> list[ItineraryRowSpec]:
    """依單一真實來源建置「跑者版」與「太太版」最終定案行程（無任何更動敘述）。"""
    specs: list[ItineraryRowSpec] = [
        # ======================================================================
        # Day 1: 3/4(四)（共同行程）
        # ======================================================================
        ItineraryRowSpec(
            kind="day_banner",
            date_label="【Day 1】3/4(四) 抵日・台場EXPO・16:35入住・本鄉搶跑鞋・上野法式烤雞・御徒町泳具藥妝・20:50返房",
            shared_key="D1_BANNER",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="09:00 - 13:00",
            category="交通",
            location_text="台北松山機場 → 東京羽田機場(T3)\n起點GMAP｜終點GMAP｜航線參考",
            location_links=(
                ("起點GMAP", gmap_search_url("台北松山機場")),
                ("終點GMAP", gmap_search_url("羽田機場 第3航廈")),
                ("航線參考", gmap_dir_url("Taipei Songshan Airport", "Haneda Airport Terminal 3", "transit")),
            ),
            details="• 航班：中華航空 CI 220（機上附熱餐，含時差約 3 小時）\n• 抵達：13:00 降落羽田 T3 → 入境（15–25分，備 Visit Japan Web QR）＋領行李海關（15–25分）＋至 2F 單軌閘口（2–3分），估 13:40–13:55 進站",
            notes="• 買票處：Apple Pay Suica 直接刷進閘；實體卡／單程票在 2F 單軌閘口旁紅色「Welcome Suica 專用發賣機」（免 ¥500 押金，現金/刷卡）、藍白售票機或 JR EAST 中心購買",
            matcha_anime="無",
            jpy=0,
            shared_key="D1_FLIGHT",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="14:20 - 15:45",
            category="行程｜報到與逛街",
            location_text="台場 Tokyo Big Sight / DiverCity / 哆啦A夢未來百貨\n地點GMAP｜哆啦A夢未來百貨GMAP",
            location_links=(
                ("地點GMAP", gmap_search_url("Tokyo Big Sight DiverCity Tokyo Plaza")),
                ("哆啦A夢未來百貨GMAP", gmap_search_url("ドラえもん未来デパート ダイバーシティ東京 プラザ店")),
            ),
            details="• 單軌轉臨海線（31–38分）：3F「2番線」搭區間快速或普通（勿搭空港快速，不停天王洲）→ 天王洲アイル南口走 6–10 分轉臨海線 2 番線（新木場行）→ 東京電訊港(IC ¥546)或國際展示場(IC ¥660)\n• 行程：Big Sight 南展館 EXPO 領物資（至 20:30，備護照＋QR）＋ DiverCity 2F「哆啦A夢未來百貨」(平日 11:00–20:00・2026/12 改裝新裝・東京唯一常設官方店；商場櫃檯若採 PIE VAT / Global Blue 羽田無法領現，須於 App 綁定信用卡)",
            notes="• 行李：暫放東京電訊港站大型置物櫃（或國際展示場站）\n• 時程：15:45 準時取行李出發赴淺草橋飯店",
            matcha_anime="• 動漫：DiverCity 2F 哆啦A夢未來百貨（全球首間官方旗艦店）・2F 獨角獸鋼彈・7F 鋼彈基地\n• 順遊：有明 small worlds EVA 彈射台",
            jpy=0,
            underline_phrases=("勿搭空港快速", "15:45 準時取行李出發"),
            shared_key="D1_ODAIBA",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="15:45 - 16:35",
            category="交通",
            location_text="台場(東京電訊港) → Belmont Hotel(淺草橋)\n起點GMAP｜終點GMAP｜大眾交通路線",
            location_links=(
                ("起點GMAP", gmap_search_url("Tokyo Teleport Station")),
                ("終點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                ("大眾交通路線", gmap_dir_url("Tokyo Teleport Station", "Belmont Hotel Tokyo Asakusabashi", "transit")),
            ),
            details="• 路線：由台場搭百合海鷗線至新橋轉都營淺草線直抵淺草橋（約 45–50 分）\n• 計程車備案（22–35 分）：若逾 16:00 遇尖峰可搭計程車直達飯店；DiverCity 1F 排班站（挑 JPN TAXI 免迎車費）約 ¥5,300–¥5,800、GO/Uber 約 ¥5,800–¥6,400（走首都高另加 ETC 約 ¥500–¥700）",
            notes="• 逛完台場立即直赴飯店寄放大型行李並提早完成入住\n• 飯店地址：東京都台東区柳橋1-2-8 ベルモントホテル",
            matcha_anime="無",
            jpy=550,
            shared_key="D1_ODAIBA_TO_HOTEL",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="16:35 - 16:55",
            category="行程｜辦理入住",
            location_text="Belmont Hotel Tokyo (淺草橋)\n地點GMAP",
            location_links=(("地點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),),
            details="• 入住：16:35 抵飯店辦理入住、放置大行李與 EXPO 物資袋，輕裝出發搶跑鞋",
            notes="• 傍晚先完成報到免去晚間入住風險",
            matcha_anime="無",
            jpy=0,
            shared_key="D1_CHECKIN",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="16:55 - 17:05",
            category="交通",
            location_text="淺草橋 → 本鄉 STEP SPORTS (水道橋)\n起點GMAP｜終點GMAP｜大眾交通路線",
            location_links=(
                ("起點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                ("終點GMAP", gmap_search_url("STEP SPORTS TOKYO FLAGSHIP STORE 本郷")),
                ("大眾交通路線", gmap_dir_url("Asakusabashi Station", "STEP SPORTS TOKYO FLAGSHIP STORE 本郷", "transit")),
            ),
            details="• 路線：搭 JR 中央・總武線各停 3 站僅 6 分直達水道橋站，A6 出口步行 1 分即抵",
            notes="• 抵日第一晚即刻先搶熱門跑鞋黃金尺寸",
            matcha_anime="無",
            jpy=150,
            shared_key="D1_TO_STEP",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="17:05 - 17:45",
            category="採買｜搶跑鞋＆跑裝旗艦",
            location_text="STEP SPORTS 東京旗艦店 (本鄉)\n地點GMAP",
            location_links=(("地點GMAP", gmap_search_url("STEP SPORTS TOKYO FLAGSHIP STORE 本郷")),),
            details="• 採買(有售Adizero壓縮短褲)：搶購競速跑鞋、日本開發 RUN EVO (KU8449 ¥12,100) 與 コントロール (IX8976 ¥15,400，均具後腰3口袋) 及能量膠",
            notes="• 營業：11:00–20:00（近水道橋站 A6 出口 1 分）\n• 退稅與優惠：結帳先付含稅價＋電子退稅登錄＋觀光客 5%–7% 券（保留收據看清退稅商 QR，僅 J-TaxRefund / JPrefund 可於羽田機台領現）",
            matcha_anime="無",
            jpy=0,
            bold_phrases=("有售Adizero壓縮短褲", "RUN EVO (KU8449 ¥12,100)", "コントロール (IX8976 ¥15,400"),
            underline_phrases=("11:00–20:00",),
            shared_key="D1_STEP_SPORTS",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="17:45 - 18:00",
            category="交通",
            location_text="本鄉(水道橋) → 上野站 (LA COCORICO)\n起點GMAP｜終點GMAP｜大眾交通路線",
            location_links=(
                ("起點GMAP", gmap_search_url("STEP SPORTS TOKYO FLAGSHIP STORE 本郷")),
                ("終點GMAP", gmap_search_url("LA COCORICO Ueno")),
                ("大眾交通路線", gmap_dir_url("Suidobashi Station", "LA COCORICO Ueno", "transit")),
            ),
            details="• 路線：搭 JR 總武線至秋葉原轉山手線至上野站並步行赴餐廳（共約 15 分）",
            notes="• 18:00 準時抵達餐廳入座",
            matcha_anime="無",
            jpy=170,
            underline_phrases=("18:00 準時抵達",),
            shared_key="D1_TO_UENO",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="18:00 - 19:00",
            category="飲食｜晚餐",
            location_text="LA COCORICO 上野店\n地點GMAP",
            location_links=(("地點GMAP", gmap_search_url("LA COCORICO Ueno")),),
            details="• 必點：法式旋轉香草烤雞、香煎鮮魚排、主廚沙拉與溫烤季節時蔬（非油炸高蛋白）",
            notes="• 訂位：透過「一休.com」或官網免費預約 18:00 時段（2位）\n• 提醒：一休僅訂座可能收約 ¥410 桌費，點套餐較單純",
            matcha_anime="無",
            jpy=3800,
            meal_check=("晚餐", "LA COCORICO 上野店", 1000),
            underline_phrases=("一休.com",),
            shared_key="D1_DINNER",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="19:00 - 20:30",
            category="採買｜御徒町泳具藥妝商圈",
            location_text="御徒町商圈＆上野丸井 (Seria/Sports Juen/OS Drug/mont-bell/UNIQLO/多慶屋)\n商圈GMAP｜Seria上野GMAP｜泳具GMAP｜唐吉上野GMAP",
            location_links=(
                ("商圈GMAP", gmap_search_url("UNIQLO Okachimachi Yoshiike")),
                ("Seria上野GMAP", gmap_search_url("Seria 上野マルイ店")),
                ("泳具GMAP", gmap_search_url("スポーツジュエン アメ横館 上野")),
                ("唐吉上野GMAP", gmap_search_url("ドン・キホーテ 上野店")),
            ),
            details="• 步行：餐後步行 2 分先逛「Seria 上野丸井 7F」(20:00 關，日本限定高品味百元文具雜貨) → 續赴御徒町商圈\n• 順序(依打烊)：① Sports Juen アメ横館泳具(19:30關) & OS Drug 藥妝(19:45關) → ② Seria 上野丸井(20:00關) → ③ mont-bell/UNIQLO(21:00關) & 多慶屋(22:00+)",
            notes="• 泳具推薦：日牌 arena/Mizuno/SWANS，免費 App 9 折+電子退稅（排除台牌）\n• 退稅分流：mont-bell(PIE VAT) 羽田不可領現須先用 App 綁卡；UNIQLO/多慶屋(J-TaxRefund) 選線上退卡最省（多慶屋 0% 費）或留羽田 Self Tax Refund 領現；Seria ¥110 不退稅",
            matcha_anime="無",
            jpy=0,
            bold_phrases=("Sports Juen アメ横館泳具",),
            underline_phrases=("19:30關", "19:45關"),
            shared_key="D1_OKACHIMACHI",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="20:30 - 20:40",
            category="交通",
            location_text="御徒町 → 淺草橋 Belmont Hotel\n起點GMAP｜終點GMAP｜大眾交通路線",
            location_links=(
                ("起點GMAP", gmap_search_url("Okachimachi Station Tokyo")),
                ("終點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                ("大眾交通路線", gmap_dir_url("Okachimachi Station Tokyo", "Belmont Hotel Tokyo Asakusabashi", "transit")),
            ),
            details="• 路線：由御徒町搭 JR 山手線至秋葉原轉 JR 總武線抵淺草橋（車程僅 5 分）",
            notes="• 20:40 抵淺草橋，輕鬆早於 21:00 返房",
            matcha_anime="無",
            jpy=160,
            shared_key="D1_TO_HOTEL",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/4(四)",
            time_range="20:40 - 20:50",
            category="行程｜超商早餐補給",
            location_text="ファミリーマート 台東柳橋一丁目店 ＆ Belmont Hotel\n地點GMAP",
            location_links=(("地點GMAP", gmap_search_url("ファミリーマート 台東柳橋一丁目店")),),
            details="• 超商：飯店旁步行 1 分鐘（約 77 公尺）至全家買隔日早餐與飲品，20:50 進房休息",
            notes="• 營業：24 小時（第 1 晚超商，四晚四家皆不同店）",
            matcha_anime="無",
            jpy=0,
            shared_key="D1_CONVINI",
        ),
        ItineraryRowSpec(
            kind="subtotal",
            date_label="Day 1 小計",
            time_range="09:00 - 20:50",
            category="小計",
            location_text="台場 / 淺草橋 / 本鄉 / 上野 / 御徒町",
            details="• 台場EXPO、16:35入住、17:05本鄉STEP SPORTS搶跑鞋\n• 18:00上野法式烤雞、御徒町泳具藥妝服飾、20:50返房",
            notes="• 含當日交通與上野晚餐",
            matcha_anime="—",
            shared_key="D1_SUB",
        ),
        # ======================================================================
        # Day 2: 3/5(五)（共同行程）
        # ======================================================================
        ItineraryRowSpec(
            kind="day_banner",
            date_label="【Day 2】3/5(五) 淺草龜十・晴空塔・國立新美術館・茶泡飯・森美術館53F夜景・柳橋超市(20:35返房)",
            shared_key="D2_BANNER",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="08:30 - 10:30",
            category="門票與體驗｜景點",
            location_text="淺草寺 / 雷門 / 龜十銅鑼燒 / 隅田公園\n地點GMAP｜龜十GMAP",
            location_links=(
                ("地點GMAP", gmap_search_url("Senso-ji Temple Asakusa")),
                ("龜十GMAP", gmap_search_url("Kameju Asakusa")),
            ),
            details="• 景點：08:30 搭淺草線至淺草參拜淺草寺、雷門與隅田公園早櫻\n• 名產：09:40 嚴守開門前抵雷門斜對面「龜十」等 10:00 開門買銅鑼燒",
            notes="• 龜十搶開門：10:00 開門（無預約），09:40 到屬第 1 梯次，約 10:10–10:20 買完離開\n• 賞味期僅 3 天，無分店",
            matcha_anime="• 抹茶：淺草寺後方「壽壽喜園」（11:00 開，世界最濃 7 階段抹茶冰）\n• 和菓子：舟和芋羊羹、藥研堀七味粉",
            jpy=500,
            bold_phrases=("10:10–10:20",),
            underline_phrases=("10:00 開門", "僅 3 天"),
            shared_key="D2_ASAKUSA",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="10:30 - 10:55",
            category="交通",
            location_text="淺草寺 → 東京晴空塔(7F)\n起點GMAP｜終點GMAP｜步行路線",
            location_links=(
                ("起點GMAP", gmap_search_url("Senso-ji Temple Asakusa")),
                ("終點GMAP", gmap_search_url("Chibo Tokyo Solamachi")),
                ("步行路線", gmap_dir_url("Senso-ji Temple Asakusa", "Tokyo Solamachi", "walking")),
            ),
            details="• 路線：10:30 步行過吾妻橋往晴空塔（約 15–20 分）\n• 進場：搭電梯上 7F 餐廳（共約 25 分）",
            notes="• 10:55 嚴守開門前抵達門口\n• 確保 11:00 開門第一波入座免排隊",
            matcha_anime="無",
            jpy=0,
            underline_phrases=("10:55 嚴守開門前抵達",),
            shared_key="D2_WALK_SKYTREE",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="11:00 - 12:15",
            category="飲食｜午餐",
            location_text="千房 (Chibo) 東京晴空塔城 7F\n地點GMAP",
            location_links=(("地點GMAP", gmap_search_url("Chibo Tokyo Solamachi")),),
            details="• 必點：現煎大阪燒（雞肉起司 / 海鮮總匯）＋鐵板溫烤蔬菜拼盤",
            notes="• 11:00 開門第一波直接入座免預約\n• 非油炸且高麗菜充足",
            matcha_anime="無",
            jpy=1800,
            meal_check=("午餐", "千房 (Chibo) 東京晴空塔城 7F", 500),
            shared_key="D2_LUNCH",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="12:15 - 14:00",
            category="門票與體驗｜登塔",
            location_text="東京晴空塔展望台 (350m+450m)\n地點GMAP｜官方購票",
            location_links=(
                ("地點GMAP", gmap_search_url("Tokyo Skytree")),
                ("官方購票", URL_SKYTREE),
            ),
            details="• 入場：4F 掃描 QR Code 快速入場（共約 105 分鐘）\n• 視野：天望甲板 (350m) ＋ 天望迴廊 (450m) 全景",
            notes=f"• 購票：官網 {URL_SKYTREE} 提前 30 天預購「日時指定券」省 ¥500/人，掃 QR 免排購票櫃檯\n• 票價：浮動套票約 ¥3,000–¥4,800（電梯預留 5–15 分）",
            matcha_anime="無",
            jpy=3200,
            underline_phrases=("預訂省 ¥500/人",),
            shared_key="D2_SKYTREE_DECK",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="14:00 - 14:40",
            category="採買｜商場購物",
            location_text="東京晴空塔城 (Tokyo Solamachi)\n地點GMAP｜橡子共和國GMAP",
            location_links=(
                ("地點GMAP", gmap_search_url("Tokyo Solamachi")),
                ("橡子共和國GMAP", gmap_search_url("どんぐり共和国 東京スカイツリータウン・ソラマチ店")),
            ),
            details="• 逛街動線：6F「祇園辻利」→ 東館 3F「3COINS」(¥330 日系文具) → 東館 2F 12番地「橡子共和國」(宮崎駿吉卜力官方專賣，10:00–21:00・支援先付後退電子登錄) → 1F「NATURAL KITCHEN &」(¥110 起鄉村雜貨)，順買晴空塔限定伴手禮\n• 提示：商場退稅若屬 PIE VAT / Global Blue 羽田無法領現須綁卡；常態伴手禮留 Day 5 羽田免稅店買更省",
            notes="• Solamachi 必買名產：\n  ① SKYTREE 限定晴空戀巧巧克力\n  ② Tokyo Banana 晴空塔限定盒\n  ③ Sugar Butter Tree 晴空塔聯名款",
            matcha_anime="• 抹茶：6F「祇園辻利」翠玉抹茶捲心酥與抹茶聖代\n• 動漫：東館 2F「橡子共和國」龍貓／宮崎駿官方周邊（10:00–21:00・Tax-Free）",
            jpy=0,
            shared_key="D2_SOLAMACHI",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="14:40 - 15:15",
            category="交通",
            location_text="押上(晴空塔) → 六本木(國立新美術館)\n起點GMAP｜終點GMAP｜大眾交通路線",
            location_links=(
                ("起點GMAP", gmap_search_url("Tokyo Skytree")),
                ("終點GMAP", gmap_search_url("The National Art Center Tokyo")),
                ("大眾交通路線", gmap_dir_url("Oshiage Station", "The National Art Center Tokyo", "transit")),
            ),
            details="• 路線：押上搭東京地鐵半藏門線至青山一丁目轉大江戶線抵六本木站（共約 35 分）",
            notes="• 直奔六本木藝術金三角，依序參觀雙美術館",
            matcha_anime="無",
            jpy=290,
            shared_key="D2_TO_ROPPONGI",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="15:15 - 16:30",
            category="門票與體驗｜美術館1",
            location_text="國立新美術館 (The National Art Center)\n地點GMAP｜官方網站",
            location_links=(
                ("地點GMAP", gmap_search_url("The National Art Center Tokyo")),
                ("官方網站", URL_NACT),
            ),
            details="• 參觀：晚餐前悠閒賞黑川紀章波浪玻璃帷幕建築、免費大廳與藝術選品或特展（75 分）",
            notes=f"• 官網 {URL_NACT}；週五開至 20:00\n• 大廳免費入場（特展現場另購約 ¥1,800–¥2,200）",
            matcha_anime="無",
            jpy=0,
            shared_key="D2_NACT",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="16:30 - 17:45",
            category="飲食｜晚餐",
            location_text="だし茶漬け えん (六本木之丘店)\n地點GMAP｜步行路線",
            location_links=(
                ("地點GMAP", gmap_search_url("Dashi Chazuke En Roppongi Hills")),
                ("步行路線", gmap_dir_url("The National Art Center Tokyo", "Roppongi Hills North Tower", "walking")),
            ),
            details="• 步行：由國立新美術館沿六本木通步行 12–15 分赴六本木之丘 North Tower B1\n• 餐點：點黃金高湯鯛魚/炭烤雞肉茶泡飯（大盛 280g 白飯＋免費續高湯＋蔬菜小鉢）",
            notes="• 16:45 離峰早鳥入座完全免排隊免預約，暖胃後再登森美術館賞夜景",
            matcha_anime="無",
            jpy=1200,
            meal_check=("晚餐", "だし茶漬け えん (六本木之丘店)", 1000),
            shared_key="D2_DINNER",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="17:45 - 19:30",
            category="門票與體驗｜美術館2",
            location_text="六本木之丘 (Roppongi Hills) ＆ 森美術館 53F\n六本木之丘GMAP｜森美術館GMAP｜官方網站",
            location_links=(
                ("六本木之丘GMAP", gmap_search_url("Roppongi Hills")),
                ("森美術館GMAP", gmap_search_url("Mori Art Museum Roppongi Hills")),
                ("官方網站", URL_MORI),
            ),
            details="• 參觀：晚餐後充裕 1 小時 45 分逛廣場大蜘蛛 Maman、毛利庭園與森美術館 53F 現代藝術展及東京鐵塔百萬夜景",
            notes=f"• 預約：官網 {URL_MORI} 事前線上購買「分時段指定券」免排隊（週五開至 22:00）\n• 雙館分置晚餐前後，節奏最舒緩不趕路",
            matcha_anime="無",
            jpy=2500,
            shared_key="D2_MORI",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="19:30 - 20:10",
            category="交通",
            location_text="六本木 → 柳橋超市 / 淺草橋飯店\n起點GMAP｜終點GMAP｜大眾交通路線",
            location_links=(
                ("起點GMAP", gmap_search_url("Mori Art Museum Roppongi Hills")),
                ("終點GMAP", gmap_search_url("マルエツ プチ 柳橋二丁目店")),
                ("大眾交通路線", gmap_dir_url("Roppongi Station", "Belmont Hotel Tokyo Asakusabashi", "transit")),
            ),
            details="• 路線：搭都營大江戶線至大門轉都營淺草線直抵淺草橋（共約 35–40 分）",
            notes="• 輕鬆返抵飯店早休養足體力",
            matcha_anime="無",
            jpy=350,
            shared_key="D2_TO_HOTEL",
        ),
        ItineraryRowSpec(
            kind="item",
            date_label="3/5(五)",
            time_range="20:10 - 20:35",
            category="行程｜超市採買",
            location_text="マルエツ プチ 柳橋二丁目店\n地點GMAP",
            location_links=(("地點GMAP", gmap_search_url("マルエツ プチ 柳橋二丁目店")),),
            details="• 採買：於飯店旁都會生鮮超市買水果、優格、熟食宵夜與飲品，20:35 前步行 3 分進飯店",
            notes="• 營業：08:00–22:00（第 2 晚專屬超市）",
            matcha_anime="無",
            jpy=0,
            shared_key="D2_SUPER",
        ),
        ItineraryRowSpec(
            kind="subtotal",
            date_label="Day 2 小計",
            time_range="08:30 - 20:35",
            category="小計",
            location_text="淺草 / 晴空塔 / 六本木雙館 / 淺草橋",
            details="• 龜十與淺草、千房、晴空塔展望台、國立新美術館\n• 茶泡飯晚餐、森美術館53F夜景與柳橋超市（20:35早休）",
            notes="• 含交通、餐飲、晴空塔與森美術館",
            matcha_anime="—",
            shared_key="D2_SUB",
        ),
    ]

    # ==========================================================================
    # Day 3: 3/6(六)（僅 07:00-09:00 分流，其餘共同同步）
    # ==========================================================================
    if not for_wife:
        specs.extend(
            [
                ItineraryRowSpec(
                    kind="day_banner",
                    date_label="【Day 3 跑者版】3/6(六) 皇居・競技場・澀谷秘魯＆RADIO EVA・原宿・羽根木賞梅・15:00希爾頓・三國一＆都廳夜景",
                    shared_key="D3_BANNER",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/6(六)",
                    time_range="07:00 - 08:35",
                    category="門票與體驗｜個人(僅1人)",
                    location_text="皇居外苑 & 皇居跑者驛站 (Raffine)\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("Imperial Palace Running Station Tokyo")),),
                    details="• 試跑：07:00 淺草橋搭車約 15 分至皇居，環皇居 5 公里賽前試跑\n• 盥洗：08:35 前於跑者驛站沖澡更衣",
                    notes="• 早場開跑避開淋浴排隊\n• 僅跑者 1 人使用（¥1,000）",
                    matcha_anime="無",
                    jpy=1000,
                    shared_key="D3_MORNING_SPLIT",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/6(六)",
                    time_range="08:35 - 09:00",
                    category="交通",
                    location_text="皇居(半藏門) → 明治神宮外苑\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("Imperial Palace Running Station Tokyo")),
                        ("終點GMAP", gmap_search_url("Meiji Jingu Gaien Tokyo")),
                        ("大眾交通路線", gmap_dir_url("Hanzomon Station", "Gaiemmae Station", "transit")),
                    ),
                    details="• 路線：步行進站搭半藏門線轉銀座線至外苑前站（合計約 20–25 分）\n• 會合：09:00 與太太於外苑前會合",
                    notes="• 往外苑銀杏並木與繪畫館方向",
                    matcha_anime="無",
                    jpy=200,
                    shared_key="D3_TO_GAIEN_SPLIT",
                ),
            ]
        )
    else:
        specs.extend(
            [
                ItineraryRowSpec(
                    kind="day_banner",
                    date_label="【Day 3 太太版】3/6(六) 睡飽會合・競技場・澀谷秘魯＆RADIO EVA・原宿・羽根木賞梅・15:00希爾頓・三國一＆都廳夜景",
                    shared_key="D3_BANNER",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/6(六)",
                    time_range="07:00 - 08:30",
                    category="行程｜飯店睡飽休息",
                    location_text="Belmont Hotel Tokyo (淺草橋)\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),),
                    details="• 休息：於飯店睡到飽、吃早餐與悠閒整裝，儲備全日步行體力",
                    notes="• 08:30 準時從飯店出發即可",
                    matcha_anime="無",
                    jpy=0,
                    shared_key="D3_MORNING_SPLIT",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/6(六)",
                    time_range="08:30 - 09:00",
                    category="交通",
                    location_text="淺草橋飯店 → 明治神宮外苑(會合)\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                        ("終點GMAP", gmap_search_url("Meiji Jingu Gaien Tokyo")),
                        ("大眾交通路線", gmap_dir_url("Asakusabashi Station", "Gaiemmae Station", "transit")),
                    ),
                    details="• 路線：搭都營淺草線至日本橋轉銀座線直達外苑前站（車程與步行約 25–30 分）\n• 會合：09:00 與先生於外苑前會合",
                    notes="• 一早搭地鐵進外苑輕鬆不趕路",
                    matcha_anime="無",
                    jpy=210,
                    shared_key="D3_TO_GAIEN_SPLIT",
                ),
            ]
        )

    # Day 3 共同行程 (09:00 - 20:10)
    specs.extend(
        [
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="09:00 - 09:20",
                category="行程｜景點散步",
                location_text="明治神宮外苑 (銀杏並木/繪畫館廣場)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Meiji Jingu Gaien Tokyo")),),
                details="• 景點：兩人會合散步外苑林蔭大道與聖德紀念繪畫館廣場拍照",
                notes="• 09:15 起往競技場 Gate E 方向移動",
                matcha_anime="無",
                jpy=0,
                shared_key="D3_GAIEN",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="09:20 - 09:30",
                category="交通",
                location_text="明治神宮外苑 → 國立競技場(Gate E)\n起點GMAP｜終點GMAP｜步行路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Meiji Jingu Gaien Tokyo")),
                    ("終點GMAP", gmap_search_url("Japan National Stadium Tokyo")),
                    ("步行路線", gmap_dir_url("Meiji Jingu Gaien Tokyo", "Japan National Stadium Tokyo", "walking")),
                ),
                details="• 路線：從神宮外苑園區步行前往國立競技場外苑門 Gate E 報到（約 5–10 分）",
                notes="• 導覽需於開場前約 15 分鐘完成 Gate E 報到",
                matcha_anime="無",
                jpy=0,
                shared_key="D3_WALK_STADIUM",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="09:30 - 11:00",
                category="門票與體驗｜場館導覽",
                location_text="國立競技場 (MUFG STADIUM TOUR)\n地點GMAP｜官方預約",
                location_links=(
                    ("地點GMAP", gmap_search_url("Japan National Stadium Tokyo")),
                    ("官方預約", URL_STADIUM_TOUR),
                ),
                details="• 導覽：90 分鐘官方早場導覽（09:30 梯次），參觀選手休息室、VIP 區並踏上奧運跑道拍照",
                notes=f"• 預約：官網 {URL_STADIUM_TOUR} 事前分時段預約（週末成人 ¥3,500），09:15 前須抵 Gate E 集合（遲到禁入場）\n• 備案：若當天無 09:30 梯次，優先先於 11:00 用餐再視場次參觀",
                matcha_anime="無",
                jpy=3500,
                shared_key="D3_STADIUM",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="11:00 - 11:25",
                category="交通",
                location_text="國立競技場(外苑前) → 澀谷 櫻之丘\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Japan National Stadium Tokyo")),
                    ("終點GMAP", gmap_search_url("Miraflores Shibuya Sakuragaoka")),
                    ("大眾交通路線", gmap_dir_url("Gaiemmae Station", "Miraflores Shibuya Sakuragaoka", "transit")),
                ),
                details="• 路線：由外苑前搭東京地鐵銀座線直達澀谷僅 4 分＋南口步行 5–7 分抵餐廳（共約 20–25 分）",
                notes="• 11:25 準時抵餐廳，避開 12:00 午間尖峰",
                matcha_anime="無",
                jpy=180,
                shared_key="D3_TO_SHIBUYA",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="11:20 - 12:15",
                category="飲食｜午餐(肝醣超補1)",
                location_text="Miraflores 澀谷 櫻之丘店 (秘魯料理)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Miraflores Shibuya Sakuragaoka")),),
                details="• 料理：週六午間套餐（秘魯香料炭烤雞肉飯定食＋藜麥溫烤蔬菜沙拉，賽前避開生魚料理）\n• 特色：非油炸高蛋白＋優質白飯碳水，腸胃好消化",
                notes="• 營業：週六午餐 11:00–15:00（午間套餐 ¥1,400–¥2,000）\n• 訂位：透過「一休.com」或官網免費線上訂位（2位）",
                matcha_anime="無",
                jpy=2000,
                meal_check=("午餐(肝醣超補1)", "Miraflores 澀谷 櫻之丘店", 500),
                underline_phrases=("一休.com",),
                shared_key="D3_LUNCH",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="12:15 - 13:30",
                category="採買｜澀谷EVA＆原宿運動",
                location_text="澀谷 PARCO 5F (RADIO EVA) → 宮下 adidas → Oakley 原宿 → 原宿 PUMA\nRADIO EVA GMAP｜adidas旗艦GMAP｜Oakley GMAP｜PUMA GMAP",
                location_links=(
                    ("RADIO EVA GMAP", gmap_search_url("RADIO EVA STORE Shibuya PARCO")),
                    ("adidas旗艦GMAP", gmap_search_url("adidas Brand Flagship Store MIYASHITA PARK")),
                    ("Oakley GMAP", gmap_search_url("OAKLEY STORE HARAJUKU")),
                    ("PUMA GMAP", gmap_search_url("PUMA STORE HARAJUKU CAT STREET")),
                ),
                details="• 路線：餐後步行至澀谷 PARCO 5F 逛 RADIO EVA STORE（EVA 官方潮牌）→ 宮下公園 adidas（South 2F 館內免稅）→ 續步至 Oakley Store 原宿直營店與同街區原宿 PUMA\n• 採買：EVA 潮流服飾、PUMA 跑鞋、Oakley 太陽眼鏡（Low Bridge Fit / Oakley Meta）與 Adizero 壓縮短褲（KU8449 / IX8976）",
                notes="• 退稅分流：澀谷 PARCO(JPrefund) 可線上退卡或羽田領現；MIYASHITA PARK 於 South 2F 走 PIE VAT(羽田無現金機，必用 App 綁卡)；PUMA 與 Oakley 先看收據退稅商 QR\n• 智慧眼鏡提醒：Oakley Meta 台灣無本地保固，Meta AI 具區域與英文語音限制",
                matcha_anime="• 動漫：澀谷 PARCO 5F RADIO EVA STORE（官方潮牌）",
                jpy=0,
                bold_phrases=("RADIO EVA STORE", "Oakley Store 原宿直營店", "Adizero 壓縮短褲"),
                underline_phrases=("South 2F 走 PIE VAT(羽田無現金機，必用 App 綁卡)",),
                shared_key="D3_HARAJUKU",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="13:30 - 13:50",
                category="交通",
                location_text="原宿(明治神宮前) → 梅ヶ丘站 (羽根木公園)\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Meiji-Jingumae Station")),
                    ("終點GMAP", gmap_search_url("Hanegi Park Setagaya")),
                    ("大眾交通路線", gmap_dir_url("Meiji-Jingumae Station", "Hanegi Park Setagaya", "transit")),
                ),
                details="• 路線：由明治神宮前站搭東京地鐵千代田線直通小田急線免換車直達「梅ヶ丘駅」（車程僅 8 分＋步行 5 分，共約 18–20 分）",
                notes="• 原宿直達梅丘免轉車，順路銜接羽根木公園賞梅",
                matcha_anime="無",
                jpy=290,
                shared_key="D3_TO_HANEGI",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="13:50 - 14:35",
                category="門票與體驗｜季節賞梅",
                location_text="羽根木公園 (世田谷 650 棵紅白梅花海)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Hanegi Park Setagaya")),),
                details="• 賞花：午後柔和順光漫步東京市區代表性賞梅名所，賞約 650 棵紅梅與白梅花海拍照（45 分）",
                notes="• 免費入場；3 月初正值梅花盛開後期，散步輕鬆不費腿力",
                matcha_anime="無",
                jpy=0,
                shared_key="D3_HANEGI",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="14:35 - 14:55",
                category="交通",
                location_text="梅ヶ丘站 → 新宿西口 (希爾頓活動)\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Umegaoka Station")),
                    ("終點GMAP", gmap_search_url("Hilton Tokyo Nishi-Shinjuku")),
                    ("大眾交通路線", gmap_dir_url("Umegaoka Station", "Hilton Tokyo Nishi-Shinjuku", "transit")),
                ),
                details="• 路線：由梅ヶ丘站搭小田急線直達新宿西口（車程 11 分）＋轉西新宿接駁／步行抵會場（共約 20 分）",
                notes="• 15:00 前準時抵活動會場（嚴守 10:00–16:00 活動時段）",
                matcha_anime="無",
                jpy=180,
                underline_phrases=("嚴守 10:00–16:00",),
                shared_key="D3_TO_HILTON",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="15:00 - 16:00",
                category="行程｜跑前活動",
                location_text="東京新宿希爾頓飯店 (10:00–16:00 活動)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Hilton Tokyo Nishi-Shinjuku")),),
                details="• 活動：參加跑前互動活動（整整 1 小時，精準配合 10:00–16:00 活動規定時段）",
                notes="• 16:00 結束後步行 3 分直登東京都廳錯峰看高空黃昏景",
                matcha_anime="無",
                jpy=0,
                shared_key="D3_HILTON",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="16:00 - 16:45",
                category="門票與體驗｜錯峰展望",
                location_text="東京都廳展望室 45F (南北雙館錯峰黃昏景)\n地點GMAP｜步行路線",
                location_links=(
                    ("地點GMAP", gmap_search_url("Tokyo Metropolitan Government Building Observatories")),
                    ("步行路線", gmap_dir_url("Hilton Tokyo Nishi-Shinjuku", "Tokyo Metropolitan Government Building", "walking")),
                ),
                details="• 錯峰優勢：16:00 尚在南＋北雙展望室同時開放時段（北館 17:30 關），避開 18:00 單館大排長龍，由希爾頓步行 3 分免費登 45F 賞高空黃昏景\n• 順踩點：同步熟悉隔日馬拉松起點週邊動線",
                notes="• 免費免預約（1F 安檢）；16:45 下樓步行 7 分抵三國一，嚴守 17:00 開門",
                matcha_anime="無",
                jpy=0,
                shared_key="D3_TOCHO_VIEW",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="16:55 - 17:40",
                category="飲食｜晚餐(肝醣超補2)",
                location_text="三國一 西口店 (新宿西口手打烏龍麵)\n地點GMAP｜步行路線",
                location_links=(
                    ("地點GMAP", gmap_search_url("三国一 西口店 新宿")),
                    ("步行路線", gmap_dir_url("Tokyo Metropolitan Government Building", "三国一 西口店 新宿", "walking")),
                ),
                details="• 搶開門：16:55 嚴守晚間 17:00 開門前抵達西新宿昭和大樓，第一波直接入座免排隊\n• 餐點：手打清湯烏龍麵（大盛高碳水好消化）＋招牌元祖和風沙拉烏龍麵 / 溫煮蔬菜小鉢",
                notes="• 營業：週六晚間 17:00–21:00（無預約名店，務必 16:55 抵門口）\n• 營養：全熱食低脂非油炸高碳水，賽前夜極佳肝醣超補餐點",
                matcha_anime="無",
                jpy=1500,
                meal_check=("晚餐(肝醣超補2)", "三國一 西口店 (新宿西口)", 1000),
                underline_phrases=("17:00 開門前抵達",),
                shared_key="D3_DINNER",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="17:40 - 18:20",
                category="採買｜西新宿攝影專門店",
                location_text="Map Camera 本館 (新宿西口)\n地點GMAP｜步行路線",
                location_links=(
                    ("地點GMAP", gmap_search_url("マップカメラ 本館 新宿")),
                    ("步行路線", gmap_dir_url("三国一 西口店 新宿", "マップカメラ 本館 新宿", "walking")),
                ),
                details="• 動線：三國一餐後原地步行 1–2 分抵西新宿 1-12-5 ぶらんしぇビル（主看 Sony 鏡頭中古/新品＆ Nextorage / CFexpress 配件）\n• 提醒：官網標「ネット限定」品項門市無現貨；外部退稅平台（TAXREFUND JAPAN）將扣手續費，0% 費可至東口或 D4 BicCamera 採購",
                notes="• 營業：11:00–19:00 準時閉館（須於餐後優先逛畢）；結帳出示實體護照供先付後退登錄，依收據退稅商確認是否須線上綁卡",
                matcha_anime="無",
                jpy=0,
                underline_phrases=("11:00–19:00 準時閉館",),
                shared_key="D3_MAP_CAMERA",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="18:25 - 19:20",
                category="採買｜新宿運動旗艦雙店",
                location_text="Alpen TOKYO ＆ adidas 新宿 ＆ KIDDY LAND 新宿店 ＆ Seria 新宿丸井 Annex\nAlpen GMAP｜adidas新宿GMAP｜KIDDY LAND新宿GMAP｜Seria新宿GMAP",
                location_links=(
                    ("Alpen GMAP", gmap_search_url("Alpen TOKYO Shinjuku")),
                    ("adidas新宿GMAP", gmap_search_url("adidas Brand Core Store Shinjuku")),
                    ("KIDDY LAND新宿GMAP", gmap_search_url("キデイランド 新宿店")),
                    ("Seria新宿GMAP", gmap_search_url("Seria 新宿マルイアネックス店")),
                ),
                details="• 順逛動線：西口穿地下道步約 7 分赴「Seria 新宿丸井 Annex 4F」(營業至 20:00，百元文具雜貨) → 步 2 分赴「KIDDY LAND 新宿店」(新宿オカダヤビル 1F–4F，10:30–20:30・支援免稅) → 東口 Alpen TOKYO（1–2F 跑者區＆順看 Omius 導熱頭帶組，須未拆封帶回台・冷卻塊易碎隨身登機）＆ adidas 新宿",
                notes="• Alpen(JPrefund/Smart Detax 約 2% 費＋5% 券) 與 adidas 新宿營業至 22:00；Omius 備選飯店旁 Run boys! Run girls!(週五至 20:00/週末至 18:00)；同區 BicCamera 新宿東口店(J-TaxRefund 至 22:00，中文店員＋線上退卡 0% 費)",
                matcha_anime="• 動漫：KIDDY LAND 新宿店 1F–4F（吉伊卡哇・史努比・日系角色旗艦）",
                jpy=0,
                bold_phrases=("1–2F 跑者區選購 Adizero", "adidas Brand Core Store 新宿"),
                shared_key="D3_ALPEN",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="19:20 - 19:55",
                category="交通",
                location_text="新宿東口 → 淺草橋 Belmont Hotel\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Alpen TOKYO Shinjuku")),
                    ("終點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                    ("大眾交通路線", gmap_dir_url("Shinjuku Station", "Belmont Hotel Tokyo Asakusabashi", "transit")),
                ),
                details="• 路線：由 JR 新宿站搭中央・總武線各停一班車直達淺草橋站（車程 18 分免轉乘，合計約 35 分）",
                notes="• 週六晚返抵淺草橋，充裕早休備戰明日 42.195K 全馬",
                matcha_anime="無",
                jpy=210,
                shared_key="D3_TO_HOTEL",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/6(六)",
                time_range="19:55 - 20:15",
                category="飲食｜賽前補給超市",
                location_text="まいばすけっと 淺草橋1丁目店\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("まいばすけっと 浅草橋1丁目店")),),
                details="• 採買：出 A1 出口順買隔日賽前早餐（香蕉/飯糰/蜂蜜蛋糕），20:15 前回飯店整理號碼布與能量膠早休",
                notes="• 營業：07:00–23:00（第 3 晚專屬超市）",
                matcha_anime="無",
                jpy=650,
                shared_key="D3_SUPER",
            ),
            ItineraryRowSpec(
                kind="subtotal",
                date_label="Day 3 小計",
                time_range="07:00 - 20:15",
                category="小計",
                location_text="皇居或飯店 / 競技場 / 澀谷原宿 / 羽根木公園 / 新宿",
                details=(
                    "• 飯店睡飽會合、競技場、澀谷秘魯＆RADIO EVA、原宿、羽根木賞梅\n• 15:00希爾頓、都廳黃昏景、17:00三國一超補、Map Camera、東口旗艦（20:15早休）"
                    if for_wife
                    else "• 皇居試跑、競技場、澀谷秘魯＆RADIO EVA、原宿、羽根木賞梅\n• 15:00希爾頓、都廳黃昏景、17:00三國一超補、Map Camera、東口旗艦（20:15早休）"
                ),
                notes="• 不含皇居試跑 ¥1,000" if for_wife else "• 僅跑者計皇居 ¥1,000",
                matcha_anime="—",
                shared_key="D3_SUB",
            ),
        ]
    )

    # ==========================================================================
    # Day 4: 3/7(日)（兩段分流：06:00–12:45 赴都廳起跑 vs 飯店早休大丸、19:55–23:05 ROCKZA vs 直回飯店早休）
    # ==========================================================================
    specs.append(
        ItineraryRowSpec(
            kind="day_banner",
            date_label=(
                "【Day 4 太太版】3/7(日) 飯店早休・東京車站大丸・Y's Road新橋・NEWoMan高輪・秋葉原・上野炭火慶功・20:40返房"
                if for_wife
                else "【Day 4 跑者版】3/7(日) 07:00赴都廳起點＆正賽・Y's Road新橋・NEWoMan高輪・秋葉原・上野炭火慶功・ROCKZA第4回"
            ),
            shared_key="D4_BANNER",
        )
    )

    if not for_wife:
        specs.extend(
            [
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="06:00 - 07:00",
                    category="行程｜賽前早餐整備(僅1人)",
                    location_text="Belmont Hotel Tokyo (淺草橋房間)\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),),
                    details="• 06:00 完食昨夜備妥之賽前低纖維高碳水早餐（開跑前 3 小時消化完畢）\n• 換穿戰袍、貼防磨貼布、配戴 Insta360 GO Ultra、攜帶官方指定透明寄物袋與號碼布/防寒舊衣",
                    notes="• 太太於房內繼續休息；出門前再次確認能量膠、鹽錠、護照影本/證件與交通卡電量",
                    matcha_anime="無",
                    jpy=0,
                    underline_phrases=("官方指定透明寄物袋",),
                    shared_key="D4_PREP",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="07:00 - 07:40",
                    category="交通｜赴東馬起點(僅1人)",
                    location_text="Belmont Hotel(淺草橋) → 新宿駅 / 東京都廳起點區\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                        ("終點GMAP", gmap_search_url("Tokyo Metropolitan Government Building")),
                        ("大眾交通路線", gmap_dir_url("Asakusabashi Station", "Shinjuku Station", "transit")),
                    ),
                    details="• 路線：淺草橋站搭 JR 中央・總武線各停直達新宿站（車程約 22 分免轉乘；或御茶水轉中央快約 17 分），自西口依大會指示步行進都廳指定 Gate",
                    notes="• 07:00 起點安檢與寄物區已開放；此時出發可避開 08:00 後新宿西口寄物排隊人潮",
                    matcha_anime="無",
                    jpy=210,
                    shared_key="D4_TO_START",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="07:40 - 09:10",
                    category="行程｜安檢寄物整列(僅1人)",
                    location_text="東京都廳 跑者安檢口＆起跑集結區\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("Tokyo Metropolitan Government Building")),),
                    details="• 07:40 進指定 Gate 隨身安檢與檢錄（備好 QR 碼與號碼布）\n• 08:15 前完成指定號車手荷物寄物（領終點東京車站領包路線卡）\n• 08:35 前進起跑分區整列熱身、開跑前 20 分脫卸防寒舊衣、08:54 參加起跑儀式",
                    notes="• 08:30 寄物截止（嚴禁逾時）；08:45 起跑區關門（逾時須退至最後一區）\n• 保溫瓶及液體規範依當屆大會安檢規定辦理",
                    matcha_anime="無",
                    jpy=0,
                    underline_phrases=("08:30 寄物截止", "08:45 起跑區關門"),
                    shared_key="D4_START_GATE",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="09:10 - 12:45",
                    category="行程｜比賽(僅1人)",
                    location_text="東京馬拉松賽道 (都廳 → 東京車站)\n起點GMAP｜終點GMAP",
                    location_links=(
                        ("起點GMAP", gmap_search_url("Tokyo Metropolitan Government Building")),
                        ("終點GMAP", gmap_search_url("Tokyo Station Gyoko-dori")),
                    ),
                    details="• 賽事：09:10 鳴槍開跑（2027 東京馬拉松正賽，個人參賽目標 Sub-330 完賽）\n• 紀錄：佩戴 Insta360 GO Ultra 分段錄影",
                    notes="• 12 分鐘快充拓展艙放腰包\n• 12:45 前後於終點領取寄物後至行幸通與太太會合",
                    matcha_anime="無",
                    jpy=0,
                    shared_key="D4_MORNING_SPLIT",
                ),
            ]
        )
    else:
        specs.extend(
            [
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="06:30 - 09:10",
                    category="行程｜飯店早休整理",
                    location_text="Belmont Hotel Tokyo (淺草橋)\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),),
                    details="• 07:00 送先生出門赴都廳起點後，續睡補眠或悠閒享用房內早餐\n• 08:30 起床盥洗整裝，隨身攜帶實體護照（大丸退稅用）與行動電源，09:10 出發",
                    notes="• 可用手機開啟大會跑者追蹤掌握先生配速，精準抓準 12:30 赴行幸通迎終點",
                    matcha_anime="無",
                    jpy=0,
                    shared_key="D4_WIFE_REST",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="09:10 - 09:30",
                    category="交通",
                    location_text="淺草橋 → 東京車站 / 大丸東京\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                        ("終點GMAP", gmap_search_url("Tokyo Station Tokyo Gift Palette")),
                        ("大眾交通路線", gmap_dir_url("Asakusabashi Station", "Tokyo Station", "transit")),
                    ),
                    details="• 路線：搭 JR 總武線至秋葉原或神田轉山手線直達東京站（約 10–15 分）",
                    notes="• Tokyo Gift Palette 週日 09:00 營業",
                    matcha_anime="無",
                    jpy=170,
                    shared_key="D4_WIFE_TRAIN",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="09:30 - 12:45",
                    category="採買｜東京車站與大丸",
                    location_text="東京車站一番街(KIDDY LAND) / 八重洲地下街(3COINS) / 大丸東京百貨\nGift Palette GMAP｜KIDDY LAND東京駅GMAP｜3COINS八重洲GMAP｜大丸東京GMAP",
                    location_links=(
                        ("Gift Palette GMAP", gmap_search_url("Tokyo Station Tokyo Gift Palette")),
                        ("KIDDY LAND東京駅GMAP", gmap_search_url("KIDDY LAND POP UP SHOP 東京駅店")),
                        ("3COINS八重洲GMAP", gmap_search_url("3COINS ヤエチカ店")),
                        ("大丸東京GMAP", gmap_search_url("Daimaru Tokyo Department Store")),
                    ),
                    details="• 09:30 Gift Palette：買 NEWYORK PERFECT CHEESE / Butter Butler / PISTA & TOKYO\n• 10:00 一番街 B1「KIDDY LAND POP UP SHOP 東京駅店」(10:00–20:30・支援一番街一括免稅) ＆ 八重洲地下街 3COINS (ヤエチカ店) ＆ 大丸東京(10:00開，虎屋羊羹)\n• 12:30 迎接：步行至丸之內行幸通終點拍先生衝線",
                    notes="• 省錢與領現警告：大丸東京採 Global Blue(約扣 2%–2.3% 費) 且羽田 T3 無法領 Global Blue 現金，務必於 App/網頁綁定信用卡！羽田有售品項留 Day 5 管制區購買",
                    matcha_anime="• 動漫：東京車站一番街動漫人物街 (KIDDY LAND POP UP SHOP / Jump Shop / 吉伊卡哇 / 寶可夢)",
                    jpy=0,
                    shared_key="D4_MORNING_SPLIT",
                ),
            ]
        )

    specs.extend(
        [
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="12:45 - 14:15",
                category="交通｜完賽與交通",
                location_text="東京車站/丸之內 → Belmont Hotel\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Tokyo Station Gyoko-dori")),
                    ("終點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                    ("大眾交通路線", gmap_dir_url("Tokyo Station", "Belmont Hotel Tokyo Asakusabashi", "transit")),
                ),
                details="• 會合：領完賽寄物與" + ("先生" if for_wife else "太太") + "會合，丸之內外帶抹茶飲品/聖代\n• 返回：搭 JR/地鐵約 15–20 分回淺草橋飯店",
                notes="• 含車資與現場外帶抹茶飲品（每人 ¥1,500）",
                matcha_anime="• 抹茶：丸之內「一保堂茶舖」、大丸東京「茶寮都路里」",
                jpy=1500,
                shared_key="D4_RETURN_HOTEL",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="14:15 - 15:15",
                category="行程｜休息恢復",
                location_text="Belmont Hotel Tokyo (淺草橋)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),),
                details="• 恢復：洗熱水澡、抬腿冰敷、補充水分與蛋白質",
                notes="• 賽後 2–4 小時為鐵腿高峰，務必休息 1 小時",
                matcha_anime="無",
                jpy=0,
                shared_key="D4_REST",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="15:15 - 15:35",
                category="交通",
                location_text="淺草橋飯店 → Y's Road 新橋店\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                    ("終點GMAP", gmap_search_url("Y's Road Shimbashi Triathlon")),
                    ("大眾交通路線", gmap_dir_url("Asakusabashi Station", "Y's Road Shimbashi Triathlon", "transit")),
                ),
                details="• 路線：淺草橋站搭都營淺草線直達新橋站（車程約 11 分）＋烏森口步行 3–4 分（總約 20 分）",
                notes="• 單線直達新橋免換車",
                matcha_anime="無",
                jpy=220,
                shared_key="D4_TO_SHINBASHI",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="15:35 - 16:15",
                category="採買｜226三鐵＆北高車褲",
                location_text="Y's Road 新橋店 (新橋トライアスロン館)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Y's Road Shimbashi Triathlon")),),
                details="• 226三鐵褲：1F 試穿比較 2XU Aero 9\"(約 ¥19,580，90密度排水墊＋強壓縮) 與 HUUB 日本限定 Long Course(約 ¥14,300)\n• 北高長程神褲：比較 PEARL iZUMi 3D-MEGA II (約 ¥15,400，300km+極厚墊) 並辦理電子退稅",
                notes="• 週日營業：11:00–19:00，日本最大級三鐵專館\n• 優惠：結帳先付含稅價＋電子退稅登錄＋出示觀光條碼券享額外折扣（看清收據系統，若非 J-TaxRefund / JPrefund 須先綁卡）",
                matcha_anime="無",
                jpy=0,
                bold_phrases=("2XU Aero 9\"", "HUUB 日本限定 Long Course", "PEARL iZUMi 3D-MEGA II"),
                underline_phrases=("電子退稅登錄",),
                shared_key="D4_YSROAD",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="16:15 - 16:25",
                category="交通",
                location_text="新橋 → 高輪 Gateway (NEWoMan高輪)\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Y's Road Shimbashi Triathlon")),
                    ("終點GMAP", gmap_search_url("NEWoMan高輪 LUFTBAUM")),
                    ("大眾交通路線", gmap_dir_url("Shimbashi Station", "Takanawa Gateway Station", "transit")),
                ),
                details="• 路線：由 JR 新橋站搭山手線／京濱東北線 2 站僅 6 分抵高輪 Gateway 站，北改札直結大樓",
                notes="• 單線直達免轉車，賽後省腳力",
                matcha_anime="無",
                jpy=160,
                shared_key="D4_TO_TAKANAWA",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="16:25 - 17:00",
                category="門票與體驗｜免費天空展望",
                location_text="NEWoMan 高輪 LUFTBAUM (28F–29F 空中植物園)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("NEWoMan高輪 LUFTBAUM")),),
                details="• 體驗：搭直達電梯登 North 棟 28F–29F 地上 150m 空中植物園「翠之庭」與「山吹之庭」，歇腿欣賞東京灣午後斜陽高空視野",
                notes="• 排隊停損：免費無預約，若 1F 電梯隊伍目測超過 15 分鐘即果斷略過，直接赴秋葉原從容採買（或預約 28F 咖啡廳享優先通道）",
                matcha_anime="無",
                jpy=0,
                underline_phrases=("超過 15 分鐘即果斷略過",),
                shared_key="D4_LUFTBAUM",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="17:00 - 17:15",
                category="交通",
                location_text="高輪 Gateway → 秋葉原 (BicCamera)\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("NEWoMan高輪 LUFTBAUM")),
                    ("終點GMAP", gmap_search_url("BicCamera AKIBA Akihabara")),
                    ("大眾交通路線", gmap_dir_url("Takanawa Gateway Station", "BicCamera AKIBA Akihabara", "transit")),
                ),
                details="• 路線：搭 JR 山手線／京濱東北線一路往北直達秋葉原（車程僅 11 分，合計約 15 分）",
                notes="• 單線直達秋葉原，順接採買與上野慶功",
                matcha_anime="無",
                jpy=170,
                shared_key="D4_TO_AKIBA",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="17:15 - 17:55",
                category="採買｜電器唐吉與動漫",
                location_text="秋葉原 (唐吉訶德秋葉原 / BicCamera AKIBA / Animate)\n唐吉秋葉原GMAP｜BicCamera GMAP",
                location_links=(
                    ("唐吉秋葉原GMAP", gmap_search_url("ドン・キホーテ 秋葉原店")),
                    ("BicCamera GMAP", gmap_search_url("BicCamera AKIBA Akihabara")),
                ),
                details="• 攝影配件：BicCamera AKIBA（線上退信用卡 0 元手續費）比價 CFexpress 4.0 Type A 副廠記憶卡／讀卡機（如 Nextorage NX-SA1PRO 專門店約 ¥11,880–13,990；Sony 原廠純正配件常受限 7% 券）\n• 激安殿堂：唐吉訶德 秋葉原店（24H，8F AKB48 劇場地標，免稅線上退信用卡 0% 費＋5%/7% 券）",
                notes="• 逛街時間約 40 分，鎖定攝影配件比價與必買模型動漫\n• 備妥護照辦理先付後退電子登錄（線上退稅建議填寫低額度或可鎖卡機制信用卡）",
                matcha_anime="• 動漫：Animate、扭蛋會館、唐吉訶德秋葉原動漫層（柯南/EVA模型/烏薩奇）",
                jpy=0,
                underline_phrases=("0 元手續費",),
                shared_key="D4_AKIBA",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="17:55 - 18:05",
                category="交通",
                location_text="秋葉原 → 上野站不忍口 (鳥光國)\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("BicCamera AKIBA Akihabara")),
                    ("終點GMAP", gmap_search_url("鳥光國 上野の森さくらテラス店")),
                    ("大眾交通路線", gmap_dir_url("Akihabara Station", "鳥光國 上野の森さくらテラス店", "transit")),
                ),
                details="• 路線：搭 JR 山手線／京濱東北線 2 站僅 4 分抵上野站，不忍口步行 1 分直抵餐廳",
                notes="• 配合晚餐 18:00 預約時段，從容抵達",
                matcha_anime="無",
                jpy=150,
                shared_key="D4_TO_UENO",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/7(日)",
                time_range="18:00 - 19:35",
                category="飲食｜晚餐(完賽慶功)",
                location_text="YAKITORI&SAKE 鳥光國 (上野の森さくらテラス店)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("鳥光國 上野の森さくらテラス店")),),
                details="• 必點：京都伏見老舖玉乃光酒造直營手打炭火燒鳥盛合、地雞炭烤料理、當季時蔬沙拉與釜飯（非油炸高蛋白）",
                notes="• 營業：週日正常營業；透過「HotPepper グルメ」或官網免費線上預約 18:00 時段（2位）\n• 動線：19:35 餐畢讓跑者提前 30 分赴淺草 ROCKZA 搶好座位、太太 20:20 前早休",
                matcha_anime="無",
                jpy=3800,
                meal_check=("晚餐(完賽慶功)", "鳥光國 上野の森さくらテラス店", 1000),
                underline_phrases=("HotPepper グルメ",),
                shared_key="D4_DINNER",
            ),
        ]
    )

    if not for_wife:
        specs.extend(
            [
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="19:35 - 20:00",
                    category="交通",
                    location_text="上野 → 淺草 (ROCKZA 劇場)\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("鳥光國 上野の森さくらテラス店")),
                        ("終點GMAP", gmap_search_url("Asakusa Rockza Theater")),
                        ("大眾交通路線", gmap_dir_url("Ueno Station", "Asakusa Rockza Theater", "transit")),
                    ),
                    details="• 路線：餐後與太太道別，由上野搭東京地鐵銀座線至淺草站並步行進淺草六區（合計約 25 分）",
                    notes="• 20:00 前抵劇場排隊購票（提前 30 分搶好座位，僅現場售票）；太太同時段搭 JR 直返淺草橋早休",
                    matcha_anime="無",
                    jpy=180,
                    shared_key="D4_EVENING_TRANSIT",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="20:25 - 22:20",
                    category="門票與體驗｜文化體驗(僅1人)",
                    location_text="淺草 ROCKZA 劇場 (第4回公演 20:30–22:20)\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("Asakusa Rockza Theater")),),
                    details="• 觀賞：晚場第 4 回公演 20:30–22:20（約 110 分鐘，全程坐著觀演不費腿力）\n• 會合：散場後獨自搭都營淺草線返淺草橋飯店與太太會合",
                    notes="• 僅跑者 1 人購票（¥6,000）\n• 務必帶實體護照查驗年齡，場內嚴禁攝影",
                    matcha_anime="無",
                    jpy=6000,
                    underline_phrases=("實體護照",),
                    shared_key="D4_NIGHT_SPLIT",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="22:20 - 22:50",
                    category="交通",
                    location_text="淺草 → Belmont Hotel(淺草橋)\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("Asakusa Rockza Theater")),
                        ("終點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                        ("大眾交通路線", gmap_dir_url("Asakusa Rockza Theater", "Belmont Hotel Tokyo Asakusabashi", "transit")),
                    ),
                    details="• 路線：散場後走至淺草站，搭都營淺草線 2 站直返淺草橋飯店一帶（合計約 25–30 分）",
                    notes="• 回房一同整理退稅品：一般衣物鞋子可穿用，消耗品離境前不可拆封食用",
                    matcha_anime="無",
                    jpy=180,
                    shared_key="D4_BACK_HOTEL",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="22:50 - 23:05",
                    category="行程｜超商宵夜補給(僅1人)",
                    location_text="セブン-イレブン 台東柳橋1丁目店\n地點GMAP",
                    location_links=(("地點GMAP", gmap_search_url("セブンイレブン 台東柳橋1丁目店")),),
                    details="• 採買：飯店旁（約 150m/步行 1–2 分）7-11 買賽後宵夜、飲品與隔日早餐，免多走遠路",
                    notes="• 營業：24 小時（第 4 晚專屬超商，四晚四家皆不同店）",
                    matcha_anime="無",
                    jpy=0,
                    shared_key="D4_CONVINI",
                ),
            ]
        )
    else:
        specs.extend(
            [
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="19:35 - 20:00",
                    category="交通",
                    location_text="上野 (鳥光國) → Belmont Hotel(淺草橋)\n起點GMAP｜終點GMAP｜大眾交通路線",
                    location_links=(
                        ("起點GMAP", gmap_search_url("鳥光國 上野の森さくらテラス店")),
                        ("終點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                        ("大眾交通路線", gmap_dir_url("鳥光國 上野の森さくらテラス店", "Belmont Hotel Tokyo Asakusabashi", "transit")),
                    ),
                    details="• 路線：慶功宴後與先生道別，步行赴上野站搭 JR 山手線/京濱東北線至秋葉原轉 JR 總武線各停抵淺草橋站，步行返飯店（合計約 20–25 分）",
                    notes="• 上野→淺草橋搭 JR 僅 ¥160（比地鐵更省更快）\n• 先生同時段獨赴淺草 ROCKZA，22:50 後回飯店會合",
                    matcha_anime="無",
                    jpy=160,
                    shared_key="D4_EVENING_TRANSIT",
                ),
                ItineraryRowSpec(
                    kind="item",
                    date_label="3/7(日)",
                    time_range="20:20 - 20:40",
                    category="行程｜超商補給＆飯店早休",
                    location_text="セブン-イレブン 台東柳橋1丁目店 ＆ Belmont Hotel\n超商GMAP｜飯店GMAP",
                    location_links=(
                        ("超商GMAP", gmap_search_url("セブンイレブン 台東柳橋1丁目店")),
                        ("飯店GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                    ),
                    details="• 採買：回飯店前順路逛街角 7-11（距飯店約 150m）買夜間飲品、點心與隔日早餐\n• 早休：20:40 前進房泡澡抬腿、整理今日大丸與秋葉原退稅戰利品後早早休息",
                    notes="• 營業：24 小時（第 4 晚專屬超商，四晚四家皆不同店）\n• 消耗品免稅袋離境前不可拆封",
                    matcha_anime="無",
                    jpy=0,
                    shared_key="D4_CONVINI",
                ),
            ]
        )

    specs.append(
        ItineraryRowSpec(
            kind="subtotal",
            date_label="Day 4 小計",
            time_range="06:30 - 20:40" if for_wife else "06:00 - 23:05",
            category="小計",
            location_text=(
                "飯店早休 / 東京車站・大丸 / 新橋 / 秋葉原 / 上野 / 淺草橋"
                if for_wife
                else "飯店 / 都廳起點 / 賽道 / 新橋 / 秋葉原 / 上野 / 淺草"
            ),
            details=(
                "• 上午大丸東京、下午新橋＆秋葉原＆御徒町、18:15 上野慶功宴\n• 餐後直回淺草橋飯店與旁 7-11 早早泡澡休息（20:40前返房）"
                if for_wife
                else "• 06:00 早餐、07:00 赴都廳安檢寄物(08:30關)、09:10 正賽\n• 下午新橋＆秋葉原＆御徒町、18:15 上野慶功宴、ROCKZA 第4回與 7-11"
            ),
            notes=(
                "• 含赴東京站 ¥170、餐後返飯店 ¥160 與慶功晚餐"
                if for_wife
                else "• 含早赴都廳 ¥210 及跑者專屬 ROCKZA 門票 ¥6,000"
            ),
            matcha_anime="—",
            shared_key="D4_SUB",
        )
    )

    # ==========================================================================
    # Day 5: 3/8(一)（共同行程）
    # ==========================================================================
    specs.extend(
        [
            ItineraryRowSpec(
                kind="day_banner",
                date_label="【Day 5】3/8(一) 退房赴羽田・先退稅寄物・花山烏龍麵早午餐・TIAT 95折免稅＆保冷袋攻略",
                shared_key="D5_BANNER",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/8(一)",
                time_range="09:30 - 10:15",
                category="交通",
                location_text="Belmont Hotel(淺草橋) → 羽田機場(T3)\n起點GMAP｜終點GMAP｜大眾交通路線",
                location_links=(
                    ("起點GMAP", gmap_search_url("Belmont Hotel Tokyo Asakusabashi")),
                    ("終點GMAP", gmap_search_url("Haneda Airport Terminal 3")),
                    ("大眾交通路線", gmap_dir_url("Asakusabashi Station", "Haneda Airport Terminal 3", "transit")),
                ),
                details="• 路線：退房後搭都營淺草線直通京急機場快特直達羽田第 3 航廈（車程約 38 分＋步行共約 45 分）",
                notes="• 於標準開櫃前 90 分鐘抵達機場，流程從容",
                matcha_anime="無",
                jpy=650,
                shared_key="D5_TO_HANEDA",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/8(一)",
                time_range="10:15 - 10:45",
                category="行程｜退稅驗貨與寄物",
                location_text="羽田 T3 出發大廳 3F (退稅機台＆寄放行李)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("Haneda Airport Terminal 3")),),
                details="• ① 退稅確認：十點離峰先至 3F 側邊退稅確認自助機（24H 約 13 台）或指定 Wi-Fi 連 VJW 刷護照取綠燈\n• ② 暫寄行李＆領現提醒：暫寄大行李後去吃早午餐；進管制區僅 J-TaxRefund / JPrefund 等支援於「Self Tax Refund」機台領現，PIE VAT 與 Global Blue 在羽田不可領現須先綁卡",
                notes="• 日本退稅制度必「先驗退稅綠燈再托運」！若亮紅燈可於旁邊人工海關驗貨\n• 寄完兩手空空吃早午餐",
                matcha_anime="無",
                jpy=0,
                underline_phrases=("先驗退稅再托運",),
                shared_key="D5_TAX_LOCKER",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/8(一)",
                time_range="10:45 - 11:45",
                category="飲食｜特別早午餐",
                location_text="五代目 花山うどん (羽田機場花園 1F)\n地點GMAP",
                location_links=(("地點GMAP", gmap_search_url("五代目 花山うどん 羽田エアポートガーデン店")),),
                details="• 走法：由 T3 室內連通道步行約 4 分直抵花園 1F\n• 餐點：10:45 排 11:00 開門第一波，品嚐 5 公分超寬「鬼ひも川烏龍麵」（上州麥豚溫麵/鬼釜 ¥1,300 起）",
                notes="• 出餐快 (10–15 分) 非油炸好消化（銀座店常排 1–2 小時）\n• 備案① 10:15 直吃選 4F「つるとんたん」（06:00開）\n• 備案② 和牛大餐選 4F「人形町今半」（11:00開）",
                matcha_anime="• 抹茶：羽田機場花園限定煎茶與抹茶伴手禮（多數禮盒於管制區免稅買更划算）",
                jpy=1800,
                meal_check=("早午餐(名店)", "五代目 花山うどん (羽田機場花園 1F)", 500),
                underline_phrases=("11:00 開門第一波",),
                shared_key="D5_BRUNCH",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/8(一)",
                time_range="11:45 - 12:30",
                category="行程｜託運、免稅店與保冷袋",
                location_text="羽田 T3 華航 L 櫃檯＆管制區免稅店\nT3地圖GMAP｜TIAT 事前預約官網",
                location_links=(
                    ("T3地圖GMAP", gmap_search_url("Haneda Airport Terminal 3")),
                    ("TIAT 事前預約官網", URL_TIAT_PREORDER),
                ),
                details="• ① 託運安檢：11:45 華航 L 櫃檯開櫃領行李託運、過安檢\n• ② 中央提貨 (24H)：過中央安檢正前方「TIAT DUTY FREE CENTRAL」領預訂免稅品與 ROYCE'\n• ③ 兩翼專賣：左轉近 110 門「TOKYO SOUVENIR NORTH」或右轉南翼買 N.Y.C.SAND/YOKU MOKU 等",
                notes=f"• 最划算買法：起飛前 14 天–24H 前於 {URL_TIAT_PREORDER} 事前預約享「免稅再 95 折（0 手續費、免排退稅機）」\n• 保冷袋規定：可「自帶空保冷袋」過安檢裝 ROYCE'！但保冷劑/冰磚禁隨身過安檢，須在安檢後免稅店購/領保冷劑再直接上機",
                matcha_anime="• 免稅熱銷：ROYCE'生巧/洋芋片、N.Y.C.SAND、NEWYORK PERFECT CHEESE、白色戀人",
                jpy=0,
                bold_phrases=("自帶空保冷袋", "免稅再 95 折"),
                underline_phrases=("保冷劑/冰磚禁隨身過安檢", "免稅再 95 折"),
                shared_key="D5_AIRSIDE",
            ),
            ItineraryRowSpec(
                kind="item",
                date_label="3/8(一)",
                time_range="14:15",
                category="交通",
                location_text="羽田機場(T3) → 台北松山機場\n起點GMAP｜終點GMAP｜航線參考",
                location_links=(
                    ("起點GMAP", gmap_search_url("Haneda Airport Terminal 3")),
                    ("終點GMAP", gmap_search_url("Taipei Songshan Airport")),
                    ("航線參考", gmap_dir_url("Haneda Airport Terminal 3", "Taipei Songshan Airport", "transit")),
                ),
                details="• 航班：中華航空 CI 221 返台（飛程約 3.5 小時含時差）",
                notes="• 平安返抵台北松山機場",
                matcha_anime="無",
                jpy=0,
                shared_key="D5_FLIGHT",
            ),
            ItineraryRowSpec(
                kind="subtotal",
                date_label="Day 5 小計",
                time_range="09:30 - 14:15",
                category="小計",
                location_text="淺草橋 / 羽田機場 T3 & 機場花園",
                details="• 先辦退稅確認與寄行李、花山烏龍麵名店早午餐\n• 11:45 開櫃托運＋TIAT 95 折免稅提領＆自備保冷袋裝 ROYCE'",
                notes="• 全程時間充裕，免稅買法最省",
                matcha_anime="—",
                shared_key="D5_SUB",
            ),
        ]
    )
    return specs


# 規格書允許不同步之僅有分流區塊鍵值
SPLIT_ONLY_KEYS = {
    "D3_BANNER",
    "D3_MORNING_SPLIT",
    "D3_TO_GAIEN_SPLIT",
    "D3_SUB",
    "D4_BANNER",
    "D4_PREP",
    "D4_TO_START",
    "D4_START_GATE",
    "D4_WIFE_REST",
    "D4_WIFE_TRAIN",
    "D4_MORNING_SPLIT",
    "D4_EVENING_TRANSIT",
    "D4_NIGHT_SPLIT",
    "D4_BACK_HOTEL",
    "D4_CONVINI",
    "D4_SUB",
}


def assert_dual_sheet_parity(
    runner_specs: list[ItineraryRowSpec],
    wife_specs: list[ItineraryRowSpec],
) -> None:
    """強制檢查跑者版與太太版在所有共同列（非分流列）完全逐欄一致。"""
    runner_shared = [s for s in runner_specs if s.shared_key not in SPLIT_ONLY_KEYS]
    wife_shared = [s for s in wife_specs if s.shared_key not in SPLIT_ONLY_KEYS]
    assert len(runner_shared) == len(wife_shared), (
        f"共同列數量不一致：跑者={len(runner_shared)}, 太太={len(wife_shared)}"
    )
    for r_spec, w_spec in zip(runner_shared, wife_shared):
        assert r_spec.shared_key == w_spec.shared_key, f"鍵值不對齊: {r_spec.shared_key} vs {w_spec.shared_key}"
        assert r_spec.kind == w_spec.kind
        assert r_spec.date_label == w_spec.date_label
        assert r_spec.time_range == w_spec.time_range
        assert r_spec.category == w_spec.category
        assert r_spec.location_text == w_spec.location_text
        assert r_spec.location_links == w_spec.location_links
        # 僅允許 3/7 12:45 會合列稱謂「太太」vs「先生」不同
        norm_r_det = r_spec.details.replace("與太太會合", "與對象會合")
        norm_w_det = w_spec.details.replace("與先生會合", "與對象會合")
        assert norm_r_det == norm_w_det, f"{r_spec.shared_key} 詳情不同:\n{r_spec.details}\n---\n{w_spec.details}"
        assert r_spec.notes == w_spec.notes, f"{r_spec.shared_key} 備註不同:\n{r_spec.notes}\n---\n{w_spec.notes}"
        assert r_spec.matcha_anime == w_spec.matcha_anime
        assert r_spec.jpy == w_spec.jpy, f"{r_spec.shared_key} 金額不同: {r_spec.jpy} vs {w_spec.jpy}"


def build_itinerary_sheet_requests(
    sheet_id: int,
    title_text: str,
    subtitle_text: str,
    specs: list[ItineraryRowSpec],
    for_wife: bool,
    sheet_budget: str = SHEET_BUDGET,
) -> tuple[list[dict[str, object]], int, int, list[tuple[int, str, str, int]]]:
    """建置純白底省墨、高可讀性的行程細流工作表。"""
    q_budget = quote_sheet_title(sheet_budget)
    requests: list[dict[str, object]] = []
    col_widths = [80, 110, 118, 206, 272, 206, 162, 74, 80]

    for s in specs:
        if s.kind == "item" and s.jpy > 0:
            assert s.category.startswith(("飲食", "交通", "門票與體驗")), f"預算外類別金額非0: {s}"

    total_data_rows = 3 + len(specs) + 1

    requests.append(unmerge_all(sheet_id, end_row=85, end_col=12))
    requests.append(
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": sheet_id,
                    "gridProperties": {"columnCount": 9, "rowCount": total_data_rows, "frozenRowCount": 3},
                },
                "fields": "gridProperties.columnCount,gridProperties.rowCount,gridProperties.frozenRowCount",
            }
        }
    )

    fmt_title = make_cell_format(
        bold=True,
        underline=True,
        font_size=SIZE_TITLE,
        h_align="CENTER",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_subtitle = make_cell_format(
        h_align="CENTER",
        fg_color=C_SLATE,
        borders=make_borders(bottom="SOLID_MEDIUM", bottom_color=C_BLACK),
    )
    fmt_col_hdr = make_cell_format(
        bold=True,
        underline=True,
        h_align="CENTER",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID_MEDIUM", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_day_banner = make_cell_format(
        bold=True,
        underline=True,
        font_size=SIZE_SECTION,
        h_align="LEFT",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID_MEDIUM", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_sub = make_cell_format(
        bold=True,
        h_align="LEFT",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_sub_center = make_cell_format(
        bold=True,
        h_align="CENTER",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_sub_jpy = make_cell_format(
        bold=True,
        h_align="RIGHT",
        fg_color=C_BLACK,
        num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"},
        borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_sub_ntd = make_cell_format(
        bold=True,
        h_align="RIGHT",
        fg_color=C_BLACK,
        num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"},
        borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_tot_jpy = make_cell_format(
        bold=True,
        h_align="RIGHT",
        fg_color=C_NAVY,
        num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"},
        borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_tot_ntd = make_cell_format(
        bold=True,
        h_align="RIGHT",
        fg_color=C_NAVY,
        num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"},
        borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK),
    )

    fmt_date = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY)
    fmt_time = make_cell_format(bold=True, h_align="CENTER", fg_color=C_BLACK)
    fmt_cat_cache = {
        key: make_cell_format(bold=True, h_align="CENTER", fg_color=col)
        for key, col in (("飲食", C_FOREST), ("門票", C_WARN), ("交通", C_SLATE), ("其他", C_NAVY))
    }

    def fmt_for_cat(cat: str) -> dict[str, object]:
        if cat.startswith("飲食"):
            return fmt_cat_cache["飲食"]
        if cat.startswith(("門票與體驗", "行程｜比賽")):
            return fmt_cat_cache["門票"]
        if cat.startswith("交通"):
            return fmt_cat_cache["交通"]
        return fmt_cat_cache["其他"]

    fmt_center = make_cell_format(h_align="CENTER")
    fmt_left = make_cell_format(h_align="LEFT")
    fmt_jpy = make_cell_format(h_align="RIGHT", num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"})
    fmt_ntd = make_cell_format(h_align="RIGHT", num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"})

    rows_data: list[dict[str, object]] = []
    row_heights: list[int] = []
    merges: list[tuple[int, int, int, int]] = []

    rows_data.append({"values": [make_rich_text_cell(title_text, fmt_title)] + [make_rich_text_cell("", fmt_title)] * 8})
    row_heights.append(44)
    merges.append((0, 1, 0, 9))

    rows_data.append({"values": [make_rich_text_cell(subtitle_text, fmt_subtitle)] + [make_rich_text_cell("", fmt_subtitle)] * 8})
    row_heights.append(36)
    merges.append((1, 2, 0, 9))

    headers = ["日期", "時間", "類別", "地點", "行程與動線", "備註", "抹茶 / 動漫", "日圓", "台幣"]
    rows_data.append({"values": [make_rich_text_cell(h, fmt_col_hdr) for h in headers]})
    row_heights.append(38)

    day_item_start: int | None = None
    day_item_end: int | None = None
    subtotal_rows: list[int] = []
    meal_entries: list[tuple[int, str, str, int]] = []

    for offset, spec in enumerate(specs):
        row_num = 4 + offset
        row_idx_0 = row_num - 1

        if spec.kind == "day_banner":
            day_item_start = None
            day_item_end = None
            rows_data.append(
                {
                    "values": [make_rich_text_cell(spec.date_label, fmt_day_banner)]
                    + [make_rich_text_cell("", fmt_day_banner)] * 8
                }
            )
            row_heights.append(46)
            merges.append((row_idx_0, row_idx_0 + 1, 0, 9))

        elif spec.kind == "item":
            if day_item_start is None:
                day_item_start = row_num
            day_item_end = row_num

            if spec.meal_check is not None:
                m_type, r_name, lim = spec.meal_check
                meal_entries.append((row_num, m_type, r_name, lim))

            vals = [
                make_rich_text_cell(spec.date_label, fmt_date),
                make_rich_text_cell(spec.time_range, fmt_time),
                make_rich_text_cell(spec.category, fmt_for_cat(spec.category)),
                make_rich_text_cell(spec.location_text, fmt_left, links=list(spec.location_links), bold_first_line=True),
                make_rich_text_cell(spec.details, fmt_left, auto_bold_bullets=True, bold_phrases=spec.bold_phrases, underline_phrases=spec.underline_phrases),
                make_rich_text_cell(spec.notes, fmt_left, auto_bold_bullets=True, bold_phrases=spec.bold_phrases, underline_phrases=spec.underline_phrases),
                make_rich_text_cell(spec.matcha_anime, fmt_left, auto_bold_bullets=True, bullet_color=C_FOREST),
                make_num_cell(spec.jpy, fmt_jpy),
                make_formula_cell(f"=ROUND(H{row_num}*{q_budget}!$B$5, 0)", fmt_ntd),
            ]
            rows_data.append({"values": vals})
            row_heights.append(
                estimate_pixel_height(
                    [spec.date_label, spec.time_range, spec.category, spec.location_text, spec.details, spec.notes, spec.matcha_anime, "", ""],
                    col_widths,
                    min_px=54,
                )
            )

        elif spec.kind == "subtotal":
            assert day_item_start is not None and day_item_end is not None
            subtotal_rows.append(row_num)
            vals = [
                make_rich_text_cell(spec.date_label, fmt_sub_center),
                make_rich_text_cell(spec.time_range, fmt_sub_center),
                make_rich_text_cell(spec.category, fmt_sub_center),
                make_rich_text_cell(spec.location_text, fmt_sub),
                make_rich_text_cell(spec.details, fmt_sub),
                make_rich_text_cell(spec.notes, fmt_sub),
                make_rich_text_cell(spec.matcha_anime, fmt_sub_center),
                make_formula_cell(f"=SUM(H{day_item_start}:H{day_item_end})", fmt_sub_jpy),
                make_formula_cell(f"=SUM(I{day_item_start}:I{day_item_end})", fmt_sub_ntd),
            ]
            rows_data.append({"values": vals})
            row_heights.append(
                estimate_pixel_height(
                    [spec.date_label, spec.time_range, spec.category, spec.location_text, spec.details, spec.notes, spec.matcha_anime, "", ""],
                    col_widths,
                    min_px=64,
                )
            )

    total_row_num = 4 + len(specs)
    h_total_formula = "=" + "+".join(f"H{r}" for r in subtotal_rows)
    i_total_formula = "=" + "+".join(f"I{r}" for r in subtotal_rows)

    role_summary = (
        "太太 1 人基準（含 3/6 休息、3/7 東京車站大丸與餐後直回飯店早休；兩人總計見總覽）"
        if for_wife
        else "跑者 1 人基準（含皇居試跑、07:00 赴都廳起點＆正賽與淺草 ROCKZA；兩人總計見總覽）"
    )
    total_vals = [
        make_rich_text_cell("五日合計", fmt_sub_center),
        make_rich_text_cell("3/4–3/8", fmt_sub_center),
        make_rich_text_cell("總計", fmt_sub_center),
        make_rich_text_cell("交通＋飲食＋門票體驗", fmt_sub),
        make_rich_text_cell(role_summary, fmt_sub),
        make_rich_text_cell("含 1.5% 手續費見總覽", fmt_sub),
        make_rich_text_cell("—", fmt_sub_center),
        make_formula_cell(h_total_formula, fmt_tot_jpy),
        make_formula_cell(i_total_formula, fmt_tot_ntd),
    ]
    rows_data.append({"values": total_vals})
    row_heights.append(74)

    requests.append(
        {
            "updateCells": {
                "start": {"sheetId": sheet_id, "rowIndex": 0, "columnIndex": 0},
                "rows": rows_data,
                "fields": "userEnteredValue,userEnteredFormat,textFormatRuns",
            }
        }
    )
    for r1, r2, c1, c2 in merges:
        requests.append(make_merge(sheet_id, r1, r2, c1, c2))
    requests.extend(set_col_widths(sheet_id, col_widths))
    requests.extend(set_row_heights(sheet_id, row_heights))

    last_item_row = total_row_num - 1
    return requests, total_row_num, last_item_row, meal_entries


def build_budget_sheet_requests(
    runner_specs: list[ItineraryRowSpec],
    runner_total_row: int,
    runner_last_row: int,
    wife_total_row: int,
    wife_last_row: int,
    meal_entries: list[tuple[int, str, str, int]],
    sheet_runner: str = SHEET_RUNNER,
    sheet_wife: str = SHEET_WIFE,
    existing_cf_count: int = 0,
) -> list[dict[str, object]]:
    """建置 100% 純白底省墨的「記帳與預算總覽」（跑者版＋太太版雙表連動對帳）。"""
    q_runner = quote_sheet_title(sheet_runner)
    q_wife = quote_sheet_title(sheet_wife)
    requests: list[dict[str, object]] = []
    col_widths = [150, 248, 86, 98, 98, 98, 94, 98, 98, 224]

    requests.append(unmerge_all(SID_BUDGET, end_row=60, end_col=12))
    requests.append(
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": SID_BUDGET,
                    "gridProperties": {"columnCount": 10, "rowCount": 41, "frozenRowCount": 2},
                },
                "fields": "gridProperties.columnCount,gridProperties.rowCount,gridProperties.frozenRowCount",
            }
        }
    )

    fmt_title = make_cell_format(
        bold=True,
        underline=True,
        font_size=SIZE_TITLE,
        h_align="CENTER",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_subtitle = make_cell_format(h_align="CENTER", fg_color=C_SLATE, borders=make_borders(bottom="SOLID_MEDIUM", bottom_color=C_BLACK))
    fmt_sec = make_cell_format(
        bold=True,
        underline=True,
        font_size=SIZE_SECTION,
        h_align="LEFT",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID_MEDIUM", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_hdr = make_cell_format(
        bold=True,
        underline=True,
        h_align="CENTER",
        fg_color=C_NAVY,
        borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID_MEDIUM", top_color=C_BLACK, bottom_color=C_BLACK),
    )
    fmt_text_l = make_cell_format(h_align="LEFT")
    fmt_text_c = make_cell_format(h_align="CENTER")
    fmt_bold_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY)
    fmt_bold_l = make_cell_format(bold=True, h_align="LEFT", fg_color=C_NAVY)
    fmt_ok_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_FOREST)
    fmt_num = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY, num_fmt={"type": "NUMBER", "pattern": "0.00"})
    fmt_pct = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY, num_fmt={"type": "PERCENT", "pattern": "0.0%"})
    fmt_int_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY, num_fmt={"type": "NUMBER", "pattern": "#,##0"})
    fmt_jpy = make_cell_format(h_align="RIGHT", num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"})
    fmt_ntd = make_cell_format(h_align="RIGHT", num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"})

    fmt_kpi_lbl = make_cell_format(bold=True, underline=True, h_align="CENTER", fg_color=C_NAVY, borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_kpi_ntd = make_cell_format(bold=True, font_size=SIZE_SECTION, h_align="CENTER", fg_color=C_NAVY, num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"})
    fmt_kpi_jpy = make_cell_format(bold=True, font_size=SIZE_SECTION, h_align="CENTER", fg_color=C_NAVY, num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"})
    fmt_kpi_sub = make_cell_format(h_align="CENTER", fg_color=C_SLATE, borders=make_borders(bottom="SOLID_MEDIUM", bottom_color=C_BLACK))

    fmt_tot_l = make_cell_format(bold=True, h_align="LEFT", fg_color=C_NAVY, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_ok_l = make_cell_format(bold=True, h_align="LEFT", fg_color=C_FOREST, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_jpy = make_cell_format(bold=True, h_align="RIGHT", fg_color=C_NAVY, num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"}, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_ntd = make_cell_format(bold=True, h_align="RIGHT", fg_color=C_NAVY, num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"}, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))

    fmt_spacer_std = make_cell_format(borders=make_borders(top="SOLID", bottom="SOLID_MEDIUM", left="NONE", right="NONE", top_color=C_GRID, bottom_color=C_BLACK))
    fmt_spacer_after_double = make_cell_format(borders=make_borders(top="DOUBLE", bottom="SOLID_MEDIUM", left="NONE", right="NONE", top_color=C_BLACK, bottom_color=C_BLACK))

    def spacer_row(after_double: bool = False) -> dict[str, object]:
        fmt = fmt_spacer_after_double if after_double else fmt_spacer_std
        return {"values": [make_rich_text_cell("", fmt) for _ in range(10)]}

    rows: list[dict[str, object]] = []
    heights: list[int] = []
    merges: list[tuple[int, int, int, int]] = []

    rows.append({"values": [make_rich_text_cell("2027 東京馬拉松 預算與記帳總覽 (Budget & Expense Dashboard)", fmt_title)] + [make_rich_text_cell("", fmt_title)] * 9})
    heights.append(46)
    merges.append((0, 1, 0, 10))

    rows.append({"values": [make_rich_text_cell("五日費用彙總（跑者版＋太太版雙表連動）・純白省墨列印・淺草橋住宿基地（採買另計）", fmt_subtitle)] + [make_rich_text_cell("", fmt_subtitle)] * 9})
    heights.append(36)
    merges.append((1, 2, 0, 10))

    rows.append({"values": [make_rich_text_cell("【基礎匯率與設定參數】", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((2, 3, 0, 10))

    rows.append({"values": [make_rich_text_cell("參數項目", fmt_hdr), make_rich_text_cell("設定值", fmt_hdr), make_rich_text_cell("單位 / 說明", fmt_hdr)] + [make_rich_text_cell("", fmt_hdr)] * 7})
    heights.append(36)
    merges.append((3, 4, 2, 10))

    rows.append({"values": [make_rich_text_cell("日圓匯率 (JPY→TWD)", fmt_bold_l), make_num_cell(0.22, fmt_num), make_rich_text_cell("預設基準匯率 (1 JPY = 0.22 NTD)", fmt_text_l)] + [make_rich_text_cell("", fmt_text_l)] * 7})
    heights.append(38)
    merges.append((4, 5, 2, 10))

    rows.append({"values": [make_rich_text_cell("海外刷卡手續費率", fmt_bold_l), make_num_cell(0.015, fmt_pct), make_rich_text_cell("信用卡海外交易手續費 (1.5%)", fmt_text_l)] + [make_rich_text_cell("", fmt_text_l)] * 7})
    heights.append(38)
    merges.append((5, 6, 2, 10))

    rows.append({"values": [make_rich_text_cell("同行人數", fmt_bold_l), make_num_cell(2, fmt_int_c), make_rich_text_cell("跑者 1 人＋太太 1 人（依跑者版與太太版行程明細各自加總）", fmt_text_l)] + [make_rich_text_cell("", fmt_text_l)] * 7})
    heights.append(38)
    merges.append((6, 7, 2, 10))

    rows.append({"values": [make_rich_text_cell("【預算核心指標 KPI 總覽】", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((7, 8, 0, 10))

    rows.append({"values": [
        make_rich_text_cell("兩人實質總預算 (含費)", fmt_kpi_lbl), make_rich_text_cell("", fmt_kpi_lbl),
        make_rich_text_cell("跑者個人預估 (含費)", fmt_kpi_lbl), make_rich_text_cell("", fmt_kpi_lbl),
        make_rich_text_cell("太太個人預估 (含費)", fmt_kpi_lbl), make_rich_text_cell("", fmt_kpi_lbl),
        make_rich_text_cell("兩人日圓總支出", fmt_kpi_lbl), make_rich_text_cell("", fmt_kpi_lbl),
        make_rich_text_cell("1.5% 刷卡費合計 (NTD)", fmt_kpi_lbl), make_rich_text_cell("", fmt_kpi_lbl),
    ]})
    heights.append(38)
    merges.extend([(8, 9, 0, 2), (8, 9, 2, 4), (8, 9, 4, 6), (8, 9, 6, 8), (8, 9, 8, 10)])

    rows.append({"values": [
        make_formula_cell("=I20", fmt_kpi_ntd), make_rich_text_cell("", fmt_kpi_ntd),
        make_formula_cell(f"=ROUND({q_runner}!H{runner_total_row}*$B$5*(1+$B$6),0)", fmt_kpi_ntd), make_rich_text_cell("", fmt_kpi_ntd),
        make_formula_cell(f"=ROUND({q_wife}!H{wife_total_row}*$B$5*(1+$B$6),0)", fmt_kpi_ntd), make_rich_text_cell("", fmt_kpi_ntd),
        make_formula_cell("=D20", fmt_kpi_jpy), make_rich_text_cell("", fmt_kpi_jpy),
        make_formula_cell("=ROUND(G20*$B$7,0)", fmt_kpi_ntd), make_rich_text_cell("", fmt_kpi_ntd),
    ]})
    heights.append(44)
    merges.extend([(9, 10, 0, 2), (9, 10, 2, 4), (9, 10, 4, 6), (9, 10, 6, 8), (9, 10, 8, 10)])

    rows.append({"values": [
        make_rich_text_cell("跑者＋太太合計 (NTD)", fmt_kpi_sub), make_rich_text_cell("", fmt_kpi_sub),
        make_formula_cell(f"=\"含皇居/ROCKZA：\"&TEXT({q_runner}!H{runner_total_row},\"¥#,##0\")", fmt_kpi_sub), make_rich_text_cell("", fmt_kpi_sub),
        make_formula_cell(f"=\"東京站/餐後早休：\"&TEXT({q_wife}!H{wife_total_row},\"¥#,##0\")", fmt_kpi_sub), make_rich_text_cell("", fmt_kpi_sub),
        make_rich_text_cell("雙方明細相加 (JPY)", fmt_kpi_sub), make_rich_text_cell("", fmt_kpi_sub),
        make_rich_text_cell("海外刷卡估計費", fmt_kpi_sub), make_rich_text_cell("", fmt_kpi_sub),
    ]})
    heights.append(56)
    merges.extend([(10, 11, 0, 2), (10, 11, 2, 4), (10, 11, 4, 6), (10, 11, 6, 8), (10, 11, 8, 10)])

    rows.append(spacer_row())
    heights.append(16)

    rows.append({"values": [make_rich_text_cell("【費用分類預算與記帳明細表】（跑者版＋太太版雙表加總）", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((12, 13, 0, 10))

    cat_hdrs = ["費用分類", "項目說明與核心內容", "支付方式", "兩人日圓", "平均一人日圓", "平均一人台幣", "單人刷卡費", "平均一人含費", "兩人台幣(含費)", "備註與說明"]
    rows.append({"values": [make_rich_text_cell(h, fmt_hdr) for h in cat_hdrs]})
    heights.append(42)

    r_cat = f"{q_runner}!$C$5:$C${runner_last_row}"
    r_jpy = f"{q_runner}!$H$5:$H${runner_last_row}"
    w_cat = f"{q_wife}!$C$5:$C${wife_last_row}"
    w_jpy = f"{q_wife}!$H$5:$H${wife_last_row}"

    def sum_both(prefix: str) -> str:
        return f'=SUMIF({r_cat}, "{prefix}", {r_jpy}) + SUMIF({w_cat}, "{prefix}", {w_jpy})'

    cat_rows = [
        ("飲食", "• LA COCORICO法式烤雞、千房大阪燒、だし茶漬け えん、Miraflores秘魯餐\n• 三國一烏龍超補、鳥光國炭火燒鳥慶功、賽前超商、花山烏龍麵早午餐(2人)", "刷卡", sum_both("飲食*"), "• 午餐 11:00–11:25、晚餐 17:20–18:15（有訂位）入座\n• 週六低脂高碳水肝醣超補（含超商早餐）"),
        ("交通", "• 羽田往返、台場→淺草橋→上野→本鄉、押上→六本木\n• 外苑→澀谷→原宿→新宿、跑者赴都廳起點、丸之內、新橋→秋葉原→上野＆各自回程", "刷卡", sum_both("交通*"), "• 以信用卡綁 Apple Pay Suica 計 1.5%\n• 現金儲值可將 C16 改「現金」"),
        ("門票與體驗", "• 淺草寺、晴空塔(350+450m)、森美術館、國立競技場Tour、東京都廳45F夜景(免費)\n• 僅跑者1人：皇居驛站(¥1,000)、淺草 ROCKZA 第4回(¥6,000)", "刷卡", sum_both("門票與體驗*"), "• 由跑者版＋太太版明細加總\n• 皇居驛站(¥1,000)與 ROCKZA(¥6,000)僅列跑者版"),
        ("採買商品(另計)", "• PUMA 跑鞋、Adizero 壓縮短褲、Omius 頭帶、Oakley 眼鏡、226 三鐵/車褲、讀卡機比價、泳具\n• mont-bell、UNIQLO、藥妝、抹茶、秋葉原唐吉與澀谷 EVA", "採買另計", sum_both("採買*"), "• 行程表僅計交通車資；推薦單品行情與日本退稅實算見第 4 分頁"),
        ("飯店住宿(已付清)", "• Belmont Hotel Tokyo（淺草橋 4 晚雙人房，已全額結清）", "已付清", "0", "• 3/4–3/8 共 4 晚雙人房已完成線上結清"),
    ]

    for idx, (cname, desc, pay, formula, note) in enumerate(cat_rows):
        r = 15 + idx
        d_cell = make_num_cell(0, fmt_jpy) if formula == "0" else make_formula_cell(formula, fmt_jpy)
        cat_fmt = make_cell_format(bold=True, h_align="CENTER", fg_color=category_color(cname))
        rows.append({"values": [
            make_rich_text_cell(cname, cat_fmt),
            make_rich_text_cell(desc, fmt_text_l, auto_bold_bullets=True),
            make_rich_text_cell(pay, fmt_text_c),
            d_cell,
            make_formula_cell(f"=ROUND(D{r}/$B$7, 0)", fmt_jpy),
            make_formula_cell(f"=ROUND(E{r}*$B$5, 0)", fmt_ntd),
            make_formula_cell(f'=IF(C{r}="刷卡", ROUND(F{r}*$B$6, 0), 0)', fmt_ntd),
            make_formula_cell(f"=F{r}+G{r}", fmt_ntd),
            make_formula_cell(f"=H{r}*$B$7", fmt_ntd),
            make_rich_text_cell(note, fmt_text_l, auto_bold_bullets=True),
        ]})
        heights.append(estimate_pixel_height([cname, desc, pay, "", "", "", "", "", "", note], col_widths, min_px=64))

    rows.append({"values": [
        make_rich_text_cell("預算費用合計", fmt_tot_c),
        make_rich_text_cell("兩人實質旅費合計（交通＋飲食＋門票體驗）", fmt_tot_l),
        make_rich_text_cell("合計", fmt_tot_c),
        make_formula_cell("=SUM(D15:D19)", fmt_tot_jpy),
        make_formula_cell("=SUM(E15:E19)", fmt_tot_jpy),
        make_formula_cell("=SUM(F15:F19)", fmt_tot_ntd),
        make_formula_cell("=SUM(G15:G19)", fmt_tot_ntd),
        make_formula_cell("=SUM(H15:H19)", fmt_tot_ntd),
        make_formula_cell("=SUM(I15:I19)", fmt_tot_ntd),
        make_rich_text_cell("跑者版＋太太版雙表自動加總對帳", fmt_tot_l),
    ]})
    heights.append(76)

    rows.append(spacer_row(after_double=True))
    heights.append(16)

    rows.append({"values": [make_rich_text_cell("【東京住宿基地詳細資訊卡】(Belmont Hotel Tokyo 淺草橋)", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((21, 22, 0, 10))

    hotel_rows = [
        ("飯店名稱", "• Belmont Hotel Tokyo（東京貝爾蒙特飯店）｜ 房費狀態：已全額線上付清（預算歸零）"),
        ("飯店地址", "• 〒111-0052 東京都台東区柳橋 1-2-8 (1 Chome-2-8 Yanagibashi, Taito-ku, Tokyo)"),
        ("地鐵與交通動線", "• ① JR 總武線「淺草橋站」東口步行 2 分鐘（秋葉原 1 站 2 分、新宿直達 15 分）\n• ② 都營淺草線「淺草橋站」A1 出口步行 3 分鐘（直通羽田第 3 航廈約 38 分免換車）"),
        ("入住與退房時間", "• 入住：15:00 後（3/4 週四 16:50 抵飯店辦妥入住，全四晚皆於 21:00 前返抵飯店休息）\n• 退房：11:00 前（3/8 週一 09:30 退房直達羽田機場）"),
        ("跑者與住宿備註", "• ① 前台 24 小時服務；退房後提供當日行李免費寄放\n• ② 3/7 賽後先回房洗熱水澡與抬腿冰敷 1 小時，再依序赴新橋三鐵館與秋葉原採買"),
        ("四晚四家超商超市", "• 3/4 全家(台東柳橋一丁目店 77m)｜3/5 マルエツ プチ(柳橋二丁目店)\n• 3/6 まいばすけっと(淺草橋1丁目店)｜3/7 7-11(台東柳橋1丁目店 150m)"),
    ]
    for idx, (k, v) in enumerate(hotel_rows):
        r0 = 22 + idx
        rows.append({"values": [make_rich_text_cell(k, fmt_bold_c), make_rich_text_cell(v, fmt_text_l, auto_bold_bullets=True)] + [make_rich_text_cell("", fmt_text_l)] * 8})
        heights.append(estimate_pixel_height([k, v + " " * 20], [col_widths[0], sum(col_widths[1:])], min_px=52))
        merges.append((r0, r0 + 1, 1, 10))

    rows.append(spacer_row())
    heights.append(16)

    rows.append({"values": [make_rich_text_cell("【正餐餐費預算合規檢核表】（午餐 <= NT$500、晚餐 <= NT$1,000）", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((29, 30, 0, 10))

    meal_hdr = [
        make_rich_text_cell("日期", fmt_hdr),
        make_rich_text_cell("餐別", fmt_hdr),
        make_rich_text_cell("餐廳名稱", fmt_hdr),
        make_rich_text_cell("", fmt_hdr),
        make_rich_text_cell("一人日圓 (JPY)", fmt_hdr),
        make_rich_text_cell("換算台幣 (NTD)", fmt_hdr),
        make_rich_text_cell("預算上限 (NTD)", fmt_hdr),
        make_rich_text_cell("是否合規", fmt_hdr),
        make_rich_text_cell("入座時段與飲食條件備註", fmt_hdr),
        make_rich_text_cell("", fmt_hdr),
    ]
    rows.append({"values": meal_hdr})
    heights.append(40)
    merges.extend([(30, 31, 2, 4), (30, 31, 8, 10)])

    runner_spec_by_row: dict[int, ItineraryRowSpec] = {4 + idx: s for idx, s in enumerate(runner_specs)}
    for idx, (it_row, m_type, rest_name, limit_ntd) in enumerate(meal_entries):
        r = 32 + idx
        r0 = r - 1
        src = runner_spec_by_row[it_row]
        note_preview = f"{src.time_range}｜{src.notes}"
        rows.append({"values": [
            make_formula_cell(f"={q_runner}!A{it_row}", fmt_bold_c),
            make_rich_text_cell(m_type, fmt_text_c),
            make_rich_text_cell(rest_name, fmt_bold_l),
            make_rich_text_cell("", fmt_text_l),
            make_formula_cell(f"={q_runner}!H{it_row}", fmt_jpy),
            make_formula_cell(f"=ROUND(E{r}*$B$5, 0)", fmt_ntd),
            make_num_cell(limit_ntd, fmt_ntd),
            make_formula_cell(f'=IF(F{r}<=G{r}, "符合", "超標")', fmt_ok_c),
            make_formula_cell(f"={q_runner}!B{it_row} & \"｜\" & {q_runner}!F{it_row}", fmt_text_l),
            make_rich_text_cell("", fmt_text_l),
        ]})
        heights.append(
            estimate_pixel_height(
                [src.date_label, m_type, rest_name, note_preview],
                [col_widths[0], col_widths[1], col_widths[2] + col_widths[3], col_widths[8] + col_widths[9]],
                min_px=72,
                extra_pad_px=30,
            )
        )
        merges.extend([(r0, r0 + 1, 2, 4), (r0, r0 + 1, 8, 10)])

    rows.append(spacer_row())
    heights.append(16)

    rows.append({"values": [make_rich_text_cell("【跨表自動對帳一致性檢查】", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((39, 40, 0, 10))

    rows.append({"values": [
        make_rich_text_cell("總覽兩人日圓與雙行程表推算差額", fmt_tot_c),
        make_rich_text_cell("", fmt_tot_c),
        make_rich_text_cell("", fmt_tot_c),
        make_formula_cell(f"=D20-({q_runner}!H{runner_total_row}+{q_wife}!H{wife_total_row})", fmt_tot_jpy),
        make_formula_cell('=IF(D41=0,"0 差額：總覽與跑者版＋太太版明細加總完全一致","請檢查行程細流類別")', fmt_tot_ok_l),
        make_rich_text_cell("", fmt_tot_l),
        make_rich_text_cell("", fmt_tot_l),
        make_rich_text_cell("", fmt_tot_l),
        make_rich_text_cell("", fmt_tot_l),
        make_rich_text_cell("", fmt_tot_l),
    ]})
    heights.append(54)
    merges.extend([(40, 41, 0, 3), (40, 41, 4, 10)])

    requests.append(
        {
            "updateCells": {
                "start": {"sheetId": SID_BUDGET, "rowIndex": 0, "columnIndex": 0},
                "rows": rows,
                "fields": "userEnteredValue,userEnteredFormat,textFormatRuns",
            }
        }
    )
    for r1, r2, c1, c2 in merges:
        requests.append(make_merge(SID_BUDGET, r1, r2, c1, c2))
    requests.extend(set_col_widths(SID_BUDGET, col_widths))
    requests.extend(set_row_heights(SID_BUDGET, heights))
    for cf_idx in range(existing_cf_count - 1, -1, -1):
        requests.append({"deleteConditionalFormatRule": {"sheetId": SID_BUDGET, "index": cf_idx}})
    requests.append(
        {
            "addConditionalFormatRule": {
                "rule": {
                    "ranges": [{"sheetId": SID_BUDGET, "startRowIndex": 31, "endRowIndex": 38, "startColumnIndex": 7, "endColumnIndex": 8}],
                    "booleanRule": {
                        "condition": {"type": "TEXT_EQ", "values": [{"userEnteredValue": "超標"}]},
                        "format": {"backgroundColor": C_WHITE, "textFormat": {"foregroundColor": C_WARN, "foregroundColorStyle": {"rgbColor": C_WARN}, "bold": True}},
                    },
                },
                "index": 0,
            }
        }
    )
    return requests


def build_shopping_sheet_requests(sheet_budget: str = SHEET_BUDGET) -> list[dict[str, object]]:
    """建置 100% 純白底省墨的「採購與訂位清單」（僅留最終採購、退稅與訂位規則）。"""
    q_budget = quote_sheet_title(sheet_budget)
    requests: list[dict[str, object]] = []
    col_widths = [148, 134, 146, 114, 128, 114, 130, 96, 94, 198]

    requests.append(unmerge_all(SID_SHOPPING, end_row=60, end_col=14))

    fmt_title = make_cell_format(bold=True, underline=True, font_size=SIZE_TITLE, h_align="CENTER", fg_color=C_NAVY, borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_subtitle = make_cell_format(h_align="CENTER", fg_color=C_SLATE, borders=make_borders(bottom="SOLID_MEDIUM", bottom_color=C_BLACK))
    fmt_sec = make_cell_format(bold=True, underline=True, font_size=SIZE_SECTION, h_align="LEFT", fg_color=C_NAVY, borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID_MEDIUM", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_hdr = make_cell_format(bold=True, underline=True, h_align="CENTER", fg_color=C_NAVY, borders=make_borders(top="SOLID_MEDIUM", bottom="SOLID_MEDIUM", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_text_l = make_cell_format(h_align="LEFT")
    fmt_text_c = make_cell_format(h_align="CENTER")
    fmt_bold_l = make_cell_format(bold=True, h_align="LEFT", fg_color=C_NAVY)
    fmt_bold_slate_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_SLATE)
    fmt_ok_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_FOREST)
    fmt_link_c = make_cell_format(bold=True, underline=True, h_align="CENTER", fg_color=C_LINK)
    fmt_jpy = make_cell_format(h_align="RIGHT", num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"})
    fmt_ntd = make_cell_format(h_align="RIGHT", num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"})
    fmt_pct = make_cell_format(h_align="CENTER", num_fmt={"type": "PERCENT", "pattern": "0%"})
    fmt_tot_l = make_cell_format(bold=True, h_align="LEFT", fg_color=C_NAVY, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_NAVY, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_jpy = make_cell_format(bold=True, h_align="RIGHT", fg_color=C_NAVY, num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"}, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_tot_ntd = make_cell_format(bold=True, h_align="RIGHT", fg_color=C_NAVY, num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"}, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_save_l = make_cell_format(bold=True, h_align="LEFT", fg_color=C_FOREST, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_save_c = make_cell_format(bold=True, h_align="CENTER", fg_color=C_FOREST, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_save_jpy = make_cell_format(bold=True, h_align="RIGHT", fg_color=C_FOREST, num_fmt={"type": "CURRENCY", "pattern": "¥#,##0"}, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))
    fmt_save_ntd = make_cell_format(bold=True, h_align="RIGHT", fg_color=C_FOREST, num_fmt={"type": "CURRENCY", "pattern": "\"NT$\"#,##0"}, borders=make_borders(top="SOLID", bottom="DOUBLE", top_color=C_BLACK, bottom_color=C_BLACK))

    fmt_spacer_std = make_cell_format(borders=make_borders(top="SOLID", bottom="SOLID_MEDIUM", left="NONE", right="NONE", top_color=C_GRID, bottom_color=C_BLACK))
    fmt_spacer_after_double = make_cell_format(borders=make_borders(top="DOUBLE", bottom="SOLID_MEDIUM", left="NONE", right="NONE", top_color=C_BLACK, bottom_color=C_BLACK))

    def spacer_row(after_double: bool = False) -> dict[str, object]:
        fmt = fmt_spacer_after_double if after_double else fmt_spacer_std
        return {"values": [make_rich_text_cell("", fmt) for _ in range(10)]}

    rows: list[dict[str, object]] = []
    heights: list[int] = []
    merges: list[tuple[int, int, int, int]] = []

    rows.append({"values": [make_rich_text_cell("2027 東京馬拉松 採購清單、退稅守則與精選訂位餐廳指南", fmt_title)] + [make_rich_text_cell("", fmt_title)] * 9})
    heights.append(46)
    merges.append((0, 1, 0, 10))

    rows.append({"values": [make_rich_text_cell("日本先付後退制度 ｜ 羽田事前預約95折與保冷袋攻略 ｜ 日牌泳具推薦 ｜ 免費線上訂位規範", fmt_subtitle)] + [make_rich_text_cell("", fmt_subtitle)] * 9})
    heights.append(36)
    merges.append((1, 2, 0, 10))

    rows.append({"values": [make_rich_text_cell("【日本退稅制度（先付後退）與羽田實戰五大守則】", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((2, 3, 0, 10))

    rules = [
        (
            "規則 1：市區先付含稅價",
            "• 流程：結帳時先付 10%（食品 8%）含稅價並完成電子免稅登錄（90 天內須攜出境）。\n• 門檻：已取消一般品與消耗品分類及 50 萬日圓上限，同日同店未稅滿 ¥5,000 即可退稅。",
        ),
        (
            "規則 2：羽田 T3 先驗貨再托運\n＆ 退稅公司能否領現分流【最關鍵】",
            "• 時序：10:15 先到 T3 3F 側邊退稅確認自助機（或連指定 Wi-Fi 用 VJW）刷護照取得綠燈，再去託運行李（單張收據缺任一件即整單失效，連坐制）！\n• ❌ 羽田不能領現金：PIE VAT（App 純數位、全日機場無現金機：mont-bell / MIYASHITA PARK / 部分商場櫃檯）與 Global Blue（羽田 Self Tax Refund 不支援、Cash JAPAN 不在羽田：大丸東京 / Yodobashi），務必當天用 App／網頁綁好信用卡！\n• ✅ 羽田管制區可領現（Self Tax Refund 機台）：僅 J-TaxRefund（BicCamera / 多慶屋 / 唐吉 / UNIQLO）與 JPrefund（Alpen / 澀谷 PARCO）等支援，過安檢後在 111 號門附近機台領現（約扣 1% 費＋百元尾數捨去）。",
        ),
        (
            "規則 3：打包分類與旅途使用",
            "• ① 一般服飾/3C (跑鞋/讀卡機/泳衣/外套/冷卻塊)：離境時須完整帶出國備查；抽中紅燈人工查驗明顯使用痕跡或缺件仍有風險。\n• ② 消耗品 (藥妝/伴手禮)：雖已取消密封袋，離境前依然嚴禁拆封食用；液體放托運、記憶卡/相機/易碎 Omius 冷卻塊隨身。",
        ),
        (
            "規則 4：各店退稅平台與手續費明細\n（線上綁卡 vs 領現精算）",
            "• 0 元手續費（須選線上退回信用卡，領現會扣 1%＋捨零頭）：J-TaxRefund 系之唐吉訶德、多慶屋、BicCamera（搭 5–7% 券）、鶴羽藥妝；STEP SPORTS 先付含稅＋電子登錄搭 5–7% 券。網頁綁卡建議用低額度或可開關鎖卡之卡片。\n• 必綁卡／會扣費平台明細：PIE VAT（約 2.5%–3%，羽田不可領現：mont-bell / MIYASHITA PARK）；Global Blue（約 2%–2.3%，羽田不可領現：大丸 / Yodobashi）；JPrefund/Smart Detax（約 2%：Alpen ＋ 5% 券、澀谷 PARCO）；UNIQLO/GU（J-TaxRefund 實測約扣 1%–10%）。OS Drug（19:45 關）小額現金買常更便宜。",
        ),
        (
            "規則 5：羽田事前預約 95 折\n＆ 自帶保冷袋規則",
            f"• 最划算買法：N.Y.C.SAND / NEWYORK PERFECT CHEESE / YOKU MOKU / ROYCE' 等，起飛前 14 天–24H 前於 {URL_TIAT_PREORDER} 預約享「免稅＋95折＋0手續費＋免排 3F 驗貨機」，過安檢正前方 TIAT CENTRAL 24H 取貨。\n• 保冷袋：可自備空保冷袋過安檢裝 ROYCE'！但保冷劑/冰磚禁過隨身安檢，只能過安檢後在免稅店附購。",
        ),
    ]
    for idx, (r_title, r_body) in enumerate(rules):
        r0 = 3 + idx
        title_up = ("【最關鍵】",) if "【最關鍵】" in r_title else ()
        rows.append({"values": [
            make_rich_text_cell(r_title, fmt_bold_l, underline_phrases=title_up),
            make_rich_text_cell(
                r_body,
                fmt_text_l,
                auto_bold_bullets=True,
                underline_phrases=("刷護照取得綠燈，再去託運行李", "直接喪失全額退稅資格", "0 元手續費", "免稅＋95折", "禁過隨身安檢"),
            ),
        ] + [make_rich_text_cell("", fmt_text_l)] * 8})
        heights.append(estimate_pixel_height([r_title, r_body], [col_widths[0], sum(col_widths[1:])], min_px=64))
        merges.append((r0, r0 + 1, 1, 10))

    rows.append(spacer_row())
    heights.append(16)

    rows.append({"values": [make_rich_text_cell("【推薦採購清單與日本參考行情價】（另計於旅費外；含日牌泳具推薦，排除台灣品牌）", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((9, 10, 0, 10))

    shop_hdrs = ["採購推薦項目", "推薦門市與地點", "預定時段", "物品分類", "含稅參考行情 (JPY)", "適用退稅", "退稅率", "退稅後參考 (JPY)", "參考台幣 (NTD)", "門市優惠與通關備註"]
    rows.append({"values": [make_rich_text_cell(h, fmt_hdr) for h in shop_hdrs]})
    heights.append(46)

    shop_items = [
        ("PUMA Fast-R 頂級競速跑鞋\n(個人／搶黃金尺寸配色)", "原宿 PUMA /\n新宿 Alpen TOKYO", "3/6(六) 12:30–14:15\n& 14:35–15:40", "跑鞋裝備", 35200, "是", 0.10, "• 2026/12 最新比價：台灣電商前代 Fast-R 3 促銷約 NT$5,000–6,980，日本退稅後約 NT$5,356–6,628（匯率 0.2104），價差較小主攻黃金尺寸或日本限定配色\n• 留電子憑單且離境須完整帶出國備查"),
        ("adidas Adizero 壓縮短褲\n(RUN EVO / コントロール)", "STEP SPORTS 本鄉 /\nMIYASHITA PARK adidas /\nAlpen & adidas 新宿", "3/4(四) 17:05 & 3/6(六) 12:15・18:25", "跑步服飾", 15400, "是", 0.10, "• 鎖定兩款(均具後腰3口袋)：\n  ① 日本開發 RUN EVO SHORT TIGHTS (KU8449，¥12,100，含拉鍊袋)\n  ② コントロール ショートレギンス (IX8976，¥15,400，RHEON 抑振、台灣官網無上架)\n• 主力與退稅：STEP SPORTS 本鄉(先付含稅＋電子登錄搭 5–7% 券約 NT$2,740–2,800)與 MIYASHITA PARK adidas(South 2F 走 PIE VAT，羽田不可領現必用 App 綁卡)\n• Outlet 評估：木更津/幕張/南大澤 Outlet 少進當季 RUN EVO 且往返需 1–3 小時，市區店最穩"),
        ("226 三鐵褲 / 北高長程車褲\n(PEARL iZUMi T230MEGA II / HUUB)", "Y's Road 新橋店\n(新橋トライアスロン館)", "3/7(日) 15:35–16:25", "三鐵/自行車", 15400, "是", 0.10, "• 北高神褲主力：PEARL iZUMi T230MEGA II 吊帶極厚墊 (¥15,400，搭 Y's Road 退稅+5%券約 NT$2,798)／HUUB 日本限定 Long Course (約 ¥14,300)\n• 比價提醒：2XU Aero 9\" 台灣代理促銷約 NT$3,080–4,446，建議專攻台灣少見之 PEARL iZUMi 吊帶版與 HUUB"),
        ("Oakley 運動太陽眼鏡 /\nOakley Meta AI 眼鏡", "原宿 Oakley Store 直營店\n/ 新宿 Alpen・Y's Road 新橋", "3/6(六) 12:30–14:15\n& 3/7順路補看", "運動太陽眼鏡", 33000, "是", 0.10, "• 高價差主力：標準 Sutro Low Bridge Fit 亞洲版日本約 ¥18,000–25,000（退稅約 NT$3,443–4,782），大幅低於台灣定價 NT$7,450–7,900\n• AI 款看 Oakley Meta Vanguard (¥96,580 起) 或 HSTN (¥77,220 起)，台灣無本地保固且 Meta AI 限區英文"),
        ("Omius 導熱頭帶＋20入 SF5\n冷卻塊 (比價備選)", "新宿 Alpen TOKYO /\n馬喰町 Run boys! Run girls!", "3/6(六) 18:25 新宿\n(或飯店旁備選)", "降溫運動裝備", 40700, "是", 0.10, "• 日本由 Rufus & Co. 代理（定價 ¥40,700，台灣整套常 NT$8,900–9,060；Y's Road 目前無販售）。Alpen TOKYO 屬官網授權經銷店（Smart Detax 約 2% 費＋視現場 5% 券，實支約 NT$7,543–7,940），現貨流動大須現場確認\n• 備選店：飯店旁日本橋馬喰町 B1F Run boys! Run girls!（週四至19:00 / 週五至20:00 / 週末至18:00・不定休）\n• 注意：退稅品須未拆封帶回台灣夏季用（2026/11 新制抽查使用痕跡恐失退稅資格）；石墨冷卻塊易碎，務必放隨身手提行李登機"),
        ("CFexpress 4.0 Type A 記憶卡 / 讀卡機\n(比價備選：Nextorage / Lexar)", "秋葉原 BicCamera AKIBA /\n新宿 Map Camera・BicCamera 新宿東口", "3/6 17:40 新宿 /\n3/7(日) 17:15 秋葉原", "攝影配件", 13990, "是", 0.10, "• 已備齊 70-200 GM II 鏡頭；讀卡機優先看 Nextorage NX-SA1PRO（USB 40Gbps 專門店免稅約 NT$2,272–2,676，MRW-G2 留作純 SD 機）\n• 門市提醒：Map Camera(19:00關) 官網標「ネット限定」者現場無庫存且退稅抽費；0% 手續費＋中文店員可選 BicCamera 新宿東口(22:00關)或 AKIBA\n• 記憶卡比價：Sony 原廠卡 / MRW-G3(不讀 SD) / Nextorage A2PRO / Lexar GOLD 4.0 512GB 台灣公司貨（正成/捷元）通常更穩更省"),
        ("日牌專業泳具(排除台牌)\narena / Mizuno / SWANS / VIEW", "上野 Sports Juen アメ横館\n/ 原宿 ARENA / MIZUNO TOKYO", "3/5(五) 18:40–19:30\n(19:30關門)", "游泳裝備", 15400, "是", 0.10, "• 極高價差首選：日本 AQUA RACING 級距僅 ¥10,000–14,000（退稅約 NT$1,913–2,678），遠低於台灣專櫃 NT$4,200–5,700；上野 Sports Juen 免費 App 享 9 折+免稅\n• 原宿 ARENA SHOP 與神田 MIZUNO TOKYO 款式最齊"),
        ("mont-bell 輕量防風\n保暖夾克 / 雨衣", "御徒町 吉池本店大樓", "3/4(四) 19:45–20:30", "戶外服飾", 13200, "是", 0.10, "• 僅部分指定門市支援退稅且走 PIE VAT（約扣 2.5%–3%，羽田無法領現必用 App 綁信用卡）；主要靠日本本體訂價優勢，離境須完整帶出備查"),
        ("UNIQLO 超極暖發熱衣\n與防風運動服", "御徒町 吉池本店 1F–4F", "3/5(五) 19:45–20:20", "休閒服飾", 8800, "是", 0.10, "• 營業至 21:00；2026/11 新制實測 UNIQLO/GU 約扣 1%–10% 不等手續費，仍依賴日本低訂價勝出"),
        ("綜合感冒藥、合利他命、\nEVE、酸痛貼布", "御徒町 OS Drug(19:45關)\n/ 多慶屋 / 秋葉原唐吉", "3/5(五) 19:30–19:45(OS)\n& 3/7(日) 17:20(秋葉原)", "藥妝保健", 5500, "是", 0.10, "• OS Drug 現金含稅價常更便宜\n• 大宗滿額於多慶屋/唐吉用 5–7% 動態券+0% 退稅費最划算"),
        ("一保堂茶舖 頂級抹茶粉\n＆ 東京車站熱門銘菓", "丸之內 / 大丸東京 /\n羽田 T3 管制區 TIAT", "3/7(日) 09:30–12:45\n& 3/8(一) 羽田提貨", "抹茶伴手禮", 4400, "是", 0.10, "• 大丸採 Global Blue 抽 2%–2.3% 費且羽田 T3 無領現機台，務必先綁信用卡！羽田有售品項於 3/8 TIAT 事前預約享 95 折免排退稅機"),
        ("祇園辻利 抹茶捲心酥\n＆ 晴空塔限定點心", "東京晴空塔 Solamachi\n(6F / 2F–4F)", "3/5(五) 14:00–14:40", "抹茶伴手禮", 2200, "否", 0.00, "• 未滿門檻直接含稅購買；重點選晴空塔限定外盒 (晴空戀巧等)"),
        ("動漫周邊與模型\n(哆啦A夢 / 吉卜力 / KIDDY LAND / EVA)", "D1 台場 2F 哆啦A夢未來百貨 /\nD2 晴空塔 2F 橡子共和國 /\nD3 澀谷 EVA ＆ 新宿 KIDDY LAND /\nD4 太太東京站 KIDDY LAND・秋葉原 Animate", "3/4 14:20・3/5 14:00\n3/6 12:15・3/6 18:25\n3/7 10:00(太太) 17:15", "動漫周邊", 6600, "是", 0.10, "• D1 台場 DiverCity 2F 哆啦A夢未來百貨(平日 11:00–20:00)為東京唯一常設官方店；D2 晴空塔東館 2F 橡子共和國(10:00–21:00)均提供免稅\n• D3 新宿 KIDDY LAND(10:30–20:30，支援免稅)；D4 太太上午順逛東京站一番街 KIDDY LAND(10:00–20:30)；秋葉原主攻模型與扭蛋"),
        ("STEP SPORTS 能量膠、\n鹽錠與 BCAA 補給", "STEP SPORTS 本鄉本店", "3/4(四) 17:05–17:45", "跑步補給", 3000, "否", 0.00, "• 馬拉松正賽期間直接拆封食用，不辦退稅；多餘液態膠返台須托運"),
        ("日本限定高質感百元/300円\n文具與生活雜貨 (太太精選)", "Seria 上野丸井7F & 新宿丸井Annex 4F /\nSolamachi NATURAL KITCHEN & 3COINS /\n東京站 3COINS ヤエチカ", "3/4 19:05・3/5 14:00\n3/6 18:25・3/7 10:00", "文具雜貨", 3300, "否", 0.00, "• Seria (¥110 均一，台灣無分店) 主攻高顏值日系文具手帳與收納\n• NATURAL KITCHEN & (¥110 起) 與 3COINS (¥330) 全在行程商場內零繞路"),
    ]

    shop_start_row = 12
    shop_end_row = shop_start_row + len(shop_items) - 1
    tot_row = shop_end_row + 1
    tax_row = tot_row + 1
    tax_free_cnt = sum(1 for item in shop_items if item[5] == "是")
    normal_cnt = len(shop_items) - tax_free_cnt

    for idx, (item, store, t_slot, cat, price_jpy, tf, rate, note) in enumerate(shop_items):
        r = shop_start_row + idx
        rows.append({"values": [
            make_rich_text_cell(item, fmt_bold_l),
            make_rich_text_cell(store, fmt_text_l),
            make_rich_text_cell(t_slot, fmt_text_c),
            make_rich_text_cell(cat, fmt_bold_slate_c),
            make_num_cell(price_jpy, fmt_jpy),
            make_rich_text_cell(tf, fmt_ok_c if tf == "是" else fmt_bold_slate_c),
            make_num_cell(rate, fmt_pct),
            make_formula_cell(f'=IF(F{r}="是", ROUND(E{r}/(1+G{r}),0), E{r})', fmt_jpy),
            make_formula_cell(f"=ROUND(H{r}*{q_budget}!$B$5*(1+{q_budget}!$B$6), 0)", fmt_ntd),
            make_rich_text_cell(note, fmt_text_l, auto_bold_bullets=True),
        ]})
        heights.append(estimate_pixel_height([item, store, t_slot, cat, "", tf, "", "", "", note], col_widths, min_px=64))

    rows.append({"values": [
        make_rich_text_cell("採購參考金額合計（另計於旅費外）", fmt_tot_l),
        make_rich_text_cell("含跑鞋/短褲/Omius/Oakley/車褲/讀卡機/泳具/服飾/藥妝", fmt_tot_l),
        make_rich_text_cell("僅供參考", fmt_tot_c),
        make_rich_text_cell(f"{len(shop_items)} 項採買", fmt_tot_c),
        make_formula_cell(f"=SUM(E{shop_start_row}:E{shop_end_row})", fmt_tot_jpy),
        make_rich_text_cell(f"{tax_free_cnt}項退稅/{normal_cnt}項一般", fmt_tot_c),
        make_rich_text_cell("混合", fmt_tot_c),
        make_formula_cell(f"=SUM(H{shop_start_row}:H{shop_end_row})", fmt_tot_jpy),
        make_formula_cell(f"=SUM(I{shop_start_row}:I{shop_end_row})", fmt_tot_ntd),
        make_rich_text_cell("實際實拿需再扣部分店家平台手續費", fmt_tot_l),
    ]})
    heights.append(62)

    rows.append({"values": [
        make_rich_text_cell("預估名目退稅省下總額", fmt_save_l),
        make_rich_text_cell("先付含稅價，於羽田 T3 掃機台確認後退還", fmt_save_l),
        make_rich_text_cell("節省效益", fmt_save_c),
        make_rich_text_cell("名目稅額", fmt_save_c),
        make_formula_cell(f"=E{tot_row}-H{tot_row}", fmt_save_jpy),
        make_rich_text_cell("10% 消費稅", fmt_save_c),
        make_rich_text_cell("節省參考", fmt_save_c),
        make_formula_cell(f"=E{tot_row}-H{tot_row}", fmt_save_jpy),
        make_formula_cell(f"=ROUND((E{tot_row}-H{tot_row})*{q_budget}!$B$5,0)", fmt_save_ntd),
        make_rich_text_cell("優先買 0% 手續費通路＋TIAT 事前預約省最多", fmt_save_l),
    ]})
    heights.append(58)

    rows.append(spacer_row(after_double=True))
    heights.append(16)

    book_sec_idx = len(rows)
    rows.append({"values": [make_rich_text_cell("【賽事行程精選餐廳・免費線上訂位指南】", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((book_sec_idx, book_sec_idx + 1, 0, 10))

    bk_hdrs = ["餐廳名稱", "建議日期與時段", "推薦招牌菜色", "免費線上訂位管道", "訂位策略與時段規範", "飲食特色與賽前考量", "訂位注意事項", "預估單人 JPY", "支付方式", "Google Maps"]
    rows.append({"values": [make_rich_text_cell(h, fmt_hdr) for h in bk_hdrs]})
    heights.append(44)

    book_rows = [
        (
            "LA COCORICO 上野店\n(法式旋轉烤雞)",
            "3/4(四) 17:35 - 18:55",
            "• 法式旋轉香草烤雞\n• 香煎鮮魚排\n• 主廚沙拉與烤時蔬",
            "一休.com / 餐廳官網\n(免收 Tabelog ¥440 費)",
            "• 建議預約 17:30 時段，18:55 結束後順接本鄉 STEP SPORTS (20:00 打烊)",
            "• 非油炸高蛋白，旋轉烤雞嫩而不油",
            "• 一休僅訂座(席のみ)可能收約 ¥410 桌費，點套餐較單純",
            3800,
            "刷卡",
            gmap_search_url("LA COCORICO Ueno"),
        ),
        (
            "Miraflores 澀谷 櫻之丘店\n(秘魯料理午餐)",
            "3/6(六) 11:25 - 12:30",
            "• 秘魯香料炭烤雞肉飯\n• 藜麥溫烤蔬菜沙拉\n• 週六午間套餐",
            "一休.com レストラン\n/ 官網線上預約 (免費)",
            "• 週六午餐 11:00–15:00，提前 2–4 週約 11:25 避開午間尖峰",
            "• 非油炸高蛋白＋優質白飯碳水，賽前避開生魚料理",
            "• 預約確認信保留，現場報姓名入座",
            2000,
            "刷卡",
            gmap_search_url("Miraflores Shibuya Sakuragaoka"),
        ),
        (
            "YAKITORI&SAKE 鳥光國\n上野の森さくらテラス店",
            "3/7(日) 18:15 - 19:55",
            "• 手打炭火燒鳥盛合\n• 地雞炭烤與釜飯\n• 當季時蔬沙拉",
            "HotPepper グルメ\n/ 官網免費線上預約",
            "• 週日正常營業，配合 ROCKZA 第4回 (20:30) 預約 18:15 時段（勿選 19:00）",
            "• 賽後黃金蛋白質修復窗口，炭火直烤非油炸",
            "• JR 上野站不忍口步行 1 分，餐後跑者搭銀座線、太太返飯店皆極順",
            3800,
            "刷卡",
            gmap_search_url("鳥光國 上野の森さくらテラス店"),
        ),
    ]
    for name, dt, dish, pipe, strat, feat, note, p_jpy, pay, gm in book_rows:
        rows.append({"values": [
            make_rich_text_cell(name, fmt_bold_l),
            make_rich_text_cell(dt, fmt_text_c),
            make_rich_text_cell(dish, fmt_text_l, auto_bold_bullets=True),
            make_rich_text_cell(pipe, fmt_text_l),
            make_rich_text_cell(strat, fmt_text_l, auto_bold_bullets=True, underline_phrases=("勿選 19:00",)),
            make_rich_text_cell(feat, fmt_text_l, auto_bold_bullets=True),
            make_rich_text_cell(note, fmt_text_l, auto_bold_bullets=True),
            make_num_cell(p_jpy, fmt_jpy),
            make_rich_text_cell(pay, fmt_text_c),
            make_formula_cell(f'=HYPERLINK("{gm}", "開啟地圖")', fmt_link_c),
        ]})
        heights.append(estimate_pixel_height([name, dt, dish, pipe, strat, feat, note, "", pay, "開啟地圖"], col_widths, min_px=72))

    rows.append(spacer_row())
    heights.append(16)

    walk_sec_idx = len(rows)
    rows.append({"values": [make_rich_text_cell("【免預約直接入座・實用餐廳備忘】（全數符合非油炸與離峰入座規定）", fmt_sec)] + [make_rich_text_cell("", fmt_sec)] * 9})
    heights.append(42)
    merges.append((walk_sec_idx, walk_sec_idx + 1, 0, 10))

    walk_hdrs = ["餐廳名稱", "建議日期與時段", "推薦招牌菜色", "入座策略與特色", "地點與動線", "營養與超補重點", "備案與注意事項", "預估單人 JPY", "支付方式", "Google Maps"]
    rows.append({"values": [make_rich_text_cell(h, fmt_hdr) for h in walk_hdrs]})
    heights.append(44)

    walk_rows = [
        ("千房 (Chibo)\n東京晴空塔城 7F", "3/5(五) 11:00 - 12:15", "• 現煎海鮮/雞肉起司大阪燒\n• 鐵板溫烤時蔬拼盤", "• 11:00 剛開門第一波免排隊", "晴空塔 Solamachi 7F", "• 非油炸、高麗菜充足、優質碳水", "• 10:55 抵門口，吃完接登塔", 1800, "刷卡", gmap_search_url("Chibo Tokyo Solamachi")),
        ("だし茶漬け えん\n(六本木之丘店)", "3/5(五) 17:20 - 18:30", "• 黃金高湯鯛魚/烤雞茶泡飯\n• 季節蔬菜小鉢", "• 17:30 入座，購票免預約", "六本木之丘 North Tower B1", "• 溫熱零油脂好消化，大盛 280g＋續湯", "• 餐後順搭地鐵赴池袋 PARCO 6F", 1200, "刷卡", gmap_search_url("Dashi Chazuke En Roppongi Hills")),
        ("三國一 西口店\n(新宿西口手打烏龍麵)", "3/6(六) 16:55 - 17:50", "• 手打清湯烏龍麵(大盛)\n• 元祖和風沙拉烏龍麵 / 溫菜", "• 嚴守晚間 17:00 開門（16:55 抵門口第一波免排隊）", "西新宿昭和大樓(都廳步7分)", "• 高碳水低脂非油炸，賽前夜肝醣超補首選", "• 餐後步行登都廳 45F 看夜景，再搭埼京線赴池袋", 1500, "刷卡", gmap_search_url("三国一 西口店 新宿")),
        ("五代目 花山うどん\n(羽田機場花園 1F)", "3/8(一) 10:45 - 11:45", "• 5cm 寬「鬼ひも川烏龍麵」\n• 上州麥豚溫麵 / 鬼釜", "• 10:45 排 11:00 開門第一波（銀座店常排 1–2 小時）", "羽田 T3 室內連通走 4 分", "• QR 點餐 10–15 分上菜，非油炸溫麵好消化", "• 10:15 直吃可選 4F つるとんたん(06:00開)；和牛可選人形町今半(11:00開)", 1800, "刷卡", gmap_search_url("五代目 花山うどん 羽田エアポートガーデン店")),
    ]
    for name, dt, dish, seat, loc, nut, note, p_jpy, pay, gm in walk_rows:
        rows.append({"values": [
            make_rich_text_cell(name, fmt_bold_l),
            make_rich_text_cell(dt, fmt_text_c),
            make_rich_text_cell(dish, fmt_text_l, auto_bold_bullets=True),
            make_rich_text_cell(seat, fmt_text_l, auto_bold_bullets=True),
            make_rich_text_cell(loc, fmt_text_l),
            make_rich_text_cell(nut, fmt_text_l, auto_bold_bullets=True),
            make_rich_text_cell(note, fmt_text_l, auto_bold_bullets=True),
            make_num_cell(p_jpy, fmt_jpy),
            make_rich_text_cell(pay, fmt_text_c),
            make_formula_cell(f'=HYPERLINK("{gm}", "開啟地圖")', fmt_link_c),
        ]})
        heights.append(estimate_pixel_height([name, dt, dish, seat, loc, nut, note, "", pay, "開啟地圖"], col_widths, min_px=68))

    requests.append(
        {
            "updateSheetProperties": {
                "properties": {
                    "sheetId": SID_SHOPPING,
                    "gridProperties": {"columnCount": 10, "rowCount": len(rows), "frozenRowCount": 2},
                },
                "fields": "gridProperties.columnCount,gridProperties.rowCount,gridProperties.frozenRowCount",
            }
        }
    )
    requests.append(
        {
            "updateCells": {
                "start": {"sheetId": SID_SHOPPING, "rowIndex": 0, "columnIndex": 0},
                "rows": rows,
                "fields": "userEnteredValue,userEnteredFormat,textFormatRuns",
            }
        }
    )
    for r1, r2, c1, c2 in merges:
        requests.append(make_merge(SID_SHOPPING, r1, r2, c1, c2))
    requests.extend(set_col_widths(SID_SHOPPING, col_widths))
    requests.extend(set_row_heights(SID_SHOPPING, heights))
    return requests


def main() -> None:
    live_titles, cf_counts = resolve_live_sheet_meta()
    sheet_runner = live_titles[SID_RUNNER]
    sheet_wife = live_titles[SID_WIFE]
    sheet_budget = live_titles[SID_BUDGET]
    sheet_shopping = live_titles[SID_SHOPPING]

    runner_specs = build_itinerary_specs(for_wife=False)
    wife_specs = build_itinerary_specs(for_wife=True)
    assert_dual_sheet_parity(runner_specs, wife_specs)

    runner_reqs, runner_tot, runner_last, runner_meals = build_itinerary_sheet_requests(
        sheet_id=SID_RUNNER,
        title_text="2027 東京馬拉松五日行程細流表（跑者版）",
        subtitle_text="3/4(四)–3/8(一) ｜ 純白省墨版 ｜ 跑者行程（含皇居試跑、07:00 赴都廳起點與淺草 ROCKZA）｜ 匯率 0.22（總覽含1.5%費）",
        specs=runner_specs,
        for_wife=False,
        sheet_budget=sheet_budget,
    )
    wife_reqs, wife_tot, wife_last, _ = build_itinerary_sheet_requests(
        sheet_id=SID_WIFE,
        title_text="2027 東京馬拉松五日行程細流表（太太專屬版）",
        subtitle_text="3/4(四)–3/8(一) ｜ 太太專屬行程（含 3/6 飯店休息、3/7 東京車站大丸與餐後直回飯店早休）｜ 匯率 0.22",
        specs=wife_specs,
        for_wife=True,
        sheet_budget=sheet_budget,
    )
    budget_reqs = build_budget_sheet_requests(
        runner_specs,
        runner_tot,
        runner_last,
        wife_tot,
        wife_last,
        runner_meals,
        sheet_runner=sheet_runner,
        sheet_wife=sheet_wife,
        existing_cf_count=cf_counts.get(SID_BUDGET, 0),
    )
    shopping_reqs = build_shopping_sheet_requests(sheet_budget=sheet_budget)

    all_reqs = runner_reqs + wife_reqs + budget_reqs + shopping_reqs
    RAW_BATCH_FILE.write_text(json.dumps({"requests": all_reqs}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"✅ 驗證雙表同步與禁止字詞通過！\n"
        f"   線上分頁對應：跑者(id={SID_RUNNER})={sheet_runner!r}、太太(id={SID_WIFE})={sheet_wife!r}、總覽(id={SID_BUDGET})={sheet_budget!r}、採購(id={SID_SHOPPING})={sheet_shopping!r}\n"
        f"   已產生 {RAW_BATCH_FILE}：總請求={len(all_reqs)}、跑者總計列=R{runner_tot}、太太總計列=R{wife_tot}"
    )


if __name__ == "__main__":
    main()
