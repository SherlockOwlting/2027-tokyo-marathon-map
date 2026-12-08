import json
import os
import time
import urllib.parse
import urllib.request

CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tracks_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

RELS = {
    "monorail": 9251462,     # 東京モノレール 羽田<->浜松町
    "keikyu_ap": 9499448,    # 京急空港線 羽田<->京急蒲田
    "ap_kaitoku": 9434683,   # エアポート快特 羽田->浅草橋->浅草
    "asakusa": 3302734,      # 都営浅草線 西馬込->押上
    "rinkai": 3304256,       # りんかい線 新木場->大崎
    "yurikamome": 3670770,   # ゆりかもめ 豊洲->新橋
    "sobu": 3351488,         # JR中央・総武緩行線 千葉->三鷹
    "yamanote": 1972920,     # JR山手線
    "hanzomon": 8026159,     # 東京メトロ半蔵門線 押上->渋谷
    "chiyoda": 443284,       # 東京メトロ千代田線
    "ginza": 8026074,        # 東京メトロ銀座線 渋谷->浅草
    "oedo": 8019883,         # 都営大江戸線 都庁前->光が丘
    "inokashira": 11602038,  # 京王井の頭線 渋谷=>吉祥寺
    "odakyu": 9483158,       # 小田急小田原線
    "marunouchi": 8015932,   # 東京メトロ丸ノ内線
}

BBOX = "35.53,139.63,35.74,139.84"
ENDPOINTS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

for key, rid in RELS.items():
    out_path = os.path.join(CACHE_DIR, f"{key}_{rid}.json")
    if os.path.exists(out_path) and os.path.getsize(out_path) > 100:
        print(f"[CACHED] {key}")
        continue
    # Minimal fast Overpass query: only ways with geometry inside Tokyo bbox
    q = f"""[out:json][timeout:18];
relation({rid})->.rel;
way(r.rel)({BBOX});
out geom;"""
    for attempt in range(4):
        ep = ENDPOINTS[attempt % len(ENDPOINTS)]
        try:
            req = urllib.request.Request(
                ep,
                data=("data=" + urllib.parse.quote(q)).encode(),
                headers={"User-Agent": "2027TokyoMapBuilder/1.0"},
            )
            with urllib.request.urlopen(req, timeout=22) as r:
                obj = json.loads(r.read().decode("utf-8"))
                open(out_path, "w").write(json.dumps(obj, ensure_ascii=False))
                ways = len(obj.get("elements", []))
                print(f"[OK] {key} ({rid}) via {ep.split('/')[2]}: ways={ways}")
                break
        except Exception as e:
            print(f"[RETRY {attempt+1}] {key} ({ep.split('/')[2]}): {e}")
            time.sleep(1.5)
