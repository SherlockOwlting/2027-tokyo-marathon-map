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

    /* 桌面預設 3 欄；mobile-cards-scroll 在桌機為 transparent wrapper */
    .main-grid {
      flex: 1;
      min-height: 0;
      display: grid;
      grid-template-columns: 330px 1fr 330px;
      gap: 10px;
      padding: 10px;
      overflow: hidden;
    }

    .mobile-cards-scroll {
      display: contents;
    }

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
      padding: 10px 11px;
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
      margin-bottom: 7px;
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

    .item-list {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }

    .item-row {
      display: flex;
      align-items: flex-start;
      gap: 7px;
      font-size: 13px;
      line-height: 1.42;
      padding: 4px 6px;
      border-radius: 7px;
      background: #fafbfc;
    }

    .item-row:hover { background: #eff4fa; }

    .item-time {
      font-weight: 800;
      color: var(--c);
      flex-shrink: 0;
      font-variant-numeric: tabular-nums;
      min-width: 40px;
    }

    .item-body { flex: 1; min-width: 0; }
    .item-name { font-weight: 700; color: #111827; }
    .item-desc { color: #374151; }
    .warn-tag { color: var(--warn); font-weight: 700; }

    .transit-chip {
      display: inline-block;
      margin-top: 3px;
      padding: 1px 6px;
      border-radius: 4px;
      font-size: 11px;
      font-weight: 600;
      color: #0F2C59;
      background: #e9eff7;
    }

    .map-shell {
      position: relative;
      background: #ffffff;
      border: 1.5px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      min-height: 220px;
    }

    #map { width: 100%; height: 100%; }
    .leaflet-tile-pane { filter: saturate(0.78) brightness(1.02); }

    .map-hint {
      position: absolute;
      top: 8px;
      left: 50%;
      transform: translateX(-50%);
      background: rgba(255, 255, 255, 0.94);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 4px 11px;
      font-size: 11.5px;
      font-weight: 700;
      color: var(--d1);
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
      z-index: 500;
      pointer-events: none;
      max-width: calc(100% - 92px);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .map-legend {
      position: absolute;
      bottom: 8px;
      left: 8px;
      background: rgba(255, 255, 255, 0.92);
      border: 1px solid var(--border);
      border-radius: 6px;
      padding: 3px 8px;
      font-size: 11px;
      font-weight: 700;
      color: #1f2937;
      z-index: 500;
      pointer-events: none;
      box-shadow: 0 1px 4px rgba(0, 0, 0, 0.12);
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

    .popup-box { font-family: "PingFang TC", "Noto Sans TC", sans-serif; min-width: 190px; }
    .popup-day { font-size: 11px; font-weight: 700; margin-bottom: 2px; }
    .popup-title { font-size: 14px; font-weight: 700; color: #111827; margin-bottom: 4px; }
    .popup-desc { font-size: 12px; color: #374151; margin-bottom: 6px; line-height: 1.4; }
    .popup-link { display: inline-block; font-size: 12px; font-weight: 700; color: #0B5394; text-decoration: underline; }

    /* 手機 / 窄螢幕單層鎖定版面：固定控制列 + 固定大小地圖框 + 下方全區可滑動全部文字行程 */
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
      .title-group p {
        display: none;
      }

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
        gap: 8px;
        padding: 8px 8px 0;
        flex: 1;
        min-height: 0;
        overflow: hidden;
      }

      .map-shell {
        flex: none;
        width: 100%;
        height: clamp(210px, 35dvh, 290px);
        min-height: 210px;
        border-radius: 10px;
      }

      .mobile-cards-scroll {
        display: flex;
        flex-direction: column;
        gap: 10px;
        flex: 1;
        min-height: 0;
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
  <div class="app">
    <header>
      <div class="title-group">
        <h1>2027 東京馬拉松實軌地圖</h1>
        <p>住宿：淺草橋 Belmont ｜ 實線＝最快鐵道/賽道 ・ 虛線＝徒步</p>
      </div>
      <div class="controls" id="controls">
        <button class="action-btn" id="btnAll" type="button">全顯</button>
        <button class="action-btn" id="btnClear" type="button">清除</button>
        <button class="action-btn" id="btnFit" type="button">置中</button>
      </div>
    </header>

    <main class="main-grid">
      <section class="map-shell">
        <div class="map-hint" id="mapHint">已顯示：Day 1</div>
        <div class="map-legend">━━ 鐵道／賽道 &nbsp; ┅ 徒步接駁</div>
        <div id="map"></div>
      </section>

      <div class="mobile-cards-scroll" id="cardsScroll">
        <section class="side-col col-left" id="colLeft"></section>
        <section class="side-col col-right" id="colRight"></section>
      </div>
    </main>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
  <script>
    const HOTEL = {
      name: "淺草橋 Belmont Hotel（住宿基地）",
      lat: 35.6974,
      lng: 139.7860,
      desc: "JR 總武線淺草橋東口 2 分、都營淺草線 A1 出口 3 分（直通羽田機場）",
      query: "Belmont Hotel Tokyo Asakusabashi"
    };

    const REAL_ROUTES = __ROUTES_JSON__;

    const ITINERARY = [
      {
        id: "D1",
        col: "left",
        short: "D1 3/4",
        title: "Day 1｜3/4(四) 入住・搶跑鞋・烤雞御徒町",
        color: "#0F2C59",
        stops: [
          { time: "13:00", name: "羽田機場 T3", desc: "華航 CI 220 抵達", transit: "起點站", lat: 35.5446, lng: 139.7676, query: "Haneda Airport Terminal 3" },
          { time: "13:40", name: "台場 EXPO・DiverCity", desc: "馬拉松 EXPO 領物資、獨角獸鋼彈", transit: "東京單軌→天王洲アイル轉臨海線 (約31–35分)", lat: 35.6298, lng: 139.7755, query: "Tokyo Big Sight DiverCity Tokyo Plaza" },
          { time: "16:35", name: "淺草橋飯店入住", desc: "提早辦理入住放行李、輕裝出門", transit: "百合海鷗號過彩虹大橋→新橋轉都營淺草線 (約41–46分)", lat: 35.6974, lng: 139.7860, query: "Belmont Hotel Tokyo Asakusabashi" },
          { time: "17:05", name: "本鄉 STEP SPORTS", desc: "先搶跑鞋、Adizero 短褲與能量膠（免稅）", transit: "JR 中央・總武線直達水道橋 (車程7–8分)", lat: 35.7042, lng: 139.7568, query: "STEP SPORTS TOKYO FLAGSHIP STORE 本郷" },
          { time: "18:00", name: "上野 LA COCORICO", desc: "預約法式旋轉香草烤雞、時蔬沙拉", transit: "JR 總武線至秋葉原轉山手/京濱東北線至上野 (約15分)", lat: 35.7138, lng: 139.7773, query: "LA COCORICO Ueno" },
          { time: "19:05", name: "御徒町泳具藥妝商圈", desc: "Sports Juen 泳具(19:30關)、OS Drug(19:45關)、mont-bell、UNIQLO、多慶屋", transit: "阿美橫丁南下徒步 (約8分)", lat: 35.7074, lng: 139.7747, query: "スポーツジュエン アメ横館 上野" },
          { time: "20:40", name: "柳橋全家 → 20:50 返房", desc: "飯店旁 77m 買隔日早餐", transit: "JR 御徒町→秋葉原轉總武線至淺草橋 (約12分)", lat: 35.6971, lng: 139.7868, query: "ファミリーマート 台東柳橋一丁目店" }
        ]
      },
      {
        id: "D2",
        col: "left",
        short: "D2 3/5",
        title: "Day 2｜3/5(五) 淺草晴空塔・六本木雙館",
        color: "#145A32",
        stops: [
          { time: "08:30", name: "淺草寺・雷門・隅田公園", desc: "參拜雷門與隅田公園早櫻", transit: "都營淺草線直達淺草 (車程5分)", lat: 35.7148, lng: 139.7967, query: "Senso-ji Temple Asakusa" },
          { time: "09:40", name: "龜十銅鑼燒", desc: "嚴守 10:00 開門第一梯次搶買", warn: true, transit: "仲見世通徒步至雷門對面 (約4分)", lat: 35.7111, lng: 139.7960, query: "Kameju Asakusa" },
          { time: "10:55", name: "千房大阪燒 7F", desc: "嚴守 11:00 開門第一波入座免排隊", warn: true, transit: "徒步過吾妻橋直抵晴空塔 (約18分)", lat: 35.7101, lng: 139.8107, query: "Chibo Tokyo Solamachi" },
          { time: "12:15", name: "晴空塔展望台＆Solamachi", desc: "350m+450m 全景、祇園辻利抹茶", transit: "同棟直達", lat: 35.7101, lng: 139.8107, query: "Tokyo Skytree" },
          { time: "15:15", name: "國立新美術館", desc: "晚餐前悠閒賞黑川紀章波浪玻璃帷幕", transit: "押上半藏門線→表參道同月台轉千代田線→乃木坂直結 (約40–44分)", lat: 35.6653, lng: 139.7263, query: "The National Art Center Tokyo" },
          { time: "16:45", name: "だし茶漬け えん", desc: "早鳥離峰茶泡飯免排隊、熱湯暖胃", transit: "六本木街區徒步 (約8分)", lat: 35.6612, lng: 139.7306, query: "Dashi Chazuke En Roppongi Hills" },
          { time: "17:45", name: "六本木之丘＆森美術館 53F", desc: "晚餐後賞現代藝術與東京鐵塔夜景", transit: "六本木之丘連通道徒步 (約3分)", lat: 35.6605, lng: 139.7292, query: "Mori Art Museum Roppongi Hills" },
          { time: "20:10", name: "柳橋超市 → 20:35 返房", desc: "マルエツ プチ買水果優格早休", transit: "都營大江戶線→大門轉淺草線至淺草橋 (約23–25分)", lat: 35.6980, lng: 139.7881, query: "マルエツ プチ 柳橋二丁目店" }
        ]
      },
      {
        id: "D3",
        col: "right",
        short: "D3 3/6",
        title: "Day 3｜3/6(六) 競技場・賞梅・錯峰都廳",
        color: "#8B1E24",
        stops: [
          { time: "07:00", name: "皇居 5K 試跑／太太睡飽", desc: "跑者皇居試跑盥洗；太太飯店休息", transit: "淺草橋淺草線→日本橋/三越前轉半藏門線 (約20分)", lat: 35.6852, lng: 139.7528, query: "Imperial Palace Running Station Tokyo" },
          { time: "09:00", name: "外苑＆國立競技場導覽", desc: "事前預約分時段、09:15 前抵 Gate E 集合", transit: "半藏門線→青山一丁目轉大江戶線至國立競技場 (約15分)", lat: 35.6779, lng: 139.7145, query: "Japan National Stadium Tokyo" },
          { time: "11:20", name: "澀谷 Miraflores", desc: "預約週六午間秘魯炭烤雞肉飯套餐", transit: "大江戶線→青山一丁目轉半藏門線至澀谷 (約13–15分)", lat: 35.6562, lng: 139.7016, query: "Miraflores Shibuya Sakuragaoka" },
          { time: "12:15", name: "澀谷 RADIO EVA・原宿運動三店", desc: "澀谷 PARCO 5F EVA 潮牌、宮下 adidas、Oakley、PUMA", transit: "澀谷PARCO→宮下→Cat Street 串聯徒步 (約18分)", lat: 35.6620, lng: 139.6987, query: "RADIO EVA STORE Shibuya PARCO" },
          { time: "13:50", name: "羽根木公園賞梅", desc: "梅ヶ丘站步 5 分，賞 650 棵紅白梅花海（免費）", transit: "返澀谷搭京王井之頭線至東松原 (約18分)", lat: 35.6578, lng: 139.6552, query: "Hanegi Park Setagaya" },
          { time: "15:00", name: "東京新宿希爾頓活動", desc: "嚴守 10:00–16:00 期間 1 小時跑前活動", transit: "步行至梅ヶ丘搭小田急線→新宿走西口地下道 C8 (約22–25分)", lat: 35.6924, lng: 139.6911, query: "Hilton Tokyo Nishi-Shinjuku" },
          { time: "16:00", name: "東京都廳 45F（錯峰黃昏景）", desc: "南＋北雙展望室同時開放，避開 18:00 大排長龍", transit: "新宿中央公園旁徒步 (約5分)", lat: 35.6896, lng: 139.6917, query: "Tokyo Metropolitan Government Building Observatories" },
          { time: "16:55", name: "三國一烏龍麵（西口店）", desc: "嚴守 17:00 晚間開門第一波・肝醣超補", warn: true, transit: "中央通往新宿西口徒步 (約8分)", lat: 35.6901, lng: 139.6976, query: "三国一 西口店 新宿" },
          { time: "17:50", name: "新宿 Alpen・adidas → 19:45 返房", desc: "飯後順逛 10 層旗艦館免排隊、返淺草橋早休", transit: "穿過新宿東口徒步後搭 JR 總武線直達淺草橋 (車程22分)", lat: 35.6908, lng: 139.7024, query: "Alpen TOKYO Shinjuku" }
        ]
      },
      {
        id: "D4",
        col: "right",
        short: "D4 3/7",
        title: "Day 4｜3/7(日) 東馬正賽・高輪・秋葉原上野",
        color: "#8A4300",
        stops: [
          { time: "07:00", name: "都廳起跑正賽／太太東京站大丸", desc: "09:10 東馬開跑；太太逛一番街與大丸", transit: "淺草橋搭 JR 總武線直達新宿/都廳 (車程22分)", lat: 35.6896, lng: 139.6917, query: "Tokyo Metropolitan Government Building" },
          { time: "12:45", name: "丸之內會合喝一保堂 → 午休", desc: "行幸通終點會合、返飯店冰敷休 1 小時", transit: "東京馬拉松主賽道實線 → 會合後 JR 回淺草橋", lat: 35.6812, lng: 139.7671, query: "Tokyo Station Gyoko-dori" },
          { time: "15:35", name: "新橋 Y's Road 三鐵館", desc: "226 三鐵褲與北高長程車褲免稅", transit: "都營淺草線直達新橋 (車程11分)", lat: 35.6664, lng: 139.7575, query: "Y's Road Shimbashi Triathlon" },
          { time: "16:25", name: "NEWoMan 高輪 LUFTBAUM", desc: "免費 28F–29F 展望（若電梯排逾 15 分即停損略過）", warn: true, transit: "JR 山手／京濱東北線至高輪ゲートウェイ (車程7分)", lat: 35.6364, lng: 139.7401, query: "NEWoMan高輪 LUFTBAUM" },
          { time: "17:15", name: "秋葉原 BicCamera・唐吉・Animate", desc: "Sony 鏡頭 0% 退稅費、EVA 模型與動漫", transit: "JR 山手／京濱東北線直達秋葉原 (約15分)", lat: 35.6984, lng: 139.7731, query: "BicCamera AKIBA Akihabara" },
          { time: "18:00", name: "上野 鳥光國（慶功宴）", desc: "預約 18:00 炭火燒鳥高蛋白慶功與時蔬", transit: "JR 山手／京濱東北線至上野 (車程3分)", lat: 35.7124, lng: 139.7745, query: "鳥光國 上野の森さくらテラス店" },
          { time: "19:35", name: "太太 20:20 返房／跑者淺草 ROCKZA", desc: "跑者 20:00 提前 30 分排隊購票搶好位", transit: "跑者銀座線往田原町 / 散場淺草線返淺草橋", lat: 35.7135, lng: 139.7932, query: "Asakusa Rockza Theater" }
        ]
      },
      {
        id: "D5",
        col: "right",
        short: "D5 3/8",
        title: "Day 5｜3/8(一) 羽田退稅・花山烏龍・返台",
        color: "#5B2C6F",
        stops: [
          { time: "09:30", name: "淺草橋退房直達羽田 T3", desc: "都營淺草線直通京急快特 38 分免換車", transit: "淺草橋 A1 → 都營淺草線直通京急機場快特", lat: 35.6974, lng: 139.7860, query: "Asakusabashi Station" },
          { time: "10:15", name: "羽田 T3 3F 退稅機＆寄行李", desc: "先刷自助退稅機取綠燈再托運", transit: "羽田 T3 直達 (約38分免轉乘)", lat: 35.5446, lng: 139.7676, query: "Haneda Airport Terminal 3" },
          { time: "10:45", name: "五代目花山烏龍麵", desc: "嚴守 11:00 開門第一波・5cm 寬烏龍麵", warn: true, transit: "T3 室內連通道徒步至羽田機場花園 1F (約4分)", lat: 35.5432, lng: 139.7644, query: "五代目 花山うどん 羽田エアポートガーデン店" },
          { time: "11:45", name: "TIAT 95折免稅 → 14:15 返台", desc: "事前預約提領 ROYCE' 與伴手禮，搭 CI 221", transit: "返回 T3 管制區登機", lat: 35.5453, lng: 139.7685, query: "Haneda Airport Terminal 3" }
        ]
      }
    ];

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

    L.marker([HOTEL.lat, HOTEL.lng], { icon: hubIcon, zIndexOffset: 900 })
      .addTo(map)
      .bindPopup(makePopupHtml("住宿基地", "#0F2C59", HOTEL.name, HOTEL.desc, HOTEL.query));

    function makePopupHtml(dayLabel, color, title, desc, query) {
      const gmapUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`;
      return `
        <div class="popup-box">
          <div class="popup-day" style="color:${color};">${dayLabel}</div>
          <div class="popup-title">${title}</div>
          <div class="popup-desc">${desc}</div>
          <a class="popup-link" href="${gmapUrl}" target="_blank" rel="noopener">開啟 Google Maps</a>
        </div>
      `;
    }

    const dayLayers = {};
    const activeDays = new Set(["D1"]);

    ITINERARY.forEach((day) => {
      const group = L.layerGroup();
      const segs = REAL_ROUTES[day.id] || [];
      const boundsPts = [];

      segs.forEach((seg) => {
        const isWalk = seg.kind === "walk";
        const isMarathon = seg.kind === "marathon";
        L.polyline(seg.pts, {
          color: day.color,
          weight: isMarathon ? 5.5 : (isWalk ? 3 : 4.5),
          opacity: isWalk ? 0.72 : 0.92,
          dashArray: isWalk ? "4, 6" : null
        })
          .bindPopup(`
            <div class="popup-box">
              <div class="popup-day" style="color:${day.color};">${day.short}｜${isWalk ? "街道徒步" : (isMarathon ? "馬拉松賽道" : "最快鐵道")}</div>
              <div class="popup-title" style="font-size:13px;">${seg.label}</div>
            </div>
          `)
          .addTo(group);

        seg.pts.forEach((pt) => boundsPts.push(pt));
      });

      const markers = [];
      day.stops.forEach((stop, idx) => {
        const icon = L.divIcon({
          className: "",
          html: `<div class="custom-pin" style="width:24px;height:24px;background:${day.color};">${idx + 1}</div>`,
          iconSize: [24, 24],
          iconAnchor: [12, 12]
        });
        const fullDesc = `${stop.desc}<br><span style="color:#0F2C59;font-weight:700;">交通：${stop.transit}</span>`;
        const m = L.marker([stop.lat, stop.lng], { icon })
          .bindPopup(makePopupHtml(`${day.short}｜${stop.time}`, day.color, `${idx + 1}. ${stop.name}`, fullDesc, stop.query));
        m.addTo(group);
        markers.push(m);
        boundsPts.push([stop.lat, stop.lng]);
      });

      dayLayers[day.id] = { group, markers, boundsPts, day };
    });

    const controlsEl = document.getElementById("controls");
    const colLeft = document.getElementById("colLeft");
    const colRight = document.getElementById("colRight");
    const mapHint = document.getElementById("mapHint");
    const btnAll = document.getElementById("btnAll");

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

      const listItems = day.stops.map((s, i) => `
        <li class="item-row" data-day="${day.id}" data-idx="${i}">
          <span class="item-time">${s.time}</span>
          <div class="item-body">
            <div>
              <span class="item-name">${i + 1}. ${s.name}</span>
              <span class="${s.warn ? "warn-tag" : "item-desc"}">（${s.desc}）</span>
            </div>
            <div class="transit-chip">${s.transit}</div>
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

      // 上方控制或點擊卡片標題只切換地圖圖層，不影響下方文字顯示與捲動位置
      card.addEventListener("click", (e) => {
        const row = e.target.closest(".item-row");
        if (row) {
          e.stopPropagation();
          const dId = row.dataset.day;
          const idx = Number(row.dataset.idx);
          if (!activeDays.has(dId)) {
            activeDays.add(dId);
            renderState(false);
          }
          const marker = dayLayers[dId].markers[idx];
          map.flyTo(marker.getLatLng(), 14, { duration: 0.45 });
          marker.openPopup();
          return;
        }
        toggleDay(day.id);
      });

      (day.col === "left" ? colLeft : colRight).appendChild(card);
    });

    function toggleDay(dayId) {
      if (activeDays.has(dayId)) {
        activeDays.delete(dayId);
      } else {
        activeDays.add(dayId);
      }
      renderState(true);
    }

    function fitActiveBounds() {
      const pts = [[HOTEL.lat, HOTEL.lng]];
      activeDays.forEach((id) => {
        pts.push(...dayLayers[id].boundsPts);
      });
      if (pts.length > 1) {
        map.fitBounds(pts, { padding: [30, 30], maxZoom: 14 });
      } else {
        map.setView([HOTEL.lat, HOTEL.lng], 12);
      }
    }

    function renderState(shouldFit) {
      ITINERARY.forEach((day) => {
        const isOn = activeDays.has(day.id);
        const layer = dayLayers[day.id].group;
        if (isOn && !map.hasLayer(layer)) layer.addTo(map);
        if (!isOn && map.hasLayer(layer)) map.removeLayer(layer);

        const pill = document.querySelector(`.day-pill[data-day="${day.id}"]`);
        const card = document.querySelector(`.day-card[data-day="${day.id}"]`);
        const badge = card.querySelector(".status-badge");
        pill.classList.toggle("active", isOn);
        card.classList.toggle("active", isOn);
        badge.textContent = isOn ? "已顯示 ✓" : "點選顯示";
      });

      if (activeDays.size === 0) {
        mapHint.textContent = "目前僅顯示住宿基地（點上方天數疊加實軌）";
      } else {
        const names = ITINERARY.filter((d) => activeDays.has(d.id)).map((d) => d.id).join("＋");
        mapHint.textContent = `地圖實軌顯示：${names}`;
      }

      if (shouldFit) fitActiveBounds();
    }

    document.getElementById("btnAll").addEventListener("click", () => {
      ITINERARY.forEach((d) => activeDays.add(d.id));
      renderState(true);
    });

    document.getElementById("btnClear").addEventListener("click", () => {
      activeDays.clear();
      renderState(true);
    });

    document.getElementById("btnFit").addEventListener("click", () => {
      fitActiveBounds();
    });

    window.addEventListener("resize", () => map.invalidateSize());
    renderState(true);
  </script>
</body>
</html>
"""

routes_json = json.dumps(ROUTES, ensure_ascii=False, separators=(",", ":"))
out = HTML_TEMPLATE.replace("__ROUTES_JSON__", routes_json)
open("/Users/sherlock/2027TOKYO/index.html", "w", encoding="utf-8").write(out)
print("Generated /Users/sherlock/2027TOKYO/index.html size=", len(out.encode("utf-8")), "bytes")