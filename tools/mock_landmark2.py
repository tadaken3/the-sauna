"""二つめの名物設備（第 2 章）の見本を描く。企画書 docs/plan_stage_long_2026-12.md の 4-2b 用。ゲームには入っていない。

使い方: SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/mock_landmark2.py
→ docs/mock/landmark2_tokyo.png / landmark2_city.png / landmark2_mountain.png
"""
import math
import os
import random
import sys

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath("docs/mock")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402

pyxel.run = lambda u, d: None
import device  # noqa: E402

device.screen_size = lambda: (512, 288)
device.load = lambda *a, **k: None
for name in ("save", "save_meta", "clear_save", "save_archive"):
    setattr(device, name, lambda *a, **k: None)
device.load_archive = lambda: []
import app as appmod  # noqa: E402

app = appmod.App()
from view import iso as isov  # noqa: E402

C, W, H = isov.C, 400, 240
line, rect = pyxel.line, pyxel.rect


def save(name):
    out = pyxel.Image(W, H)
    out.blt(0, 0, pyxel.screen, 0, 0, W, H)
    out.save(f"{OUT}/landmark2_{name}.png", 3)


def sign(x, y, text, fg="gold", bg="noren0"):
    isov._draw_sign(x, y, text, app.small, fg, bg)


def boards(o, x0, y0, x1, y1, base, seam, step=0.5):
    """床板: 横に目地を入れる。"""
    o.floor(x0, y0, x1, y1, C[base])
    y = y0 + step
    while y < y1:
        line(*o.p(x0, y), *o.p(x1, y), C[seam])
        y += step


def lounger(o, x, y, who=None):
    """寝ころぶイス。who があれば、寝ている人（顔の番号）。"""
    o.box(x, y, x + 0.7, y + 1.5, 3, 1, C["cloth"], C["metal2"], C["stone2"])
    o.box(x, y - 0.1, x + 0.7, y + 0.35, 4, 4, C["cloth"], C["stone2"], C["stone2"])
    if who is not None:
        sx, sy = o.p(x + 0.35, y + 0.8, 5)
        isov.person(sx - 1, sy + 1, who, "lie", mood="totonou")


def tokyo():
    """都心: 夜景のインフィニティ水風呂。屋上の手前のふちまで水が張り、外へこぼれ落ちる。"""
    rnd = random.Random(4)
    o = isov.Iso(W, ox=188, oy=62)
    isov.background(o, "tokyo", H, False, None)
    for row, (top, col) in enumerate(((150, "bldg2"), (178, "bldg1"), (206, "bldg0"))):  # 下に見える、低いビルの群れ
        x = -8 * row
        while x < W:
            w, y = rnd.randint(22, 42), top + rnd.randint(-8, 8)
            rect(x, y, w, H - y, C[col])
            rect(x, y, w, 2, C["asph2"])
            for wy in range(y + 6, H, 7):
                for wx in range(x + 4, x + w - 4, 6):
                    if rnd.random() < 0.38:
                        rect(wx, wy, 2, 3, C[rnd.choice(("win0", "win0", "win1"))])
            x += w + 1
    gw, gd = 17, 10
    # 自分の店のビル（屋上の下）
    for x in range(gw):
        o.quad(o.p(x, gd, -4), o.p(x + 1, gd, -4), o.p(x + 1, gd, -200), o.p(x, gd, -200), C["steel0"])
    o.quad(o.p(gw, 0, -4), o.p(gw, gd, -4), o.p(gw, gd, -200), o.p(gw, 0, -200), C["steel1"])
    for z in range(-34, -200, -24):
        for x in range(gw):
            lit = rnd.random() < 0.55
            o.quad(o.p(x + 0.2, gd, z), o.p(x + 0.8, gd, z), o.p(x + 0.8, gd, z - 13), o.p(x + 0.2, gd, z - 13), C["glow" if lit else "night1"])
        for y in range(gd):
            lit = rnd.random() < 0.55
            o.quad(o.p(gw, y + 0.2, z), o.p(gw, y + 0.8, z), o.p(gw, y + 0.8, z - 13), o.p(gw, y + 0.2, z - 13), C["win0" if lit else "night2"])
    o.quad(o.p(gw, 0), o.p(gw, gd), o.p(gw, gd, -8), o.p(gw, 0, -8), C["conc2"])
    boards(o, 0, 0, gw, gd, "deck1", "deck0")
    for a, b in (((0, 0), (gw, 0)), ((0, 0), (0, 4.6))):  # 奥のガラスの手すり
        pyxel.dither(0.5)
        o.quad(o.p(*a), o.p(*b), o.p(*b, 13), o.p(*a, 13), C["water3"])
        pyxel.dither(1)
        line(*o.p(*a, 13), *o.p(*b, 13), C["metal2"])
    y0 = 4.6  # ここから手前がぜんぶ水
    o.floor(0, y0, gw, gd, C["water0"])
    o.floor(0, y0 + 1.1, gw, gd, C["water1"])
    o.floor(0, y0 - 0.3, gw, y0, C["stone2"])
    o.quad(o.p(0, y0), o.p(gw, y0), o.p(gw, y0, -3), o.p(0, y0, -3), C["tile1"])
    for i in range(1, 17, 2):  # 水の中の明かり
        x, y = o.p(i, y0 + 0.5)
        pyxel.dither(0.5)
        pyxel.elli(x - 9, y - 3, 19, 9, C["water3"])
        pyxel.dither(1)
        rect(x - 1, y, 3, 2, C["glow"])
    for _ in range(95):  # 水に映る街の明かり（たてに短くのびる）
        x, y = rnd.uniform(0.3, gw - 0.3), rnd.uniform(y0 + 1.6, gd - 0.2)
        sx, sy = o.p(x, y)
        rect(sx, sy - 2, 2, rnd.randint(2, 5), C[rnd.choice(("win0", "win0", "neon0", "neon1", "water3"))])
    # ふちからこぼれる水: 手前の面をうすく流れ、下のみぞに落ちる
    o.quad(o.p(0, gd), o.p(gw, gd), o.p(gw, gd, -15), o.p(0, gd, -15), C["water2"])
    for i in range(gw * 6):
        x = i / 6
        line(*o.p(x, gd, -1), *o.p(x, gd, -rnd.randint(6, 15)), C[rnd.choice(("water3", "water1", "towel0"))])
    line(*o.p(0, gd), *o.p(gw, gd), C["towel0"])
    o.box(0, gd, gw, gd + 0.35, -19, 4, C["water1"], C["metal1"], C["metal1"])
    # 奥のデッキ: イス・植木・たき火台
    for x, who in ((1.2, 3), (2.8, None), (4.4, 74), (8.6, 201), (10.2, None), (11.8, 130)):
        lounger(o, x, 1.3, who)
    for x in (0.6, 6.7, 13.6):
        o.box(x, 0.4, x + 0.8, 1.2, 0, 7, C["plant0"], C["conc0"], C["conc1"])
        cx, cy = o.p(x + 0.4, 0.8, 14)
        pyxel.circ(cx, cy, 6, C["plant0"])
        pyxel.circ(cx - 1, cy - 2, 4, C["plant1"])
    o.box(14.6, 0.5, 16.8, 2.7, 0, 24, C["conc2"], C["conc1"], C["conc0"])  # 塔屋（階段の出口）
    o.quad(o.p(15.2, 2.7), o.p(16.2, 2.7), o.p(16.2, 2.7, 17), o.p(15.2, 2.7, 17), C["glow"])
    for x, y, who, pose, mood in ((2.2, 7.2, 65, "bath", "cold"), (5.0, 9.2, 10, "bath", "relax"), (6.6, 9.3, 300, "bath", "relax"),
                                  (10.4, 7.3, 141, "bath", "cold"), (13.2, 9.2, 520, "bath", "totonou"),
                                  (7.7, 3.9, 87, "stand", None), (13.4, 3.7, 212, "stand", None)):
        sx, sy = o.p(x, y)
        if pose == "bath":
            pyxel.ellib(sx - 9, sy - 5, 19, 7, C["water3"])
        isov.person(sx, sy, who, pose, mood=mood, face=-1 if pose == "bath" else 1)
    sign(78, 12, "夜景のインフィニティ水風呂")
    sign(*o.p(15.3, 6.0, 4), "16℃", "water3", "noren0")
    save("tokyo")


def lantern(x, y, col="red"):
    rect(x - 2, y - 1, 5, 1, C["line"])
    rect(x - 3, y, 7, 7, C[col])
    rect(x - 1, y + 1, 2, 5, C["fire1"])
    rect(x - 2, y + 7, 5, 1, C["line"])


WEAR = (("noren1", "noren0"), ("rtile0", "tree1"), ("accent1", "accent0"))  # 館内着の色（地, 帯とえり）


def guest(sx, sy, look, pose, n, mood=None, face=1):
    """館内着（作務衣）の客。上下そろいの色に、V のえりと帯。"""
    base, trim = (C[k] for k in WEAR[n % len(WEAR)])
    keep, isov.PANTS = isov.PANTS, (WEAR[n % len(WEAR)][0],)
    isov.person(sx, sy, look, pose, face=face, clothed=True, mood=mood, own={"tshirt": (base, base)})
    isov.PANTS = keep
    top = sy - (4 if pose == "sit" else 7) - 8
    for k in range(3):  # えり（白い線の V）
        pyxel.pset(sx - 2 + k, top + k, C["towel0"])
        pyxel.pset(sx + 2 - k, top + k, C["towel0"])
    rect(sx - 4, top + 5, 9, 1, trim)


def city():
    """地方都市: 蔵のサ飯横丁。なまこ壁の蔵の中に、屋台が 3 つならぶ。"""
    o = isov.Iso(W, ox=172, oy=88)
    isov.background(o, "city", H, False, None)
    gw, gd, wh = 16, 9, 56
    o.floor(-0.8, -0.8, gw + 0.8, gd + 0.8, C["field0"], -8)
    o.box(0, 0, gw, gd, -7, 7, C["stone1"], C["stone0"], C["stone1"])
    o.floor(0, 0, gw, gd, C["stone2"])
    for x in range(gw):  # 石だたみ（1 枚ずつずらす）
        for y in range(gd):
            if (x * 5 + y * 3) % 4 == 0:
                o.floor(x, y, x + 1, y + 1, C["concrete1"])
    for x in range(gw + 1):
        line(*o.p(x, 0), *o.p(x, gd), C["stone1"])
    for y in range(gd + 1):
        line(*o.p(0, y), *o.p(gw, y), C["stone1"])
    walls = ((o.wall_y, gw, lambda k, z: o.p(k, 0, z), "white0"), (o.wall_x, gd, lambda k, z: o.p(0, k, z), "white1"))
    for wall, n, at, col in walls:
        wall(0, 0, n, wh, C[col])
        wall(0, 0, n, 20, C["sumi1"])
        for k in range(n):  # なまこ壁: 黒い瓦に、白いななめの目地
            for a, b in (((k, 0), (k + 1, 10)), ((k + 1, 0), (k, 10)), ((k, 10), (k + 1, 20)), ((k + 1, 10), (k, 20))):
                line(*at(*a), *at(*b), C["white2"])
        for z in (20, 21):
            line(*at(0, z), *at(n, z), C["white2"])
        for k in range(0, n + 1, 4):  # 柱
            x, y = at(k, 0)
            rect(x - 1, y - wh, 3, wh, C["log0"])
        for dz in range(4):  # はり
            line(*at(0, wh - 6 + dz), *at(n, wh - 6 + dz), C["log1" if dz > 1 else "log0"])
    # 瓦の屋根の、奥のふちだけ残す
    o.box(-0.7, -0.9, gw + 0.4, 0, wh, 5, C["metal1"], C["sumi1"], C["metal0"])
    o.box(-0.9, -0.9, 0, gd + 0.2, wh, 5, C["metal1"], C["sumi1"], C["metal0"])
    for k in range(gw * 2 + 1):
        line(*o.p(k / 2 - 0.5, -0.9, wh + 5), *o.p(k / 2 - 0.5, 0, wh + 5), C["metal2"])
    for k in range(gd * 2 + 1):
        line(*o.p(-0.9, k / 2, wh + 5), *o.p(0, k / 2, wh + 5), C["metal2"])
    # 蔵のまど
    for k in (2.6, 6.4):
        o.wall_x(0, k, k + 1.2, 15, C["log0"], 28)
        o.wall_x(0, k + 0.15, k + 1.05, 11, C["glow"], 30)
        for j in (0.45, 0.75):
            line(*o.p(0, k + j, 30), *o.p(0, k + j, 41), C["log0"])
    # 屋台 3 つ
    stalls = ((1.0, "カレー", "rred1", "accent1"), (6.0, "ラーメン", "noren1", "noren0"), (11.0, "定食", "rtile0", "plant0"))
    for n, (x, name, col, dark) in enumerate(stalls):
        w = 4.0
        sx, sy = o.p(x + w / 2 + 0.3, 1.0)
        isov.staff(sx, sy)
        o.box(x, 1.5, x + w, 2.4, 0, 11, C["cedar4"], C["cedar1"], C["cedar2"], C["cedar0"])  # カウンター
        for k in range(1, 8):
            line(*o.p(x + w * k / 8, 2.4, 1), *o.p(x + w * k / 8, 2.4, 10), C["cedar0"])
        for k in range(3):  # なべと、どんぶり
            cx, cy = o.p(x + 0.8 + k * 1.2, 1.9, 12)
            if k == 0:
                rect(cx - 4, cy - 5, 9, 6, C["metal2"])
                pyxel.elli(cx - 4, cy - 7, 9, 4, C[("fire1", "bottle0", "cloth")[n]])
            else:
                pyxel.elli(cx - 3, cy - 2, 7, 4, C["rred1" if n == 1 else "towel0"])
                pyxel.elli(cx - 2, cy - 2, 5, 2, C[("cedar1", "gold", "towel0")[n]])
        for px in (x, x + w):
            a = o.p(px, 2.4, 0)
            rect(a[0] - 1, a[1] - 38, 2, 38, C["log1"])
        for k in range(8):  # 日よけの屋根（しま）
            xa, xb = x - 0.2 + (w + 0.4) * k / 8, x - 0.2 + (w + 0.4) * (k + 1) / 8
            o.quad(o.p(xa, 0.6, 46), o.p(xb, 0.6, 46), o.p(xb, 2.8, 36), o.p(xa, 2.8, 36), C["cloth" if k % 2 else col])
            o.quad(o.p(xa, 2.8, 36), o.p(xb, 2.8, 36), o.p(xb, 2.8, 32), o.p(xa, 2.8, 32), C["stone2" if k % 2 else dark])
        a = o.p(x + w - 0.1, 2.9, 31)
        lantern(a[0], a[1])
        at = o.p(x + w / 2, 1.2, 55)
        sign(at[0], at[1], name, "text", dark)
        sx, sy = o.p(x + 1.2, 3.3)
        guest(sx, sy, (77, 402, 911)[n], "stand", n)
    # 長いテーブルが 2 つ。両がわに座って食べる
    for x in (2.2, 9.2):
        looks = (10, 75, 300, 141)
        for k in range(3):
            sx, sy = o.p(x + 0.8 + k * 1.6, 5.0, 4)
            guest(sx, sy, looks[k] + int(x) * 64, "sit", k + int(x), mood="relax")
        o.box(x, 5.4, x + 5, 6.6, 0, 9, C["cedar3"], C["cedar1"], C["cedar2"], C["cedar0"])
        for k in range(6):
            cx, cy = o.p(x + 0.5 + k * 0.8, 5.75 + (k % 2) * 0.5, 10)
            pyxel.elli(cx - 3, cy - 2, 7, 4, C["rred1" if k % 3 == 0 else "towel0"])
            pyxel.elli(cx - 2, cy - 2, 5, 2, C[("gold", "cedar1", "plant1")[k % 3]])
            if k % 2:
                rect(cx + 5, cy - 5, 3, 5, C["bottle0"])
                rect(cx + 5, cy - 6, 3, 2, C["towel0"])
        o.box(x, 7.2, x + 5, 7.8, 0, 4, C["cedar4"], C["cedar1"], C["cedar2"])
        for k in (0, 2):
            sx, sy = o.p(x + 1.0 + k * 1.5, 7.5, 1)
            guest(sx, sy, looks[3] + k * 91 + int(x) * 8, "sit", k + int(x) + 1, face=-1)
    # 上にわたした、ちょうちんのひも
    a, b = o.p(0, 4.4, 50), o.p(gw, 4.4, 50)
    prev = None
    for k in range(41):
        q = k / 40
        x, y = a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q + 8 * abs(math.sin(q * math.pi * 4))
        if prev:
            line(*prev, x, y, C["line"])
        prev = (x, y)
        if k % 5 == 3:
            lantern(int(x), int(y), "red" if k % 2 else "cloth")
    for r in ((0, gd, gw, gd + 0.2), (gw, 0, gw + 0.2, gd + 0.2)):  # 手前の壁の切り口
        o.box(*r, 0, 6, C["cap"], C["white1"], C["sumi1"])
    sign(66, 12, "蔵のサ飯横丁")
    save("city")


def smoke(x, y, n, seed):
    """けむり: まるい白いかたまり。上へいくほど大きく、右へ流れる。網点は 0.5 だけ。"""
    rnd = random.Random(seed)
    for k in range(n):
        cx, cy = x + k * 5 + rnd.randint(-3, 3), y - k * 8
        pyxel.dither(0.5)
        pyxel.circ(cx, cy, 4 + k, C["stone2"])
        pyxel.circ(cx - 2, cy - 2, 2 + k * 0.7, C["cloth"])
        pyxel.dither(1)


def mountain():
    """山あい: けむりの大サウナ小屋。煙突がなく、すすで黒い丸太の部屋に、大きな石の山。"""
    rnd = random.Random(2)
    o = isov.Iso(W, ox=186, oy=92)
    isov.background(o, "mountain", H, False, None)
    gw, gd, wh = 13, 8, 54
    o.floor(-0.8, -0.8, gw + 0.8, gd + 3.6, C["meadow0"], -6)
    o.box(0, 0, gw, gd, -6, 6, C["stone0"], C["stone0"], C["stone1"])
    boards(o, 0, 0, gw, gd, "floor1", "floor0")
    for wall, n, at, dark, lit in ((o.wall_y, gw, lambda k, z: o.p(k, 0, z), "hair0", "floor0"),
                                   (o.wall_x, gd, lambda k, z: o.p(0, k, z), "line", "ui1")):
        for z in range(0, wh, 6):  # 丸太を 1 段ずつ。上ほど、すすで黒い
            base = "floor2" if z < 12 else ("floor0" if z < 30 else lit)
            wall(0, 0, n, 6, C[base], z)
            line(*at(0, z), *at(n, z), C[dark])
            line(*at(0, z + 4), *at(n, z + 4), C["floor2" if z < 30 else "floor0"])
    # 草の屋根の、奥のふち
    o.box(-0.8, -1.4, gw + 0.6, 0, wh, 7, C["meadow1"], C["log0"], C["log1"])
    o.box(-1.4, -1.4, 0, gd + 0.3, wh, 7, C["meadow1"], C["log0"], C["log1"])
    for _ in range(120):
        if rnd.random() < 0.6:
            x, y = rnd.uniform(-1.2, gw + 0.4), rnd.uniform(-1.3, -0.1)
        else:
            x, y = rnd.uniform(-1.3, -0.1), rnd.uniform(-1.2, gd)
        a = o.p(x, y, wh + 7)
        line(a[0], a[1], a[0], a[1] - rnd.randint(1, 3), C[rnd.choice(("tree2", "plant1", "meadow0"))])
    # けむり出しの小窓（煙突のかわり）
    o.wall_y(0, 10.4, 11.8, 9, C["log1"], 40)
    o.wall_y(0, 10.6, 11.6, 6, C["sky3"], 41)
    # 3 段のベンチ（奥の壁ぞい）
    for k, (y1, h) in enumerate(((1.3, 27), (2.6, 18), (3.9, 9))):
        y0 = y1 - 1.3
        o.box(0, y0, 8.6, y1, 0, h, C[("cedar1", "cedar2", "cedar3")[k]], C[("floor0", "floor1", "floor2")[k]], C["cedar0"], C["cedar0"])
        for q in (0.45, 0.9):
            line(*o.p(0, y0 + q, h), *o.p(8.6, y0 + q, h), C["cedar0"])
    people = ((1.4, 0.9, 27, 65), (3.6, 0.9, 27, 10), (6.6, 0.9, 27, 203), (2.4, 2.2, 18, 140), (5.2, 2.2, 18, 330),
              (7.4, 2.2, 18, 519), (1.2, 3.5, 9, 912), (4.0, 3.5, 9, 78))
    for i, (x, y, z, who) in enumerate(people):
        sx, sy = o.p(x, y + 0.3, z - 2)
        isov.person(sx, sy, who, "sit", hat=i % 3 != 1, mood="sweat", kind="sauner")
    # 石の山のストーブ: 石を積んだかまどに、赤い火。煙突はない
    pyxel.dither(0.5)
    o.floor(8.6, 0.6, gw, 6.4, C["accent0"])
    pyxel.dither(1)
    o.box(9.3, 1.2, 12.5, 4.4, 0, 17, C["stone0"], C["rock0"], C["rock1"], C["metal1"])
    for z in (0, 6, 12):
        for k in range(6):
            q = (k + (z // 6 % 2) / 2) * 3.2 / 6
            line(*o.p(9.3 + q, 4.4, z), *o.p(9.3 + q, 4.4, z + 5), C["metal1"])
            line(*o.p(12.5, 1.2 + q, z), *o.p(12.5, 1.2 + q, z + 5), C["metal1"])
        line(*o.p(9.3, 4.4, z + 5), *o.p(12.5, 4.4, z + 5), C["metal1"])
        line(*o.p(12.5, 1.2, z + 5), *o.p(12.5, 4.4, z + 5), C["metal1"])
    o.quad(o.p(10.1, 4.4, 1), o.p(11.8, 4.4, 1), o.p(11.8, 4.4, 11), o.p(10.1, 4.4, 11), C["line"])
    o.quad(o.p(10.3, 4.4, 1), o.p(11.6, 4.4, 1), o.p(11.4, 4.4, 8), o.p(10.5, 4.4, 8), C["fire0"])
    o.quad(o.p(10.6, 4.4, 1), o.p(11.3, 4.4, 1), o.p(11.1, 4.4, 5), o.p(10.8, 4.4, 5), C["glow"])
    for layer in range(5):  # 石の山
        n = 6 - layer
        for a in range(n):
            for b in range(n):
                x, y = 9.6 + layer * 0.24 + a * 0.5, 1.5 + layer * 0.24 + b * 0.5
                cx, cy = o.p(x, y, 18 + layer * 5)
                pyxel.circ(cx, cy, 4, C["metal1"])
                pyxel.circ(cx - 1, cy - 1, 3, C[("stone0", "stone1", "rock0", "rock1")[(a * 3 + b * 5 + layer) % 4]])
                if (a * 7 + b * 3 + layer) % 9 == 0:
                    rect(cx, cy + 2, 2, 1, C["fire1"])
    # 天井ぎわにたまる、うすいけむり
    pyxel.dither(0.5)
    for x in range(1, 10, 2):
        a = o.p(x, 0.3, 45 + (x % 4))
        pyxel.elli(a[0] - 15, a[1] - 3, 34, 8, C["stone0"])
    pyxel.dither(1)
    # 熱をかきまわす人と、水おけ
    sx, sy = o.p(8.3, 5.9)
    isov.staff(sx, sy)
    o.box(9.6, 5.6, 10.3, 6.3, 0, 7, C["water2"], C["cedar1"], C["cedar2"])
    # 手前の壁の切り口と、入口
    for x0, x1 in ((0, 5.2), (7.2, gw)):
        o.box(x0, gd, x1, gd + 0.35, 0, 8, C["log2"], C["log0"], C["log1"])
    o.box(gw, 0, gw + 0.35, gd + 0.35, 0, 8, C["log2"], C["log0"], C["log1"])
    # 外: 積んだまきと、丸太のいす、すずむ人
    boards(o, 4.6, gd + 0.4, 8.2, gd + 2.6, "deck2", "deck1")
    for row in range(3):
        for k in range(8 - row):
            cx, cy = o.p(9.0 + k * 0.5 + row * 0.25, gd + 1.5, 3 + row * 5)
            pyxel.circ(cx, cy, 3, C["cedar1"])
            pyxel.circ(cx, cy, 2, C["cedar3"])
            pyxel.pset(cx, cy, C["cedar1"])
    for x, y, who, pose, mood in ((5.4, 9.8, 87, "stand", None), (2.6, 10.0, 212, "sit", "totonou"), (1.0, 10.0, 21, "sit", "relax")):
        sx, sy = o.p(x, y)
        if pose == "sit":
            pyxel.elli(sx - 6, sy - 6, 13, 6, C["log2"])
            rect(sx - 6, sy - 3, 13, 4, C["log0"])
        isov.person(sx, sy, who, pose, mood=mood, hat=pose == "sit", kind="sauner")
    a = o.p(11.1, -0.6, 58)
    smoke(a[0] + 4, a[1] - 6, 7, 5)
    sign(66, 12, "けむりの大サウナ小屋")
    sign(*o.p(5.0, 0, 44), "80℃", "fire1", "line")
    save("mountain")


for draw in (tokyo, city, mountain):
    pyxel.cls(0)
    isov.LABELS = None
    draw()
