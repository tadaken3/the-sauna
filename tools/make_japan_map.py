"""日本地図のドット絵のデータ（sauna_inc/view/japan.py）を作る。

県境のもと: Natural Earth 5.1.2 の admin-1（1:10m、パブリックドメイン。naturalearthdata.com）。
使い方: python3 tools/make_japan_map.py <都道府県の GeoJSON>
  GeoJSON は feature ごとに properties.code（1～47 の県番号）を持つもの。
"""

import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PREFS = ("hokkaido aomori iwate miyagi akita yamagata fukushima ibaraki tochigi gunma saitama chiba tokyo kanagawa "
         "niigata toyama ishikawa fukui yamanashi nagano gifu shizuoka aichi mie shiga kyoto osaka hyogo nara wakayama "
         "tottori shimane okayama hiroshima yamaguchi tokushima kagawa ehime kochi fukuoka saga nagasaki kumamoto oita "
         "miyazaki kagoshima okinawa").split()
W, H, K = 222, 208, 13.6            # 絵の大きさと、緯度 1 度のドット数
WEST, NORTH = 128.5, 45.6
LON = math.cos(math.radians(38))
FINE = 5                            # 1 ドットを 5×5 に分けて、いちばん多い県にする
OKINAWA = (14, 14, 24.0, 127.6, 26.95)   # 左上の別枠: x, y, 1 度のドット数, 西の端, 北の端
# もとのデータにない北方領土（この大きさでは数ドットなので、おおよその形）
NORTHERN = [
    [(145.42, 43.72), (145.65, 43.72), (146.10, 44.00), (146.57, 44.42), (146.30, 44.44), (145.85, 44.15), (145.55, 43.95)],
    [(146.85, 44.42), (147.10, 44.42), (147.90, 44.85), (148.88, 45.35), (148.80, 45.52), (147.90, 45.25), (147.20, 44.80)],
    [(146.62, 43.78), (146.90, 43.75), (146.92, 43.88), (146.65, 43.89)],
    [(145.95, 43.42), (146.33, 43.48), (146.33, 43.58), (145.98, 43.50)],
]


def rings(geometry):
    polys = geometry["coordinates"] if geometry["type"] == "MultiPolygon" else [geometry["coordinates"]]
    return [poly[0] for poly in polys]


def fill(points, code, votes):
    """多角形の中の細かい点に票を入れる（points は細かいドットの座標）。"""
    ys = [y for _, y in points]
    for row in range(max(0, math.floor(min(ys))), min(H * FINE - 1, math.ceil(max(ys))) + 1):
        y, cross = row + 0.5, []
        for (x0, y0), (x1, y1) in zip(points, points[1:] + points[:1]):
            if (y0 <= y) != (y1 <= y):
                cross.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        cross.sort()
        for a, b in zip(cross[::2], cross[1::2]):
            for col in range(max(0, math.ceil(a - 0.5)), min(W * FINE - 1, math.floor(b - 0.5)) + 1):
                votes.setdefault((col // FINE, row // FINE), Counter())[code] += 1


def main(path):
    votes = {}
    for f in json.load(open(path, encoding="utf-8"))["features"]:
        code = int(f["properties"]["code"])
        for ring in rings(f["geometry"]) + (NORTHERN if code == 1 else []):
            south, west = max(p[1] for p in ring), max(p[0] for p in ring)
            if code == 47:
                x, y, k, lon, lat = OKINAWA
                if west < lon:                       # 宮古・八重山は枠の外
                    continue
            else:
                x, y, k, lon, lat = 0, 0, K, WEST, NORTH
                if south < 30.2:                     # 奄美と小笠原は、はぶく
                    continue
            fill([((x + (a - lon) * LON * k) * FINE, (y + (lat - b) * k) * FINE) for a, b in ring], code, votes)
    dot = {}
    for at, c in votes.items():
        if sum(c.values()) >= FINE * FINE * 0.45:
            dot[at] = c.most_common(1)[0][0]
    # 県ざかいの線: 右か下がちがう県なら、そのドットをあける
    line = {(x, y) for (x, y), c in dot.items() if any(dot.get(n, c) != c for n in ((x + 1, y), (x, y + 1)))}
    runs = {p: [] for p in PREFS}
    for y in range(H):
        x = 0
        while x < W:
            c = dot.get((x, y)) if (x, y) not in line else None
            n = 1
            while c and dot.get((x + n, y)) == c and (x + n, y) not in line:
                n += 1
            if c:
                runs[PREFS[c - 1]].append(f"{x},{y},{n}")
            x += n
    out = ['"""日本地図のドット絵。tools/make_japan_map.py が作る（手で直さない）。',
           "", "県境のもとは Natural Earth（パブリックドメイン）。県 → 横にぬるところ「x,y,幅」の並び。", '"""', "",
           f"W, H = {W}, {H}", "RUNS = {"]
    for p, r in runs.items():
        out.append(f'    "{p}": (')
        text = " ".join(r)
        while text:
            cut = len(text) if len(text) <= 104 else text.rfind(" ", 0, 104) + 1
            out.append(f'        "{text[:cut]}"')
            text = text[cut:]
        out[-1] += "),"
    (ROOT / "sauna_inc/view/japan.py").write_text("\n".join(out + ["}"]) + "\n", encoding="utf-8")
    print({p: sum(int(q.split(",")[2]) for q in r) for p, r in runs.items()})


if __name__ == "__main__":
    main(sys.argv[1])
