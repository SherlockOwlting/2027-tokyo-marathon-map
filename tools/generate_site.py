"""Generate self-contained offline-capable 2027 Tokyo Marathon interactive itinerary map."""

import json
import os

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(TOOLS_DIR)

ROUTES = json.load(open(os.path.join(TOOLS_DIR, "routes_bundle.json"), encoding="utf-8"))
OFFLINE_BASE = json.load(open(os.path.join(TOOLS_DIR, "offline_basemap.json"), encoding="utf-8"))
LEAFLET_CSS = open(os.path.join(TOOLS_DIR, "vendor", "leaflet.inline.css"), encoding="utf-8").read()
LEAFLET_JS = open(os.path.join(TOOLS_DIR, "vendor", "leaflet.js"), encoding="utf-8").read().replace("</script>", "<\\/script>")

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="#0F2C59" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <title>2027 東京馬拉松五天四夜離線實軌地圖</title>
  <link rel="manifest" href="./manifest.webmanifest" />
  <link rel="apple-touch-icon" href="./icon-192.png" />
  <style>
__LEAFLET_CSS__
  </style>
  <style>
    :root {
      --bg: #f6f8fb;
      --card: #ffffff;
      --border: #d8dee6;
      --text: #111827;
      --muted: #4b5563;
      --d1: #1D4ED8;
      --d2: #15803D;
      --d3: #DC2626;
      --d4: #D97706;
      --d5: #7E22CE;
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

    .title-group {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }

    .title-text h1 {
      margin: 0;
      font-size: 16px;
      font-weight: 800;
      color: var(--d1);
      line-height: 1.25;
    }

    .title-text p {
      margin: 2px 0 0;
      font-size: 11.5px;
      color: var(--muted);
    }

    .top-utility-btns {
      display: flex;
      align-items: center;
      gap: 5px;
      flex-shrink: 0;
    }

    .util-btn {
      padding: 5px 9px;
      border-radius: 8px;
      border: 1.5px solid var(--d1);
      background: #f0f6ff;
      color: var(--d1);
      font-size: 11.5px;
      font-weight: 800;
      cursor: pointer;
      white-space: nowrap;
    }

    .util-btn:hover { background: #e0edff; }
    .util-btn.offline-ready {
      border-color: #145A32;
      background: #ecfdf5;
      color: #145A32;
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

    .day-pill .shape-slot {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex: none;
    }

    .day-pill.active {
      background: var(--c);
      color: #ffffff;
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
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 6px;
      padding-bottom: 5px;
      border-bottom: 1px solid #e5e7eb;
    }

    .day-title {
      display: inline-flex;
      align-items: flex-start;
      gap: 6px;
      font-size: 14px;
      line-height: 1.38;
      font-weight: 800;
      color: var(--c);
      min-width: 0;
    }

    .day-title-shape {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 14px;
      height: 1.38em;
      flex-shrink: 0;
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
      align-items: flex-start;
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

    .item-shape {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 18px;
      height: 1.44em;
      flex-shrink: 0;
    }

    .item-time {
      font-weight: 800;
      color: var(--c);
      flex-shrink: 0;
      font-variant-numeric: tabular-nums;
      min-width: 39px;
      line-height: 1.44;
    }

    .item-body {
      flex: 1;
      min-width: 0;
      line-height: 1.44;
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
      background: #f1f5f9;
      border: 1.5px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      min-height: 160px;
    }

    #map {
      width: 100%;
      height: 100%;
      background: #f1f5f9;
    }

    .leaflet-tile-pane { filter: saturate(0.78) brightness(1.02); }

    .offline-dist-label {
      font-size: 11px;
      font-weight: 700;
      color: #475569;
      background: rgba(255, 255, 255, 0.78);
      padding: 1px 4px;
      border-radius: 4px;
      white-space: nowrap;
      border: 1px solid #cbd5e1;
      pointer-events: none;
    }

    .offline-dist-label.sea {
      color: #1d4ed8;
      background: rgba(219, 234, 254, 0.85);
      border-color: #93c5fd;
    }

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
        width: 390px;
        max-width: calc(100% - 710px);
        max-height: 55%;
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

    .dock-top-actions {
      display: flex;
      align-items: center;
      gap: 5px;
    }

    .dock-mini-btn {
      padding: 2px 7px;
      border-radius: 999px;
      border: 1px solid #cbd5e1;
      background: #f8fafc;
      color: var(--d1);
      font-size: 10.5px;
      font-weight: 800;
      cursor: pointer;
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

    .dock-step { padding: 4px 0; }
    .dock-step + .dock-step { border-top: 1px dashed #e2e8f0; }

    .dock-step.current {
      background: #f8fafc;
      margin: 2px -6px;
      padding: 6px 8px;
      border-radius: 6px;
      border-top: none;
    }

    .dock-line {
      font-size: 12.5px;
      line-height: 1.44;
      color: #111827;
    }

    .dock-line.dock-current-head {
      display: flex;
      align-items: flex-start;
      gap: 6px;
    }

    .dock-shape {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 18px;
      height: 1.44em;
      flex-shrink: 0;
    }

    .dock-time {
      font-weight: 800;
      font-variant-numeric: tabular-nums;
      margin-right: 4px;
    }

    .dock-line.dock-current-head .dock-time {
      margin-right: 0;
      flex-shrink: 0;
      line-height: 1.44;
    }

    .dock-title-text {
      flex: 1;
      min-width: 0;
      line-height: 1.44;
    }

    .dock-time.in { color: var(--in-color); }
    .dock-time.cur { color: #0F2C59; }
    .dock-time.out { color: var(--out-color); }

    .dock-subline {
      margin-top: 2px;
      font-size: 12px;
      color: #374151;
      line-height: 1.45;
    }

    .dock-bullets {
      margin: 4px 0 0;
      padding-left: 16px;
      display: flex;
      flex-direction: column;
      gap: 3px;
    }

    .dock-bullets li { line-height: 1.42; }
    .dock-k { font-weight: 800; color: #0F2C59; }
    .dock-warn { font-weight: 800; color: #B91C1C; }

    .custom-pin {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.38));
    }

    .custom-pin.pin-selected {
      transform: scale(1.24);
      filter: drop-shadow(0 0 3px #FEF08A) drop-shadow(0 3px 8px rgba(2, 132, 199, 0.72));
    }

    .hub-pin {
      display: flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      background: #0F2C59;
      color: #FDE047;
      font-size: 14px;
      font-weight: 800;
      border: 3px solid #ffffff;
      box-shadow: 0 2px 8px rgba(0, 0, 0, 0.45);
    }

    /* 攻略／採購／退稅／離線手冊 Modal */
    .guide-modal {
      display: none;
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.55);
      z-index: 2000;
      padding: calc(10px + env(safe-area-inset-top)) 10px calc(10px + env(safe-area-inset-bottom));
      align-items: center;
      justify-content: center;
    }

    .guide-modal.open { display: flex; }

    .guide-sheet {
      width: 100%;
      max-width: 820px;
      max-height: 90dvh;
      background: #ffffff;
      border-radius: 14px;
      box-shadow: 0 18px 42px rgba(15, 23, 42, 0.35);
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }

    .guide-header {
      padding: 11px 14px;
      background: #0F2C59;
      color: #ffffff;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      flex: none;
    }

    .guide-header h2 {
      margin: 0;
      font-size: 15px;
      font-weight: 800;
    }

    .guide-close {
      padding: 4px 10px;
      border-radius: 999px;
      border: 1px solid rgba(255,255,255,0.45);
      background: rgba(255,255,255,0.14);
      color: #ffffff;
      font-size: 12px;
      font-weight: 800;
      cursor: pointer;
    }

    .guide-tabs {
      display: flex;
      gap: 6px;
      padding: 8px 12px;
      background: #f1f5f9;
      border-bottom: 1px solid var(--border);
      overflow-x: auto;
      flex: none;
    }

    .guide-tab {
      padding: 6px 11px;
      border-radius: 999px;
      border: 1.5px solid #cbd5e1;
      background: #ffffff;
      color: #334155;
      font-size: 12px;
      font-weight: 800;
      cursor: pointer;
      white-space: nowrap;
    }

    .guide-tab.active {
      background: #0F2C59;
      color: #ffffff;
      border-color: #0F2C59;
    }

    .guide-body {
      flex: 1;
      overflow-y: auto;
      -webkit-overflow-scrolling: touch;
      padding: 12px 14px 18px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      font-size: 13px;
      line-height: 1.5;
    }

    .g-card {
      border: 1.5px solid #e2e8f0;
      border-radius: 10px;
      padding: 10px 12px;
      background: #ffffff;
    }

    .g-card h3 {
      margin: 0 0 6px;
      font-size: 14px;
      font-weight: 800;
      color: #0F2C59;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .g-tag {
      font-size: 11px;
      font-weight: 800;
      padding: 2px 7px;
      border-radius: 999px;
      background: #eef2ff;
      color: #1e3a8a;
      white-space: nowrap;
    }

    .g-tag.warn { background: #fee2e2; color: #991b1b; }
    .g-tag.ok { background: #dcfce7; color: #166534; }

    .g-list {
      margin: 0;
      padding-left: 17px;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    .g-kv {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      align-items: stretch;
    }

    @media (max-width: 860px) {
      .g-kv { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }

    @media (max-width: 540px) {
      .g-kv { grid-template-columns: 1fr; }
    }

    .g-item-box {
      border: 1px solid #e2e8f0;
      border-left: 4px solid #0F2C59;
      border-radius: 8px;
      padding: 8px 10px;
      background: #fafcff;
      display: flex;
      flex-direction: column;
    }

    .g-item-box.g-item-wide {
      grid-column: span 2;
    }

    @media (max-width: 540px) {
      .g-item-box.g-item-wide { grid-column: auto; }
    }

    .g-item-head {
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 3px;
      margin-bottom: 5px;
    }

    .g-item-title {
      font-size: 13px;
      font-weight: 800;
      color: #0F2C59;
      line-height: 1.35;
      width: 100%;
    }

    .g-price {
      font-size: 11.5px;
      color: #145A32;
      font-weight: 800;
      background: #ecfdf5;
      padding: 2px 6px;
      border-radius: 5px;
      line-height: 1.35;
      white-space: normal;
    }

    .g-meta {
      font-size: 12px;
      color: #374151;
      line-height: 1.42;
    }

    .offline-panel {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .offline-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }

    .primary-btn {
      padding: 8px 14px;
      border-radius: 9px;
      border: none;
      background: #0F2C59;
      color: #ffffff;
      font-size: 13px;
      font-weight: 800;
      cursor: pointer;
    }

    .primary-btn:disabled { opacity: 0.6; cursor: wait; }

    .secondary-btn {
      padding: 8px 12px;
      border-radius: 9px;
      border: 1px solid #cbd5e1;
      background: #ffffff;
      color: #334155;
      font-size: 12.5px;
      font-weight: 700;
      cursor: pointer;
    }

    .progress-bar {
      width: 100%;
      height: 10px;
      border-radius: 999px;
      background: #e2e8f0;
      overflow: hidden;
    }

    .progress-fill {
      height: 100%;
      width: 0%;
      background: #145A32;
      transition: width 0.2s ease;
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
      max-height: 220px !important;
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
      }

      .title-text h1 { font-size: 14px; white-space: nowrap; }
      .title-text p { display: none; }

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
        max-height: 225px;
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
        <div class="title-text">
          <h1>2027 東京馬拉松實軌地圖</h1>
          <p>點下方行程開啟詳細攻略與導航；點右方「攻略手冊／離線快取」查閱採購退稅與離線安裝</p>
        </div>
        <div class="top-utility-btns">
          <button class="util-btn" id="btnOpenGuide" type="button">攻略手冊</button>
          <button class="util-btn" id="btnOpenOffline" type="button">離線圖磚</button>
        </div>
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

  <!-- 完整攻略／採購／退稅／離線管理手冊 -->
  <div class="guide-modal" id="guideModal" role="dialog" aria-modal="true" aria-labelledby="guideModalTitle">
    <div class="guide-sheet">
      <div class="guide-header">
        <h2 id="guideModalTitle">2027 東京馬拉松 隨身離線手冊</h2>
        <button class="guide-close" id="btnCloseGuide" type="button">✕ 關閉</button>
      </div>
      <div class="guide-tabs" id="guideTabs">
        <button class="guide-tab active" data-tab="shopping" type="button">採購與退稅</button>
        <button class="guide-tab" data-tab="dining" type="button">訂位・住宿・超商</button>
        <button class="guide-tab" data-tab="schedule" type="button">入境・分流・預算</button>
        <button class="guide-tab" data-tab="offline" type="button">離線運作與圖磚</button>
      </div>
      <div class="guide-body" id="guideBody"></div>
    </div>
  </div>

  <script>
__LEAFLET_JS__
  </script>
  <script>
    const HOTEL = {
      name: "淺草橋 Belmont Hotel Tokyo",
      lat: 35.6974,
      lng: 139.7860,
      addr: "〒111-0052 東京都台東区柳橋 1-2-8",
      desc: "JR 總武線淺草橋東口步 2 分（秋葉原 2 分／新宿 15 分）、都營淺草線 A1 步 3 分（直通羽田 T3 38 分）；入住 15:00 後／退房 11:00 前，24H 前台且退房後免費寄物",
      query: "Belmont Hotel Tokyo Asakusabashi"
    };

    const REAL_ROUTES = __ROUTES_JSON__;
    const OFFLINE_BASE = __OFFLINE_BASE_JSON__;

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

    function shapeSvg(shape, color, num = "", size = 26, strokeColor = "#ffffff", strokeW = 2.2) {
      let geom = "";
      let textY = 18.2;
      if (shape === "circle") {
        geom = `<circle cx="14" cy="14" r="11.5" fill="${color}" stroke="${strokeColor}" stroke-width="${strokeW}"/>`;
      } else if (shape === "square") {
        geom = `<rect x="3" y="3" width="22" height="22" rx="3" fill="${color}" stroke="${strokeColor}" stroke-width="${strokeW}"/>`;
      } else if (shape === "triangle") {
        geom = `<polygon points="14,1.5 26.5,24.8 1.5,24.8" fill="${color}" stroke="${strokeColor}" stroke-width="${strokeW}" stroke-linejoin="round"/>`;
        textY = 21.2;
      } else if (shape === "diamond") {
        geom = `<polygon points="14,1.2 26.8,14 14,26.8 1.2,14" fill="${color}" stroke="${strokeColor}" stroke-width="${strokeW}" stroke-linejoin="round"/>`;
        textY = 18.4;
      } else if (shape === "pentagon") {
        geom = `<polygon points="14,1.4 26.4,10.5 21.7,25.2 6.3,25.2 1.6,10.5" fill="${color}" stroke="${strokeColor}" stroke-width="${strokeW}" stroke-linejoin="round"/>`;
        textY = 19.0;
      }
      const label = num !== "" ? `<text x="14" y="${textY}" text-anchor="middle" font-size="12" font-weight="800" fill="#ffffff" font-family="PingFang TC, Noto Sans TC, sans-serif">${num}</text>` : "";
      return `<svg width="${size}" height="${size}" viewBox="0 0 28 28" aria-hidden="true" style="display:block;flex:none;">${geom}${label}</svg>`;
    }

    const ITINERARY = [
      {
        id: "D1",
        col: "left",
        short: "D1 3/4",
        title: "Day 1｜3/4(四) 入住・搶跑鞋・烤雞御徒町",
        color: "#1D4ED8",
        shape: "circle",
        stops: [
          {
            time: "13:00", name: "羽田機場 T3（華航 CI 220 著陸）", query: "Haneda Airport Terminal 3",
            dockTitleHtml: pLink("羽田機場第 3 航廈 T3", "Haneda Airport Terminal 3"),
            desc: "準時落地後預估約 40–50 分完成通關領行李至單軌",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">時程預估（13:00 準時落地）：</span>下機步行＋入境證照查驗（預備 Visit Japan Web QR 約 15–25 分）＋領托運行李＆電子海關（15–25 分，合計約 35–50 分）＋出 2F 入境大廳步至單軌閘口（2–3 分）→ 實務約 <strong>13:40–13:55</strong> 進單軌。</li>
              <li><span class="dock-k">買票／刷卡處：</span>出 2F 入境大廳直走到底即抵${pLink("東京單軌 羽田T3站 2F 閘口", "Haneda Airport Terminal 3 Station Tokyo Monorail")}。有 <strong>Apple Pay Suica</strong> 可直接感應進閘免買票；買實體卡／票可於閘口旁<strong>紅色「Welcome Suica 專用發賣機」</strong>（免 ¥500 押金、支援現金／信用卡）、藍色自動售票機或旁側 JR EAST 服務中心辦理。</li>
              <li><span class="dock-k">月台與轉乘關鍵：</span>過 2F 閘口上 <strong>3F「2番線（濱松町方向）」</strong>。<span class="dock-warn">⚠️ 勿搭「空港快速」（不停天王洲アイル）</span>，請搭<strong>「區間快速」或「普通」</strong>至${pLink("天王洲アイル站", "Tennozu Isle Station")}（14–17 分），由<strong>南口</strong>出閘步行 6–10 分（過平面路口，推大行李抓 10 分）進${pLink("臨海線天王洲アイル站", "Tennozu Isle Station Rinkai Line")} <strong>2番線（新木場方向）</strong>：1 站抵東京電訊港（IC ¥546 / 紙票 ¥550），2 站抵國際展示場（IC ¥660 / 紙票 ¥670）。</li>
            </ul>`,
            lat: 35.5446, lng: 139.7676
          },
          {
            time: "14:20", name: "台場 EXPO・DiverCity", query: "Tokyo Big Sight DiverCity Tokyo Plaza",
            dockTitleHtml: `${pLink("台場 EXPO (Tokyo Big Sight)", "Tokyo Big Sight")}・${pLink("DiverCity", "DiverCity Tokyo Plaza")}`,
            desc: "馬拉松 EXPO 領物資、2F 哆啦A夢未來百貨、獨角獸鋼彈（15:45 取行李出發）",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">行李與動線：</span>先將大行李暫寄${pLink("東京電訊港站大型置物櫃", "Tokyo Teleport Station")}（改札內外皆有）轉臨海線 1 站至${pLink("國際展示場站", "Kokusai-Tenjijo Station")}（步 3–7 分）進 ${pLink("Tokyo Big Sight 南展館", "Tokyo Big Sight")} 領物資（週四 10:00–21:00，領物資至 20:30；<strong>務必攜帶實體護照＋報到交換 QR</strong>）。</li>
              <li><span class="dock-k">順遊與撤離：</span>領完回${pLink("DiverCity", "DiverCity Tokyo Plaza")} 逛 ${pLink("2F 哆啦A夢未來百貨公司", "ドラえもん未来デパート ダイバーシティ東京 プラザ店")}（<strong>平日 11:00–20:00</strong>・2026/12 改裝新裝・東京唯一常設官方店；商場櫃檯若採 PIE VAT / Global Blue 羽田無法領現，須於 App 綁定信用卡）與 2F ${pLink("獨角獸鋼彈", "Unicorn Gundam Statue DiverCity")}／7F 鋼彈基地（鄰近另有有明 ${pLink("small worlds EVA 彈射台", "SMALL WORLDS TOKYO")}）。<strong>15:45 準時取行李</strong>步往${pLink("お台場海浜公園站", "Odaiba-kaihinkoen Station")}搭百合海鷗號赴飯店（約 ¥550）。</li>
              <li><span class="dock-k">計程車備案：</span>若逾 16:00 遇下班尖峰，可直接至 DiverCity 1F 排班站（挑 JPN TAXI 免迎車費，約 <strong>¥5,300–¥5,800</strong>）或以 <strong>GO / Uber</strong> 叫車（約 <strong>¥5,800–¥6,400</strong>，走首都高另加 ETC 約 ¥500–¥700），22–35 分直達飯店（出示地址：<code>東京都台東区柳橋1-2-8 ベルモントホテル</code>）。</li>
            </ul>`,
            lat: 35.6298, lng: 139.7755
          },
          {
            time: "16:35", name: "淺草橋飯店入住", query: "Belmont Hotel Tokyo Asakusabashi",
            dockTitleHtml: pLink("淺草橋 Belmont Hotel 入住", "Belmont Hotel Tokyo Asakusabashi"),
            desc: "辦理入住放置大行李與 EXPO 物資袋、輕裝出門",
            dockDescHtml: `16:35 抵 ${pLink("Belmont Hotel", "Belmont Hotel Tokyo Asakusabashi")}（15:00 後可辦入住），寄放大型行李與 EXPO 物資袋，換輕裝出發搶跑鞋（旁淺草橋站 JR 總武線直達水道橋僅 ¥150）。`,
            lat: 35.6974, lng: 139.7860
          },
          {
            time: "17:05", name: "本鄉 STEP SPORTS", query: "STEP SPORTS TOKYO FLAGSHIP STORE 本郷",
            dockTitleHtml: pLink("本鄉 STEP SPORTS 東京旗艦店", "STEP SPORTS TOKYO FLAGSHIP STORE 本郷"),
            desc: "搶競速跑鞋、Adizero 短褲與能量膠（先付含稅＋電子退稅）",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">交通營業：</span>${pLink("水道橋站", "Suidobashi Station")} A6 出口步 1 分，營業 11:00–20:00；抵日當晚搶黃金尺寸。</li>
              <li><span class="dock-k">採買鎖定：</span>競速跑鞋、日本版 Adizero 後腰 3 口袋短褲 <strong>KU8449（RUN EVO, ¥12,100）</strong>＆<strong>IX8976（コントロール, ¥15,400）</strong>、能量膠（預計賽中拆封食用不辦退稅，多餘液態膠返台須托運）。</li>
              <li><span class="dock-k">退稅優惠：</span>2026/11 新制結帳先付含稅價＋電子退稅登錄＋觀光客 5%–7% 折價券（看清收據系統 QR；僅 J-TaxRefund / JPrefund 可於羽田機台領現）。</li>
            </ul>`,
            lat: 35.7042, lng: 139.7568
          },
          {
            time: "18:00", name: "上野 LA COCORICO", query: "LA COCORICO Ueno",
            dockTitleHtml: pLink("上野 LA COCORICO", "LA COCORICO Ueno"),
            desc: "預約 18:00 法式旋轉香草烤雞、鮮魚排與時蔬沙拉",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">訂位策略：</span>位於${pLink("上野の森さくらテラス", "Ueno no Mori Sakura Terrace")}，透過「一休.com」或官網免費預約 18:00（2 位）。提醒：僅訂座（席のみ）可能收約 ¥410 桌費，建議直接點套餐更單純。</li>
              <li><span class="dock-k">必點餐費：</span>法式旋轉香草烤雞、香煎鮮魚排、主廚沙拉與溫烤時蔬（非油炸高蛋白，預估 ¥3,800/人・刷卡）。</li>
            </ul>`,
            lat: 35.7138, lng: 139.7773
          },
          {
            time: "19:05", name: "御徒町泳具藥妝＆Seria 上野丸井", query: "スポーツジュエン アメ横館 上野",
            dockTitleHtml: `${pLink("御徒町泳具藥妝商圈", "スポーツジュエン アメ横館 上野")}＆${pLink("Seria 上野丸井 7F", "Seria 上野マルイ店")}`,
            desc: "Sports Juen(19:30關)、OS Drug(19:45關)、Seria 上野丸井 7F(20:00關)、mont-bell、UNIQLO、多慶屋",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">衝刺順序 ①（最先關）：</span>${pLink("Sports Juen アメ横館", "スポーツジュエン アメ横館 上野")}（<strong>19:30 關</strong>，買日牌 arena / Mizuno / SWANS 免費 App 9 折＋免稅；旁 ${pLink("BENEX 館", "スポーツジュエン BENEX館 上野")} 3F 可看 Adizero）→ ${pLink("OS Drug 上野店", "OSドラッグ 上野店")}（<strong>19:45 關</strong>，現金含稅常比大店退稅便宜）。</li>
              <li><span class="dock-k">衝刺順序 ②（文具＋御徒町）：</span>${pLink("Seria 上野丸井 7F", "Seria 上野マルイ店")}（<strong>20:00 關</strong>，日本限定高質感 ¥110 文具手帳與收納，不退稅）→ ${pLink("mont-bell 御徒町", "mont-bell 御徒町")}（<strong>PIE VAT</strong> 約 2.5%–3%，<strong>羽田不可領現必用 App 綁卡</strong>）→ ${pLink("UNIQLO 吉池", "UNIQLO Okachimachi Yoshiike")}（21:00 關，J-TaxRefund 抽 1–10%）→ ${pLink("多慶屋 御徒町", "多慶屋 御徒町")}（22:00+，J-TaxRefund 5–7% 券＋<strong>線上退卡 0% 費</strong>，或至羽田機台領現）。20:30 搭 JR 回淺草橋（¥160）。</li>
            </ul>`,
            lat: 35.7074, lng: 139.7747
          },
          {
            time: "20:40", name: "柳橋全家 → 20:50 返房", query: "ファミリーマート 台東柳橋一丁目店",
            dockTitleHtml: `${pLink("柳橋全家", "ファミリーマート 台東柳橋一丁目店")} → 20:50 返${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "飯店旁 77m 買隔日早餐後早休",
            dockDescHtml: `${pLink("全家 台東柳橋一丁目店", "ファミリーマート 台東柳橋一丁目店")}（24H，距飯店僅 77m）買隔日早餐與飲品，20:50 前進房休息（四晚四家超商超市皆不同家）。`,
            lat: 35.6971, lng: 139.7868
          }
        ]
      },
      {
        id: "D2",
        col: "left",
        short: "D2 3/5",
        title: "Day 2｜3/5(五) 淺草晴空塔・六本木雙館",
        color: "#15803D",
        shape: "square",
        stops: [
          {
            time: "08:30", name: "淺草寺・雷門・隅田公園", query: "Senso-ji Temple Asakusa",
            dockTitleHtml: `${pLink("淺草寺", "Senso-ji Temple Asakusa")}・${pLink("雷門", "Kaminarimon Gate")}・${pLink("隅田公園", "Sumida Park Asakusa")}`,
            desc: "參拜雷門與隅田公園早櫻",
            dockDescHtml: `參拜${pLink("淺草寺", "Senso-ji Temple Asakusa")}、${pLink("雷門", "Kaminarimon Gate")}與${pLink("隅田公園", "Sumida Park Asakusa")}早櫻（香火預算 ¥500）。周邊備忘：寺後 ${pLink("壽壽喜園", "寿々喜園 浅草本店")}（11:00 開，7 階段最濃抹茶冰）、舟和芋羊羹、藥研堀七味粉。`,
            lat: 35.7148, lng: 139.7967
          },
          {
            time: "09:40", name: "龜十銅鑼燒", query: "Kameju Asakusa",
            dockTitleHtml: pLink("龜十銅鑼燒", "Kameju Asakusa"),
            desc: "嚴守 10:00 開門第一梯次搶買", warn: true,
            dockDescHtml: `位於${pLink("雷門", "Kaminarimon Gate")}斜對面的${pLink("龜十", "Kameju Asakusa")}無預約制，10:00 開門；09:40 卡位第一梯次約 10:10–10:20 買完（注意僅此一家、賞味期僅 3 天）。10:30 步行過吾妻橋往晴空塔（約 15–20 分）。`,
            lat: 35.7111, lng: 139.7960
          },
          {
            time: "10:55", name: "千房大阪燒 7F", query: "Chibo Tokyo Solamachi",
            dockTitleHtml: pLink("千房大阪燒（晴空塔城 7F）", "Chibo Tokyo Solamachi"),
            desc: "嚴守 11:00 開門第一波入座免排隊", warn: true,
            dockDescHtml: `10:55 抵 ${pLink("Solamachi 7F 千房", "Chibo Tokyo Solamachi")} 搶 11:00 開門第一波入座免預約。推薦雞肉起司／海鮮總匯大阪燒＋鐵板溫烤蔬菜拼盤（非油炸、高麗菜充足，約 ¥1,800/人・刷卡）。`,
            lat: 35.7101, lng: 139.8107
          },
          {
            time: "12:15", name: "晴空塔展望台＆Solamachi", query: "Tokyo Skytree",
            dockTitleHtml: `${pLink("晴空塔展望台", "Tokyo Skytree")}＆${pLink("Solamachi", "Tokyo Solamachi")}`,
            desc: "350m+450m 全景、東館 2F 橡子共和國、東館 3F 3COINS、1F NK、祇園辻利",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">登塔策略：</span>官網提前 30 天預購「日時指定券」（省 ¥500/人，套票約 ¥3,000–¥4,800），4F 掃 QR 免排購票直上 350m+450m（電梯預留 5–15 分）。</li>
              <li><span class="dock-k">Solamachi 垂直動線 (14:00–14:40)：</span>下塔由上往下逛 6F ${pLink("祇園辻利抹茶", "祇園辻利 東京スカイツリータウン・ソラマチ店")} → ${pLink("東館 3F 3COINS", "3COINS 東京ソラマチ店")}（¥330 日系文具）→ ${pLink("東館 2F 橡子共和國", "どんぐり共和国 東京スカイツリータウン・ソラマチ店")}（12 番地・宮崎駿吉卜力官方專賣，<strong>10:00–21:00・電子退稅</strong>；商場若屬 PIE VAT / Global Blue 羽田無法領現必綁卡）→ ${pLink("1F NATURAL KITCHEN &", "NATURAL KITCHEN 東京ソラマチ店")}（¥110 起鄉村雜貨），並順買晴空塔限定外盒（晴空戀巧、Tokyo Banana 限定盒、Sugar Butter Tree 聯名；常態伴手禮留 D5 羽田買免稅 95 折）。</li>
            </ul>`,
            lat: 35.7101, lng: 139.8107
          },
          {
            time: "15:15", name: "國立新美術館", query: "The National Art Center Tokyo",
            dockTitleHtml: pLink("國立新美術館", "The National Art Center Tokyo"),
            desc: "晚餐前悠閒賞黑川紀章波浪玻璃帷幕",
            dockDescHtml: `自${pLink("乃木坂站", "Nogizaka Station")} 6 號出口直結進${pLink("國立新美術館", "The National Art Center Tokyo")}（週五開至 20:00）。大廳與建築免費參觀（若看特展現場購票約 ¥1,800–¥2,200）。`,
            lat: 35.6653, lng: 139.7263
          },
          {
            time: "16:45", name: "だし茶漬け えん", query: "Dashi Chazuke En Roppongi Hills",
            dockTitleHtml: pLink("だし茶漬け えん（六本木之丘）", "Dashi Chazuke En Roppongi Hills"),
            desc: "早鳥離峰茶泡飯免排隊、熱湯暖胃",
            dockDescHtml: `自美術館步 12–15 分至 ${pLink("六本木之丘 North Tower B1", "Dashi Chazuke En Roppongi Hills")}，買食券免預約・16:45 離峰免排隊。點黃金高湯鯛魚或烤雞茶泡飯（大盛 280g 白飯＋免費續高湯＋蔬菜小鉢，約 ¥1,200/人・刷卡）。`,
            lat: 35.6612, lng: 139.7306
          },
          {
            time: "17:45", name: "六本木之丘＆森美術館 53F", query: "Mori Art Museum Roppongi Hills",
            dockTitleHtml: `${pLink("六本木之丘", "Roppongi Hills")}＆${pLink("森美術館 53F", "Mori Art Museum Roppongi Hills")}`,
            desc: "晚餐後賞現代藝術與東京鐵塔夜景",
            dockDescHtml: `晚餐後逛廣場大蜘蛛 Maman、毛利庭園與登 ${pLink("森美術館 53F", "Mori Art Museum Roppongi Hills")} 賞東京鐵塔夜景（週五開至 22:00；官網事前購「分時段指定券」免排隊，約 ¥2,500/人）。`,
            lat: 35.6605, lng: 139.7292
          },
          {
            time: "20:10", name: "柳橋超市 → 20:35 返房", query: "マルエツ プチ 柳橋二丁目店",
            dockTitleHtml: `${pLink("柳橋マルエツ プチ超市", "マルエツ プチ 柳橋二丁目店")} → 20:35 返${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "マルエツ プチ買水果優格早休",
            dockDescHtml: `${pLink("マルエツ プチ 柳橋二丁目店", "マルエツ プチ 柳橋二丁目店")}（08:00–22:00，第 2 晚生鮮超市）買水果優格宵夜，20:35 前步 3 分返飯店早休。`,
            lat: 35.6980, lng: 139.7881
          }
        ]
      },
      {
        id: "D3",
        col: "right",
        short: "D3 3/6",
        title: "Day 3｜3/6(六) 競技場・賞梅・錯峰都廳",
        color: "#DC2626",
        shape: "triangle",
        stops: [
          {
            time: "07:00", name: "皇居 5K 試跑／太太睡飽", query: "Imperial Palace Running Station Tokyo",
            dockTitleHtml: `${pLink("皇居外苑 & 跑者驛站", "Imperial Palace Running Station Tokyo")}／${pLink("太太飯店休息", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "跑者皇居試跑盥洗；太太飯店睡飽 08:30 出發",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">跑者：</span>07:00 出發赴${pLink("皇居 Raffine 驛站", "Imperial Palace Running Station Tokyo")}（¥1,000）試跑 5K 並於 08:35 前沖澡，搭半藏門線轉銀座線赴外苑前。</li>
              <li><span class="dock-k">太太：</span>於${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}睡飽吃早餐，08:30 搭淺草線至日本橋轉銀座線赴外苑前（¥210），09:00 會合。</li>
            </ul>`,
            lat: 35.6852, lng: 139.7528
          },
          {
            time: "09:00", name: "外苑＆國立競技場導覽", query: "Japan National Stadium Tokyo",
            dockTitleHtml: `${pLink("明治神宮外苑", "Meiji Jingu Gaien Tokyo")}＆${pLink("國立競技場", "Japan National Stadium Tokyo")}`,
            desc: "09:15 前 Gate E 集合・09:30 官方導覽",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">行程重點：</span>09:00 會合散步${pLink("外苑銀杏並木", "Meiji Jingu Gaien Tokyo")} → <span class="dock-warn">09:15 前須抵 ${pLink("國立競技場 Gate E", "Japan National Stadium Tokyo")} 報到（遲到禁入場）</span>，參加 09:30–11:00 MUFG 官方 90 分鐘導覽（官網預約週末成人 ¥3,500；備案：若無 09:30 場則 11:00 先用餐再參觀）。</li>
            </ul>`,
            lat: 35.6779, lng: 139.7145
          },
          {
            time: "11:20", name: "澀谷 Miraflores", query: "Miraflores Shibuya Sakuragaoka",
            dockTitleHtml: pLink("澀谷 Miraflores（櫻之丘）", "Miraflores Shibuya Sakuragaoka"),
            desc: "預約週六午間秘魯炭烤雞肉飯套餐（超補 1）",
            dockDescHtml: `賽前肝醣超補第 1 餐；透過「一休.com」或官網免費預約（2 位，保留確認信現場報姓名）。必點${pLink("Miraflores 澀谷櫻之丘", "Miraflores Shibuya Sakuragaoka")} 秘魯炭烤雞肉飯定食＋藜麥溫烤蔬菜（非油炸無生魚，週六午間套餐約 ¥1,400–¥2,000・刷卡）。`,
            lat: 35.6562, lng: 139.7016
          },
          {
            time: "12:15", name: "澀谷 RADIO EVA・原宿運動三店", query: "RADIO EVA STORE Shibuya PARCO",
            dockTitleHtml: `${pLink("澀谷 RADIO EVA", "RADIO EVA STORE Shibuya PARCO")}・${pLink("原宿運動三店", "PUMA STORE HARAJUKU CAT STREET")}`,
            desc: "PARCO EVA、宮下 adidas、Oakley、PUMA",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">① ${pLink("澀谷 PARCO 5F RADIO EVA", "RADIO EVA STORE Shibuya PARCO")}：</span>EVA 官方潮牌（PARCO 館內採 JPrefund，可線上退卡或羽田領現）。</li>
              <li><span class="dock-k">② ${pLink("MIYASHITA PARK adidas", "adidas Brand Flagship Store MIYASHITA PARK")}：</span>South 2F 走 <strong>PIE VAT（羽田無現金機，必用 App 綁卡）</strong>；找 Adizero <strong>KU8449 (¥12,100) / IX8976 (¥15,400)</strong>。</li>
              <li><span class="dock-k">③ ${pLink("Oakley Store 原宿", "OAKLEY STORE HARAJUKU")}：</span>看 Sutro / Radar EV / Sphaera（鎖定 <strong>Low Bridge Fit 亞洲版</strong>，約 ¥18,000–25,000）或 Meta Vanguard ¥96,580 起 / HSTN ¥77,220 起（台灣無保固且 AI 限區英文）。結帳問先付後退電子登錄（依收據退稅商操作）。</li>
              <li><span class="dock-k">④ ${pLink("原宿 PUMA", "PUMA STORE HARAJUKU CAT STREET")}：</span>Fast-R 頂級競速跑鞋（¥35,200 退稅 ¥32,000，離境須完整帶出備查；看清收據退稅商 QR）。</li>
            </ul>`,
            lat: 35.6620, lng: 139.6987
          },
          {
            time: "13:50", name: "羽根木公園賞梅", query: "Hanegi Park Setagaya",
            dockTitleHtml: pLink("羽根木公園賞梅", "Hanegi Park Setagaya"),
            desc: "賞 650 棵紅白梅花海（免費輕鬆散步）",
            dockDescHtml: `從${pLink("明治神宮前站", "Meiji-Jingumae Station")}搭千代田線直通小田急線 8 分直達${pLink("梅ヶ丘站", "Umegaoka Station")}免轉車（步 5 分進${pLink("羽根木公園", "Hanegi Park Setagaya")}，免費賞 650 棵紅白梅花海約 45 分不費腿力）。`,
            lat: 35.6578, lng: 139.6552
          },
          {
            time: "15:00", name: "東京新宿希爾頓活動", query: "Hilton Tokyo Nishi-Shinjuku",
            dockTitleHtml: pLink("東京新宿希爾頓", "Hilton Tokyo Nishi-Shinjuku"),
            desc: "嚴守 10:00–16:00 期間 1 小時跑前活動",
            dockDescHtml: `從${pLink("西新宿站", "Nishi-Shinjuku Station")} C8 出口直通（或由新宿西口接駁／步行）進入${pLink("新宿希爾頓", "Hilton Tokyo Nishi-Shinjuku")}參加 10:00–16:00 跑前活動，16:00 結束步行 3 分赴都廳。`,
            lat: 35.6924, lng: 139.6911
          },
          {
            time: "16:00", name: "東京都廳 45F（錯峰黃昏景）", query: "Tokyo Metropolitan Government Building Observatories",
            dockTitleHtml: pLink("東京都廳 45F 展望室", "Tokyo Metropolitan Government Building Observatories"),
            desc: "南＋北雙展望室同時開放，避開 18:00 排隊",
            dockDescHtml: `免費免預約（1F 安檢）。利用 <strong>16:00 南＋北雙展望室同開</strong>（北館 17:30 關）避開 18:00 後單館排隊，在${pLink("東京都廳第一本廳舍", "Tokyo Metropolitan Government Building Observatories")} 45F 賞黃昏景並實勘隔日起點動線。16:45 步 7 分往三國一。`,
            lat: 35.6896, lng: 139.6917
          },
          {
            time: "16:55", name: "三國一烏龍麵＆17:40 Map Camera", query: "三国一 西口店 新宿",
            dockTitleHtml: `${pLink("三國一烏龍麵（新宿西口店）", "三国一 西口店 新宿")}・17:40 ${pLink("Map Camera 本館", "マップカメラ 本館 新宿")}`,
            desc: "17:00 首波肝醣超補，17:40 步 1 分逛 Map Camera(19:00 關)", warn: true,
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">16:55 晚餐：</span>無預約名店（週六晚 17:00–21:00），抵${pLink("西新宿昭和大樓三國一", "三国一 西口店 新宿")}第一波入座；點手打清湯烏龍麵大盛＋沙拉烏龍／溫煮時蔬（約 ¥1,500/人・刷卡）。</li>
              <li><span class="dock-k">17:40–18:20 攝影：</span>餐畢步 1–2 分直入隔壁 ${pLink("Map Camera 本館", "マップカメラ 本館 新宿")}（<strong>11:00–19:00 準時關門</strong>）。提醒：官網標「ネット限定」者門市無現貨；退稅走外部系統會扣手續費（帶護照正本）。</li>
            </ul>`,
            lat: 35.6901, lng: 139.6976
          },
          {
            time: "18:25", name: "新宿 Alpen・KIDDY LAND・Seria → 20:15 返房", query: "Alpen TOKYO Shinjuku",
            dockTitleHtml: `${pLink("新宿 Alpen TOKYO", "Alpen TOKYO Shinjuku")}・${pLink("KIDDY LAND 新宿", "キデイランド 新宿店")}・${pLink("Seria 新宿丸井 Annex", "Seria 新宿マルイアネックス店")} → 20:15 返${pLink("飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "20:00 關 Seria、20:30 關 KIDDY LAND 新宿 1–4F、Alpen 旗艦館，20:15 早休",
            dockDescHtml: `由西口穿地下道步約 7 分赴東口先逛 ${pLink("Seria 新宿丸井 Annex 4F", "Seria 新宿マルイアネックス店")}（<strong>20:00 關</strong>，品項極齊的高質感 ¥110 文具雜貨），接著步 2 分赴 ${pLink("KIDDY LAND 新宿店", "キデイランド 新宿店")}（新宿オカダヤビル 1F–4F，<strong>10:30–20:30・支援免稅</strong>）與 10 層 ${pLink("Alpen TOKYO", "Alpen TOKYO Shinjuku")}（至 22:00，觀光 5% 券＋Smart Detax 約 2% 手續費；也可順看日本授權經銷 <strong>Omius 導熱頭帶＋20入 SF5</strong> 約 ¥40,700，須未拆封帶回台灣夏季用、冷卻塊易碎隨身登機；備選飯店附近 ${pLink("Run boys! Run girls!", "Run boys! Run girls! 日本橋馬喰町")}）、${pLink("adidas 新宿", "adidas Brand Core Store Shinjuku")}；若要買記憶卡且需中文店員與 0% 退稅手續費可順逛同區 ${pLink("BicCamera 新宿東口店", "BicCamera Shinjuku East Store")}（至 22:00）；搭 JR 總武線直達淺草橋（¥210），出 A1 至 ${pLink("まいばすけっと 淺草橋1丁目店", "まいばすけっと 浅草橋1丁目店")}（07:00–23:00）買明日早餐後 20:15 返房整裝。`,
            lat: 35.6908, lng: 139.7024
          }
        ]
      },
      {
        id: "D4",
        col: "right",
        short: "D4 3/7",
        title: "Day 4｜3/7(日) 東馬正賽・高輪・秋葉原上野",
        color: "#D97706",
        shape: "diamond",
        stops: [
          {
            time: "07:00", name: "都廳起跑正賽／太太東京站 KIDDY・3COINS・大丸", query: "Tokyo Metropolitan Government Building",
            dockTitleHtml: `${pLink("都廳起跑正賽", "Tokyo Metropolitan Government Building")}／${pLink("東京車站大丸", "Daimaru Tokyo Department Store")}・${pLink("KIDDY LAND 東京駅", "KIDDY LAND POP UP SHOP 東京駅店")}・${pLink("3COINS 八重洲", "3COINS ヤエチカ店")}`,
            desc: "08:30 寄物截止・09:10 開跑；太太逛一番街 KIDDY LAND、八重洲 3COINS 與大丸", warn: true,
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">跑者時間表：</span>06:00 完食低纖早餐＋配戴 Insta360 GO Ultra（12 分快充艙放腰包）＋帶透明寄物袋＋防寒舊衣；07:00 搭 JR 赴新宿（¥210）；07:40 進${pLink("都廳起點", "Tokyo Metropolitan Government Building")}安檢 → <span class="dock-warn">08:30 寄物截止（嚴禁逾時）</span> → <strong>08:45 起跑區關門</strong> → <strong>09:10 起跑（目標 Sub-330）</strong>。</li>
              <li><span class="dock-k">太太行程：</span>08:30 起床帶<strong>實體護照＋行動電源</strong>，09:10 出發（¥170）；09:30 ${pLink("Gift Palette", "Tokyo Station Tokyo Gift Palette")}（NEWYORK PERFECT CHEESE / Butter Butler）→ 10:00 一番街 B1 ${pLink("KIDDY LAND POP UP SHOP 東京駅店", "KIDDY LAND POP UP SHOP 東京駅店")}（10:00–20:30・支援一番街一括退稅，注意收據退稅商）＆ ${pLink("八重洲地下街 3COINS (ヤエチカ店)", "3COINS ヤエチカ店")} ＆ ${pLink("大丸東京", "Daimaru Tokyo Department Store")}（<strong>Global Blue 抽 2.3% 且羽田無法領現金，務必於 App/網頁綁定信用卡</strong>；常態伴手禮留 D5 羽田買）；用追蹤 App 掌握配速，12:30 至行幸通迎衝線。</li>
            </ul>`,
            lat: 35.6896, lng: 139.6917
          },
          {
            time: "12:45", name: "丸之內會合喝一保堂 → 午休", query: "Tokyo Station Gyoko-dori",
            dockTitleHtml: `${pLink("丸之內行幸通會合", "Tokyo Station Gyoko-dori")}・${pLink("一保堂", "一保堂茶舗 東京丸の内店")} → ${pLink("午休飯店", "Belmont Hotel Tokyo Asakusabashi")}`,
            desc: "終點會合、返飯店冰敷恢復 1 小時",
            dockDescHtml: `領完賽寄物於${pLink("丸之內行幸通", "Tokyo Station Gyoko-dori")}會合拍衝線，順喝${pLink("一保堂丸之內", "一保堂茶舗 東京丸の内店")}或${pLink("茶寮都路里", "茶寮都路里 大丸東京店")}（¥1,500），搭車回${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")} <strong>14:15–15:15 務必洗熱水澡＋抬腿冰敷 1 小時</strong>（防賽後 2–4H 鐵腿高峰）。`,
            lat: 35.6812, lng: 139.7671
          },
          {
            time: "15:35", name: "新橋 Y's Road 三鐵館", query: "Y's Road Shimbashi Triathlon",
            dockTitleHtml: pLink("新橋 Y's Road 三鐵館", "Y's Road Shimbashi Triathlon"),
            desc: "試穿 226 三鐵褲與北高長程車褲（先付含稅電子退稅＋折扣券）",
            dockDescHtml: `淺草線直達新橋（¥220），週日營業 11:00–19:00。於 ${pLink("Y's Road 新橋店", "Y's Road Shimbashi Triathlon")} 試穿比較：<strong>226 三鐵褲</strong>（2XU Aero 9" 約 ¥19,580 / HUUB 日本限定 Long Course 約 ¥14,300）＆<strong>北高神褲</strong>（PEARL iZUMi T230MEGA II 約 ¥15,400），結帳先付含稅價＋電子退稅＋觀光條碼 5%–8% 券（看清收據系統，若非 J-TaxRefund / JPrefund 須先綁卡）。`,
            lat: 35.6664, lng: 139.7575
          },
          {
            time: "16:25", name: "NEWoMan 高輪 LUFTBAUM", query: "NEWoMan高輪 LUFTBAUM",
            dockTitleHtml: pLink("NEWoMan 高輪 LUFTBAUM", "NEWoMan高輪 LUFTBAUM"),
            desc: "免費 28F–29F 展望（若排逾 15 分即停損略過）", warn: true,
            dockDescHtml: `${pLink("高輪ゲートウェイ站", "Takanawa Gateway Station")} 北改札直結，乘直達電梯登 North 棟 28–29F「翠之庭／山吹之庭」免費展望。<span class="dock-warn">⚠️ 停損規則：1F 電梯隊伍若目測超過 15 分鐘即果斷略過赴秋葉原</span>（或預約 28F 咖啡廳享優先通道）。`,
            lat: 35.6364, lng: 139.7401
          },
          {
            time: "17:15", name: "秋葉原 BicCamera・唐吉・Animate", query: "BicCamera AKIBA Akihabara",
            dockTitleHtml: `秋葉原 ${pLink("BicCamera", "BicCamera AKIBA Akihabara")}・${pLink("唐吉", "ドン・キホーテ 秋葉原店")}・${pLink("Animate", "アニメイト秋葉原")}`,
            desc: "攝影記憶卡/讀卡機比價、線上退信用卡 0% 費、EVA 模型與動漫",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">電器／攝影配件：</span>${pLink("BicCamera AKIBA", "BicCamera AKIBA Akihabara")} 選<strong>線上退回信用卡享 0% 手續費</strong>，可順看 <strong>Lexar GOLD 4.0 512GB (VPG400)</strong> 或 Nextorage（註：Sony 原廠純正配件多排除 7% 券且 <code>MRW-G3</code> 不支援 SD；高價記憶卡與相機請隨身登機）。</li>
              <li><span class="dock-k">藥妝／動漫：</span>${pLink("唐吉訶德秋葉原店", "ドン・キホーテ 秋葉原店")}（24H，8F AKB48 劇場，線上退信用卡 0% 費＋5/7% 動態券）、${pLink("Animate 秋葉原", "アニメイト秋葉原")}（柯南/EVA/烏薩奇；消耗品離境前嚴禁拆封）。</li>
            </ul>`,
            lat: 35.6984, lng: 139.7731
          },
          {
            time: "18:00", name: "上野 鳥光國（慶功宴）", query: "鳥光國 上野の森さくらテラス店",
            dockTitleHtml: pLink("上野 鳥光國（慶功宴）", "鳥光國 上野の森さくらテラス店"),
            desc: "預約 18:00 炭火燒鳥高蛋白慶功與時蔬",
            dockDescHtml: `JR 2 站抵上野不忍口步 1 分（¥150）；於${pLink("鳥光國 上野の森さくらテラス店", "鳥光國 上野の森さくらテラス店")}透過「HotPepper グルメ」或官網免費預約 18:00–18:15（2 位，勿約 19:00 以免趕不上 ROCKZA）。必點手打炭火燒鳥、釜飯、時蔬（非油炸，約 ¥3,800/人・刷卡）。`,
            lat: 35.7124, lng: 139.7745
          },
          {
            time: "19:35", name: "太太 20:20 返房／跑者淺草 ROCKZA", query: "Asakusa Rockza Theater",
            dockTitleHtml: `${pLink("太太 20:20 返飯店", "Belmont Hotel Tokyo Asakusabashi")}／${pLink("跑者淺草 ROCKZA", "Asakusa Rockza Theater")}`,
            desc: "跑者 20:00 排隊購票（帶實體護照・禁攝影）", warn: true,
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">太太：</span>19:35 餐畢搭 JR 返回淺草橋（¥160），於街角 ${pLink("7-11 台東柳橋1丁目店", "セブン-イレブン 台東柳橋1丁目店")}（150m）買補給後 20:20 前泡澡早休、整理退稅品。</li>
              <li><span class="dock-k">跑者：</span>19:35 搭銀座線往淺草（¥180），<strong>20:00 前現場排隊購票</strong>（¥6,000，僅現場售票；第 4 回 20:30–22:20 全程坐著觀演）。<span class="dock-warn">⚠️ 務必帶實體護照查驗 18 禁年齡，場內嚴禁任何攝影（含 AI 眼鏡）</span>！散場搭淺草線（¥180）22:50 抵 7-11 買宵夜返房。</li>
            </ul>`,
            lat: 35.7135, lng: 139.7932
          }
        ]
      },
      {
        id: "D5",
        col: "right",
        short: "D5 3/8",
        title: "Day 5｜3/8(一) 羽田退稅・花山烏龍・返台",
        color: "#7E22CE",
        shape: "pentagon",
        stops: [
          {
            time: "09:30", name: "淺草橋退房直達羽田 T3", query: "Asakusabashi Station",
            dockTitleHtml: `${pLink("淺草橋站", "Asakusabashi Station")}退房直達${pLink("羽田 T3", "Haneda Airport Terminal 3")}`,
            desc: "都營淺草線直通京急快特 38 分免換車",
            dockDescHtml: `11:00 前辦妥${pLink("淺草橋飯店", "Belmont Hotel Tokyo Asakusabashi")}退房，步至${pLink("都營淺草橋站 A1", "Asakusabashi Station")}搭直通京急機場快特 38 分直達羽田 T3（¥650，全程 45 分），早於華航開櫃 90 分抵機場。`,
            lat: 35.6974, lng: 139.7860
          },
          {
            time: "10:15", name: "羽田 T3 3F 退稅機＆寄行李", query: "Haneda Airport Terminal 3",
            dockTitleHtml: pLink("羽田 T3 3F 退稅機＆寄行李", "Haneda Airport Terminal 3"),
            desc: "必先刷自助退稅機取綠燈再去托運", warn: true,
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">① 先驗退稅（關鍵）：</span>十點離峰先至 ${pLink("羽田 T3 出發大廳 3F", "Haneda Airport Terminal 3")} 側邊退稅確認自助機（24H 約 13 台）或指定 Wi-Fi 連 VJW 刷護照取得<strong>綠燈</strong>（亮紅燈由旁人工海關查驗；<span class="dock-warn">未刷機先託運將喪失全額退稅資格</span>）。</li>
              <li><span class="dock-k">② 暫寄行李＆領現分流：</span>大行李暫寄 3F 寄物櫃（¥600–¥800）後輕鬆吃早午餐；進管制區僅 <strong>J-TaxRefund / JPrefund</strong> 可於「Self Tax Refund」機台領現，<strong>PIE VAT / Global Blue 羽田無法領現必先綁卡</strong>。</li>
            </ul>`,
            lat: 35.5446, lng: 139.7676
          },
          {
            time: "10:45", name: "五代目花山烏龍麵", query: "五代目 花山うどん 羽田エアポートガーデン店",
            dockTitleHtml: pLink("五代目花山烏龍麵（羽田機場花園 1F）", "五代目 花山うどん 羽田エアポートガーデン店"),
            desc: "嚴守 11:00 開門第一波・5cm 寬烏龍麵",
            dockDescHtml: `走 T3 室內連通道約 4 分進${pLink("羽田機場花園", "Haneda Airport Garden")} 1F 排 11:00 ${pLink("花山烏龍麵", "五代目 花山うどん 羽田エアポートガーデン店")} 第一波（QR 點餐 10–15 分上菜，5cm 寬鬼ひも川烏龍麵／上州麥豚約 ¥1,300–¥1,800）。備案：10:15 想直吃可選 4F「つるとんたん」（06:00開），想吃和牛選 4F「人形町今半」（11:00開）。`,
            lat: 35.5432, lng: 139.7644
          },
          {
            time: "11:45", name: "TIAT 95折免稅 → 14:15 返台", query: "Haneda Airport Terminal 3",
            dockTitleHtml: `${pLink("羽田 T3 TIAT 免稅店", "Haneda Airport Terminal 3")} → 14:15 返台`,
            desc: "11:45 華航 L 櫃託運・TIAT 提貨與保冷袋規則",
            dockDescHtml: `<ul class="dock-bullets">
              <li><span class="dock-k">託運與免稅 95 折：</span>11:45 至華航 L 櫃檯託運、過安檢正前方 <strong>TIAT DUTY FREE CENTRAL (24H)</strong> 提貨（起飛前 14 天–24H 前於 <a class="gmap-route" href="https://duty-free-japan.jp/haneda/jp/" target="_blank" rel="noopener">TIAT 事前預約官網</a> 預約享 <strong>免稅再 95 折＋0 手續費＋免排 3F 機台</strong>）；兩翼專賣買 N.Y.C.SAND / YOKU MOKU / NEWYORK PERFECT CHEESE，14:15 搭 CI 221 返松山。</li>
              <li><span class="dock-k">ROYCE' 保冷袋規則：</span>可<strong>「自帶空保冷袋」</strong>過安檢，但<strong>保冷劑／冰磚禁止過隨身安檢</strong>，須於安檢後免稅店購／領保冷劑再直接上機。</li>
            </ul>`,
            lat: 35.5453, lng: 139.7685
          }
        ]
      }
    ];

    // 依內容高度由短至長分列排序，使同列三張卡片高度齊平、減少空白浪費
    const SHOPPING_ITEMS = [
      // Row 1：精簡短卡（3 張等高）
      { item: "mont-bell 輕量防風外套／雨衣", price: "¥13,200 → 退稅 ¥12,000", time: "D1 3/4 19:45–20:30",
        shops: pLink("mont-bell 御徒町", "mont-bell 御徒町"),
        note: "僅部分門市可退且走 PIE VAT（扣 2.5%–3%，羽田無現金機必用 App 綁卡），主要靠日本低訂價；離境須完整帶出備查。" },
      { item: "STEP SPORTS 能量膠・鹽錠・BCAA", price: "約 ¥3,000（賽用不退稅）", time: "D1 3/4 17:05–17:45",
        shops: pLink("本鄉 STEP SPORTS", "STEP SPORTS TOKYO FLAGSHIP STORE 本郷"),
        note: "正賽期間即拆封食用故直接結含稅價不退稅；未用完之液態能量膠返台須放托運行李。" },
      { item: "祇園辻利抹茶捲＆晴空塔限定點心", price: "含稅約 ¥2,200（一般直購）", time: "D2 3/5 14:00–14:40",
        shops: pLink("東京晴空塔 Solamachi", "Tokyo Solamachi"),
        note: "未滿免稅門檻直接含稅買，專買晴空塔限定外盒款（晴空戀巧、Tokyo Banana 限定、6F 祇園辻利）。" },
      // Row 2：中短卡（3 張等高）
      { item: "UNIQLO 超極暖發熱衣＆防風衣", price: "¥8,800 → 退稅 ¥8,000", time: "D1 3/4 19:45–20:30",
        shops: pLink("UNIQLO 吉池本店", "UNIQLO Okachimachi Yoshiike"),
        note: "營業至 21:00；2026/11 實測 J-TaxRefund 扣 1%–10% 手續費，可選線上退卡或羽田機台領現，靠日本低訂價勝出。" },
      { item: "一保堂抹茶＆東京車站限定銘菓", price: "¥4,400 → 退稅 ¥4,000", time: "D4 3/7 上午 / D5 3/8 TIAT 提貨",
        shops: `${pLink("一保堂丸之內", "一保堂茶舗 東京丸の内店")} / ${pLink("大丸東京", "Daimaru Tokyo Department Store")} / 羽田 TIAT`,
        note: "大丸採 Global Blue 抽 2%–2.3% 且羽田無法領現必先綁卡；N.Y.C.SAND / ROYCE' 等留 D5 TIAT 預約免稅再 95 折。" },
      { item: "常備藥妝・合利他命・EVE・貼布", price: "¥5,500 → 退稅 ¥5,000", time: "D1 3/4 19:30–19:45 / D4 3/7 17:15",
        shops: `${pLink("OS Drug 上野店", "OSドラッグ 上野店")} / ${pLink("多慶屋", "多慶屋 御徒町")} / ${pLink("唐吉秋葉原", "ドン・キホーテ 秋葉原店")}`,
        note: "OS Drug(19:45關) 現金含稅常更便宜；滿額大宗選多慶屋或唐吉用 5–7% 動態券＋0% 退稅手續費。消耗品離境前不可拆封！" },
      // Row 3：標準卡（3 張等高）
      { item: "PUMA Fast-R 頂級競速跑鞋 (個人／搶黃金尺寸配色)", price: "¥35,200 → 退稅 ¥32,000（約 NT$6,733）", time: "D3 3/6 12:15–13:30 / 18:25",
        shops: `${pLink("原宿 PUMA", "PUMA STORE HARAJUKU CAT STREET")} / ${pLink("新宿 Alpen", "Alpen TOKYO Shinjuku")}`,
        note: "原宿 PUMA 至 20:00；台灣前代 Fast-R 3 促銷約 NT$5,000–6,980（匯率 0.2104 計價差縮小），主攻黃金尺寸或日本限定色，離境須完整帶出備查。" },
      { item: "日牌專業泳具 (arena / Mizuno / SWANS)", price: "¥15,400 → 退稅 ¥14,000（約 NT$1,913–2,678 起）", time: "D1 3/4 19:05–19:30",
        shops: `${pLink("上野 Sports Juen アメ横館", "スポーツジュエン アメ横館 上野")} / ${pLink("BENEX 館", "スポーツジュエン BENEX館 上野")}`,
        note: "極高價差（台灣專櫃常 NT$4,200–5,700）：19:30 關門須排第一站！免費 App 享 9 折＋免稅；旁 BENEX 館 3F 可看跑服。排除台牌。" },
      { item: "Oakley 運動太陽眼鏡 / Oakley Meta AI", price: "常規 ¥18–25k (約 NT$3,443–4,782) / AI ¥77,220 起", time: "D3 3/6 12:15–13:30",
        shops: `${pLink("Oakley 原宿直營", "OAKLEY STORE HARAJUKU")} / ${pLink("新宿 Alpen", "Alpen TOKYO Shinjuku")}`,
        note: "高價差主力：標準 Sutro Low Bridge Fit 亞洲版遠低於台灣定價 NT$7,450–7,900；AI 款 Vanguard ¥96,580 起 / HSTN ¥77,220 起台灣無保固且限區英文。" },
      // Row 4：中高卡（3 張等高）
      { item: "226 三鐵／北高長程車褲 (PEARL iZUMi T230MEGA II / HUUB)", price: "¥15,400 → 退稅 ¥14,000（券後約 NT$2,798）", time: "D4 3/7 15:35–16:15",
        shops: pLink("Y's Road 新橋三鐵館", "Y's Road Shimbashi Triathlon"),
        note: "北高神褲主力：PEARL iZUMi T230MEGA II 吊帶 300km+ 極厚墊 (¥15,400)／HUUB 日本限定 Long Course (約 ¥14,300)。2XU Aero 9吋台灣促銷約 NT$3,080–4,446 不必日本扛；全店免稅＋5–8% 券。" },
      { item: "日本限定高質感百元／300円文具與生活雜貨 (太太精選)", price: "¥3,300（一般含稅不退稅）", time: "D1 19:05・D2 14:00・D3 18:25・D4 10:00",
        shops: `${pLink("Seria 上野丸井7F", "Seria 上野マルイ店")} / ${pLink("Solamachi NATURAL KITCHEN &", "NATURAL KITCHEN 東京ソラマチ店")} / ${pLink("Seria 新宿丸井Annex", "Seria 新宿マルイアネックス店")} / ${pLink("東京站 3COINS ヤエチカ", "3COINS ヤエチカ店")}`,
        note: "Seria（¥110 均一，台灣無分店）主打高顏值日系文具手帳與收納；NATURAL KITCHEN &（¥110 起）與 3COINS（¥330）全在行程商場內零繞路。" },
      { item: "Omius 導熱頭帶＋20 入 SF5 冷卻塊（比價備選）", price: "¥40,700 → 退稅 ¥37,000（約 NT$7,543–7,940）", time: "D3 3/6 18:25（或馬喰町備選）",
        shops: `${pLink("新宿 Alpen TOKYO", "Alpen TOKYO Shinjuku")} / ${pLink("馬喰町 Run boys! Run girls!", "Run boys! Run girls! 日本橋馬喰町")}`,
        note: "日本正規代理價 ¥40,700（台灣整套常 NT$8,900–9,060；Y's Road 無販售），Alpen TOKYO 屬官網授權店（Smart Detax 約 2% 費＋視現場 5% 券），現貨流動大須現場確認；備選店馬喰町 B1F 週五至20:00、週末至18:00不定休。須未拆封帶回台灣夏季用、冷卻塊易碎隨身登機。" },
      // Row 5：最長卡配對（3 張全滿等高）
      { item: "adidas Adizero 壓縮短褲 (KU8449 / IX8976)", price: "¥12,100–¥15,400 → 退稅約 NT$2,946（券後約 NT$2,800）", time: "D1 3/4 17:05 / D3 3/6 12:15 & 18:25",
        shops: `${pLink("本鄉 STEP SPORTS", "STEP SPORTS TOKYO FLAGSHIP STORE 本郷")} / ${pLink("宮下 adidas", "adidas Brand Flagship Store MIYASHITA PARK")} / ${pLink("新宿 Alpen", "Alpen TOKYO Shinjuku")}`,
        note: "均具後腰 3 口袋：RUN EVO (KU8449 ¥12,100 含拉鍊袋)、コントロール (IX8976 ¥15,400 RHEON 抑振、台灣未賣)。STEP SPORTS 先付含稅電子登錄＋5–7% 券；MIYASHITA PARK 走 PIE VAT 羽田無法領現必綁卡。" },
      { item: "CFexpress 4.0 Type A 記憶卡 / 讀卡機（比價備選）", price: "NX-SA1PRO 參考 ¥13,990 → 退稅約 NT$2,676", time: "D3 17:40 Map Camera / D4 17:15 秋葉原",
        shops: `${pLink("新宿 Map Camera", "マップカメラ 本館 新宿")} / ${pLink("BicCamera 新宿東口", "BicCamera Shinjuku East Store")} / ${pLink("BicCamera AKIBA", "BicCamera AKIBA Akihabara")}`,
        note: "已備齊 70-200 GM II；MRW-G2 留作純 SD 機。D3 餐畢 17:40 先逛 Map Camera（19:00 關・注意『ネット限定』門市無現貨且退稅抽費）；0% 手續費＋中文店員可往東口或 AKIBA BicCamera 比價；Lexar GOLD 4.0 512GB 台灣公司貨更穩。" },
      { item: "動漫周邊與模型 (哆啦A夢 / 吉卜力 / KIDDY LAND / EVA)", price: "¥6,600 → 退稅 ¥6,000", time: "D1 14:20・D2 14:00・D3 12:15 & 18:25・D4 10:00 & 17:15",
        shops: `${pLink("台場 2F 哆啦A夢未來百貨", "ドラえもん未来デパート ダイバーシティ東京 プラザ店")} / ${pLink("晴空塔 2F 橡子共和國", "どんぐり共和国 東京スカイツリータウン・ソラマチ店")} / ${pLink("新宿 KIDDY LAND", "キデイランド 新宿店")} / ${pLink("東京站 KIDDY LAND", "KIDDY LAND POP UP SHOP 東京駅店")} / ${pLink("澀谷 RADIO EVA", "RADIO EVA STORE Shibuya PARCO")} / ${pLink("Animate 秋葉原", "アニメイト秋葉原")}`,
        note: "D1 DiverCity 2F 哆啦A夢未來百貨(平日 11:00–20:00・免稅)為東京唯一常設官方店；D2 晴空塔東館 2F 橡子共和國(10:00–21:00・免稅)；D3 新宿 KIDDY LAND(10:30–20:30・免稅)；D4 太太上午順逛一番街 B1 東京站 KIDDY LAND(10:00–20:30)；秋葉原主攻模型與扭蛋。" }
    ];

    const guideModal = document.getElementById("guideModal");
    const guideBody = document.getElementById("guideBody");
    const btnOpenGuide = document.getElementById("btnOpenGuide");
    const btnOpenOffline = document.getElementById("btnOpenOffline");
    const btnCloseGuide = document.getElementById("btnCloseGuide");
    let currentGuideTab = "shopping";
    let isPrecaching = false;

    function computeOfflineTileList() {
      function deg2num(latDeg, lonDeg, zoom) {
        const latRad = (latDeg * Math.PI) / 180;
        const n = Math.pow(2, zoom);
        const x = Math.floor(((lonDeg + 180) / 360) * n);
        const y = Math.floor(((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n);
        return [x, y];
      }
      const seen = new Set();
      const out = [];
      function addTile(z, x, y) {
        const k = `${z}/${x}/${y}`;
        if (!seen.has(k)) {
          seen.add(k);
          out.push({ z, x, y, url: `https://tile.openstreetmap.org/${k}.png` });
        }
      }
      function addBox(minLat, minLon, maxLat, maxLon, zooms) {
        zooms.forEach((z) => {
          const [x0, y1] = deg2num(minLat, minLon, z);
          const [x1, y0] = deg2num(maxLat, maxLon, z);
          for (let x = Math.min(x0, x1); x <= Math.max(x0, x1); x++) {
            for (let y = Math.min(y0, y1); y <= Math.max(y0, y1); y++) {
              addTile(z, x, y);
            }
          }
        });
      }
      // Core Tokyo + Haneda-Odaiba corridors
      addBox(35.615, 139.648, 35.724, 139.820, [11, 12, 13]);
      addBox(35.538, 139.738, 35.636, 139.795, [12, 13]);
      // Z14 along all path points
      addTile(14, ...deg2num(HOTEL.lat, HOTEL.lng, 14));
      Object.values(REAL_ROUTES).forEach((legs) => {
        legs.forEach((leg) => {
          leg.segments.forEach((seg) => {
            seg.pts.forEach((pt) => {
              const [cx, cy] = deg2num(pt[0], pt[1], 14);
              addTile(14, cx, cy);
            });
          });
        });
      });
      // Z15 3x3 around each actual itinerary stop + hotel
      const pinCoords = [[HOTEL.lat, HOTEL.lng]];
      ITINERARY.forEach((d) => d.stops.forEach((s) => pinCoords.push([s.lat, s.lng])));
      pinCoords.forEach(([lat, lng]) => {
        const [cx, cy] = deg2num(lat, lng, 15);
        for (let dx = -1; dx <= 1; dx++) {
          for (let dy = -1; dy <= 1; dy++) {
            addTile(15, cx + dx, cy + dy);
          }
        }
      });
      return out;
    }

    const OFFLINE_TILES = computeOfflineTileList();

    async function getTileCacheCount() {
      if (!("caches" in window)) return { supported: false, count: 0 };
      try {
        const cache = await caches.open("tokyo2027-tiles-v1");
        const keys = await cache.keys();
        return { supported: true, count: keys.length };
      } catch (_) {
        return { supported: false, count: 0 };
      }
    }

    async function refreshOfflineBadge() {
      const info = await getTileCacheCount();
      if (info.supported && info.count >= 50) {
        btnOpenOffline.classList.add("offline-ready");
        btnOpenOffline.textContent = `離線 ✅ (${info.count})`;
      } else if (!navigator.onLine) {
        btnOpenOffline.textContent = "目前離線";
      } else {
        btnOpenOffline.classList.remove("offline-ready");
        btnOpenOffline.textContent = info.count > 0 ? `離線圖磚 (${info.count})` : "離線圖磚";
      }
    }

    async function renderGuideTab(tabName) {
      currentGuideTab = tabName;
      document.querySelectorAll(".guide-tab").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabName));

      if (tabName === "shopping") {
        guideBody.innerHTML = `
          <div class="g-card">
            <h3>日本 2026/11「先付後退」新制＆林氏璧實測五大守則 <span class="g-tag warn">D5 先刷綠燈再託運</span></h3>
            <ul class="g-list">
              <li><strong>規則 1｜已取消分類與上限：</strong>取消一般品/消耗品分類及 50 萬上限，同日同店未稅滿 ¥5,000 先付含稅全額並登錄護照（90 天內須帶出境）。</li>
              <li><strong>規則 2｜羽田 T3 先掃紅綠燈再託運（連坐制）＆領現公司限制：</strong>D5 10:15 託運前先到 T3 3F 自助機（或連指定 Wi-Fi 用 VJW）刷護照取得<strong>綠燈</strong>！單張收據缺任一件即整單失效。<span class="dock-warn">⚠️ 羽田管制區「Self Tax Refund」機台僅支援 J-TaxRefund / JPrefund 等領現（扣約 1%＋捨零頭）</span>；<strong>PIE VAT</strong>（mont-bell / MIYASHITA PARK）與 <strong>Global Blue</strong>（大丸東京 / Yodobashi）在<strong>羽田 T3 無法領現金</strong>，必事前於 App／網頁綁好信用卡！</li>
              <li><strong>規則 3｜使用與隨身規定：</strong>服飾／3C 離境時須完整帶出（紅燈抽查若有明顯使用痕跡或缺件仍有風險）；消耗品離境前<strong>嚴禁拆封</strong>；液體託運、記憶卡／相機／易碎 Omius 冷卻塊隨身登機。</li>
              <li><strong>規則 4｜實測退稅平台＆手續費：</strong><strong>線上退卡 0% 費（機台領現反扣 1%＋捨零頭）：</strong>J-TaxRefund 系之唐吉訶德、多慶屋、BicCamera（搭 5–7% 券）、鶴羽藥妝；STEP SPORTS 先付含稅＋電子登錄搭 5–7% 券（填卡號建議用低額度／可鎖卡）。<strong>必先綁卡／扣費平台：</strong>PIE VAT（2.5%–3%，羽田無現金機：mont-bell / MIYASHITA PARK）、Global Blue（2%–2.3%，羽田無現金機：大丸 / Yodobashi）、Alpen JPrefund 約 2%、UNIQLO/GU 實測扣 1%–10%；OS Drug 現金常更便宜。</li>
              <li><strong>規則 5｜TIAT 95 折＋ROYCE' 保冷袋：</strong>起飛前 14 天–24H 於 <a class="gmap-route" href="https://duty-free-japan.jp/haneda/jp/" target="_blank" rel="noopener">TIAT 事前預約官網</a> 預訂伴手禮，享<strong>免稅再 95 折（0 手續費＋免排 3F 機台）</strong>，過安檢正前方 TIAT CENTRAL 24H 取貨。可自備空保冷袋過安檢，但<strong>保冷劑禁隨身</strong>，須過安檢後在免稅店購買。</li>
            </ul>
          </div>
          <div class="g-card">
            <h3>推薦採購清單（15 項參考｜合計 ¥216,090 / 退稅 ¥197,218 ≈ NT$41,495 @0.2104） <span class="g-tag">點擊藍字直開 GMAP</span></h3>
            <div class="g-kv">
              ${SHOPPING_ITEMS.map((x) => `
                <div class="g-item-box${x.wide ? " g-item-wide" : ""}">
                  <div class="g-item-head"><div class="g-item-title">${x.item}</div><div class="g-price">${x.price}</div></div>
                  <div class="g-meta"><strong>時段：</strong>${x.time}<br/><strong>門市：</strong>${x.shops}<br/>${x.note}</div>
                </div>
              `).join("")}
            </div>
          </div>
        `;
      } else if (tabName === "dining") {
        guideBody.innerHTML = `
          <div class="g-card">
            <h3>淺草橋住宿基地｜${pLink("Belmont Hotel Tokyo", HOTEL.query)} <span class="g-tag ok">房費已付清</span></h3>
            <div class="g-meta">
              <strong>日文地址：</strong><code id="hotelAddrText">${HOTEL.addr}</code>
              <button class="secondary-btn" id="btnCopyHotelAddr" type="button" style="padding:2px 8px;font-size:11px;margin-left:6px;">複製地址</button><br/>
              <strong>雙鐵交通：</strong>JR 總武線淺草橋東口步 2 分（秋葉原 2 分／新宿 15 分直達）；都營淺草線 A1 出口步 3 分（38 分直通羽田 T3）。<br/>
              <strong>時間規範：</strong>入住 15:00 後／退房 11:00 前，24H 前台且退房後提供當日免費寄放行李。
            </div>
          </div>
          <div class="g-card">
            <h3>需免費線上訂位餐廳（3 間｜避免扣桌費技巧）<span class="g-tag">2 位・午餐 ≤ NT$500 / 晚餐 ≤ NT$1,000</span></h3>
            <ul class="g-list">
              <li><strong>D1 3/4 18:00｜${pLink("LA COCORICO 上野店", "LA COCORICO Ueno")}</strong>（約 ¥3,800/人・刷卡）：上野の森さくらテラス。透過<strong>一休.com 或官網</strong>免費預約（避開 Tabelog ¥440 費）；僅訂位可能收約 ¥410 桌費，建議點套餐（法式旋轉烤雞、鮮魚排、時蔬沙拉）。</li>
              <li><strong>D3 3/6 11:20｜${pLink("Miraflores 澀谷櫻之丘", "Miraflores Shibuya Sakuragaoka")}</strong>（約 ¥1,400–¥2,000/人・刷卡）：週六午間套餐（秘魯炭烤雞肉飯＋藜麥溫烤蔬菜，非油炸無生魚）。透過<strong>一休.com 或官網</strong>免費預約 2 位，保留確認信報姓名入座。</li>
              <li><strong>D4 3/7 18:00｜${pLink("鳥光國 上野の森さくらテラス店", "鳥光國 上野の森さくらテラス店")}</strong>（約 ¥3,800/人・刷卡）：透過<strong>HotPepper グルメ 或官網</strong>免費預約 18:00–18:15（勿選 19:00 以免耽誤 20:00 排 ROCKZA）。手打炭火燒鳥、地雞料理、釜飯與時蔬。</li>
            </ul>
          </div>
          <div class="g-card">
            <h3>免預約卡位名店（4 間）＆ 四晚超商超市清冊</h3>
            <ul class="g-list">
              <li><strong>D2 3/5 10:55｜${pLink("千房大阪燒 晴空塔 7F", "Chibo Tokyo Solamachi")}</strong>（¥1,800）：11:00 開門第一波直入免排，吃完接登塔。</li>
              <li><strong>D2 3/5 16:45｜${pLink("だし茶漬け えん 六本木之丘 North Tower B1", "Dashi Chazuke En Roppongi Hills")}</strong>（¥1,200）：買食券早鳥免排隊，高湯鯛魚/雞肉茶泡飯大盛 280g＋續湯。</li>
              <li><strong>D3 3/6 16:55｜${pLink("三國一 西口店（西新宿昭和大樓）", "三国一 西口店 新宿")}</strong>（¥1,500）：嚴守 17:00 開門第一波；清湯手打烏龍大盛、沙拉烏龍與溫時蔬（賽前夜肝醣超補）。</li>
              <li><strong>D5 3/8 10:45｜${pLink("五代目花山烏龍麵 羽田機場花園 1F", "五代目 花山うどん 羽田エアポートガーデン店")}</strong>（¥1,800）：排 11:00 開門第一波；備案：① 10:15 直吃 4F つるとんたん（06:00開）、② 和牛 4F 人形町今半（11:00開）。</li>
              <li><strong>四晚四家超商超市：</strong>3/4 ${pLink("全家 台東柳橋一丁目店", "ファミリーマート 台東柳橋一丁目店")}（77m 24H）｜3/5 ${pLink("マルエツ プチ 柳橋二丁目店", "マルエツ プチ 柳橋二丁目店")}（08:00–22:00）｜3/6 ${pLink("まいばすけっと 淺草橋1丁目店", "まいばすけっと 浅草橋1丁目店")}（07:00–23:00）｜3/7 ${pLink("7-11 台東柳橋1丁目店", "セブン-イレブン 台東柳橋1丁目店")}（150m 24H）。</li>
            </ul>
          </div>
        `;
        const copyBtn = document.getElementById("btnCopyHotelAddr");
        if (copyBtn) {
          copyBtn.addEventListener("click", async () => {
            try {
              await navigator.clipboard.writeText(HOTEL.addr);
              copyBtn.textContent = "已複製 ✅";
              setTimeout(() => { copyBtn.textContent = "複製地址"; }, 1800);
            } catch (_) {
              copyBtn.textContent = HOTEL.addr;
            }
          });
        }
      } else if (tabName === "schedule") {
        guideBody.innerHTML = `
          <div class="g-card">
            <h3>D1 (3/4) 13:00 著陸羽田 T3 → 台場實務時間＆買票攻略 <span class="g-tag ok">估 14:20 抵台場</span></h3>
            <ul class="g-list">
              <li><strong>13:00 著陸 → 13:40–13:55 進單軌：</strong>下機入境證照（15–25 分，備妥 Visit Japan Web QR）＋等行李與海關（15–25 分）＋出 2F 入境大廳直行 2–3 分抵單軌 2F 閘口。</li>
              <li><strong>買票／IC 卡：</strong>有 <strong>Apple Pay Suica</strong> 直接感應進閘。若需購實體票或卡，2F 單軌閘口旁即有<strong>紅色 Welcome Suica 專用發賣機</strong>（免押金，可用現金／信用卡）、一般藍白購票機與 JR EAST 服務中心。</li>
              <li><strong>乘車月台與警告：</strong>上 <strong>3F「2番線（濱松町方向）」</strong>，<span style="color:#B91C1C;font-weight:800;">千萬勿搭「空港快速」（過站不停天王洲アイル）</span>；搭<strong>區間快速或普通</strong> 14–17 分抵天王洲アイル → <strong>南口</strong>出閘過路口走 6–10 分 → 轉<strong>臨海線 2 番線（新木場行）</strong>：1 站東京電訊港（IC ¥546 / 紙票 ¥550，寄行李、DiverCity）或 2 站國際展示場（IC ¥660 / 紙票 ¥670，步 3–7 分進 Big Sight EXPO；須帶護照＋QR，領至 20:30）。</li>
              <li><strong>14:20–15:45 停留台場（約 85 分）：</strong>領物資與逛 DiverCity 2F 哆啦A夢未來百貨(平日 11:00–20:00・免稅)／看鋼彈後，15:45 準時取行李搭百合海鷗號轉淺草線 16:35 抵飯店入住；若逾 16:00 遇下班尖峰，可搭計程車 22–35 分直達飯店（DiverCity 1F 排班站挑 JPN TAXI 約 ¥5,300–¥5,800、GO/Uber 約 ¥5,800–¥6,400；走首都高另加 ETC 約 ¥500–¥700）。</li>
            </ul>
          </div>
          <div class="g-card">
            <h3>Day 3 (3/6) ＆ Day 4 (3/7) 跑者 vs 太太分流與會合點</h3>
            <ul class="g-list">
              <li><strong>D3 07:00–09:00：</strong>跑者 07:00 赴皇居試跑 5K＋Raffine 盥洗（¥1,000）；太太於飯店睡飽吃早餐，08:30 搭淺草線→日本橋轉銀座線（¥210），<strong>09:00 於外苑前會合</strong>，09:15 前抵競技場 Gate E。</li>
              <li><strong>D4 06:00–12:45：</strong>跑者 06:00 吃早餐、07:00 搭 JR 赴新宿都廳、07:40 安檢、<strong>08:30 寄物截止（嚴禁逾時）</strong>、08:45 分區關門、09:10 起跑；太太 09:10 帶實體護照出發，09:30 Gift Palette、10:00 一番街 B1 KIDDY LAND 東京駅店＆八重洲 3COINS＆大丸東京，<strong>12:30 至丸之內行幸通終點會合</strong>。</li>
              <li><strong>D4 19:35 鳥光國餐後：</strong>太太搭 JR 回淺草橋（¥160），20:20 前 7-11 買補給早休；跑者搭銀座線赴淺草（¥180），20:00 現場排隊看 ROCKZA 第 4 回（20:30–22:20，<strong>帶實體護照・禁攝影</strong>），22:50 返飯店。</li>
            </ul>
          </div>
          <div class="g-card">
            <h3>兩人五日核心旅費預算總覽（不含另計採購｜已付清 Belmont 住宿）<span class="g-tag">匯率 0.22・含 1.5% 海外費</span></h3>
            <ul class="g-list">
              <li><strong>兩人實質總支出：</strong>日圓合計 <strong>¥71,570</strong>（換算台幣含 1.5% 刷卡費合計 <strong>NT$15,984</strong>）。</li>
              <li><strong>個人明細基準：</strong>跑者 <strong>¥39,400（含費 NT$8,798）</strong>〔含皇居 ¥1,000 與 ROCKZA ¥6,000〕；太太 <strong>¥32,170（含費 NT$7,184）</strong>。</li>
              <li><strong>分類明細：</strong>飲食 ¥33,100（兩人含費 NT$7,392，所有午餐 ≤ NT$500、晚餐 ≤ NT$1,000 全合規）／交通 ¥12,070（兩人含費 NT$2,696）／門票與體驗 ¥26,400（兩人含費 NT$5,896）。</li>
            </ul>
          </div>
        `;
      } else if (tabName === "offline") {
        const cacheInfo = await getTileCacheCount();
        const isFileProto = location.protocol === "file:";
        const swReady = ("serviceWorker" in navigator) && !isFileProto;
        guideBody.innerHTML = `
          <div class="offline-panel">
            <div class="g-card">
              <h3>離線運作狀態與圖磚快取 <span class="g-tag ${cacheInfo.count >= 50 ? "ok" : ""}">${navigator.onLine ? "目前有網路" : "目前離線中"}</span></h3>
              <div class="g-meta">
                <strong>執行環境：</strong>${isFileProto ? "本機單檔 file:// 模式（文字、攻略手冊、實軌線與矢量底圖皆已離線內嵌）" : "網頁託管模式（PWA Service Worker " + (swReady ? "支援" : "不支援") + "）"}<br/>
                <strong>已快取詳細街道圖磚：</strong><span id="tileCountText">${cacheInfo.supported ? cacheInfo.count + " 張" : "當前協定不支援瀏覽器快取（但內建矢量底圖照樣可看）"}</span>（完整五日路線＋各站周邊 Z11–Z15 共 <strong>${OFFLINE_TILES.length} 張</strong>，約 3–4 MB）
              </div>
              <div class="offline-actions" style="margin-top:8px;">
                <button class="primary-btn" id="btnPrecacheTiles" type="button" ${(!cacheInfo.supported || isPrecaching) ? "disabled" : ""}>預載全五日路線圖磚 (${OFFLINE_TILES.length} 張)</button>
                <button class="secondary-btn" id="btnClearTiles" type="button" ${!cacheInfo.supported ? "disabled" : ""}>清除圖磚快取</button>
              </div>
              <div class="progress-bar" style="margin-top:8px;"><div class="progress-fill" id="tileProgressFill"></div></div>
              <div class="g-meta" id="tileProgressMsg" style="margin-top:4px;">${cacheInfo.count >= OFFLINE_TILES.length ? "✅ 全路線圖磚已快取完成，可安心離線使用。" : "建議出發前在 Wi-Fi 下按一次「預載全五日路線圖磚」。"}</div>
            </div>

            <div class="g-card">
              <h3>這份 HTML 如何保證在日本弱網／斷網都能用？</h3>
              <ul class="g-list">
                <li><strong>① 核心程式碼與資料 100% 單檔內嵌（免 CDN）：</strong>地圖引擎（Leaflet 1.9.4）、五天真實鐵道／步行座標軌跡、全部攻略／採購／退稅／餐廳／飯店地址都直接編譯在同一個 HTML 裡，即使完全無網路也能秒開文字與全部路線，不會掛掉。</li>
                <li><strong>② 內建東京離線矢量底圖（零圖磚備援）：</strong>已預先內嵌東京灣海岸線、隅田川／荒川／神田川／多摩川、皇居與大公園輪廓及區域地名，當網路斷線且未快取到該區街道圖磚時，底圖會自動顯示東京地理相對位置與五天彩色路線，不出現空白灰格。</li>
                <li><strong>③ PWA「加到主畫面」永久離線啟動（最關鍵步驟）：</strong>
                  <br/>• <strong>iPhone Safari：</strong>打開 GitHub Pages 網址 → 下方「分享」圖示 → <strong>「加入主畫面」</strong>（務必加到主畫面，切勿只存成檔案；iOS「檔案 App」預覽 HTML 會擋掉 JavaScript，主畫面 PWA 圖示才會啟用完整離線快取＋GPS 定位）。
                  <br/>• <strong>Android Chrome：</strong>右上角「⋮」→ <strong>「安裝應用程式 / 加到主畫面」</strong>，可離線秒開。</li>
                <li><strong>④ Google Maps App 雙保險：</strong>出發前在手機 Google Maps App 點右上角頭像 → 「離線地圖 → 選取自己的地圖」下載<strong>東京區域</strong>；這樣從對話框點藍色地點或步行路線跳轉 Google Maps 時，在無網路下也能離線看地圖與步行導航（註：即時電車時刻換乘仍需微弱網路，但車次方向、月台番線與轉乘站在本頁離線手冊已寫齊）。</li>
              </ul>
            </div>
          </div>
        `;

        const btnPre = document.getElementById("btnPrecacheTiles");
        const btnClr = document.getElementById("btnClearTiles");
        const fill = document.getElementById("tileProgressFill");
        const msg = document.getElementById("tileProgressMsg");
        const countEl = document.getElementById("tileCountText");

        if (cacheInfo.count > 0 && fill) {
          fill.style.width = `${Math.min(100, Math.round((cacheInfo.count / OFFLINE_TILES.length) * 100))}%`;
        }

        if (btnPre && cacheInfo.supported) {
          btnPre.addEventListener("click", async () => {
            if (isPrecaching) return;
            isPrecaching = true;
            btnPre.disabled = true;
            const cache = await caches.open("tokyo2027-tiles-v1");
            let done = 0;
            let failed = 0;
            const queue = [...OFFLINE_TILES];
            async function worker() {
              while (queue.length > 0) {
                const t = queue.shift();
                try {
                  const hit = await cache.match(t.url);
                  if (!hit) {
                    const res = await fetch(t.url, { mode: "cors" });
                    if (res && res.ok) {
                      await cache.put(t.url, res);
                    } else {
                      failed++;
                    }
                    await new Promise((r) => setTimeout(r, 70));
                  }
                } catch (_) {
                  failed++;
                }
                done++;
                if (fill) fill.style.width = `${Math.round((done / OFFLINE_TILES.length) * 100)}%`;
                if (msg) msg.textContent = `正在快取圖磚 ${done} / ${OFFLINE_TILES.length}${failed ? `（略過 ${failed}）` : ""}…`;
              }
            }
            await Promise.all([worker(), worker()]);
            const after = await getTileCacheCount();
            if (countEl) countEl.textContent = `${after.count} 張`;
            if (msg) msg.textContent = failed === 0
              ? `✅ 已預載 ${after.count} 張路線圖磚！離線也可瀏覽詳細街道圖。`
              : `✅ 完成預載（累計快取 ${after.count} 張，失敗 ${failed} 張可再試）。`;
            btnPre.disabled = false;
            isPrecaching = false;
            refreshOfflineBadge();
          });
        }

        if (btnClr && cacheInfo.supported) {
          btnClr.addEventListener("click", async () => {
            await caches.delete("tokyo2027-tiles-v1");
            if (countEl) countEl.textContent = "0 張";
            if (fill) fill.style.width = "0%";
            if (msg) msg.textContent = "已清除圖磚快取；地圖仍保留內建東京矢量底圖。";
            refreshOfflineBadge();
          });
        }
      }
    }

    function openGuideModal(initialTab = "shopping") {
      guideModal.classList.add("open");
      renderGuideTab(initialTab);
    }

    function closeGuideModal() {
      guideModal.classList.remove("open");
    }

    btnOpenGuide.addEventListener("click", () => openGuideModal("shopping"));
    btnOpenOffline.addEventListener("click", () => openGuideModal("offline"));
    btnCloseGuide.addEventListener("click", closeGuideModal);
    guideModal.addEventListener("click", (e) => {
      if (e.target === guideModal) closeGuideModal();
    });
    document.getElementById("guideTabs").addEventListener("click", (e) => {
      const tab = e.target.closest(".guide-tab");
      if (tab) renderGuideTab(tab.dataset.tab);
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && guideModal.classList.contains("open")) closeGuideModal();
    });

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
            <span class="dock-role-hint">★ 住宿基地｜${HOTEL.addr}</span>
            <div class="dock-top-actions">
              <button class="dock-mini-btn" id="btnDockDining" type="button">訂位・超商冊</button>
              <button class="dock-close" id="btnCloseDock" type="button" aria-label="關閉看板">✕</button>
            </div>
          </div>
          <div class="dock-step current">
            <div class="dock-line">${pLink(HOTEL.name, HOTEL.query)}</div>
            <div class="dock-subline">${HOTEL.desc}</div>
          </div>
        `;
        const dd = document.getElementById("btnDockDining");
        if (dd) dd.addEventListener("click", (e) => { e.stopPropagation(); openGuideModal("dining"); });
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
            <span class="dock-role-hint" style="color:${day.color};">${day.short}｜站點攻略與來去程導航</span>
            <div class="dock-top-actions">
              <button class="dock-mini-btn" id="btnDockTaxShop" type="button">採購・退稅表</button>
              <button class="dock-close" id="btnCloseDock" type="button" aria-label="關閉看板">✕</button>
            </div>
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
            <div class="dock-line dock-current-head"><span class="dock-shape">${shapeSvg(day.shape, day.color, idx + 1, 18, "#ffffff", 1.5)}</span><span class="dock-time cur" style="color:${day.color};">${stop.time}</span><span class="dock-title-text">${stop.dockTitleHtml}</span></div>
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
        const tsBtn = document.getElementById("btnDockTaxShop");
        if (tsBtn) tsBtn.addEventListener("click", (e) => { e.stopPropagation(); openGuideModal("shopping"); });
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

    // 離線地理矢量底圖層（zIndex 150：位於 tilePane 200 下方；圖磚缺漏或斷網時透明底自然顯露）
    map.createPane("offlineBase");
    map.getPane("offlineBase").style.zIndex = 150;
    map.createPane("offlineLabelPane");
    map.getPane("offlineLabelPane").style.zIndex = 155;
    map.getPane("offlineLabelPane").style.pointerEvents = "none";

    const offlineRenderer = L.canvas({ pane: "offlineBase", padding: 0.35 });
    const offlineGeoLayer = L.layerGroup().addTo(map);

    (OFFLINE_BASE.parks || []).forEach((pts) => {
      L.polygon(pts, {
        renderer: offlineRenderer, pane: "offlineBase", interactive: false,
        color: "#86efac", weight: 1, fillColor: "#dcfce7", fillOpacity: 0.55
      }).addTo(offlineGeoLayer);
    });
    (OFFLINE_BASE.rivers || []).forEach((pts) => {
      L.polyline(pts, {
        renderer: offlineRenderer, pane: "offlineBase", interactive: false,
        color: "#93c5fd", weight: 2.8, opacity: 0.78
      }).addTo(offlineGeoLayer);
    });
    (OFFLINE_BASE.coast || []).forEach((pts) => {
      L.polyline(pts, {
        renderer: offlineRenderer, pane: "offlineBase", interactive: false,
        color: "#60a5fa", weight: 1.8, opacity: 0.85
      }).addTo(offlineGeoLayer);
    });
    (OFFLINE_BASE.rails || []).forEach((pts) => {
      L.polyline(pts, {
        renderer: offlineRenderer, pane: "offlineBase", interactive: false,
        color: "#cbd5e1", weight: 1.2, dashArray: "3, 3", opacity: 0.75
      }).addTo(offlineGeoLayer);
    });
    (OFFLINE_BASE.labels || []).forEach((lb) => {
      const icon = L.divIcon({
        className: "",
        html: `<div class="offline-dist-label${lb.sea ? " sea" : ""}">${lb.name}</div>`,
        iconSize: [0, 0],
        iconAnchor: [24, 9]
      });
      L.marker([lb.lat, lb.lng], { icon, pane: "offlineLabelPane", interactive: false }).addTo(offlineGeoLayer);
    });

    const TRANSPARENT_TILE = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";
    const osmTileLayer = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap | 含離線矢量備援",
      maxZoom: 19,
      crossOrigin: "anonymous",
      errorTileUrl: TRANSPARENT_TILE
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
          html: `<div class="custom-pin" data-pin-id="${day.id}_${idx}">${shapeSvg(day.shape, day.color, idx + 1, 26, "#ffffff", 2.2)}</div>`,
          iconSize: [26, 26],
          iconAnchor: [13, 13]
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
      pill.innerHTML = `<span class="shape-slot">${shapeSvg(day.shape, "currentColor", "", 11, "none", 0)}</span>${day.short}`;
      pill.addEventListener("click", () => toggleDay(day.id));
      controlsEl.insertBefore(pill, btnAll);

      const card = document.createElement("article");
      card.className = "day-card";
      card.dataset.day = day.id;
      card.style.setProperty("--c", day.color);

      // 下方行程卡片維持極簡「幾點＋在哪裡＋做什麼」呈現，並標示對應形狀編號
      const listItems = day.stops.map((s, i) => `
        <li class="item-row" data-day="${day.id}" data-idx="${i}">
          <span class="item-shape">${shapeSvg(day.shape, day.color, i + 1, 18, "#ffffff", 1.5)}</span>
          <span class="item-time">${s.time}</span>
          <div class="item-body">
            <span class="item-name">${s.name}</span>
            <span class="${s.warn ? "warn-tag" : "item-desc"}">（${s.desc}）</span>
          </div>
        </li>
      `).join("");

      card.innerHTML = `
        <div class="day-header">
          <div class="day-title"><span class="day-title-shape">${shapeSvg(day.shape, day.color, "", 14, "none", 0)}</span><span>${day.title}</span></div>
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

      const offlineTag = navigator.onLine ? "" : "（離線模式）";
      if (focusedStop) {
        const rowEl = document.querySelector(`.item-row[data-day="${focusedStop.dayId}"][data-idx="${focusedStop.idx}"]`);
        if (rowEl) rowEl.classList.add("focused");
        const pinEl = document.querySelector(`.custom-pin[data-pin-id="${focusedStop.dayId}_${focusedStop.idx}"]`);
        if (pinEl) pinEl.classList.add("pin-selected");
        const stopObj = dayLayers[focusedStop.dayId].day.stops[focusedStop.idx];
        mapHint.textContent = `${focusedStop.dayId} 第${focusedStop.idx + 1}站：${stopObj.name}${offlineTag}`;
        btnClearFocus.classList.add("show");
        mapLegend.innerHTML = `<span class="lg-in">━━ 怎麼來</span><span class="lg-out">━━ 怎麼去</span><span style="color:#6b7280;">┅ 徒步</span>`;
      } else {
        btnClearFocus.classList.remove("show");
        mapLegend.innerHTML = `<span>━━ 鐵道／賽道</span><span>┅ 徒步</span>`;
        if (activeDays.size === 0) {
          mapHint.textContent = `目前僅顯示住宿基地${offlineTag}`;
        } else {
          const names = ITINERARY.filter((d) => activeDays.has(d.id)).map((d) => d.id).join("＋");
          mapHint.textContent = `地圖實軌顯示：${names}${offlineTag}`;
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
    window.addEventListener("online", () => { renderState(false); refreshOfflineBadge(); });
    window.addEventListener("offline", () => { renderState(false); refreshOfflineBadge(); });

    if ("serviceWorker" in navigator && location.protocol !== "file:") {
      navigator.serviceWorker.register("./sw.js").then(() => refreshOfflineBadge()).catch(() => {});
    }

    requestAnimationFrame(() => applyMobileSplit());
    renderState(true);
    refreshOfflineBadge();
  </script>
</body>
</html>
"""

routes_json = json.dumps(ROUTES, ensure_ascii=False, separators=(",", ":"))
offline_base_json = json.dumps(OFFLINE_BASE, ensure_ascii=False, separators=(",", ":"))
out = (
    HTML_TEMPLATE
    .replace("__LEAFLET_CSS__", LEAFLET_CSS)
    .replace("__LEAFLET_JS__", LEAFLET_JS)
    .replace("__ROUTES_JSON__", routes_json)
    .replace("__OFFLINE_BASE_JSON__", offline_base_json)
)
out_path = os.path.join(ROOT_DIR, "index.html")
open(out_path, "w", encoding="utf-8").write(out)
print(f"Generated {out_path} size=", len(out.encode("utf-8")), "bytes")
