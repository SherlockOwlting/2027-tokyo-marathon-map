import heapq
import json
import math
import os
import urllib.parse
import urllib.request

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(TOOLS_DIR, "tracks_cache")
WALK_CACHE_FILE = os.path.join(TOOLS_DIR, "walk_cache.json")
OUT_JSON = os.path.join(TOOLS_DIR, "routes_bundle.json")
STATIONS_FILE = os.path.join(TOOLS_DIR, "osm_stations.json")


def haversine_m(lat1, lon1, lat2, lon2):
    R = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


def load_station_coords():
    raw = json.load(open(STATIONS_FILE))["elements"]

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
        "ueno_ginza": (35.71189, 139.77535),
        "okachimachi_jr": find("御徒町", "東日本旅客鉄道"),
        "asakusa_toei": (35.70894, 139.79647),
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

    unique_keys = list(pts.keys())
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

    HOTEL = {"name": "淺草橋 Belmont Hotel", "lat": 35.6974, "lng": 139.7860, "query": "Belmont Hotel Tokyo Asakusabashi"}

    # Canonical stop metadata matching index.html ITINERARY
    STOPS = {
        "D1": [
            ("羽田機場 T3", 35.5446, 139.7676, "Haneda Airport Terminal 3"),
            ("台場 EXPO・DiverCity", 35.6298, 139.7755, "Tokyo Big Sight DiverCity Tokyo Plaza"),
            ("淺草橋飯店入住", 35.6974, 139.7860, "Belmont Hotel Tokyo Asakusabashi"),
            ("本鄉 STEP SPORTS", 35.7042, 139.7568, "STEP SPORTS TOKYO FLAGSHIP STORE 本郷"),
            ("上野 LA COCORICO", 35.7138, 139.7773, "LA COCORICO Ueno"),
            ("御徒町泳具藥妝＆Seria 上野丸井", 35.7074, 139.7747, "スポーツジュエン アメ横館 上野"),
            ("柳橋全家 → 20:50 返房", 35.6971, 139.7868, "ファミリーマート 台東柳橋一丁目店"),
        ],
        "D2": [
            ("淺草寺・雷門・隅田公園", 35.7148, 139.7967, "Senso-ji Temple Asakusa"),
            ("龜十銅鑼燒", 35.7111, 139.7960, "Kameju Asakusa"),
            ("千房大阪燒 7F", 35.7101, 139.8107, "Chibo Tokyo Solamachi"),
            ("晴空塔展望台＆Solamachi", 35.7101, 139.8107, "Tokyo Skytree"),
            ("國立新美術館", 35.6653, 139.7263, "The National Art Center Tokyo"),
            ("だし茶漬け えん", 35.6612, 139.7306, "Dashi Chazuke En Roppongi Hills"),
            ("六本木之丘＆森美術館 53F", 35.6605, 139.7292, "Mori Art Museum Roppongi Hills"),
            ("柳橋超市 → 20:35 返房", 35.6980, 139.7881, "マルエツ プチ 柳橋二丁目店"),
        ],
        "D3": [
            ("皇居 5K 試跑／太太睡飽", 35.6852, 139.7528, "Imperial Palace Running Station Tokyo"),
            ("外苑＆國立競技場導覽", 35.6779, 139.7145, "Japan National Stadium Tokyo"),
            ("澀谷 Miraflores", 35.6562, 139.7016, "Miraflores Shibuya Sakuragaoka"),
            ("澀谷 RADIO EVA・原宿運動三店", 35.6620, 139.6987, "RADIO EVA STORE Shibuya PARCO"),
            ("羽根木公園賞梅", 35.6578, 139.6552, "Hanegi Park Setagaya"),
            ("東京新宿希爾頓活動", 35.6924, 139.6911, "Hilton Tokyo Nishi-Shinjuku"),
            ("東京都廳 45F（錯峰黃昏景）", 35.6896, 139.6917, "Tokyo Metropolitan Government Building Observatories"),
            ("三國一烏龍麵＆17:40 Map Camera", 35.6901, 139.6976, "三国一 西口店 新宿"),
            ("新宿 Alpen・KIDDY LAND・Seria → 20:15 返房", 35.6908, 139.7024, "Alpen TOKYO Shinjuku"),
        ],
        "D4": [
            ("都廳起跑正賽／太太東京站大丸・3COINS", 35.6896, 139.6917, "Tokyo Metropolitan Government Building"),
            ("丸之內會合喝一保堂 → 午休", 35.6812, 139.7671, "Tokyo Station Gyoko-dori"),
            ("新橋 Y's Road 三鐵館", 35.6664, 139.7575, "Y's Road Shimbashi Triathlon"),
            ("NEWoMan 高輪 LUFTBAUM", 35.6364, 139.7401, "NEWoMan高輪 LUFTBAUM"),
            ("秋葉原 BicCamera・唐吉・Animate", 35.6984, 139.7731, "BicCamera AKIBA Akihabara"),
            ("上野 鳥光國（慶功宴）", 35.7124, 139.7745, "鳥光國 上野の森さくらテラス店"),
            ("太太 20:20 返房／跑者淺草 ROCKZA", 35.7135, 139.7932, "Asakusa Rockza Theater"),
        ],
        "D5": [
            ("淺草橋退房直達羽田 T3", 35.6974, 139.7860, "Asakusabashi Station"),
            ("羽田 T3 3F 退稅機＆寄行李", 35.5446, 139.7676, "Haneda Airport Terminal 3"),
            ("五代目花山烏龍麵", 35.5432, 139.7644, "五代目 花山うどん 羽田エアポートガーデン店"),
            ("TIAT 95折免稅 → 14:15 返台", 35.5453, 139.7685, "Haneda Airport Terminal 3"),
        ],
    }

    def pt(day, idx):
        if idx == -1:
            return (HOTEL["lat"], HOTEL["lng"])
        s = STOPS[day][idx]
        return (s[1], s[2])

    def meta(day, idx):
        if idx == -1:
            return HOTEL
        s = STOPS[day][idx]
        return {"name": s[0], "lat": s[1], "lng": s[2], "query": s[3]}

    def make_leg(day, from_idx, to_idx, travel_mode, summary, segs, override_from=None, override_to=None):
        fm = override_from if override_from else meta(day, from_idx)
        tm = override_to if override_to else meta(day, to_idx)
        return {
            "id": f"{day}_{from_idx}_{to_idx}",
            "fromIdx": from_idx,
            "toIdx": to_idx,
            "fromName": fm["name"],
            "fromLat": fm["lat"],
            "fromLng": fm["lng"],
            "fromQuery": fm["query"],
            "toName": tm["name"],
            "toLat": tm["lat"],
            "toLng": tm["lng"],
            "toQuery": tm["query"],
            "travelMode": travel_mode,
            "summary": summary,
            "segments": segs,
        }

    # Day 4 Tokyo Marathon Official Course waypoints
    marathon_wps = [
        (35.6896, 139.6917), (35.6939, 139.7011), (35.6912, 139.7360),
        (35.7021, 139.7451), (35.6959, 139.7576), (35.6968, 139.7707),
        (35.7077, 139.7728), (35.6968, 139.7707), (35.6820, 139.7736),
        (35.7033, 139.7911), (35.7108, 139.7964), (35.7033, 139.7911),
        (35.6961, 139.7972), (35.6821, 139.8005), (35.6719, 139.7985),
        (35.6821, 139.8005), (35.6961, 139.7972), (35.6820, 139.7736),
        (35.6712, 139.7651), (35.6749, 139.7595), (35.6476, 139.7478),
        (35.6749, 139.7595), (35.6812, 139.7671),
    ]
    marathon_res = route_street(marathon_wps, "foot", wc)

    bundle = {
        "D1": [
            make_leg("D1", 0, 1, "transit", "東京單軌(區間快速/普通)→天王洲アイル轉臨海線 (約31–38分)", [
                rail("monorail", "haneda_t3_mono", "tennozu_mono", "東京單軌電車（羽田T3 3F 2番線區間快速/普通 → 天王洲アイル・約14–17分，勿搭空港快速）"),
                walk(st["tennozu_mono"], st["tennozu_rinkai"], "天王洲アイル南口轉乘臨海線步行"),
                rail("rinkai", "tennozu_rinkai", "tokyo_teleport", "臨海線 2番線新木場行（天王洲アイル → 東京電訊港・約4分／下站國際展示場 EXPO）"),
                walk(st["tokyo_teleport"], pt("D1", 1), "步進台場 DiverCity / 轉往 Big Sight EXPO"),
            ]),
            make_leg("D1", 1, 2, "transit", "百合海鷗號→新橋轉都營淺草線 (約41–46分)", [
                walk(pt("D1", 1), st["odaiba_kaihin"], "步至お台場海浜公園站"),
                rail("yurikamome", "odaiba_kaihin", "shimbashi_yuri", "百合海鷗號（跨彩虹大橋 → 新橋・約13分）"),
                rail("keikyu_asakusa", "shimbashi_toei", "asakusabashi_toei", "都營淺草線（新橋 → 淺草橋・約13分）"),
                walk(st["asakusabashi_toei"], pt("D1", 2), "淺草橋站步進飯店"),
            ]),
            make_leg("D1", 2, 3, "transit", "JR 中央・總武線直達水道橋 (車程7–8分)", [
                walk(pt("D1", 2), st["asakusabashi_jr"], "步至 JR 淺草橋站"),
                rail("sobu", "asakusabashi_jr", "suidobashi_jr", "JR 中央・總武線（淺草橋 → 水道橋・約7分直達）"),
                walk(st["suidobashi_jr"], pt("D1", 3), "水道橋東口步至 STEP SPORTS 本鄉"),
            ]),
            make_leg("D1", 3, 4, "transit", "JR 總武線→秋葉原轉山手/京濱東北至上野 (約15分)", [
                walk(pt("D1", 3), st["suidobashi_jr"], "返 JR 水道橋站"),
                rail("sobu", "suidobashi_jr", "akihabara_jr", "JR 總武線（水道橋 → 秋葉原・約4分）"),
                rail("keihin", "akihabara_jr", "ueno_jr", "JR 山手／京濱東北線（秋葉原 → 上野・約3分）"),
                walk(st["ueno_jr"], pt("D1", 4), "不忍口步至 LA COCORICO 上野"),
            ]),
            make_leg("D1", 4, 5, "walking", "阿美橫丁南下徒步往御徒町 (約8分)", [
                walk(pt("D1", 4), pt("D1", 5), "阿美橫丁徒步往御徒町"),
            ]),
            make_leg("D1", 5, 6, "transit", "JR 御徒町→秋葉原轉總武線至淺草橋 (約12分)", [
                walk(pt("D1", 5), st["okachimachi_jr"], "步至 JR 御徒町站"),
                rail("keihin", "okachimachi_jr", "akihabara_jr", "JR 山手／京濱東北線（御徒町 → 秋葉原・約2分）"),
                rail("sobu", "akihabara_jr", "asakusabashi_jr", "JR 總武線（秋葉原 → 淺草橋・約2分）"),
                walk(st["asakusabashi_jr"], pt("D1", 6), "步至柳橋全家＆飯店"),
            ]),
        ],
        "D2": [
            make_leg("D2", -1, 0, "transit", "都營淺草線直達淺草 (車程5分)", [
                walk(pt("D2", -1), st["asakusabashi_toei"], "步至淺草橋 A1"),
                rail("keikyu_asakusa", "asakusabashi_toei", "asakusa_toei", "都營淺草線（淺草橋 → 淺草・約5分）"),
                walk(st["asakusa_toei"], pt("D2", 0), "步入雷門・淺草寺"),
            ]),
            make_leg("D2", 0, 1, "walking", "仲見世通徒步至雷門龜十 (約4分)", [
                walk(pt("D2", 0), pt("D2", 1), "仲見世通步至雷門龜十"),
            ]),
            make_leg("D2", 1, 2, "walking", "徒步過吾妻橋直抵晴空塔城 (約18分)", [
                walk(pt("D2", 1), pt("D2", 2), "過吾妻橋直抵晴空塔城"),
            ]),
            make_leg("D2", 2, 3, "walking", "晴空塔 Solamachi 同棟館內移動 (約3分)", [
                {"kind": "walk", "label": "晴空塔城 7F → 4F 展望台入口（同棟直達）", "pts": [[35.7101, 139.8107], [35.7101, 139.8098], [35.7101, 139.8107]]},
            ]),
            make_leg("D2", 3, 4, "transit", "押上半藏門線→表參道轉千代田線→乃木坂 (約40–44分)", [
                walk(pt("D2", 3), st["oshiage_metro"], "步入押上站"),
                rail("hanzomon", "oshiage_metro", "omotesando_metro", "半藏門線（押上 → 表參道・約33分）"),
                rail("chiyoda", "omotesando_metro", "nogizaka_metro", "千代田線（表參道對面轉乘 → 乃木坂・約2分）"),
                walk(st["nogizaka_metro"], pt("D2", 4), "6出口直結國立新美術館"),
            ]),
            make_leg("D2", 4, 5, "walking", "六本木街區徒步至 North Tower (約8分)", [
                walk(pt("D2", 4), pt("D2", 5), "六本木徒步至 North Tower"),
            ]),
            make_leg("D2", 5, 6, "walking", "六本木之丘連通道徒步至森美術館 (約3分)", [
                walk(pt("D2", 5), pt("D2", 6), "連通道步至森美術館"),
            ]),
            make_leg("D2", 6, 7, "transit", "都營大江戶線→大門轉淺草線至淺草橋 (約23–25分)", [
                walk(pt("D2", 6), st["roppongi_oedo"], "步至大江戶線六本木站"),
                rail("oedo", "roppongi_oedo", "daimon_oedo", "都營大江戶線（六本木 → 大門・約6分）"),
                rail("keikyu_asakusa", "daimon_asakusa", "asakusabashi_toei", "都營淺草線（大門 → 淺草橋・約14分）"),
                walk(st["asakusabashi_toei"], pt("D2", 7), "步至柳橋超市＆飯店"),
            ]),
        ],
        "D3": [
            make_leg("D3", -1, 0, "transit", "淺草線→日本橋/三越前轉半藏門線 (約20分)", [
                walk(pt("D3", -1), st["asakusabashi_toei"], "步至淺草橋站"),
                rail("keikyu_asakusa", "asakusabashi_toei", "nihombashi_toei", "都營淺草線（淺草橋 → 日本橋・約5分）"),
                walk(st["nihombashi_toei"], st["mitsukoshimae_metro"], "站內通道至三越前"),
                rail("hanzomon", "mitsukoshimae_metro", "hanzomon_metro", "半藏門線（三越前 → 半藏門・約8分）"),
                walk(st["hanzomon_metro"], pt("D3", 0), "步抵皇居外苑/跑者驛站"),
            ]),
            make_leg("D3", 0, 1, "transit", "半藏門線→青山一丁目轉大江戶線 (約15分)", [
                walk(pt("D3", 0), st["hanzomon_metro"], "步返半藏門站"),
                rail("hanzomon", "hanzomon_metro", "aoyama_oedo", "半藏門線（半藏門 → 青山一丁目・約4分）"),
                rail("oedo", "aoyama_oedo", "kokuritsu_oedo", "都營大江戶線（青山一丁目 → 國立競技場・約2分）"),
                walk(st["kokuritsu_oedo"], pt("D3", 1), "步至國立競技場 Gate E"),
            ]),
            make_leg("D3", 1, 2, "transit", "大江戶線→青山一丁目轉半藏門線至澀谷 (約13–15分)", [
                walk(pt("D3", 1), st["kokuritsu_oedo"], "進國立競技場站"),
                rail("oedo", "kokuritsu_oedo", "aoyama_oedo", "都營大江戶線（國立競技場 → 青山一丁目・約2分）"),
                rail("hanzomon", "aoyama_oedo", "shibuya_metro", "半藏門線（青山一丁目 → 澀谷・約4分）"),
                walk(st["shibuya_metro"], pt("D3", 2), "步至櫻之丘 Miraflores"),
            ]),
            make_leg("D3", 2, 3, "walking", "澀谷PARCO→宮下→Cat Street 串聯徒步 (約18分)", [
                walk_chain([pt("D3", 2), pt("D3", 3), (35.6649, 139.7024), (35.6665, 139.7052)], "澀谷PARCO→宮下→原宿Oakley/PUMA徒步"),
            ]),
            make_leg("D3", 3, 4, "transit", "返澀谷搭京王井之頭線至東松原 (約18分)", [
                walk((35.6665, 139.7052), st["shibuya_keio"], "返澀谷京王線入口"),
                rail("inokashira", "shibuya_keio", "higashi_matsubara", "京王井之頭線（澀谷 → 東松原・約9分）"),
                walk(st["higashi_matsubara"], pt("D3", 4), "東松原步入羽根木公園"),
            ]),
            make_leg("D3", 4, 5, "transit", "梅ヶ丘搭小田急線→新宿走西口地下道 (約22–25分)", [
                walk(pt("D3", 4), st["umegaoka"], "步往南至梅ヶ丘站"),
                rail("odakyu", "umegaoka", "shinjuku_odakyu", "小田急線（梅ヶ丘 → 新宿・約12–15分）"),
                walk(st["shinjuku_odakyu"], pt("D3", 5), "新宿西口地下道步抵希爾頓"),
            ]),
            make_leg("D3", 5, 6, "walking", "新宿中央公園旁徒步至東京都廳 (約5分)", [
                walk(pt("D3", 5), pt("D3", 6), "步至東京都廳展望室"),
            ]),
            make_leg("D3", 6, 7, "walking", "中央通徒步往新宿西口三國一 (約8分)", [
                walk(pt("D3", 6), pt("D3", 7), "中央通步至西口三國一"),
            ]),
            make_leg("D3", 7, 8, "walking", "西口 Map Camera 徒步穿越至東口 Alpen TOKYO (約7分)", [
                walk(pt("D3", 7), pt("D3", 8), "由西口 Map Camera 往東口 Alpen TOKYO"),
            ]),
            make_leg("D3", 8, 9, "transit", "新宿搭 JR 中央・總武線直達淺草橋返飯店 (車程22分)", [
                walk(pt("D3", 8), st["shinjuku_jr"], "步入 JR 新宿站"),
                rail("sobu", "shinjuku_jr", "asakusabashi_jr", "JR 中央・總武線（新宿 → 淺草橋・約22分直達）"),
                walk(st["asakusabashi_jr"], pt("D3", -1), "返抵淺草橋飯店"),
            ], override_to=HOTEL),
        ],
        "D4": [
            make_leg("D4", -1, 0, "transit", "JR 總武線直達新宿起點都廳區 (車程22分)", [
                walk(pt("D4", -1), st["asakusabashi_jr"], "早起步至 JR 淺草橋站"),
                rail("sobu", "asakusabashi_jr", "shinjuku_jr", "JR 總武線（淺草橋 → 新宿・約22分直達起點區）"),
                walk(st["shinjuku_jr"], pt("D4", 0), "西口步入東京都廳起點檢錄區"),
            ]),
            make_leg("D4", 0, 1, "walking", "2027 東京馬拉松官方賽道實路 (都廳→淺草→門仲→銀座→田町→東京車站)", [
                {"kind": "marathon", "label": "2027 東京馬拉松賽道主線（都廳→飯田橋→上野→淺草→門仲→銀座→田町→東京車站）", "pts": marathon_res["pts"]},
            ]),
            make_leg("D4", 1, 2, "transit", "東京站返飯店冰敷休 1H 再搭都營淺草線直達新橋", [
                walk(pt("D4", 1), st["tokyo_jr"], "丸之內步進東京站"),
                rail("keihin", "tokyo_jr", "akihabara_jr", "JR 山手／京濱東北線（東京 → 秋葉原・約4分）"),
                rail("sobu", "akihabara_jr", "asakusabashi_jr", "JR 總武線（秋葉原 → 淺草橋・約2分返飯店冰敷）"),
                walk(st["asakusabashi_jr"], pt("D4", -1), "進飯店休息 1 小時"),
                walk(pt("D4", -1), st["asakusabashi_toei"], "午休後步至淺草橋站"),
                rail("keikyu_asakusa", "asakusabashi_toei", "shimbashi_toei", "都營淺草線（淺草橋 → 新橋・約11分直達）"),
                walk(st["shimbashi_toei"], pt("D4", 2), "步至 Y's Road 新橋三鐵館"),
            ]),
            make_leg("D4", 2, 3, "transit", "JR 山手／京濱東北線至高輪ゲートウェイ (車程7分)", [
                walk(pt("D4", 2), st["shimbashi_jr"], "步入 JR 新橋站"),
                rail("keihin", "shimbashi_jr", "takanawa_jr", "JR 山手／京濱東北線（新橋 → 高輪ゲートウェイ・約7分）"),
                walk(st["takanawa_jr"], pt("D4", 3), "步至 NEWoMan 高輪 LUFTBAUM"),
            ]),
            make_leg("D4", 3, 4, "transit", "JR 山手／京濱東北線直達秋葉原 (車程15分)", [
                walk(pt("D4", 3), st["takanawa_jr"], "返高輪ゲートウェイ站"),
                rail("keihin", "takanawa_jr", "akihabara_jr", "JR 山手／京濱東北線（高輪 → 秋葉原・約15分直達）"),
                walk(st["akihabara_jr"], pt("D4", 4), "步入秋葉原電器唐吉動漫區"),
            ]),
            make_leg("D4", 4, 5, "transit", "JR 山手／京濱東北線至上野 (車程3分)", [
                walk(pt("D4", 4), st["akihabara_jr"], "返 JR 秋葉原站"),
                rail("keihin", "akihabara_jr", "ueno_jr", "JR 山手／京濱東北線（秋葉原 → 上野・約3分）"),
                walk(st["ueno_jr"], pt("D4", 5), "步入鳥光國慶功宴"),
            ]),
            make_leg("D4", 5, 6, "transit", "銀座線→田原町往淺草 ROCKZA（太太搭 JR 返淺草橋飯店）", [
                walk(pt("D4", 5), st["ueno_ginza"], "步入銀座線上野站"),
                rail("ginza", "ueno_ginza", "tawaramachi_ginza", "東京Metro銀座線（上野 → 田原町・約3分）"),
                walk(st["tawaramachi_ginza"], pt("D4", 6), "步進淺草六區 ROCKZA 劇場"),
            ]),
            make_leg("D4", 6, 7, "transit", "ROCKZA 散場搭都營淺草線返淺草橋飯店 (約10分)", [
                walk(pt("D4", 6), st["asakusa_toei"], "散場步至都營淺草站"),
                rail("keikyu_asakusa", "asakusa_toei", "asakusabashi_toei", "都營淺草線（淺草 → 淺草橋返飯店・約5分）"),
                walk(st["asakusabashi_toei"], pt("D4", -1), "步返淺草橋飯店休息"),
            ], override_to=HOTEL),
        ],
        "D5": [
            make_leg("D5", 0, 1, "transit", "淺草橋 A1→都營淺草線直通京急機場快特至羽田 T3 (約38分)", [
                walk(pt("D5", -1), st["asakusabashi_toei"], "退房步至淺草橋 A1"),
                rail("keikyu_asakusa", "asakusabashi_toei", "haneda_t3_keikyu", "都營淺草線直通京急機場快特（淺草橋 → 羽田T3・約38分免換車）"),
                walk(st["haneda_t3_keikyu"], pt("D5", 1), "入 T3 出發大廳退稅寄行李"),
            ]),
            make_leg("D5", 1, 2, "walking", "T3 室內連通道徒步至羽田機場花園 1F (約4分)", [
                walk(pt("D5", 1), pt("D5", 2), "T3 室內連通道步進羽田機場花園 1F 花山烏龍麵"),
            ]),
            make_leg("D5", 2, 3, "walking", "返回 T3 託運過安檢領取 TIAT 免稅品 (約5分)", [
                walk(pt("D5", 2), pt("D5", 3), "返 T3 託運過安檢領取 TIAT 免稅品"),
            ]),
        ],
    }

    for d, legs in bundle.items():
        pts = sum(len(s["pts"]) for leg in legs for s in leg["segments"])
        print(f"{d}: legs={len(legs)}, total_pts={pts}")

    open(OUT_JSON, "w").write(json.dumps(bundle, ensure_ascii=False))
    print("Wrote", OUT_JSON, "size=", os.path.getsize(OUT_JSON))


if __name__ == "__main__":
    main()
