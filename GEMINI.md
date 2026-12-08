# 2027 東京馬拉松專案工作區強制規範

在任何工作區（本機 Git 倉庫 `/Users/sherlock/2027TOKYO` 或 iCloud 同步資料夾 `~/Library/Mobile Documents/com~apple~CloudDocs/2027TOKYO`）接收行程、餐飲、採買、預算或地圖修改需求時，**必須強制遵守以下規則**：

1. **強制先讀規格書**：動手前先完整閱讀 [docs/SPEC.md](./docs/SPEC.md)，確認 4 個同步端點（3 個 Google 服務 ＋ GitHub）之檔案定位、分流邊界、省墨規定與離線網頁架構。
2. **四端同步輸出（禁止漏改單一端點）**：
   - **1. Google Sheets**（ID：`1tO1nGoNXGXjsc0_GDdnSm1aQlkwDh_9wEl3BjrX5S9E`）：透過 `sync_google_sheets.py` + `gsheets` CLI 同步 4 張工作表並匯出最新 `.xlsx`。`行程細流`（太太版）與 `行程細流(跑者版)` 除規格書明定之三處分流時段外，其餘共同列**必須 100% 絕對同步**。
   - **2. Google Docs**（ID：`1Jhe5JQnjOpyJPzxr92cugnfdNu6FwAicwsCQKFJeum8`）：透過 `generate_tokyo_route_map.py` + `sync_google_docs.py` + `gdocs` CLI 同步單頁橫式 A4 三欄精華版與直式省墨地圖，並驗證嚴格維持 1 頁。
   - **3. Google Drive / Google Sites**（Drive ID：`13PXwUNpjzT5gKyAjCDpblKYlTVLhfF86`｜網站：https://sites.google.com/view/2027-tokyo-marathon-map）：更新 `2027_tokyo_interactive_map.html` 並上傳覆寫 Drive 檔案（供 Google Sites 嵌入預覽）。
   - **4. GitHub Repository ＋ GitHub Pages**（Repo：`https://github.com/SherlockOwlting/2027-tokyo-marathon-map.git`｜網站：https://sherlockowlting.github.io/2027-tokyo-marathon-map/）：於任一工作區依序執行 `python3 tools/build_real_routes.py`（若點位或路段異動）→ `python3 tools/generate_site.py` 產生離線 PWA 版 `index.html`，commit 並 `git push origin main`。
3. **跨資料夾 Git 單一真實來源同步鐵律**：
   - 本專案已整併為**單一統一 Git 倉庫**（同時納入 Google 三端腳本／產出與 GitHub Pages PWA 原始碼），`/Users/sherlock/2027TOKYO` 與 iCloud 同步資料夾 `~/Library/Mobile Documents/com~apple~CloudDocs/2027TOKYO` **皆已連結並追蹤 `origin/main`**。
   - **開始作業前必先同步遠端**：動手前先執行 `git pull --rebase origin main`；修改後於工作區重編並執行 `git add -A && git commit -m "<說明>" && git push origin main`。
   - ❌ **嚴禁**使用 `git push --force`，亦**禁止**手動覆蓋 `index.html`、`sw.js`、`manifest.webmanifest`、`tools/*`（`index.html` 一律由 [tools/generate_site.py](./tools/generate_site.py) 重新生成）。
   - 於 iCloud 資料夾執行 Git 後，若暫存鬆散物件增多，建議執行 `git gc --prune=now` 減少 iCloud Drive 同步負擔；`gh` CLI 為選用查詢工具，未安裝時仍可直接正常 `git push origin main`。
4. **禁止保留更動敘述**：試算表與產出表格內僅保留最終定案結果，不得出現「移至、調來、原本、取代、實查、差異、改為」等修改歷程文字。
5. **極致省墨純白列印**：Google Sheets 四分頁背景一律為 `#FFFFFF`（零灰底、零黑底色塊），內文最低字級 `12pt`；Google Docs 亦維持純白底橫式 A4 單頁。
