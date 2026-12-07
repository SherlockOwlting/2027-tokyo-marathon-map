import json

ROUTES = json.load(open("/Users/sherlock/2027TOKYO/tools/routes_bundle.json", encoding="utf-8"))

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <title>2027 東京馬拉松五天四夜實軌互動行程地圖</title>
  <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" crossorigin="" />
  <style>
    :root {
      --bg: #f6f8fb;
      --card: #ffffff;
      --border: #d8dee6;
      --text: #111827;
      --muted: #4b5563;
      --d1: #0F2C59;
      --d2: #145A32;
      --d3: #8B1E24;
      --d4: #8A4300;
      --d5: #5B2C6F;
      --warn: #B91C1C;
      --in-color: #0284C7;
      --out-color: #EA580C;
      --link: #0B5394;
    }

    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }

    html, body {
      margin: 0;
      padding: 0;
      width: 100%;
      height: 100%;
      overflow: hidden;
      overscroll-behavior: none;
      background: var(--bg);
      color: var(--text);
      font-family: "PingFang TC", "Noto Sans TC", "Microsoft JhengHei", -apple-system, sans-serif;
    }

    .app {
      display: flex;
      flex-direction: column;
      width: 100%;
      height: 100dvh;
      overflow: hidden;
    }

    header {
      flex: none;
      background: #ffffff;
      border-bottom: 1.5px solid var(--border);
      padding: 8px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      z-index: 1000;
    }

    .title-group h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 800;
      color: var(--d1);
      line-height: 1.25;
    }

    .title-group p {
      margin: 2px 0 0;
      font-size: 11.5px;
      color: var(--muted);
    }

    .controls {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
    }

    .day-pill {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 5px 10px;
      border-radius: 999px;
      border: 2px solid var(--c);
      background: #ffffff;
      color: var(--c);
      font-size: 12.5px;
      font-weight: 700;
      cursor: pointer;
      transition: background 0.15s ease, color 0.15s ease;
      user-select: none;
      flex-shrink: 0;
    }

    .day-pill .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      border: 2px solid var(--c);
      background: #ffffff;
    }

    .day-pill.active {
      background: var(--c);
      color: #ffffff;
    }

    .day-pill.active .dot {
      background: #ffffff;
      border-color: #ffffff;
    }

    .action-btn {
      padding: 5px 9px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #ffffff;
      color: var(--text);
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      flex-shrink: 0;
    }

    .action-btn:hover { background: #eef2f6; }

    /* 桌面 3 欄排版 */
    .main-grid {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: 330px 1fr 330px;
      gap: 10px;
      padding: 10px;
      overflow: hidden;
      position: relative;
    }

    .mobile-cards-scroll { display: contents; }
    .splitter { display: none; }

    .side-col {
      display: flex;
      flex-direction: column;
      gap: 10px;
      overflow-y: auto;
      min-height: 0;
      padding-right: 2px;
    }

    .col-left { grid-column: 1; grid-row: 1; }
    .map-shell { grid-column: 2; grid-row: 1; }
    .col-right { grid-column: 3; grid-row: 1; }

    .day-card {
      background: var(--card);
      border: 1.5px solid var(--border);
      border-left: 5px solid var(--c);
      border-radius: 10px;
      padding: 10px 12px;
      cursor: pointer;
      transition: box-shadow 0.15s ease, border-color 0.15s ease;
      opacity: 1;
    }

    .day-card.active {
      border-color: var(--c);
      box-shadow: 0 3px 12px rgba(15, 44, 89, 0.12);
    }

    .day-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 6px;
      padding-bottom: 5px;
      border-bottom: 1px solid #e5e7eb;
    }

    .day-title {
      font-size: 14px;
      font-weight: 800;
      color: var(--c);
    }

    .status-badge {
      font-size: 11px;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      border: 1px solid var(--c);
      color: var(--c);
      background: #ffffff;
      white-space: nowrap;
      flex-shrink: 0;
    }

    .day-card.active .status-badge {
      background: var(--c);
      color: #ffffff;
    }

    /* 下方文字行程回復極簡風格：幾點 在哪裡 做什麼 */
    .item-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 5px;
    }

    .item-row {
      display: flex;
      align-items: baseline;
      gap: 7px;
      font-size: 12.8px;
      line-height: 1.44;
      padding: 4px 6px;
      border-radius: 6px;
      border: 1.5px solid transparent;
      transition: background 0.12s ease, border-color 0.12s ease;
    }

    .item-row:hover { background: #f1f5f9; }

    .item-row.focused {
      background: #eef6ff;
      border-color: var(--in-color);
    }

    .item-time {
      font-weight: 800;
      color: var(--c);
      flex-shrink: 0;
      font-variant-numeric: tabular-nums;
      min-width: 39px;
    }

    .item-name { font-weight: 700; color: #111827; }
    .item-desc { color: #374151; }
    .warn-tag { color: var(--warn); font-weight: 700; }

    /* 對話框內地點／路線超連結：護眼深鈷藍底線 */
    a.gmap-place {
      color: var(--link);
      font-weight: 800;
      text-decoration: underline;
      text-decoration-thickness: 1.5px;
      text-underline-offset: 2px;
      cursor: pointer;
    }

    a.gmap-place:hover { color: #063563; }

    a.gmap-route {
      color: var(--link);
      font-weight: 700;
      text-decoration: underline;
      text-decoration-thickness: 1.5px;
      text-underline-offset: 2px;
      cursor: pointer;
    }

    a.gmap-route:hover { color: #063563; }

    /* 地圖外框 */
    .map-shell {
      position: relative;
      background: #ffffff;
      border: 1.5px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      min-height: 160px;
    }

    #map { width: 100%; height: 100%; }
    .leaflet-tile-pane { filter: saturate(0.78) brightness(1.02); }

    .map-hint {
      position: absolute;
      top: 8px;
      left: 48px;
      right: 92px;
      margin: 0 auto;
      width: fit-content;
      max-width: calc(100% - 140px);
      background: rgba(255, 255, 255, 0.95);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--d1);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
      z-index: 500;
      pointer-events: none;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      text-align: center;
    }

    .map-tools {
      position: absolute;
      top: 8px;
      right: 8px;
      z-index: 600;
      display: flex;
      flex-direction: column;
      gap: 6px;
      align-items: flex-end;
    }

    .map-tool-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      padding: 6px 9px;
      border-radius: 8px;
      border: 1px solid #cbd5e1;
      background: rgba(255, 255, 255, 0.96);
      color: #0F2C59;
      font-size: 11.5px;
      font-weight: 800;
      cursor: pointer;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.16);
      white-space: nowrap;
      min-height: 30px;
    }

    .map-tool-btn:hover { background: #f1f5f9; }
    .map-tool-btn.active {
      background: #0F2C59;
      color: #ffffff;
      border-color: #0F2C59;
    }
    .map-tool-btn.gps-on {
      background: #1D4ED8;
      color: #ffffff;
      border-color: #1D4ED8;
    }
    .map-tool-btn.clear-focus {
      background: #FEF3C7;
      color: #92400E;
      border-color: #F59E0B;
      display: none;
    }
    .map-tool-btn.clear-focus.show { display: inline-flex; }

    .map-legend {
      position: absolute;
      bottom: 8px;
      left: 8px;
      background: rgba(255, 255, 255, 0.94);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 4px 8px;
      font-size: 11px;
      font-weight: 700;
      color: #1f2937;
      z-index: 500;
      pointer-events: none;
      box-shadow: 0 1px 5px rgba(0, 0, 0, 0.14);
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      align-items: center;
      max-width: calc(100% - 16px);
    }

    .lg-in { color: var(--in-color); font-weight: 800; }
    .lg-out { color: var(--out-color); font-weight: 800; }

    /* 詳細對話框看板：手機停靠於分隔線正下方（完全不蓋地圖／不壓縮地圖）、桌機停靠於中間地圖右下角 */
    .focus-dock {
      display: none;
      background: #ffffff;
      border: 1.5px solid #cbd5e1;
      border-radius: 10px;
      padding: 8px 11px;
      font-size: 12.5px;
      line-height: 1.44;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.12);
      z-index: 700;
    }

    .focus-dock.visible { display: block; }

    @media (min-width: 1081px) {
      .focus-dock {
        position: absolute;
        bottom: 20px;
        right: 365px;
        width: 345px;
        max-width: calc(100% - 730px);
        max-height: 48%;
        overflow-y: auto;
      }
    }

    .dock-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 4px;
    }

    .dock-role-hint {
      font-size: 11px;
      font-weight: 800;
      color: var(--d1);
    }

    .dock-close {
      flex: none;
      width: 22px;
      height: 22px;
      border-radius: 999px;
      border: 1px solid #cbd5e1;
      background: #f8fafc;
      color: #334155;
      font-size: 12px;
      font-weight: 800;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
    }

    .dock-step {
      padding: 4px 0;
    }

    .dock-step + .dock-step {
      border-top: 1px dashed #e2e8f0;
    }

    .dock-step.current {
      background: #f8fafc;
      margin: 2px -6px;
      padding: 5px 6px;
      border-radius: 6px;
      border-top: none;
    }

    .dock-line {
      font-size: 12.5px;
      line-height: 1.42;
      color: #111827;
    }

    .dock-time {
      font-weight: 800;
      font-variant-numeric: tabular-nums;
      margin-right: 4px;
    }

    .dock-time.in { color: var(--in-color); }
    .dock-time.cur { color: #0F2C59; }
    .dock-time.out { color: var(--out-color); }

    .dock-subline {
      margin-top: 1px;
      font-size: 12px;
      color: #374151;
      line-height: 1.4;
    }

    .custom-pin {
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      font-weight: 800;
      font-size: 11px;
      color: #ffffff;
      border: 2px solid #ffffff;
      box-shadow: 0 2px 6px rgba(0, 0, 0, 0.35);
    }

    .custom-pin.pin-selected {
      transform: scale(1.22);
      border: 3px solid #FEF08A;
      box-shadow: 0 0 0 3px rgba(2, 132, 199, 0.5), 0 3px 10px rgba(0, 0, 0, 0.45);
    }

    .hub-pin {
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      background: #0F2C59;
      color: #ffffff;
      font-size: 14px;
      font-weight: 800;
      border: 3px solid #ffffff;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.45);
    }

    /* 全螢幕放大模式 */
    .app.map-fullscreen .mobile-cards-scroll,
    .app.map-fullscreen .splitter,
    .app.map-fullscreen .col-left,
    .app.map-fullscreen .col-right {
      display: none !important;
    }

    .app.map-fullscreen .main-grid {
      display: flex !important;
      flex-direction: column !important;
      padding: 6px !important;
      gap: 6px !important;
    }

    .app.map-fullscreen .map-shell {
      flex: 1 1 auto !important;
      width: 100% !important;
      height: auto !important;
      min-height: 0 !important;
    }

    .app.map-fullscreen .focus-dock {
      position: static !important;
      width: 100% !important;
      max-width: 100% !important;
      max-height: 210px !important;
      overflow-y: auto !important;
      flex: none !important;
    }

    @media (max-width: 1080px) {
      header {
        padding: calc(6px + env(safe-area-inset-top)) 10px 7px;
        gap: 5px;
      }

      .title-group {
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
      }

      .title-group h1 { font-size: 14.5px; white-space: nowrap; }
      .title-group p { display: none; }

      .controls {
        width: 100%;
        flex-wrap: wrap;
        justify-content: flex-start;
        gap: 5px;
      }

      .day-pill { padding: 4px 8px; font-size: 11.5px; }
      .action-btn { padding: 4px 8px; font-size: 11.5px; }

      .main-grid {
        display: flex;
        flex-direction: column;
        gap: 0;
        padding: 6px 8px 0;
        flex: 1;
        min-height: 0;
        overflow: hidden;
      }

      .map-shell {
        flex: none;
        width: 100%;
        height: var(--map-h, 50dvh);
        min-height: 150px;
        border-radius: 10px;
      }

      .splitter {
        display: flex;
        flex: none;
        width: 100%;
        height: 20px;
        align-items: center;
        justify-content: center;
        cursor: ns-resize;
        touch-action: none;
        user-select: none;
        position: relative;
      }

      .splitter-grip {
        width: 54px;
        height: 5px;
        border-radius: 999px;
        background: #94a3b8;
        transition: background 0.15s ease, width 0.15s ease;
      }

      .splitter.dragging .splitter-grip {
        width: 84px;
        background: #0F2C59;
      }

      .splitter-hint {
        position: absolute;
        right: 6px;
        font-size: 10px;
        font-weight: 700;
        color: #64748b;
        pointer-events: none;
      }

      .focus-dock {
        flex: none;
        margin-bottom: 6px;
        max-height: 205px;
        overflow-y: auto;
      }

      .mobile-cards-scroll {
        display: flex;
        flex-direction: column;
        gap: 10px;
        flex: 1;
        min-height: 96px;
        overflow-y: auto;
        -webkit-overflow-scrolling: touch;
        overscroll-behavior: contain;
        padding: 0 0 calc(16px + env(safe-area-inset-bottom));
      }

      .side-col {
        overflow: visible;
        min-height: auto;
        padding-right: 0;
        flex: none;
      }
    }
  </style>
</head>
<body>
  <div class="app" id="appRoot">
    <header>
      <div class="title-group">
        <h1>2027 東京馬拉松實軌地圖</h1>
        <p>點下方極簡行程開啟詳細對話框；對話框內藍字底線可直接跳轉 Google Maps 地標與導航路線</p>
      </div>
      <div class="controls" id="controls">
        <button class="action-btn" id="btnAll" type="button">全顯</button>
        <button class="action-btn" id="btnClear" type="button">清除</button>
        <button class="action-btn" id="btnFit" type="button">置中</button>
      </div>
    </header>

    <main class="main-grid" id="mainGrid">
      <section class="map-shell" id="mapShell">
        <div class="map-hint" id="mapHint">地圖實軌顯示：D1</div>
        <div class="map-tools">
          <button class="map-tool-btn" id="btnFullscreen" type="button" aria-label="放大或還原地圖">⛶ 全螢幕</button>
          <button class="map-tool-btn" id="btnLocate" type="button" aria-label="取得目前裝置定位">◎ 定位</button>
          <button class="map-tool-btn clear-focus" id="btnClearFocus" type="button">✕ 恢復全天色</button>
        </div>
        <div class="map-legend" id="mapLegend">
          <span>━━ 鐵道／賽道</span>
          <span>┅ 徒步</span>
        </div>
        <div id="map"></div>
      </section>

      <div class="splitter" id="splitter" role="separator" aria-orientation="horizontal" aria-label="上下拖曳調整地圖與行程比例">
        <div class="splitter-grip"></div>
        <span class="splitter-hint">上下拖曳調比例</span>
      </div>

      <aside class="focus-dock" id="focusDock" aria-live="polite"></aside>

      <div class="mobile-cards-scroll" id="cardsScroll">
        <section class="side-col col-left" id="colLeft"></section>
        <section class="side-col col-right" id="colRight"></section>
      </div>
    </main>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
  <script>
    const HOTEL = {
      name: "淺草橋 Belmont Hotel",
      lat: 35.6974,
      lng: 139.7860,
      desc: "JR 總武線淺草橋東口 2 分、都營淺草線 A1 出口 3 分（直通羽田機場）",
      query: "Belmont Hotel Tokyo Asakusabashi"
    };

    const REAL_ROUTES = __ROUTES_JSON__;

    function gmapUrl(query) {
      return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`;
    }

    function gmapDirUrl(fromLat, fromLng, toLat, toLng, mode) {
      return `https://www.google.com/maps/dir/?api=1&origin=${fromLat},${fromLng}&destination=${toLat},${toLng}&travelmode=${mode || "transit"}`;
    }

    function pLink(label, query) {
      return `<a class="gmap-place" href="${gmapUrl(query)}" target="_blank" rel="noopener">${label}</a>`;
    }

    function rLink(label, fromLat, fromLng, toLat, toLng, mode) {
      return `<a class="gmap-route" href="${gmapDirUrl(fromLat, fromLng, toLat, toLng, mode)}" target="_blank" rel="noopener">${label}</a>`;
    }

    const ITINERARY = [
      {
        id: "D1",
        col: "left",
        short: "D1 3/4",
        title: "Day 1｜3/4(四) 入住・搶跑鞋・烤雞御徒町",
        color: "#0F2C59",
        stops: [
          {
            time: "13:00", name: "羽田機場 T3", query: "Haneda Airport Terminal 3",
            dockTitleHtml: pLink("羽田機場 T3", "Haneda Airport Terminal 3"),
            desc: "華航 CI 220 抵達",
            dockDescHtml: `華航 CI 220 抵達，入境前往${pLink("羽田單軌第3航廈站", "Haneda Airport Terminal 3 Station Tokyo Monorail")}`,
            lat: 35.5446, lng: 139.7676
          },
          {
            time: "13:40", name: "台場 EXPO・DiverCity", query: "Tokyo Big Sight DiverCity Tokyo Plaza",
            dockTitleHtml: `${pLink("台場 EXPO (Tokyo Big Sight)", "Tokyo Big Sight")}・${pLink("DiverCity", "DiverCity Tokyo Plaza")}`,
            desc: "馬拉松 EXPO 領物資、獨角獸鋼彈",
            dockDescHtml: `於 ${pLink("Tokyo Big Sight", "Tokyo Big Sight")} 領物資、順逛 ${pLink("DiverCity 獨角獸鋼彈", "Unicorn Gundam Statue DiverCity")}`,
            lat: 35.6298, lng: 139.7755
          },
          {
            time: "16:35", name: "淺草橋飯店入住", query: "Belmont Hotel Tokyo Asakusabashi",
            dockTitleHtml: pLink("淺草橋 Belmont Hotel 入住", "Belmont Hotel Tokyo Asakusabashi"),
            desc: "提早辦理入住放行李、輕裝出門",
            dockDescHtml: `辦理 ${pLink("Belmont Hotel", "Belmont Hotel Tokyo Asakusabashi")} 入住寄放行李、換輕裝出門`,
            lat: 35.6974, lng: 139.7860
          },
          {
            time: "17:05", name: "本鄉 STEP SPORTS", query: "STEP SPORTS TOKYO FLAGSHIP STORE 本郷",
            dockTitleHtml: pLink("本鄉 STEP SPORTS 東京旗艦店", "STEP SPORTS TOKYO FLAGSHIP STORE 本郷"),
            desc: "先搶跑鞋、Adizero 短褲與能量膠（免稅）",
            dockDescHtml: `搶購跑鞋、Adizero 短褲（KU8449 / IX8976）與能量膠（近${pLink("水道橋站", "Suidobashi Station")}）`,
            lat: 35.7042, lng: 139.7568
          },
          {
            time: "18:00", name: "上野 LA COCORICO", query: "LA COCORICO Ueno",
            dockTitleHtml: pLink("上野 LA COCORICO", "LA COCORICO Ueno"),
            desc: "預約法式旋轉香草烤雞、時蔬沙拉",
            dockDescHtml: `於${pLink("上野の森さくらテラス", "Ueno no Mori Sakura Terrace")}吃法式旋轉香草烤雞、時蔬沙拉`,
            lat: 35.7138, lng: 139.7773
          },
          {
            time: "19:05", name: "御徒町泳具藥妝商圈", query: "スポーツジュエン アメ横館 上野",
            dockTitleHtml: pLink("御徒町泳具藥妝商圈", "スポーツジュエン アメ横館 上野"),
            desc: "Sports Juen 泳具(19:30關)、OS Drug(19:45關)、mont-bell、UNIQLO、多慶屋",
            dockDescHtml: `依打烊順序逛 ${pLink("Sports Juen 泳具", "スポーツジュエン アメ横館 上野")}(19:30關)、${pLink("OS Drug", "OSドラッグ 上野店")}(19:45關)、${pLink("mont-bell 御徒町", "mont-bell 御徒町")}、${pLink("UNIQLO 吉池", "UNIQLO Okachimachi Yoshiike")}、${pLink("多慶屋", "多慶屋 御徒町")}`,
            lat: 35.7074, lng: 139.7747
          },
          {
            time: "20:40", name: "柳橋全家 → 20:50 返房", query: "ファミリーマート 台東柳橋一丁目店",
            dockTitleHtml: `${pLink("柳橋全家", "ファミリーマート 台東柳橋一丁目店")} → 20:50 返${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "飯店旁 77m 買隔日早餐",
            dockDescHtml: `${pLink("全家 台東柳橋一丁目店", "ファミリーマート 台東柳橋一丁目店")}（距飯店 77m）買隔日早餐後返房`,
            lat: 35.6971, lng: 139.7868
          }
        ]
      },
      {
        id: "D2",
        col: "left",
        short: "D2 3/5",
        title: "Day 2｜3/5(五) 淺草晴空塔・六本木雙館",
        color: "#145A32",
        stops: [
          {
            time: "08:30", name: "淺草寺・雷門・隅田公園", query: "Senso-ji Temple Asakusa",
            dockTitleHtml: `${pLink("淺草寺", "Senso-ji Temple Asakusa")}・${pLink("雷門", "Kaminarimon Gate")}・${pLink("隅田公園", "Sumida Park Asakusa")}`,
            desc: "參拜雷門與隅田公園早櫻",
            dockDescHtml: `參拜${pLink("淺草寺", "Senso-ji Temple Asakusa")}、${pLink("雷門", "Kaminarimon Gate")}與${pLink("隅田公園", "Sumida Park Asakusa")}早櫻`,
            lat: 35.7148, lng: 139.7967
          },
          {
            time: "09:40", name: "龜十銅鑼燒", query: "Kameju Asakusa",
            dockTitleHtml: pLink("龜十銅鑼燒", "Kameju Asakusa"),
            desc: "嚴守 10:00 開門第一梯次搶買", warn: true,
            dockDescHtml: `嚴守 10:00 開門第一梯次於${pLink("龜十", "Kameju Asakusa")}搶買（${pLink("雷門", "Kaminarimon Gate")}斜對面）`,
            lat: 35.7111, lng: 139.7960
          },
          {
            time: "10:55", name: "千房大阪燒 7F", query: "Chibo Tokyo Solamachi",
            dockTitleHtml: pLink("千房大阪燒（晴空塔城 7F）", "Chibo Tokyo Solamachi"),
            desc: "嚴守 11:00 開門第一波入座免排隊", warn: true,
            dockDescHtml: `嚴守 11:00 開門第一波於 ${pLink("千房 7F", "Chibo Tokyo Solamachi")} 入座免排隊`,
            lat: 35.7101, lng: 139.8107
          },
          {
            time: "12:15", name: "晴空塔展望台＆Solamachi", query: "Tokyo Skytree",
            dockTitleHtml: `${pLink("晴空塔展望台", "Tokyo Skytree")}＆${pLink("Solamachi", "Tokyo Solamachi")}`,
            desc: "350m+450m 全景、祇園辻利抹茶",
            dockDescHtml: `登${pLink("東京晴空塔", "Tokyo Skytree")}（350m+450m）、逛 ${pLink("Solamachi", "Tokyo Solamachi")} 與 6F ${pLink("祇園辻利抹茶", "祇園辻利 東京スカイツリータウン・ソラマチ店")}`,
            lat: 35.7101, lng: 139.8107
          },
          {
            time: "15:15", name: "國立新美術館", query: "The National Art Center Tokyo",
            dockTitleHtml: pLink("國立新美術館", "The National Art Center Tokyo"),
            desc: "晚餐前悠閒賞黑川紀章波浪玻璃帷幕",
            dockDescHtml: `自${pLink("乃木坂站", "Nogizaka Station")} 6 號出口直結進${pLink("國立新美術館", "The National Art Center Tokyo")}`,
            lat: 35.6653, lng: 139.7263
          },
          {
            time: "16:45", name: "だし茶漬け えん", query: "Dashi Chazuke En Roppongi Hills",
            dockTitleHtml: pLink("だし茶漬け えん（六本木之丘）", "Dashi Chazuke En Roppongi Hills"),
            desc: "早鳥離峰茶泡飯免排隊、熱湯暖胃",
            dockDescHtml: `於 ${pLink("North Tower B1", "Dashi Chazuke En Roppongi Hills")} 早鳥離峰吃高湯茶泡飯`,
            lat: 35.6612, lng: 139.7306
          },
          {
            time: "17:45", name: "六本木之丘＆森美術館 53F", query: "Mori Art Museum Roppongi Hills",
            dockTitleHtml: `${pLink("六本木之丘", "Roppongi Hills")}＆${pLink("森美術館 53F", "Mori Art Museum Roppongi Hills")}`,
            desc: "晚餐後賞現代藝術與東京鐵塔夜景",
            dockDescHtml: `逛${pLink("六本木之丘", "Roppongi Hills")}並登 ${pLink("森美術館 53F", "Mori Art Museum Roppongi Hills")} 賞現代藝術與東京鐵塔夜景`,
            lat: 35.6605, lng: 139.7292
          },
          {
            time: "20:10", name: "柳橋超市 → 20:35 返房", query: "マルエツ プチ 柳橋二丁目店",
            dockTitleHtml: `${pLink("柳橋マルエツ プチ超市", "マルエツ プチ 柳橋二丁目店")} → 20:35 返${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "マルエツ プチ買水果優格早休",
            dockDescHtml: `於${pLink("マルエツ プチ 柳橋二丁目店", "マルエツ プチ 柳橋二丁目店")}買水果優格後返飯店早休`,
            lat: 35.6980, lng: 139.7881
          }
        ]
      },
      {
        id: "D3",
        col: "right",
        short: "D3 3/6",
        title: "Day 3｜3/6(六) 競技場・賞梅・錯峰都廳",
        color: "#8B1E24",
        stops: [
          {
            time: "07:00", name: "皇居 5K 試跑／太太睡飽", query: "Imperial Palace Running Station Tokyo",
            dockTitleHtml: `${pLink("皇居外苑 & 跑者驛站", "Imperial Palace Running Station Tokyo")}／${pLink("太太飯店休息", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "跑者皇居試跑盥洗；太太飯店休息",
            dockDescHtml: `跑者赴${pLink("皇居 Raffine 驛站", "Imperial Palace Running Station Tokyo")}試跑 5K 盥洗；太太於${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}睡飽後赴外苑會合`,
            lat: 35.6852, lng: 139.7528
          },
          {
            time: "09:00", name: "外苑＆國立競技場導覽", query: "Japan National Stadium Tokyo",
            dockTitleHtml: `${pLink("明治神宮外苑", "Meiji Jingu Gaien Tokyo")}＆${pLink("國立競技場", "Japan National Stadium Tokyo")}`,
            desc: "事前預約分時段、09:15 前抵 Gate E 集合",
            dockDescHtml: `散步${pLink("外苑銀杏並木", "Meiji Jingu Gaien Tokyo")}，09:15 前抵 ${pLink("國立競技場 Gate E", "Japan National Stadium Tokyo")} 參加導覽`,
            lat: 35.6779, lng: 139.7145
          },
          {
            time: "11:20", name: "澀谷 Miraflores", query: "Miraflores Shibuya Sakuragaoka",
            dockTitleHtml: pLink("澀谷 Miraflores（櫻之丘）", "Miraflores Shibuya Sakuragaoka"),
            desc: "預約週六午間秘魯炭烤雞肉飯套餐",
            dockDescHtml: `預約於${pLink("Miraflores 澀谷櫻之丘", "Miraflores Shibuya Sakuragaoka")}吃秘魯炭烤雞肉飯（非油炸高蛋白）`,
            lat: 35.6562, lng: 139.7016
          },
          {
            time: "12:15", name: "澀谷 RADIO EVA・原宿運動三店", query: "RADIO EVA STORE Shibuya PARCO",
            dockTitleHtml: `${pLink("澀谷 RADIO EVA", "RADIO EVA STORE Shibuya PARCO")}・${pLink("原宿運動三店", "PUMA STORE HARAJUKU CAT STREET")}`,
            desc: "澀谷 PARCO 5F EVA 潮牌、宮下 adidas、Oakley、PUMA",
            dockDescHtml: `依序逛 ${pLink("澀谷 PARCO 5F RADIO EVA", "RADIO EVA STORE Shibuya PARCO")} → ${pLink("MIYASHITA PARK adidas 旗艦", "adidas Brand Flagship Store MIYASHITA PARK")} → ${pLink("Oakley Store 原宿", "OAKLEY STORE HARAJUKU")} → ${pLink("PUMA 原宿", "PUMA STORE HARAJUKU CAT STREET")}`,
            lat: 35.6620, lng: 139.6987
          },
          {
            time: "13:50", name: "羽根木公園賞梅", query: "Hanegi Park Setagaya",
            dockTitleHtml: pLink("羽根木公園賞梅", "Hanegi Park Setagaya"),
            desc: "梅ヶ丘站步 5 分，賞 650 棵紅白梅花海（免費）",
            dockDescHtml: `${pLink("梅ヶ丘站", "Umegaoka Station")}步 5 分抵${pLink("羽根木公園", "Hanegi Park Setagaya")}賞 650 棵紅白梅花海（免費）`,
            lat: 35.6578, lng: 139.6552
          },
          {
            time: "15:00", name: "東京新宿希爾頓活動", query: "Hilton Tokyo Nishi-Shinjuku",
            dockTitleHtml: pLink("東京新宿希爾頓", "Hilton Tokyo Nishi-Shinjuku"),
            desc: "嚴守 10:00–16:00 期間 1 小時跑前活動",
            dockDescHtml: `從${pLink("西新宿站", "Nishi-Shinjuku Station")} C8 出口直通${pLink("新宿希爾頓", "Hilton Tokyo Nishi-Shinjuku")}參加 10:00–16:00 跑前活動`,
            lat: 35.6924, lng: 139.6911
          },
          {
            time: "16:00", name: "東京都廳 45F（錯峰黃昏景）", query: "Tokyo Metropolitan Government Building Observatories",
            dockTitleHtml: pLink("東京都廳 45F 展望室", "Tokyo Metropolitan Government Building Observatories"),
            desc: "南＋北雙展望室同時開放，避開 18:00 大排長龍",
            dockDescHtml: `於${pLink("東京都廳第一本廳舍", "Tokyo Metropolitan Government Building Observatories")} 45F 賞錯峰黃昏夜景（免費）`,
            lat: 35.6896, lng: 139.6917
          },
          {
            time: "16:55", name: "三國一烏龍麵（西口店）", query: "三国一 西口店 新宿",
            dockTitleHtml: pLink("三國一烏龍麵（新宿西口店）", "三国一 西口店 新宿"),
            desc: "嚴守 17:00 晚間開門第一波・肝醣超補", warn: true,
            dockDescHtml: `嚴守 17:00 第一波於${pLink("三國一 西口店", "三国一 西口店 新宿")}吃熱烏龍麵高碳水超補`,
            lat: 35.6901, lng: 139.6976
          },
          {
            time: "17:50", name: "新宿 Alpen・adidas → 19:45 返房", query: "Alpen TOKYO Shinjuku",
            dockTitleHtml: `${pLink("新宿 Alpen TOKYO", "Alpen TOKYO Shinjuku")}・${pLink("adidas 新宿", "adidas Brand Core Store Shinjuku")} → 19:45 返${pLink("飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "飯後順逛 10 層旗艦館免排隊、返淺草橋早休",
            dockDescHtml: `逛 10 層 ${pLink("Alpen TOKYO", "Alpen TOKYO Shinjuku")} 與 ${pLink("adidas 新宿", "adidas Brand Core Store Shinjuku")}，搭 JR 返回${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            lat: 35.6908, lng: 139.7024
          }
        ]
      },
      {
        id: "D4",
        col: "right",
        short: "D4 3/7",
        title: "Day 4｜3/7(日) 東馬正賽・高輪・秋葉原上野",
        color: "#8A4300",
        stops: [
          {
            time: "07:00", name: "都廳起跑正賽／太太東京站大丸", query: "Tokyo Metropolitan Government Building",
            dockTitleHtml: `${pLink("都廳起跑正賽", "Tokyo Metropolitan Government Building")}／${pLink("東京車站大丸", "Daimaru Tokyo Department Store")}`,
            desc: "09:10 東馬開跑；太太逛一番街與大丸",
            dockDescHtml: `跑者赴${pLink("東京都廳", "Tokyo Metropolitan Government Building")}安檢整列 09:10 起跑；太太逛 ${pLink("Gift Palette", "Tokyo Station Tokyo Gift Palette")} 與${pLink("大丸東京", "Daimaru Tokyo Department Store")}`,
            lat: 35.6896, lng: 139.6917
          },
          {
            time: "12:45", name: "丸之內會合喝一保堂 → 午休", query: "Tokyo Station Gyoko-dori",
            dockTitleHtml: `${pLink("丸之內行幸通會合", "Tokyo Station Gyoko-dori")}・${pLink("一保堂", "一保堂茶舗 東京丸の内店")} → ${pLink("午休飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "行幸通終點會合、返飯店冰敷休 1 小時",
            dockDescHtml: `於${pLink("丸之內行幸通", "Tokyo Station Gyoko-dori")}會合拍衝線、喝${pLink("一保堂丸之內", "一保堂茶舗 東京丸の内店")}後返${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}冰敷`,
            lat: 35.6812, lng: 139.7671
          },
          {
            time: "15:35", name: "新橋 Y's Road 三鐵館", query: "Y's Road Shimbashi Triathlon",
            dockTitleHtml: pLink("新橋 Y's Road 三鐵館", "Y's Road Shimbashi Triathlon"),
            desc: "226 三鐵褲與北高長程車褲免稅",
            dockDescHtml: `於 ${pLink("Y's Road 新橋店", "Y's Road Shimbashi Triathlon")} 試穿 2XU / HUUB 三鐵褲與 Pearl Izumi 車褲（免稅）`,
            lat: 35.6664, lng: 139.7575
          },
          {
            time: "16:25", name: "NEWoMan 高輪 LUFTBAUM", query: "NEWoMan高輪 LUFTBAUM",
            dockTitleHtml: pLink("NEWoMan 高輪 LUFTBAUM", "NEWoMan高輪 LUFTBAUM"),
            desc: "免費 28F–29F 展望（若電梯排逾 15 分即停損略過）", warn: true,
            dockDescHtml: `${pLink("高輪ゲートウェイ站", "Takanawa Gateway Station")}旁免費 28–29F ${pLink("LUFTBAUM 展望", "NEWoMan高輪 LUFTBAUM")}（排隊逾 15 分即略過）`,
            lat: 35.6364, lng: 139.7401
          },
          {
            time: "17:15", name: "秋葉原 BicCamera・唐吉・Animate", query: "BicCamera AKIBA Akihabara",
            dockTitleHtml: `秋葉原 ${pLink("BicCamera", "BicCamera AKIBA Akihabara")}・${pLink("唐吉", "ドン・キホーテ 秋葉原店")}・${pLink("Animate", "アニメイト秋葉原")}`,
            desc: "Sony 鏡頭 0% 退稅費、EVA 模型與動漫",
            dockDescHtml: `依序逛 ${pLink("BicCamera AKIBA", "BicCamera AKIBA Akihabara")}（鏡頭 0% 退稅費）、${pLink("唐吉訶德秋葉原店", "ドン・キホーテ 秋葉原店")}、${pLink("Animate 秋葉原", "アニメイト秋葉原")}`,
            lat: 35.6984, lng: 139.7731
          },
          {
            time: "18:00", name: "上野 鳥光國（慶功宴）", query: "鳥光國 上野の森さくらテラス店",
            dockTitleHtml: pLink("上野 鳥光國（慶功宴）", "鳥光國 上野の森さくらテラス店"),
            desc: "預約 18:00 炭火燒鳥高蛋白慶功與時蔬",
            dockDescHtml: `於${pLink("鳥光國 上野の森さくらテラス店", "鳥光國 上野の森さくらテラス店")}享用預約 18:00 炭火燒鳥慶功`,
            lat: 35.7124, lng: 139.7745
          },
          {
            time: "19:35", name: "太太 20:20 返房／跑者淺草 ROCKZA", query: "Asakusa Rockza Theater",
            dockTitleHtml: `${pLink("太太 20:20 返飯店", "Belmont Hotel Tokyo Asakusabashi")}／${pLink("跑者淺草 ROCKZA", "Asakusa Rockza Theater")}`,
            desc: "跑者 20:00 提前 30 分排隊購票搶好位",
            dockDescHtml: `太太餐後返${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}；跑者赴${pLink("淺草 ROCKZA 劇場", "Asakusa Rockza Theater")} 20:00 排隊購票觀演（須帶實體護照）`,
            lat: 35.7135, lng: 139.7932
          }
        ]
      },
      {
        id: "D5",
        col: "right",
        short: "D5 3/8",
        title: "Day 5｜3/8(一) 羽田退稅・花山烏龍・返台",
        color: "#5B2C6F",
        stops: [
          {
            time: "09:30", name: "淺草橋退房直達羽田 T3", query: "Asakusabashi Station",
            dockTitleHtml: `${pLink("淺草橋站", "Asakusabashi Station")}退房直達${pLink("羽田 T3", "Haneda Airport Terminal 3")}`,
            desc: "都營淺草線直通京急快特 38 分免換車",
            dockDescHtml: `自${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}步至${pLink("都營淺草橋站 A1", "Asakusabashi Station")}直通京急快特往羽田`,
            lat: 35.6974, lng: 139.7860
          },
          {
            time: "10:15", name: "羽田 T3 3F 退稅機＆寄行李", query: "Haneda Airport Terminal 3",
            dockTitleHtml: pLink("羽田 T3 3F 退稅機＆寄行李", "Haneda Airport Terminal 3"),
            desc: "先刷自助退稅機取綠燈再托運",
            dockDescHtml: `於 ${pLink("羽田 T3 出發大廳 3F", "Haneda Airport Terminal 3")} 先刷自助退稅機取綠燈再暫寄／托運行李`,
            lat: 35.5446, lng: 139.7676
          },
          {
            time: "10:45", name: "五代目花山烏龍麵", query: "五代目 花山うどん 羽田エアポートガーデン店",
            dockTitleHtml: pLink("五代目花山烏龍麵（羽田機場花園 1F）", "五代目 花山うどん 羽田エアポートガーデン店"),
            desc: "嚴守 11:00 開門第一波・5cm 寬烏龍麵", warn: true,
            dockDescHtml: `走 T3 連通道進${pLink("羽田機場花園", "Haneda Airport Garden")} 1F 排 11:00 ${pLink("花山烏龍麵", "五代目 花山うどん 羽田エアポートガーデン店")}第一波`,
            lat: 35.5432, lng: 139.7644
          },
          {
            time: "11:45", name: "TIAT 95折免稅 → 14:15 返台", query: "Haneda Airport Terminal 3",
            dockTitleHtml: `${pLink("羽田 T3 TIAT 免稅店", "Haneda Airport Terminal 3")} → 14:15 返台`,
            desc: "事前預約提領 ROYCE' 與伴手禮，搭 CI 221",
            dockDescHtml: `過安檢至 ${pLink("TIAT CENTRAL", "Haneda Airport Terminal 3")} 領 95 折預訂免稅品與保冷袋裝 ROYCE'，搭 CI 221 返台`,
            lat: 35.5453, lng: 139.7685
          }
        ]
      }
    ];

    const focusDock = document.getElementById("focusDock");

    function renderFocusDock(mode, payload) {
      if (!mode) {
        focusDock.classList.remove("visible");
        focusDock.innerHTML = "";
        return;
      }

      if (mode === "hotel") {
        focusDock.innerHTML = `
          <div class="dock-top">
            <span class="dock-role-hint">★ 住宿基地</span>
            <button class="dock-close" id="btnCloseDock" type="button" aria-label="關閉看板">✕</button>
          </div>
          <div class="dock-step current">
            <div class="dock-line">${pLink(HOTEL.name, HOTEL.query)}</div>
            <div class="dock-subline">${HOTEL.desc}</div>
          </div>
        `;
      } else if (mode === "leg") {
        const { day, leg, segLabel } = payload;
        focusDock.innerHTML = `
          <div class="dock-top">
            <span class="dock-role-hint" style="color:${day.color};">${day.short}｜實軌路段資訊</span>
            <button class="dock-close" id="btnCloseDock" type="button" aria-label="關閉看板">✕</button>
          </div>
          <div class="dock-step">
            <div class="dock-line">${pLink(leg.fromName, leg.fromQuery)} → ${pLink(leg.toName, leg.toQuery)}</div>
            <div class="dock-subline">${rLink(segLabel + "（點此開啟導航路線）", leg.fromLat, leg.fromLng, leg.toLat, leg.toLng, leg.travelMode)}</div>
          </div>
        `;
      } else if (mode === "stop") {
        const { day, stop, idx } = payload;
        const legs = REAL_ROUTES[day.id] || [];
        const incoming = legs.find((l) => l.toIdx === idx);
        const outgoing = legs.find((l) => l.fromIdx === idx);

        let html = `
          <div class="dock-top">
            <span class="dock-role-hint" style="color:${day.color};">${day.short}｜站點詳細與來去程導航</span>
            <button class="dock-close" id="btnCloseDock" type="button" aria-label="關閉看板">✕</button>
          </div>
        `;

        if (incoming) {
          const fromTime = incoming.fromIdx >= 0 ? day.stops[incoming.fromIdx].time : "飯店出發";
          html += `
            <div class="dock-step">
              <div class="dock-line"><span class="dock-time in">● 來 ${fromTime}</span>${pLink(incoming.fromName, incoming.fromQuery)}</div>
              <div class="dock-subline">${rLink(incoming.summary, incoming.fromLat, incoming.fromLng, incoming.toLat, incoming.toLng, incoming.travelMode)}</div>
            </div>
          `;
        }

        html += `
          <div class="dock-step current">
            <div class="dock-line"><span class="dock-time cur">${stop.time} ${idx + 1}.</span>${stop.dockTitleHtml}</div>
            <div class="dock-subline">${stop.dockDescHtml}</div>
          </div>
        `;

        if (outgoing) {
          const toTime = (outgoing.toIdx >= 0 && outgoing.toIdx < day.stops.length) ? day.stops[outgoing.toIdx].time : "返房";
          html += `
            <div class="dock-step">
              <div class="dock-line"><span class="dock-time out">● 去 ${toTime}</span>${pLink(outgoing.toName, outgoing.toQuery)}</div>
              <div class="dock-subline">${rLink(outgoing.summary, outgoing.fromLat, outgoing.fromLng, outgoing.toLat, outgoing.toLng, outgoing.travelMode)}</div>
            </div>
          `;
        }

        focusDock.innerHTML = html;
      }

      focusDock.classList.add("visible");
      const closeBtn = document.getElementById("btnCloseDock");
      if (closeBtn) {
        closeBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          clearFocus(true);
        });
      }
    }

    const map = L.map("map", {
      zoomControl: true,
      dragging: true,
      tap: false
    }).setView([35.685, 139.752], 12);

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 19
    }).addTo(map);

    const hubIcon = L.divIcon({
      className: "",
      html: `<div class="hub-pin" style="width:28px;height:28px;">★</div>`,
      iconSize: [28, 28],
      iconAnchor: [14, 14]
    });

    const hotelMarker = L.marker([HOTEL.lat, HOTEL.lng], { icon: hubIcon, zIndexOffset: 900 }).addTo(map);
    hotelMarker.on("click", () => {
      renderFocusDock("hotel");
      setTimeout(() => map.invalidateSize({ animate: false }), 20);
    });

    const highlightLayer = L.layerGroup().addTo(map);
    const dayLayers = {};
    const activeDays = new Set(["D1"]);
    let focusedStop = null;

    ITINERARY.forEach((day) => {
      const group = L.layerGroup();
      const legs = REAL_ROUTES[day.id] || [];
      const boundsPts = [];
      const legObjs = [];

      legs.forEach((leg) => {
        const lines = [];
        leg.segments.forEach((seg) => {
          const isWalk = seg.kind === "walk";
          const isMarathon = seg.kind === "marathon";
          const poly = L.polyline(seg.pts, {
            color: day.color,
            weight: isMarathon ? 5.5 : (isWalk ? 3 : 4.5),
            opacity: isWalk ? 0.72 : 0.92,
            dashArray: isWalk ? "4, 6" : null
          });
          poly.on("click", (ev) => {
            L.DomEvent.stopPropagation(ev);
            renderFocusDock("leg", { day, leg, segLabel: seg.label });
            setTimeout(() => map.invalidateSize({ animate: false }), 20);
          });
          poly.addTo(group);
          lines.push({ poly, isWalk, isMarathon, seg });
          seg.pts.forEach((pt) => boundsPts.push(pt));
        });
        legObjs.push({ leg, lines });
      });

      const markers = [];
      day.stops.forEach((stop, idx) => {
        const icon = L.divIcon({
          className: "",
          html: `<div class="custom-pin" data-pin-id="${day.id}_${idx}" style="width:24px;height:24px;background:${day.color};">${idx + 1}</div>`,
          iconSize: [24, 24],
          iconAnchor: [12, 12]
        });
        const m = L.marker([stop.lat, stop.lng], { icon });
        m.on("click", () => {
          focusStop(day.id, idx, { fitView: true });
        });
        m.addTo(group);
        markers.push(m);
        boundsPts.push([stop.lat, stop.lng]);
      });

      dayLayers[day.id] = { group, legObjs, markers, boundsPts, day };
    });

    const controlsEl = document.getElementById("controls");
    const colLeft = document.getElementById("colLeft");
    const colRight = document.getElementById("colRight");
    const mapHint = document.getElementById("mapHint");
    const mapLegend = document.getElementById("mapLegend");
    const btnAll = document.getElementById("btnAll");
    const btnClearFocus = document.getElementById("btnClearFocus");

    ITINERARY.forEach((day) => {
      const pill = document.createElement("button");
      pill.type = "button";
      pill.className = "day-pill";
      pill.dataset.day = day.id;
      pill.style.setProperty("--c", day.color);
      pill.innerHTML = `<span class="dot"></span>${day.short}`;
      pill.addEventListener("click", () => toggleDay(day.id));
      controlsEl.insertBefore(pill, btnAll);

      const card = document.createElement("article");
      card.className = "day-card";
      card.dataset.day = day.id;
      card.style.setProperty("--c", day.color);

      // 下方行程卡片維持極簡「幾點＋在哪裡＋做什麼」呈現
      const listItems = day.stops.map((s, i) => `
        <li class="item-row" data-day="${day.id}" data-idx="${i}">
          <span class="item-time">${s.time}</span>
          <div>
            <span class="item-name">${i + 1}. ${s.name}</span>
            <span class="${s.warn ? "warn-tag" : "item-desc"}">（${s.desc}）</span>
          </div>
        </li>
      `).join("");

      card.innerHTML = `
        <div class="day-header">
          <div class="day-title">${day.title}</div>
          <span class="status-badge">點選顯示</span>
        </div>
        <ul class="item-list">${listItems}</ul>
      `;

      card.addEventListener("click", (e) => {
        const row = e.target.closest(".item-row");
        if (row) {
          e.stopPropagation();
          const dId = row.dataset.day;
          const idx = Number(row.dataset.idx);
          focusStop(dId, idx, { fitView: true });
          return;
        }
        toggleDay(day.id);
      });

      (day.col === "left" ? colLeft : colRight).appendChild(card);
    });

    function focusStop(dayId, idx, opts = {}) {
      if (!activeDays.has(dayId)) {
        activeDays.add(dayId);
      }
      focusedStop = { dayId, idx };
      const layerInfo = dayLayers[dayId];
      const stopObj = layerInfo.day.stops[idx];
      renderFocusDock("stop", { day: layerInfo.day, stop: stopObj, idx });
      renderState(false);

      requestAnimationFrame(() => {
        map.invalidateSize({ animate: false });
        if (opts.fitView) {
          const marker = layerInfo.markers[idx];
          const legs = (REAL_ROUTES[dayId] || []).filter((l) => l.toIdx === idx || l.fromIdx === idx);
          const pts = [[marker.getLatLng().lat, marker.getLatLng().lng]];
          legs.forEach((l) => l.segments.forEach((s) => pts.push(...s.pts)));
          if (pts.length > 2) {
            map.fitBounds(pts, { paddingTopLeft: [44, 42], paddingBottomRight: [90, 26], maxZoom: 14, animate: false });
          } else {
            map.setView(marker.getLatLng(), 14, { animate: false });
          }
        }
      });
    }

    function clearFocus(shouldFit = false) {
      focusedStop = null;
      renderFocusDock(null);
      renderState(false);
      requestAnimationFrame(() => {
        map.invalidateSize({ animate: false });
        if (shouldFit) fitActiveBounds();
      });
    }

    function toggleDay(dayId) {
      if (activeDays.has(dayId)) {
        activeDays.delete(dayId);
        if (focusedStop && focusedStop.dayId === dayId) {
          focusedStop = null;
          renderFocusDock(null);
        }
      } else {
        activeDays.add(dayId);
      }
      renderState(false);
      requestAnimationFrame(() => {
        map.invalidateSize({ animate: false });
        fitActiveBounds();
      });
    }

    function fitActiveBounds() {
      const pts = [[HOTEL.lat, HOTEL.lng]];
      activeDays.forEach((id) => {
        pts.push(...dayLayers[id].boundsPts);
      });
      if (pts.length > 1) {
        map.fitBounds(pts, { paddingTopLeft: [42, 42], paddingBottomRight: [86, 26], maxZoom: 14, animate: false });
      } else {
        map.setView([HOTEL.lat, HOTEL.lng], 12, { animate: false });
      }
    }

    function renderState(shouldFit) {
      highlightLayer.clearLayers();

      document.querySelectorAll(".item-row.focused").forEach((el) => el.classList.remove("focused"));
      document.querySelectorAll(".custom-pin.pin-selected").forEach((el) => el.classList.remove("pin-selected"));

      ITINERARY.forEach((day) => {
        const isOn = activeDays.has(day.id);
        const dl = dayLayers[day.id];
        if (isOn && !map.hasLayer(dl.group)) dl.group.addTo(map);
        if (!isOn && map.hasLayer(dl.group)) map.removeLayer(dl.group);

        const pill = document.querySelector(`.day-pill[data-day="${day.id}"]`);
        const card = document.querySelector(`.day-card[data-day="${day.id}"]`);
        const badge = card.querySelector(".status-badge");
        pill.classList.toggle("active", isOn);
        card.classList.toggle("active", isOn);
        badge.textContent = isOn ? "已顯示 ✓" : "點選顯示";

        const isFocusDay = focusedStop && focusedStop.dayId === day.id;
        dl.legObjs.forEach(({ leg, lines }) => {
          const isIncoming = isFocusDay && leg.toIdx === focusedStop.idx;
          const isOutgoing = isFocusDay && leg.fromIdx === focusedStop.idx;

          lines.forEach(({ poly, isWalk, isMarathon, seg }) => {
            if (!focusedStop) {
              poly.setStyle({
                color: day.color,
                weight: isMarathon ? 5.5 : (isWalk ? 3 : 4.5),
                opacity: isWalk ? 0.72 : 0.92
              });
            } else {
              poly.setStyle({
                color: day.color,
                weight: isMarathon ? 4 : 3,
                opacity: isFocusDay ? 0.24 : 0.14
              });
              if (isIncoming || isOutgoing) {
                const hiColor = isIncoming ? "#0284C7" : "#EA580C";
                L.polyline(seg.pts, {
                  color: "#ffffff",
                  weight: 9,
                  opacity: 0.94,
                  dashArray: isWalk ? "4, 6" : null,
                  interactive: false
                }).addTo(highlightLayer);
                const hiLine = L.polyline(seg.pts, {
                  color: hiColor,
                  weight: 5.5,
                  opacity: 1,
                  dashArray: isWalk ? "4, 6" : null
                });
                hiLine.on("click", (ev) => {
                  L.DomEvent.stopPropagation(ev);
                  renderFocusDock("leg", { day, leg, segLabel: seg.label });
                  setTimeout(() => map.invalidateSize({ animate: false }), 20);
                });
                hiLine.addTo(highlightLayer);
              }
            }
          });
        });
      });

      if (focusedStop) {
        const rowEl = document.querySelector(`.item-row[data-day="${focusedStop.dayId}"][data-idx="${focusedStop.idx}"]`);
        if (rowEl) rowEl.classList.add("focused");
        const pinEl = document.querySelector(`.custom-pin[data-pin-id="${focusedStop.dayId}_${focusedStop.idx}"]`);
        if (pinEl) pinEl.classList.add("pin-selected");
        const stopObj = dayLayers[focusedStop.dayId].day.stops[focusedStop.idx];
        mapHint.textContent = `${focusedStop.dayId} 第${focusedStop.idx + 1}站：${stopObj.name}`;
        btnClearFocus.classList.add("show");
        mapLegend.innerHTML = `<span class="lg-in">━━ 怎麼來</span><span class="lg-out">━━ 怎麼去</span><span style="color:#6b7280;">┅ 徒步</span>`;
      } else {
        btnClearFocus.classList.remove("show");
        mapLegend.innerHTML = `<span>━━ 鐵道／賽道</span><span>┅ 徒步接駁</span>`;
        if (activeDays.size === 0) {
          mapHint.textContent = "目前僅顯示住宿基地（點上方天數疊加實軌）";
        } else {
          const names = ITINERARY.filter((d) => activeDays.has(d.id)).map((d) => d.id).join("＋");
          mapHint.textContent = `地圖實軌顯示：${names}`;
        }
      }

      if (shouldFit) fitActiveBounds();
    }

    document.getElementById("btnAll").addEventListener("click", () => {
      focusedStop = null;
      renderFocusDock(null);
      ITINERARY.forEach((d) => activeDays.add(d.id));
      renderState(false);
      requestAnimationFrame(() => {
        map.invalidateSize({ animate: false });
        fitActiveBounds();
      });
    });

    document.getElementById("btnClear").addEventListener("click", () => {
      focusedStop = null;
      renderFocusDock(null);
      activeDays.clear();
      renderState(false);
      requestAnimationFrame(() => {
        map.invalidateSize({ animate: false });
        fitActiveBounds();
      });
    });

    document.getElementById("btnFit").addEventListener("click", () => {
      fitActiveBounds();
    });

    btnClearFocus.addEventListener("click", (e) => {
      e.stopPropagation();
      clearFocus(true);
    });

    map.on("click", () => {
      if (focusedStop) {
        clearFocus(false);
      } else if (focusDock.classList.contains("visible")) {
        renderFocusDock(null);
        map.invalidateSize({ animate: false });
      }
    });

    const appRoot = document.getElementById("appRoot");
    const btnFullscreen = document.getElementById("btnFullscreen");
    btnFullscreen.addEventListener("click", (e) => {
      e.stopPropagation();
      const isFs = appRoot.classList.toggle("map-fullscreen");
      btnFullscreen.classList.toggle("active", isFs);
      btnFullscreen.textContent = isFs ? "✕ 還原" : "⛶ 全螢幕";
      setTimeout(() => map.invalidateSize(), 60);
    });

    const btnLocate = document.getElementById("btnLocate");
    let gpsMarker = null;
    let gpsCircle = null;
    let gpsWatchId = null;

    function updateGpsDot(pos, shouldFly) {
      const { latitude, longitude, accuracy } = pos.coords;
      const ll = [latitude, longitude];
      if (!gpsCircle) {
        gpsCircle = L.circle(ll, {
          radius: accuracy,
          color: "#2563EB",
          weight: 1,
          fillColor: "#3B82F6",
          fillOpacity: 0.15
        }).addTo(map);
      } else {
        gpsCircle.setLatLng(ll).setRadius(accuracy);
      }
      if (!gpsMarker) {
        gpsMarker = L.circleMarker(ll, {
          radius: 8,
          color: "#ffffff",
          weight: 3,
          fillColor: "#2563EB",
          fillOpacity: 1
        }).addTo(map);
      } else {
        gpsMarker.setLatLng(ll);
      }
      btnLocate.classList.add("gps-on");
      btnLocate.textContent = "◎ 定位中";
      if (shouldFly) {
        map.flyTo(ll, Math.max(map.getZoom(), 15), { duration: 0.5 });
        mapHint.textContent = `已定位（誤差 ±${Math.round(accuracy)}m）`;
      }
    }

    btnLocate.addEventListener("click", (e) => {
      e.stopPropagation();
      if (!navigator.geolocation) {
        mapHint.textContent = "此瀏覽器不支援 GPS 定位";
        return;
      }
      btnLocate.textContent = "定位中…";
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          updateGpsDot(pos, true);
          if (gpsWatchId === null) {
            gpsWatchId = navigator.geolocation.watchPosition(
              (p) => updateGpsDot(p, false),
              () => {},
              { enableHighAccuracy: true, maximumAge: 10000 }
            );
          }
        },
        (err) => {
          btnLocate.classList.remove("gps-on");
          btnLocate.textContent = "◎ 定位";
          mapHint.textContent = err.code === 1 ? "請允許網站存取裝置位置" : "目前無法取得 GPS 定位";
        },
        { enableHighAccuracy: true, timeout: 10000, maximumAge: 15000 }
      );
    });

    const mainGrid = document.getElementById("mainGrid");
    const mapShell = document.getElementById("mapShell");
    const splitter = document.getElementById("splitter");
    let customMapRatio = 0.50;
    let rafResize = null;

    function applyMobileSplit() {
      if (window.innerWidth > 1080 || appRoot.classList.contains("map-fullscreen")) {
        map.invalidateSize();
        return;
      }
      const gridH = mainGrid.clientHeight - splitter.offsetHeight - 6;
      if (gridH > 260) {
        const targetH = Math.max(150, Math.min(gridH - 120, Math.round(gridH * customMapRatio)));
        mapShell.style.setProperty("--map-h", `${targetH}px`);
      }
      map.invalidateSize({ animate: false });
    }

    let dragging = false;
    let startY = 0;
    let startMapH = 0;

    splitter.addEventListener("pointerdown", (e) => {
      if (window.innerWidth > 1080) return;
      dragging = true;
      startY = e.clientY;
      startMapH = mapShell.getBoundingClientRect().height;
      splitter.classList.add("dragging");
      splitter.setPointerCapture(e.pointerId);
      e.preventDefault();
    });

    splitter.addEventListener("pointermove", (e) => {
      if (!dragging) return;
      const gridH = mainGrid.clientHeight - splitter.offsetHeight - 6;
      const nextH = Math.max(150, Math.min(gridH - 120, Math.round(startMapH + (e.clientY - startY))));
      customMapRatio = nextH / Math.max(1, gridH);
      mapShell.style.setProperty("--map-h", `${nextH}px`);
      if (!rafResize) {
        rafResize = requestAnimationFrame(() => {
          map.invalidateSize({ animate: false });
          rafResize = null;
        });
      }
    });

    function endDrag(e) {
      if (!dragging) return;
      dragging = false;
      splitter.classList.remove("dragging");
      try { splitter.releasePointerCapture(e.pointerId); } catch (_) {}
      map.invalidateSize({ animate: false });
    }

    splitter.addEventListener("pointerup", endDrag);
    splitter.addEventListener("pointercancel", endDrag);

    window.addEventListener("resize", () => applyMobileSplit());
    requestAnimationFrame(() => applyMobileSplit());
    renderState(true);
  </script>
</body>
</html>
"""

routes_json = json.dumps(ROUTES, ensure_ascii=False, separators=(",", ":"))
out = HTML_TEMPLATE.replace("__ROUTES_JSON__", routes_json)
open("/Users/sherlock/2027TOKYO/index.html", "w", encoding="utf-8").write(out)
print("Generated /Users/sherlock/2027TOKYO/index.html size=", len(out.encode("utf-8")), "bytes")
