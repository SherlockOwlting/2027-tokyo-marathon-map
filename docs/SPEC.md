# 2027 東京馬拉松五日行程四端同步規格書 (SPEC)

本文件為本專案唯一權威規範，完整定義 **三個 Google 線上服務 ＋ GitHub Repository／Pages** 的架構、ID／網址、單一真實來源（SSOT）腳本、業務規則與同步作業流程。任何新對話在接收新需求時，皆須依本規格書同步輸出至全部端點。

---

## 1. 四端同步架構總覽（3 個 Google 服務 ＋ GitHub）

| 序號 | 平台 / 服務 | 識別碼與線上連結 | 權威腳本 / 產出檔案 | 主要用途 |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Google Sheets** | ID：`1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E`<br>https://docs.google.com/spreadsheets/d/1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E/edit?gid=0#gid=0 | iCloud 工作區：`sync_google_sheets.py`<br>同步匯出：`2027_東京馬拉松_五日行程與預算表_線上同步版.xlsx` | 雙人五日行程細流、跨表預算總覽、15 項採購與退稅實算、餐廳訂位指南 |
| **2** | **Google Docs** | ID：`1Jhe5JQnjOpyJPzxr92cugnfdNu6FwAicwsCQKFJeum8`<br>https://docs.google.com/document/d/1Jhe5JQnjOpyJPzxr92cugnfdNu6FwAicwsCQKFJeum8/edit | iCloud 工作區：<br>`generate_tokyo_route_map.py`<br>`sync_google_docs.py`<br>`2027_tokyo_route_map_portrait.png` | 橫式 A4 單頁三欄列印精華版（左 Day 1–2｜中直式省墨地圖｜右 Day 3–5） |
| **3** | **Google Drive / Sites** | Drive ID：`13PXwUNpjzT5gKyAjCDpblKYlTVLhfF86`<br>https://drive.google.com/file/d/13PXwUNpjzT5gKyAjCDpblKYlTVLhfF86/view?usp=drivesdk<br>Google Sites：https://sites.google.com/view/2027-tokyo-marathon-map | iCloud 工作區：`2027_tokyo_interactive_map.html` | Google Drive 單檔儲存與 Google Sites 內嵌備份網頁 |
| **4** | **GitHub Repo / Pages** | Repo：`SherlockOwlting/2027-tokyo-marathon-map`<br>Git Remote：`https://github.com/SherlockOwlting/2027-tokyo-marathon-map.git`<br>Pages：https://sherlockowlting.github.io/2027-tokyo-marathon-map/ | Git 倉庫根目錄：<br>`tools/build_real_routes.py`<br>`tools/build_offline_assets.py`<br>`tools/generate_site.py`<br>產出：`index.html`、`sw.js`、`manifest.webmanifest` | 主力手機版單層滿版實軌互動地圖＋PWA 離線手冊（內嵌 Leaflet、OSM/OSRM 實軌、矢量底圖、採購退稅手冊） |

### 雙工作區與單一真實來源說明（兩邊皆直連同一個 GitHub `main`）

本專案已整併為**單一統一 Git 倉庫**（`https://github.com/SherlockOwlting/2027-tokyo-marathon-map.git`，`main` 分支），同時收錄 Google 三端腳本／產出與 GitHub Pages PWA 網頁原始碼：

1. **本機 Git 工作區**：`/Users/sherlock/2027TOKYO`（連結 `origin/main` 與選用工具 `gh` CLI `SherlockOwlting`）。
2. **iCloud 跨機共享工作區**：`~/Library/Mobile Documents/com~apple~CloudDocs/2027TOKYO`（透過 iCloud Drive 跨 `sherlock` 與 `PC1130401002` 兩台 Mac 自動同步），**同樣已初始化 `.git/` 並追蹤同一條 `origin/main`**，同時具備 Google 三端腳本與離線網頁建置工具 `tools/`。
   *(註：改動前先 `git pull --rebase origin main`，改完後原地重編四端並 `git push origin main`，兩台 Mac 與兩個工作區即可無痛共用同一套最新版本。)*

---

## 2. 端點 1｜Google Sheets 詳細規格

### 2.1 四張工作表 `sheetId` 與職責

| 分頁順序 | 工作表名稱 | `sheetId` | 職責與連動契約 |
| :--- | :--- | :--- | :--- |
| 0 | `行程細流` | `1290602090` | **太太專屬行程**（含 3/6 飯店睡飽、3/7 東京車站大丸與八重洲 3COINS、3/7 餐後直回飯店早休；第 1 分頁預設列印用） |
| 1 | `行程細流(跑者版)` | `0` | **跑者行程**（含 3/6 皇居試跑、3/7 07:00 赴都廳起點與正賽、3/7 淺草 ROCKZA） |
| 2 | `記帳與預算總覽` | `1` | 參數設定（`B5=0.22`、`B6=1.5%`、`B7=2`）、直接加總雙表、正餐合規檢核（`R32:R38`）與 0 差額對帳（`D41 == 0`） |
| 3 | `採購與訂位清單` | `2` | 退稅與羽田守則、採買行情參考（不入旅費預算）與餐廳免費線上訂位指南 |

*(註：`sync_google_sheets.py` 執行時會透過 `resolve_live_sheet_titles()` 即時查詢各 `sheetId` 線上名稱產生跨表公式，避免重新命名分頁導致公式斷鏈。)*

### 2.2 雙表分流與絕對同步鐵律

**鐵律：除了下表明確定義的 3 處分流時段外，`行程細流`（太太專屬）與 `行程細流(跑者版)` 的其餘所有日期、時間、類別、地點、超連結、行程與動線、備註、抹茶/動漫及日圓金額，在未來任何修改時都必須保持 100% 絕對同步。**

| 日期與時段 | `行程細流(跑者版)`（`sheetId=0`） | `行程細流`（`sheetId=1290602090`，太太專屬） |
| :--- | :--- | :--- |
| **3/6(六) 07:00 - 09:00** | 皇居外苑 & 跑者驛站試跑 5km（`¥1,000`）→ 半藏門搭車至外苑前會合（`¥200`） | Belmont Hotel 飯店睡到飽休息（`¥0`）→ 淺草橋搭車至外苑前會合（`¥210`） |
| **3/7(日) 06:00 - 12:45** | 06:00 賽前早餐整備（`¥0`）→ 07:00 淺草橋搭 JR 赴新宿/都廳（`¥210`）→ 07:40 都廳安檢・08:30 寄物截止・08:45 關門整列（`¥0`）→ 09:10 東馬正賽（都廳 → 東京車站，`¥0`） | 06:30–09:10 飯店補眠整裝（`¥0`）→ 09:10 淺草橋赴東京站車資（`¥170`）＋東京車站一番街（KIDDY LAND POP UP SHOP 東京駅店） / Gift Palette / 八重洲地下街 3COINS / 大丸東京百貨，12:30 至行幸通會合（`¥0`） |
| **3/7(日) 19:55 - 23:05** | 19:55 上野搭銀座線赴淺草（`¥180`）→ 20:25–22:20 淺草 ROCKZA 第 4 回公演（`¥6,000`）→ 22:20 淺草搭淺草線返淺草橋（`¥180`）→ 22:50 柳橋 7-11 宵夜補給（`¥0`） | 19:55 晚餐後由上野直搭 JR 返淺草橋 Belmont Hotel（`¥160`）→ 20:20–20:40 順逛柳橋 7-11 補給後回房泡澡早休（`¥0`） |

*(程式檢查：透過 `sync_google_sheets.py` 內的 `assert_dual_sheet_parity()` 與 `FORBIDDEN_CHANGE_NARRATION` 強制驗證。)*

### 2.3 試算表省墨視覺與禁止字眼規範

- **禁止保留更動敘述**：儲存格禁止出現 `移至`、`移入`、`調至`、`調來`、`原本`、`取代`、`免繞`、`不再`、`實查`、`差異`、`改訂`、`改為`、`排入` 等字眼，只留最後定案結果。
- **極致省墨純白底 (`#FFFFFF`) 與 5 階高對比深色字體**：
  - 所有儲存格背景固定 `#FFFFFF`（禁止灰底／黑底填滿）。
  - 純黑 `#000000`：內文／時間／金額。
  - 深海軍藍 `#0F2C59`：標題（`16pt`）、日標題（`14pt`）、表頭（`12pt`）、地點首行、小計總計。
  - 統一超連結鈷藍 `#0B5394`（粗體底線）：全表所有可點擊連結。
  - 沉穩深酒紅 `#8B1E24`（粗體底線）：截止時間、預約與退稅關鍵警示。
  - 深松墨綠 `#145A32`：飲食與抹茶/動漫標籤、優惠與合規狀態；副標題用 `#2B3A4A`。
- **可印寬度與字級**：內文最低 `12pt`，列高至少 `54px`，總寬 `~1,290–1,310px` 適配橫式 A4 單頁寬度。

### 2.4 Google Sheets 同步指令（CLI：`gsheets`）

```bash
# 於 iCloud 工具目錄執行（搭配既有 .venv）
python3 sync_google_sheets.py
gsheets mutate raw-batch 1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E -f google_sheets_sync_batch.json
gsheets readonly export 1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E ./2027_東京馬拉松_五日行程與預算表_線上同步版.xlsx --format xlsx
```

---

## 3. 端點 2｜Google Docs 詳細規格

- **文件 ID**：`1Jhe5JQnjOpyJPzxr92cugnfdNu6FwAicwsCQKFJeum8`
- **版面與字體契約**：
  - 嚴格 **單頁橫式 A4**（`841.89 x 595.28 pt`），四邊窄邊距（上 `14pt`、下 `12pt`、左 `16pt`、右 `16pt`），`100%` 純白底 `#FFFFFF`。
  - **1×3 無底色三欄架構**（欄寬 `[254, 294, 260]` pt）：左欄 `Day 1–2`｜中欄直式省墨地圖（嵌入尺寸 `282 x 470 pt`）｜右欄 `Day 3–5`。
  - 字型：`Noto Sans TC`（`⬟` 輔以 `Noto Sans Symbols 2`）；頂部主標題粗體 `13pt`、每日標題 **粗體 `12.5pt` 加底線**；行程條列 **標準 `10.5pt`**（僅「嚴守」開門死線使用粗體 `#DC2626`）；左右欄每筆皆冠上與中央地圖一致的「五日代表色＋實心幾何形狀＋數字」：**D1 `●` `#1D4ED8`**、**D2 `■` `#15803D`**、**D3 `▲` `#DC2626`**、**D4 `◆` `#D97706`**、**D5 `⬟` `#7E22CE`**（全三端地圖與文件完全一致），中央直式地圖底圖含黑虛線行政區界、黑實線海岸公園與實際搭乘之 JR／電車／地鐵／私鐵四類軌道標註。
- **同步指令（CLI：`gdocs`）**：

```bash
python3 generate_tokyo_route_map.py   # 更新 2027_tokyo_route_map_portrait.svg / .png
python3 sync_google_docs.py           # 透過 gdocs 寫入文字、三欄表格與精準尺寸插圖
# 修改後須匯出 PDF 或目視確認嚴格維持 1 頁不溢頁
```

---

## 4. 端點 3｜Google Drive / Google Sites 詳細規格

- **Google Drive 檔案 ID**：`13PXwUNpjzT5gKyAjCDpblKYlTVLhfF86`
- **對應檔案**：`2027_tokyo_interactive_map.html`（單頁純 HTML，Leaflet 互動地圖）
- **Google Sites 網站**：https://sites.google.com/view/2027-tokyo-marathon-map
- **同步方式與注意事項**：
  - Google Sites 本身無公開 REST 寫入 API；若需維持 Drive 備份與 Sites 內嵌頁同步，更新 `2027_tokyo_interactive_map.html` 後透過 `gdrive` 工具覆寫 File ID `13PXwUNpjzT5gKyAjCDpblKYlTVLhfF86`（或於 Google Sites 編輯器重新貼上嵌入碼）。
  - ⚠️ Google Sites 會強制套用兩層 `iframe` 與左下角平台 `(i)` 按鈕，手機實戰操作已改以 **端點 4（GitHub Pages PWA）** 為主力入口。

---

## 5. 端點 4｜GitHub Repository ＋ GitHub Pages 詳細規格

- **Repository**：`https://github.com/SherlockOwlting/2027-tokyo-marathon-map.git`（預設分支 `main`，含 `.nojekyll`）
- **GitHub Pages 線上網址**：https://sherlockowlting.github.io/2027-tokyo-marathon-map/
- **GitHub CLI（`gh`）登入帳號**：`SherlockOwlting`

### 5.1 檔案架構與建置管線

| 檔案 / 腳本 | 職責 | 何時執行 |
| :--- | :--- | :--- |
| `tools/fetch_tracks.py` | 透過 Overpass API 快取東京各鐵道線真實幾何至 `tools/tracks_cache/` | 僅新增未快取的鐵道線時執行 |
| `tools/build_real_routes.py` | 結合 OSM 鐵道 Dijkstra ＋ OSRM 街道步行 ＋ 東馬官方賽道 waypoints，編譯出 `tools/routes_bundle.json` | 行程站點座標、先後順序或路線變更時執行 |
| `tools/build_offline_assets.py` | 簡化東京灣海岸線/河川/公園為 `tools/offline_basemap.json`、清理 Leaflet CSS 圖片引用、產生 `icon-192.png`／`icon-512.png` | 僅需更新離線底圖輪廓或 PWA 圖示時執行 |
| `tools/generate_site.py` | 將內嵌 `LEAFLET_CSS`／`LEAFLET_JS`、`routes_bundle.json`、`offline_basemap.json`、五日 `ITINERARY`、站點攻略與 4 分頁 `攻略手冊`（15 項採購／退稅 5 守則／訂位名店／飯店超商／分流預算／離線管理）編譯進單一 `index.html` | **每次文字、時間、店家、攻略、連結或介面變更時必執行** |
| `sw.js` ＋ `manifest.webmanifest` | PWA Service Worker 快取（快取 App Shell、`manifest`、PNG 圖示及 `tile.openstreetmap.org` CORS 圖磚） | 若更改檔案清單或強制升版快取時同步調整 `APP_CACHE` 版號 |

### 5.2 GitHub Pages UI 與離線 PWA 技術規範

1. **單層滿版無 `(i)` 介面**：手機版採 `100dvh` 單層視窗（上方天數按鈕＋`攻略手冊`／`離線圖磚` ＋ 可拖曳 `#splitter` 調整地圖與清單比例＋`⛶ 全螢幕`／`◎ 定位`＋底部極簡可滑動清單）。
2. **文字行程區極簡原則**：下方／兩側列表維持「時間 ＋ `編號. 名稱` ＋ `(簡述)`」格式，列表內連結與 `.transit-chip` 維持 `0`。
3. **詳細對話框 (`#focusDock`)**：手機停靠於 `#splitter` 正下方、桌機停靠於地圖右下角（不遮擋路線亦不壓縮地圖）；顯示來程 (`#0284C7` 藍線) ＋ 當站詳細攻略（所有具體店家皆加上 `#0B5394` 深鈷藍底線直開 Google Maps）＋ 去程 (`#EA580C` 橘線)，路線說明本身可直接點擊導航 `google.com/maps/dir`。
4. **完全離線運作三層保護契約（斷網／弱網必過）**：
   - **① 零外部 CDN 單檔自給**：`generate_site.py` 必須將 `tools/vendor/leaflet.inline.css`（已移除外部 `images/*.png` 引用）與 `tools/vendor/leaflet.js`（Leaflet 1.9.4）及 `routes_bundle.json`、五日文字攻略與 `SHOPPING_ITEMS` 全數內嵌進 `index.html`，確保離線 `file://` 或 `sw.js` 皆不因外部資源失敗而中斷。
   - **② 內建東京離線矢量底圖（`offlineBase` 畫布層，`zIndex=150`）**：嵌入 `tools/offline_basemap.json`（東京灣海岸線 `125` 段、河川 `64` 段、公園綠地 `16` 區、背景鐵道骨架 `180` 段與 `16` 個主要地名標籤）。`L.tileLayer` 必須設定 `crossOrigin: "anonymous"`（避免 Safari/Chrome 計算 opaque 7MB 虛假配額）與透明 1x1 GIF `errorTileUrl`，使斷網或未快取縮放層級處自動顯露下方矢量地理底圖與五天彩色路線。
   - **③ PWA Service Worker ＋ 200 張走廊圖磚預載**：`manifest.webmanifest` 與 `sw.js` 對同源 HTML 採 `Network-First（2.2 秒逾時即改讀快取）`，對 `tile.openstreetmap.org` 採 `Cache-First`；頁內提供「預載全五日路線圖磚 (200 張)」涵蓋東京市區與羽田－台場走廊 `Z11–Z15`（約 3–4 MB），供 iPhone Safari「加入主畫面」／Android Chrome「安裝應用程式」離線秒開（iOS 不可僅靠檔案 App 預覽 `.html`，會被停用 JS）。
   - 更新內容並測試無誤後執行推送與 Pages 建置確認：

```bash
git pull --rebase origin main
python3 tools/build_real_routes.py   # 若有改動點位或路線
python3 tools/generate_site.py
git add -A
git commit -m "<描述此次同步變更>"
git push origin main
# 若環境有安裝 gh CLI，可選擇性確認 Pages 建置狀態（無 gh 不影響自動部署）：
gh api /repos/SherlockOwlting/2027-tokyo-marathon-map/pages/builds/latest --jq '{status, commit}'
```

### 5.3 跨工作區／iCloud 共同 GitHub 同步規則

不論在本機 `/Users/sherlock/2027TOKYO` 或 iCloud 工作區 `~/Library/Mobile Documents/com~apple~CloudDocs/2027TOKYO` 執行四端同步：
- **遠端位置固定**：`https://github.com/SherlockOwlting/2027-tokyo-marathon-map.git`（分支 `main`）。
- **動手前先拉取，禁止強制覆蓋**：編輯前先執行 `git pull --rebase origin main`；修改後於同一工作區重跑對應 Google 同步腳本及 `python3 tools/generate_site.py` 重新產生 `index.html`，再用 `git push origin main` 推送（**嚴禁**使用 `git push --force`，亦不可直接手動覆寫未重編的 `index.html`、`sw.js`、`manifest.webmanifest`、`tools/*`）。
- **iCloud `.git` 瘦身維護**：在 iCloud 資料夾提交或拉取較多物件後，可執行 `git gc --prune=now` 將鬆散物件打包，減少 iCloud Drive 小檔同步負擔。`gh` CLI 僅為查詢 Pages 狀態之選用工具，缺少 `gh` 時直接 `git push origin main` 仍會觸發 GitHub Pages 自動部署。

---

## 6. 核心旅遊、採買與退稅業務定案參數（全域共用）

- **旅遊期間與住宿**：`2027/3/4(四)–3/8(一)` 5 天 4 夜，淺草橋 **Belmont Hotel Tokyo**（`〒111-0052 東京都台東区柳橋 1-2-8`，已全額付清）。
- **四晚超商／超市不重複**：`3/4` 全家台東柳橋一丁目店 → `3/5` マルエツ プチ柳橋二丁目店 → `3/6` まいばすけっと淺草橋1丁目店 → `3/7` 7-11 台東柳橋1丁目店。
- **D1 羽田抵台場實務基準（準時落地前提下之完整拆解）**：
  - `13:00` 華航 CI 220 著陸羽田機場 T3 → 下機入境證照查驗（備 Visit Japan Web QR 約 `15–25 分`）＋等行李與電子海關掃碼（`15–25 分`，合計出關約 `35–50 分`）＋出 2F 入境大廳直走到底抵東京單軌閘口（`2–3 分`）→ 實務約 `13:40–13:55` 抵單軌站 2F 閘口。
  - **買票與刷卡（2F 同層）**：手機 `Apple Pay Suica / PASMO` 可直接感應進閘免購票；實體卡／單程票在 2F 單軌閘口旁**紅色「Welcome Suica 專用發賣機」**（免 ¥500 押金，支援現金／信用卡選額儲值）、藍色自動售票機或旁側 **JR EAST 服務中心（駅たびコンシェルジュ）**辦理。
  - **搭車月台與轉乘關鍵**：過 2F 閘口上 **3F「2番線（濱松町方向）」月台**；❌ **嚴禁搭「空港快速 (Haneda Express)」（直達濱松町、不停天王洲アイル）**，必須搭**「區間快速」或「普通」**（`14–17 分`）至天王洲アイル → 由**南口**出閘步行過路口 `6–10 分`（推大行李預留 10 分）進臨海線 **2番線（新木場方向）**：1 站至東京電訊港（IC ¥546 / 紙票 ¥550，寄放大型行李於站內置物櫃並逛 DiverCity）；2 站至國際展示場（IC ¥660 / 紙票 ¥670，步行 `3–7 分`進 Tokyo Big Sight 南展館 EXPO 領物資，週四開至 21:00／領物資至 20:30，**必帶實體護照＋交換 QR**）。
  - **抵台場標準定案時間**：**`14:20`**（`14:20–15:45` 實質停留約 85 分；`15:45` 準時取行李步行至お台場海浜公園站搭百合海鷗號轉淺草線赴飯店，`16:35` 辦理入住）。
- **餐飲原則**：非油炸、無生冷、有蔬菜沙拉；無訂位店於開門第一波離峰入座；午餐 `≤ NT$500/人`、晚餐 `≤ NT$1,000/人`；`3/6(六)` 兩餐為熱食高碳水肝醣超補。
- **採買與退稅重點**：
  - **adidas Adizero**：鎖定後腰 3 口袋 `KU8449`（RUN EVO ¥12,100）與 `IX8976`（コントロール ¥15,400），本鄉 `STEP SPORTS`（先付含稅＋電子登錄搭 5–7% 券）與 `MIYASHITA PARK`（South 2F 走 PIE VAT 羽田無法領現必綁卡）首選。
  - **226 三鐵／北高車褲**：D4 `Y's Road 新橋三鐵館`（PEARL iZUMi T230MEGA II 約 ¥15,400、HUUB Long Course 約 ¥14,300；2XU Aero 9" 台灣促銷約 NT$3,080–4,446 不必日本扛），全店免稅＋5–8% 觀光條碼券。
  - **Omius 導熱頭帶＋20 入 SF5 冷卻塊（比價備選）**：日本由 Rufus & Co. 代理（定價 ¥40,700，退稅 ¥37,000 約 NT$7,543–7,940 vs 台灣整套 NT$8,900–9,060；`Y's Road` 目前無販售）。D3 `18:25` `Alpen TOKYO` 屬官網授權店（Smart Detax 約 2% 費＋視現場 5% 券），備選飯店旁 `Run boys! Run girls!`（日本橋馬喰町 B1F；週四至 19:00、週五至 20:00、週末至 18:00 且不定休）；須未拆封帶回台灣夏季用、石墨冷卻塊易碎務必隨身手提登機。
  - **Oakley / Meta**：D3 `Oakley 原宿直營店` 試戴 Low Bridge Fit 亞洲版；AI 款（Vanguard ¥96,580 起 / HSTN ¥77,220 起）台灣無本地保固且具 AI 區域與英文語音限制。
  - **日牌泳具**：僅推日牌（`arena`、`Mizuno`、`SWANS`、`VIEW`），**排除台灣品牌**；D1 `19:30` 關門的 `Sports Juen` 列為晚餐後第一優先。
  - **文具生活與動漫雜貨**：`DiverCity 2F 哆啦A夢未來百貨`（D1 14:20，平日 11:00–20:00・免稅）、`Seria 上野丸井 7F`（D1 19:05，20:00關）、Solamachi `1F NATURAL KITCHEN & / 東館 2F 橡子共和國(10:00–21:00・宮崎駿吉卜力官方專賣免稅) / 東館 3F 3COINS`（D2 14:00）、西新宿 `Map Camera 本館`（D3 17:40，11:00–19:00 關・餐後先逛）、`KIDDY LAND 新宿店`（D3 18:25，10:30–20:30・免稅）＆ `Seria 新宿丸井 Annex 4F`（20:00關）、東京站 `一番街 B1 KIDDY LAND 東京駅店`（10:00–20:30）＆ `八重洲地下街 3COINS ヤエチカ店`（D4 10:00 太太路線）。
  - **2026/11 先付後退制度＆羽田 T3 領現限制（林氏璧／空港官方規則整合）**：取消一般品/消耗品分類及 50 萬上限；D5 `10:15` 託運前須於羽田 T3 出發大廳 3F 自助機（或連指定 Wi-Fi 用 VJW）刷護照取得綠燈再託運（單張收據連坐制）。⚠️ **退稅公司於羽田 T3 領現差異**：管制區內 `Self Tax Refund` 機台僅支援 **J-TaxRefund**（BicCamera／多慶屋／唐吉／UNIQLO）與 **JPrefund**（Alpen／澀谷 PARCO）等領現（約扣 1% 費＋百元零頭捨去）；**PIE VAT**（全機場無現金機：mont-bell / MIYASHITA PARK）與 **Global Blue**（羽田機台不支援、Cash JAPAN 不在羽田：大丸東京 / Yodobashi）在 **羽田無法領現**，務必於市區或當天用 App／網頁綁好低額度信用卡；BicCamera／多慶屋／唐吉線上退信用卡享 `0%` 手續費。伴手禮優先於 `TIAT` 預約享免稅再 95 折。

---

## 7. 標準四端同步作業流程 (Checklist)

每次收到新需求時，按下列步驟執行並全數核對：

1. ✅ **更新端點 1（Google Sheets）**：更新 `sync_google_sheets.py` → 通過雙表一致與禁止字眼驗證 → 寫入 `1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E` → 匯出 `.xlsx` 驗證 `D41 == 0`、`R32:R38` 全符合、`#FFFFFF` 純白與 `>= 12pt`。
2. ✅ **更新端點 2（Google Docs）**：更新 `generate_tokyo_route_map.py`（若路線/地名變動）＋ `sync_google_docs.py` → 同步 `1Jhe5JQnjOpyJPzxr92cugnfdNu6FwAicwsCQKFJeum8` → 確認單頁橫式 A4 不溢頁。
3. ✅ **更新端點 3（Google Drive / Sites）**：更新 `2027_tokyo_interactive_map.html` → 覆寫 Drive ID `13PXwUNpjzT5gKyAjCDpblKYlTVLhfF86`（並確認 Google Sites 內嵌）。
4. ✅ **更新端點 4（GitHub Repo ＋ GitHub Pages）**：先 `git pull --rebase origin main` → 視需要重建 `tools/build_real_routes.py` → 執行 `tools/generate_site.py` 產出新版 `index.html`（含離線 PWA 與手冊）→ commit 並 `git push origin main` 至 `https://github.com/SherlockOwlting/2027-tokyo-marathon-map.git` → 若有安裝 `gh` 可確認 Pages 建置為 `built`。
