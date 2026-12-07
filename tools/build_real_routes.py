import heapq
import json
import math
import os
import urllib.parse
import urllib.request

CACHE_DIR = "/Users/sherlock/2027TOKYO/tools/tracks_cache"
WALK_CACHE_FILE = "/Users/sherlock/2027TOKYO/tools/walk_cache.json"
OUT_JSON = "/Users/sherlock/2027TOKYO/tools/routes_bundle.json"

STATIONS_FILE = "/Users/sherlock/2027TOKYO/tools/osm_stations.json"


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def load_station_coords():
    raw = json.load(open(STATIONS_FILE))["elements"]
    # Explicit verified coordinates from osm_stations.json by operator
    # Fallback finder if needed
    def find(name, op_sub=""):
        cands = []
        for e in raw:
            tags = e.get("tags", {})
            nm = tags.get("name", "")
            op = tags.get("operator", "")
            if name == nm and (not op_sub or op_sub in op):
                cands.append((e["lat"], e["lon"]))
        if not cands:
            for e in raw:
                tags = e.get("tags", {})
                nm = tags.get("name", "")
                if name in nm and (not op_sub or op_sub in tags.get("operator", "")):
                    cands.append((e["lat"], e["lon"]))
        assert cands, f"Missing station {name} ({op_sub})"
        return cands[0]

    return {
        "haneda_t3_mono": find("羽田空港第3ターミナル", "モノレール"),
        "haneda_t3_keikyu": find("羽田空港第3ターミナル", "京浜急行"),
        "tenkubashi_keikyu": find("天空橋", "京浜急行"),
        "tenkubashi_mono": find("天空橋", "モノレール"),
        "tennozu_mono": find("天王洲アイル", "モノレール"),
        "tennozu_rinkai": find("天王洲アイル", "臨海"),
        "tokyo_teleport": find("東京テレポート", "臨海"),
        "odaiba_kaihin": find("お台場海浜公園", "ゆりかもめ"),
        "shimbashi_yuri": find("新橋", "ゆりかもめ"),
        "shimbashi_toei": find("新橋", "東京都交通局"),
        "shimbashi_jr": find("新橋", "東日本旅客鉄道"),
        "asakusabashi_toei": find("浅草橋", "東京都交通局"),
        "asakusabashi_jr": find("浅草橋", "東日本旅客鉄道"),
        "suidobashi_jr": find("水道橋", "東日本旅客鉄道"),
        "akihabara_jr": find("秋葉原", "東日本旅客鉄道"),
        "ueno_jr": find("上野", "東日本旅客鉄道"),
        "ueno_ginza": (35.71189, 139.77535),  # 東京メトロ 銀座線 上野
        "okachimachi_jr": find("御徒町", "東日本旅客鉄道"),
        "asakusa_toei": (35.70894, 139.79647),  # 都營淺草線 淺草駅
        "asakusa_ginza": find("浅草", "東京地下鉄"),
        "oshiage_metro": find("押上", "東京地下鉄"),
        "omotesando_metro": find("表参道", "東京地下鉄"),
        "nogizaka_metro": find("乃木坂", "東京地下鉄"),
        "roppongi_oedo": find("六本木", "東京都交通局"),
        "daimon_oedo": (35.65693, 139.75471),
        "daimon_asakusa": (35.65674, 139.75536),
        "nihombashi_toei": (35.68214, 139.77521),
        "mitsukoshimae_metro": (35.68524, 139.77315),
        "hanzomon_metro": find("半蔵門", "東京地下鉄"),
        "aoyama_oedo": find("青山一丁目", "東京都交通局"),
        "kokuritsu_oedo": find("国立競技場", "東京都交通局"),
        "shibuya_metro": find("渋谷", "東京地下鉄"),
        "shibuya_keio": find("渋谷", "京王電鉄"),
        "higashi_matsubara": find("東松原", "京王電鉄"),
        "umegaoka": find("梅ヶ丘", "小田急電鉄"),
        "shinjuku_odakyu": (35.68970, 139.69960),
        "shinjuku_jr": find("新宿", "東日本旅客鉄道"),
        "tokyo_jr": find("東京", "東日本旅客鉄道"),
        "takanawa_jr": find("高輪ゲートウェイ", "東日本旅客鉄道"),
        "tawaramachi_ginza": find("田原町", "東京地下鉄"),
    }


def build_rail_graph(rel_filenames):
    adj = {}
    pts = {}

    def key(lat, lon):
        return (round(lat, 5), round(lon, 5))

    def add_edge(k1, k2):
        if k1 == k2:
            return
        d = haversine_m(pts[k1][0], pts[k1][1], pts[k2][0], pts[k2][1])
        adj.setdefault(k1, []).append((k2, d))
        adj.setdefault(k2, []).append((k1, d))

    way_endpoints = []
    for fn in rel_filenames:
        path = os.path.join(CACHE_DIR, fn)
        data = json.load(open(path))
        for el in data.get("elements", []):
            if el.get("type") != "way":
                continue
            geom = el.get("geometry", [])
            if len(geom) < 2:
                continue
            prev_k = None
            for pt in geom:
                k = key(pt["lat"], pt["lon"])
                pts[k] = (pt["lat"], pt["lon"])
                if prev_k is not None:
                    add_edge(prev_k, k)
                prev_k = k
            way_endpoints.append(key(geom[0]["lat"], geom[0]["lon"]))
            way_endpoints.append(key(geom[-1]["lat"], geom[-1]["lon"]))

    # Bridge tiny track gaps (e.g. switch gaps / clipped edges <= 140m) between endpoints
    unique_keys = list(pts.keys())
    # Grid index ~0.002 deg (~200m) for fast bridging across all nodes near gaps
    grid = {}
    for k in unique_keys:
        gk = (int(k[0] * 500), int(k[1] * 500))
        grid.setdefault(gk, []).append(k)

    for k in set(way_endpoints):
        gx, gy = int(k[0] * 500), int(k[1] * 500)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for nb in grid.get((gx + dx, gy + dy), ()):
                    if nb == k:
                        continue
                    d = haversine_m(pts[k][0], pts[k][1], pts[nb][0], pts[nb][1])
                    if d <= 160.0:
                        # slightly penalize bridging vs real rail so Dijkstra prefers connected rail
                        pen = d * 2.5
                        adj.setdefault(k, []).append((nb, pen))
                        adj.setdefault(nb, []).append((k, pen))
    return adj, pts


def rail_shortest_path(graph, start_latlon, end_latlon):
    adj, pts = graph
    if not pts:
        return [start_latlon, end_latlon]

    def snap(lat, lon):
        best_k, best_d = None, 1e18
        for k, (plat, plon) in pts.items():
            d = (plat - lat) ** 2 + (plon - lon) ** 2
            if d < best_d:
                best_d = d
                best_k = k
        return best_k

    s = snap(*start_latlon)
    t = snap(*end_latlon)
    dist = {s: 0.0}
    prev = {}
    pq = [(0.0, s)]
    while pq:
        cd, u = heapq.heappop(pq)
        if u == t:
            break
        if cd > dist.get(u, 1e18):
            continue
        for v, w in adj.get(u, ()):
            nd = cd + w
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, v))
    if t not in prev and s != t:
        raise RuntimeError(f"Disconnected rail path {start_latlon} -> {end_latlon}")
    cur = t
    out = []
    while cur is not None:
        out.append([round(pts[cur][0], 5), round(pts[cur][1], 5)])
        cur = prev.get(cur)
    out.reverse()
    return out


def douglas_peucker(coords, eps_deg=0.00012):
    if len(coords) <= 2:
        return coords

    def perp_dist(p, a, b):
        if a == b:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        dx, dy = b[0] - a[0], b[1] - a[1]
        num = abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0])
        return num / math.hypot(dx, dy)

    max_d, idx = 0.0, 0
    for i in range(1, len(coords) - 1):
        d = perp_dist(coords[i], coords[0], coords[-1])
        if d > max_d:
            max_d, idx = d, i
    if max_d > eps_deg:
        left = douglas_peucker(coords[: idx + 1], eps_deg)
        right = douglas_peucker(coords[idx:], eps_deg)
        return left[:-1] + right
    return [coords[0], coords[-1]]


def load_walk_cache():
    if os.path.exists(WALK_CACHE_FILE):
        return json.load(open(WALK_CACHE_FILE))
    return {}


def save_walk_cache(c):
    open(WALK_CACHE_FILE, "w").write(json.dumps(c, ensure_ascii=False))


def route_street(coords_list, profile="foot", cache=None):
    key = profile + ":" + ";".join(f"{round(a,5)},{round(b,5)}" for a, b in coords_list)
    if cache is not None and key in cache:
        return cache[key]
    coord_str = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in coords_list)
    if profile == "foot":
        url = f"https://routing.openstreetmap.de/routed-foot/route/v1/foot/{coord_str}?overview=full&geometries=geojson"
    else:
        url = f"https://router.project-osrm.org/route/v1/driving/{coord_str}?overview=full&geometries=geojson"
    req = urllib.request.Request(url, headers={"User-Agent": "2027TokyoMapBuilder/1.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        res = json.loads(r.read().decode("utf-8"))
    pts = [[round(c[1], 5), round(c[0], 5)] for c in res["routes"][0]["geometry"]["coordinates"]]
    simp = douglas_peucker(pts, 0.00010)
    dist_m = round(res["routes"][0]["distance"])
    val = {"pts": simp, "dist_m": dist_m}
    if cache is not None:
        cache[key] = val
        save_walk_cache(cache)
    return val


def main():
    st = load_station_coords()
    wc = load_walk_cache()

    graphs = {
        "monorail": build_rail_graph(["monorail_9251462.json"]),
        "keikyu_asakusa": build_rail_graph(["ap_kaitoku_9434683.json", "asakusa_3302734.json", "keikyu_ap_9499448.json"]),
        "rinkai": build_rail_graph(["rinkai_3304256.json"]),
        "yurikamome": build_rail_graph(["yurikamome_3670770.json"]),
        "sobu": build_rail_graph(["sobu_3351488.json"]),
        "keihin": build_rail_graph(["keihin_5195691.json"]),
        "hanzomon": build_rail_graph(["hanzomon_8026159.json"]),
        "chiyoda": build_rail_graph(["chiyoda_443284.json"]),
        "ginza": build_rail_graph(["ginza_8026074.json"]),
        "oedo": build_rail_graph(["oedo_8019883.json"]),
        "inokashira": build_rail_graph(["inokashira_11602038.json"]),
        "odakyu": build_rail_graph(["odakyu_9483158.json"]),
        "marunouchi": build_rail_graph(["marunouchi_8015932.json"]),
    }

    def rail(gname, s_from, s_to, label, mode="rail"):
        pts = douglas_peucker(rail_shortest_path(graphs[gname], st[s_from], st[s_to]), 0.00012)
        return {"kind": mode, "label": label, "pts": pts}

    def walk(a, b, label):
        r = route_street([a, b], "foot", wc)
        return {"kind": "walk", "label": f"{label}（約{max(1, round(r['dist_m']/75))}分・{r['dist_m']}m）", "pts": r["pts"]}

    def walk_chain(waypoints, label):
        r = route_street(waypoints, "foot", wc)
        return {"kind": "walk", "label": f"{label}（{r['dist_m']}m）", "pts": r["pts"]}

    # Venues (exact points matching ITINERARY stops + Hotel)
    P = {
        "hotel": (35.6974, 139.7860),
        "d1_haneda": (35.5446, 139.7676),
        "d1_odaiba": (35.6298, 139.7755),
        "d1_step": (35.7042, 139.7568),
        "d1_ueno_coco": (35.7138, 139.7773),
        "d1_okachimachi": (35.7074, 139.7747),
        "d1_famima": (35.6971, 139.7868),
        "d2_sensoji": (35.7148, 139.7967),
        "d2_kameju": (35.7111, 139.7960),
        "d2_chibo": (35.7101, 139.8107),
        "d2_nact": (35.6653, 139.7263),
        "d2_en": (35.6612, 139.7306),
        "d2_mori": (35.6605, 139.7292),
        "d2_maruetsu": (35.6980, 139.7881),
        "d3_kokyo": (35.6852, 139.7528),
        "d3_stadium": (35.6779, 139.7145),
        "d3_miraflores": (35.6562, 139.7016),
        "d3_harajuku": (35.6620, 139.6987),
        "d3_hanegi": (35.6578, 139.6552),
        "d3_hilton": (35.6924, 139.6911),
        "d3_tocho": (35.6896, 139.6917),
        "d3_sangoku": (35.6901, 139.6976),
        "d3_alpen": (35.6908, 139.7024),
        "d4_tocho": (35.6896, 139.6917),
        "d4_finish": (35.6812, 139.7671),
        "d4_ys": (35.6664, 139.7575),
        "d4_takanawa": (35.6364, 139.7401),
        "d4_akiba": (35.6984, 139.7731),
        "d4_toriko": (35.7124, 139.7745),
        "d4_rockza": (35.7135, 139.7932),
        "d5_haneda": (35.5446, 139.7676),
        "d5_hanayama": (35.5432, 139.7644),
        "d5_tiat": (35.5453, 139.7685),
    }

    # Day 4 Tokyo Marathon Official Course waypoints along closed avenues (foot profile ignores one-way detours)
    marathon_wps = [
        (35.6896, 139.6917),  # 東京都廳起點
        (35.6939, 139.7011),  # 新宿大ガード東
        (35.6912, 139.7360),  # 市ヶ谷外堀
        (35.7021, 139.7451),  # 飯田橋
        (35.6959, 139.7576),  # 神保町
        (35.6968, 139.7707),  # 須田町
        (35.7077, 139.7728),  # 上野広小路折返
        (35.6968, 139.7707),  # 須田町回神田
        (35.6820, 139.7736),  # 日本橋
        (35.7033, 139.7911),  # 蔵前
        (35.7108, 139.7964),  # 浅草雷門折返
        (35.7033, 139.7911),  # 回蔵前
        (35.6961, 139.7972),  # 両国
        (35.6821, 139.8005),  # 清澄白河
        (35.6719, 139.7985),  # 門前仲町(富岡八幡宮折返)
        (35.6821, 139.8005),  # 回清澄白河
        (35.6961, 139.7972),  # 回両国
        (35.6820, 139.7736),  # 回日本橋
        (35.6712, 139.7651),  # 銀座四丁目
        (35.6749, 139.7595),  # 日比谷
        (35.6476, 139.7478),  # 田町(芝五丁目折返)
        (35.6749, 139.7595),  # 回日比谷
        (35.6812, 139.7671),  # 東京車站行幸通終點
    ]
    marathon_res = route_street(marathon_wps, "foot", wc)

    bundle = {
        "D1": [
            # 羽田T3 -> 台場EXPO: 東京單軌 -> 天王洲アイル -> 臨海線
            rail("monorail", "haneda_t3_mono", "tennozu_mono", "東京單軌電車（羽田T3 → 天王洲アイル・約17分）"),
            walk(st["tennozu_mono"], st["tennozu_rinkai"], "天王洲アイル站轉乘步行"),
            rail("rinkai", "tennozu_rinkai", "tokyo_teleport", "臨海線（天王洲アイル → 東京テレポート・約4分）"),
            walk(st["tokyo_teleport"], P["d1_odaiba"], "站出步進台場 DiverCity / EXPO"),
            # 台場 -> 淺草橋飯店: お台場海浜公園 -> 百合海鷗號(過彩虹大橋) -> 新橋轉淺草線 -> 淺草橋
            walk(P["d1_odaiba"], st["odaiba_kaihin"], "步至お台場海浜公園站"),
            rail("yurikamome", "odaiba_kaihin", "shimbashi_yuri", "百合海鷗號（跨彩虹大橋 → 新橋・約13分）"),
            rail("keikyu_asakusa", "shimbashi_toei", "asakusabashi_toei", "都營淺草線（新橋 → 淺草橋・約13分）"),
            walk(st["asakusabashi_toei"], P["hotel"], "淺草橋站步進飯店"),
            # 淺草橋飯店 -> 本鄉 STEP SPORTS: JR 總武線各停直達水道橋
            walk(P["hotel"], st["asakusabashi_jr"], "步至 JR 淺草橋站"),
            rail("sobu", "asakusabashi_jr", "suidobashi_jr", "JR 中央・總武線（淺草橋 → 水道橋・約7分直達）"),
            walk(st["suidobashi_jr"], P["d1_step"], "水道橋東口步至 STEP SPORTS 本鄉"),
            # 本鄉 -> 上野 LA COCORICO: 水道橋 JR -> 秋葉原轉山手/京濱東北 -> 上野
            walk(P["d1_step"], st["suidobashi_jr"], "返水道橋站"),
            rail("sobu", "suidobashi_jr", "akihabara_jr", "JR 總武線（水道橋 → 秋葉原・約4分）"),
            rail("keihin", "akihabara_jr", "ueno_jr", "JR 山手／京濱東北線（秋葉原 → 上野・約3分）"),
            walk(st["ueno_jr"], P["d1_ueno_coco"], "不忍口步至 LA COCORICO"),
            # 上野 -> 御徒町: 徒步
            walk(P["d1_ueno_coco"], P["d1_okachimachi"], "阿美橫丁徒步往御徒町"),
            # 御徒町 -> 柳橋全家 / 飯店: JR 御徒町 -> 秋葉原轉總武 -> 淺草橋
            walk(P["d1_okachimachi"], st["okachimachi_jr"], "步至 JR 御徒町站"),
            rail("keihin", "okachimachi_jr", "akihabara_jr", "JR 山手／京濱東北線（御徒町 → 秋葉原・約2分）"),
            rail("sobu", "akihabara_jr", "asakusabashi_jr", "JR 總武線（秋葉原 → 淺草橋・約2分）"),
            walk(st["asakusabashi_jr"], P["d1_famima"], "步至柳橋全家＆飯店"),
        ],
        "D2": [
            # 飯店 -> 淺草寺: 都營淺草線
            walk(P["hotel"], st["asakusabashi_toei"], "步至淺草橋 A1"),
            rail("keikyu_asakusa", "asakusabashi_toei", "asakusa_toei", "都營淺草線（淺草橋 → 淺草・約5分）"),
            walk(st["asakusa_toei"], P["d2_sensoji"], "步入雷門・淺草寺"),
            # 淺草寺 -> 龜十 -> 晴空塔 (過吾妻橋): 徒步
            walk(P["d2_sensoji"], P["d2_kameju"], "仲見世通步至雷門龜十"),
            walk(P["d2_kameju"], P["d2_chibo"], "過吾妻橋直抵晴空塔城"),
            # 押上 -> 國立新美術館: 半藏門線 -> 表參道同月台對面轉千代田線 -> 乃木坂
            walk(P["d2_chibo"], st["oshiage_metro"], "步入押上站"),
            rail("hanzomon", "oshiage_metro", "omotesando_metro", "半藏門線（押上 → 表參道・約33分）"),
            rail("chiyoda", "omotesando_metro", "nogizaka_metro", "千代田線（表參道對面轉乘 → 乃木坂・約2分）"),
            walk(st["nogizaka_metro"], P["d2_nact"], "6出口直結國立新美術館"),
            # 國立新美術館 -> だし茶漬け えん -> 六本木之丘森美術館: 徒步
            walk(P["d2_nact"], P["d2_en"], "六本木徒步至 North Tower"),
            walk(P["d2_en"], P["d2_mori"], "連通道步至森美術館"),
            # 六本木之丘 -> 柳橋超市/飯店: 大江戶線 -> 大門轉淺草線 -> 淺草橋
            walk(P["d2_mori"], st["roppongi_oedo"], "步至大江戶線六本木站"),
            rail("oedo", "roppongi_oedo", "daimon_oedo", "都營大江戶線（六本木 → 大門・約6分）"),
            rail("keikyu_asakusa", "daimon_asakusa", "asakusabashi_toei", "都營淺草線（大門 → 淺草橋・約14分）"),
            walk(st["asakusabashi_toei"], P["d2_maruetsu"], "步至柳橋超市＆飯店"),
        ],
        "D3": [
            # 淺草橋 -> 皇居(半藏門): 淺草線 -> 日本橋/三越前轉半藏門線 -> 半藏門
            walk(P["hotel"], st["asakusabashi_toei"], "步至淺草橋站"),
            rail("keikyu_asakusa", "asakusabashi_toei", "nihombashi_toei", "都營淺草線（淺草橋 → 日本橋・約5分）"),
            walk(st["nihombashi_toei"], st["mitsukoshimae_metro"], "站內通道至三越前"),
            rail("hanzomon", "mitsukoshimae_metro", "hanzomon_metro", "半藏門線（三越前 → 半藏門・約8分）"),
            walk(st["hanzomon_metro"], P["d3_kokyo"], "步抵皇居外苑/跑者驛站"),
            # 皇居 -> 國立競技場: 半藏門線 -> 青山一丁目轉大江戶線
            walk(P["d3_kokyo"], st["hanzomon_metro"], "步返半藏門站"),
            rail("hanzomon", "hanzomon_metro", "aoyama_oedo", "半藏門線（半藏門 → 青山一丁目・約4分）"),
            rail("oedo", "aoyama_oedo", "kokuritsu_oedo", "都營大江戶線（青山一丁目 → 國立競技場・約2分）"),
            walk(st["kokuritsu_oedo"], P["d3_stadium"], "步至國立競技場 Gate E"),
            # 國立競技場 -> 澀谷 Miraflores: 大江戶線 -> 青山一丁目轉半藏門線 -> 澀谷
            walk(P["d3_stadium"], st["kokuritsu_oedo"], "進國立競技場站"),
            rail("oedo", "kokuritsu_oedo", "aoyama_oedo", "都營大江戶線（國立競技場 → 青山一丁目・約2分）"),
            rail("hanzomon", "aoyama_oedo", "shibuya_metro", "半藏門線（青山一丁目 → 澀谷・約4分）"),
            walk(st["shibuya_metro"], P["d3_miraflores"], "步至櫻之丘 Miraflores"),
            # Miraflores -> 澀谷 PARCO / 宮下 / 原宿運動三店: 徒步
            walk_chain([P["d3_miraflores"], P["d3_harajuku"], (35.6649, 139.7024), (35.6665, 139.7052)], "澀谷PARCO→宮下→原宿Oakley/PUMA徒步"),
            # 原宿/澀谷 -> 羽根木公園: 步返澀谷站搭京王井之頭線 -> 東松原
            walk((35.6665, 139.7052), st["shibuya_keio"], "返澀谷京王線入口"),
            rail("inokashira", "shibuya_keio", "higashi_matsubara", "京王井之頭線（澀谷 → 東松原・約9分）"),
            walk(st["higashi_matsubara"], P["d3_hanegi"], "東松原步入羽根木公園"),
            # 羽根木公園 -> 西新宿希爾頓: 小田急 梅ヶ丘 -> 新宿 + 地下連通道
            walk(P["d3_hanegi"], st["umegaoka"], "步往南至梅ヶ丘站"),
            rail("odakyu", "umegaoka", "shinjuku_odakyu", "小田急線（梅ヶ丘 → 新宿・約12–15分）"),
            walk(st["shinjuku_odakyu"], P["d3_hilton"], "新宿西口地下道步抵希爾頓"),
            # 希爾頓 -> 都廳 -> 三國一 -> 新宿 Alpen
            walk(P["d3_hilton"], P["d3_tocho"], "步至東京都廳展望室"),
            walk(P["d3_tocho"], P["d3_sangoku"], "中央通步至西口三國一"),
            walk(P["d3_sangoku"], P["d3_alpen"], "穿越西口往東口 Alpen TOKYO"),
            # 新宿 Alpen -> 淺草橋飯店: JR 總武線直達
            walk(P["d3_alpen"], st["shinjuku_jr"], "步入 JR 新宿站"),
            rail("sobu", "shinjuku_jr", "asakusabashi_jr", "JR 中央・總武線（新宿 → 淺草橋・約22分直達）"),
            walk(st["asakusabashi_jr"], P["hotel"], "返抵淺草橋飯店"),
        ],
        "D4": [
            # 淺草橋 -> 都廳起點: JR 總武線直達新宿 + 步進都廳
            walk(P["hotel"], st["asakusabashi_jr"], "早起步至 JR 淺草橋站"),
            rail("sobu", "asakusabashi_jr", "shinjuku_jr", "JR 總武線（淺草橋 → 新宿・約22分直達起點區）"),
            walk(st["shinjuku_jr"], P["d4_tocho"], "西口步入東京都廳起點檢錄區"),
            # 東京馬拉松官方實際路線 (42.195km)
            {"kind": "marathon", "label": f"2027 東京馬拉松官方賽道主線（{round(marathon_res['dist_m']/1000, 1)} km｜都廳→上野→淺草→門前仲町→銀座→田町→東京車站）", "pts": marathon_res["pts"]},
            # 終點東京車站 -> 淺草橋飯店午休 + 淺草橋 -> 新橋 Y's Road
            walk(P["d4_finish"], st["tokyo_jr"], "丸之內步進東京站"),
            rail("keihin", "tokyo_jr", "akihabara_jr", "JR 山手／京濱東北線（東京 → 秋葉原・約4分）"),
            rail("sobu", "akihabara_jr", "asakusabashi_jr", "JR 總武線（秋葉原 → 淺草橋・約2分返飯店冰敷）"),
            walk(P["hotel"], st["asakusabashi_toei"], "午休後步至淺草橋站"),
            rail("keikyu_asakusa", "asakusabashi_toei", "shimbashi_toei", "都營淺草線（淺草橋 → 新橋・約11分直達）"),
            walk(st["shimbashi_toei"], P["d4_ys"], "步至 Y's Road 新橋三鐵館"),
            # 新橋 -> 高輪 -> 秋葉原 -> 上野 (JR 山手/京濱東北)
            walk(P["d4_ys"], st["shimbashi_jr"], "步入 JR 新橋站"),
            rail("keihin", "shimbashi_jr", "takanawa_jr", "JR 山手／京濱東北線（新橋 → 高輪ゲートウェイ・約7分）"),
            walk(st["takanawa_jr"], P["d4_takanawa"], "步至 NEWoMan 高輪 LUFTBAUM"),
            walk(P["d4_takanawa"], st["takanawa_jr"], "返高輪ゲートウェイ站"),
            rail("keihin", "takanawa_jr", "akihabara_jr", "JR 山手／京濱東北線（高輪 → 秋葉原・約15分直達）"),
            walk(st["akihabara_jr"], P["d4_akiba"], "步入秋葉原電器唐吉動漫區"),
            walk(P["d4_akiba"], st["akihabara_jr"], "返 JR 秋葉原站"),
            rail("keihin", "akihabara_jr", "ueno_jr", "JR 山手／京濱東北線（秋葉原 → 上野・約3分）"),
            walk(st["ueno_jr"], P["d4_toriko"], "步入鳥光國慶功宴"),
            # 上野 -> 淺草 ROCKZA (跑者銀座線) + ROCKZA -> 淺草橋返房
            walk(P["d4_toriko"], st["ueno_ginza"], "步入銀座線上野站"),
            rail("ginza", "ueno_ginza", "tawaramachi_ginza", "東京Metro銀座線（上野 → 田原町・約3分）"),
            walk(st["tawaramachi_ginza"], P["d4_rockza"], "步進淺草六區 ROCKZA 劇場"),
            walk(P["d4_rockza"], st["asakusa_toei"], "散場步至都營淺草站"),
            rail("keikyu_asakusa", "asakusa_toei", "asakusabashi_toei", "都營淺草線（淺草 → 淺草橋返飯店・約5分）"),
        ],
        "D5": [
            walk(P["hotel"], st["asakusabashi_toei"], "退房步至淺草橋 A1"),
            rail("keikyu_asakusa", "asakusabashi_toei", "haneda_t3_keikyu", "都營淺草線直通京急機場快特（淺草橋 → 羽田T3・約38分免換車）"),
            walk(st["haneda_t3_keikyu"], P["d5_haneda"], "入 T3 出發大廳退稅寄行李"),
            walk(P["d5_haneda"], P["d5_hanayama"], "T3 室內連通道步進羽田機場花園 1F 花山烏龍麵"),
            walk(P["d5_hanayama"], P["d5_tiat"], "返 T3 託運過安檢領取 TIAT 免稅品"),
        ],
    }

    # Verify max segment gap and stats
    for day, segs in bundle.items():
        total_pts = 0
        max_gap = 0
        for s in segs:
            pts = s["pts"]
            total_pts += len(pts)
            for i in range(len(pts) - 1):
                g = haversine_m(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
                if g > max_gap:
                    max_gap = g
        print(f"{day}: segments={len(segs)}, total_pts={total_pts}, max_vertex_gap={round(max_gap)}m")

    open(OUT_JSON, "w").write(json.dumps(bundle, ensure_ascii=False))
    print("Wrote", OUT_JSON, "size=", os.path.getsize(OUT_JSON))


if __name__ == "__main__":
    main()
