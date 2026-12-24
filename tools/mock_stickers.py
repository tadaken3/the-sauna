"""企画の見本: THE SAUNA PASSPORT の第 1 弾（関東 7 枚 ＋ 名店 1 枚）のステッカーの絵。ゲームには入っていない。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/mock_stickers.py
出力: docs/mock/stickers_kanto.png（一覧）・stickers_kanto_page.png（査証のページに貼ったところ）

ステッカーは 1 枚ずつ透明の台紙（Image）に描き、白いふちと影は形に合わせて自動で付ける。
"""
import math
import os
import sys

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath(os.path.join("docs", "mock"))
sys.path.insert(0, ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

pyxel.init(512, 288, title="sticker mock")
from view import palette  # noqa: E402
from view.palette import C  # noqa: E402

palette.setup()
FONT = pyxel.Font(os.path.join(ROOT, "assets", "umplus_j12r.bdf"))
SMALL = pyxel.Font(os.path.join(ROOT, "assets", "umplus_j10r.bdf"))
KEY = 14                      # 台紙の透明の色
CW, CH = 124, 116             # 台紙の大きさ
WHITE, INK = C["white0"], C["line"]


def big(im, cx, y, s, col, k=2, font=FONT, bold=0, edge=None):
    """字を k 倍で、cx を真ん中にして描く。edge: ふちの色。"""
    w = font.text_width(s)
    t = pyxel.Image(w + 2, 16)
    t.cls(KEY)
    t.text(0, 0, s, 7, font)
    x0 = cx - (w * k) // 2
    dots = [(x0 + x * k, y + yy * k) for yy in range(16) for x in range(w + 1) if t.pget(x, yy) == 7]
    if edge is not None:
        for x, yy in dots:
            im.rect(x - 2, yy - 2, k + bold + 4, k + 4, edge)
    for x, yy in dots:
        im.rect(x, yy, k + bold, k, col)


def steam(im, x, y, h, col):
    for i in range(h):
        im.rect(x + round(2 * math.sin(i / 2.6)), y + i, 2, 1, col)


# --- 8 枚の絵 ------------------------------------------------------------------
def ibaraki(im):
    """つくばロケットサウナ: ロケットの形に切ったもの。"""
    cx = 62
    for w, h, k in ((13, 30, "fire0"), (9, 23, "fire1"), (4, 14, "glow")):   # 噴射
        im.tri(cx - w, 78, cx + w, 78, cx, 78 + h, C[k])
    im.tri(cx - 17, 50, cx - 34, 84, cx - 14, 77, C["red"])
    im.tri(cx + 17, 50, cx + 34, 84, cx + 14, 77, C["red"])
    im.elli(cx - 19, 6, 39, 92, C["tile3"])
    im.rect(cx - 19, 80, 39, 20, KEY)
    for w, h, k in ((13, 30, "fire0"), (9, 23, "fire1"), (4, 14, "glow")):
        im.tri(cx - w, 81, cx + w, 81, cx, 81 + h, C[k])
    for y in range(6, 24):                                                    # 先の赤
        for x in range(cx - 19, cx + 20):
            if im.pget(x, y) == C["tile3"]:
                im.pset(x, y, C["red"])
    for y in range(24, 80):                                                   # 右がわの影
        for x in range(cx + 11, cx + 20):
            if im.pget(x, y) == C["tile3"]:
                im.pset(x, y, C["tile1"])
    im.rect(cx - 13, 77, 27, 5, C["metal1"])
    im.circ(cx, 36, 10, C["metal1"])
    im.circ(cx, 36, 8, C["night1"])
    im.circ(cx, 38, 5, C["skin0"])                                            # 窓からのぞく人
    im.rect(cx - 6, 30, 13, 3, C["felt1"])
    im.rect(cx - 4, 28, 9, 3, C["felt1"])
    im.pset(cx - 2, 37, INK), im.pset(cx + 2, 37, INK)
    im.line(cx - 1, 40, cx + 1, 40, C["accent0"])
    big(im, cx, 50, "熱", C["accent0"], 2, bold=1)


def tochigi(im):
    """グランドスパ 北大門: 赤い門。"""
    im.rect(8, 12, 108, 92, C["rred0"])
    im.rectb(11, 15, 102, 86, C["gold"])
    im.rect(14, 18, 96, 58, C["night0"])
    im.circ(62, 38, 17, C["glow"])
    im.tri(20, 40, 62, 24, 104, 40, C["tree0"])                               # 屋根
    im.rect(20, 39, 85, 4, C["tree1"])
    im.tri(20, 42, 14, 36, 28, 40, C["tree1"])
    im.tri(104, 42, 110, 36, 96, 40, C["tree1"])
    im.rect(28, 43, 69, 6, C["cedar1"])
    for x in (28, 44, 74, 90):
        im.rect(x, 49, 7, 27, C["red"])
        im.rect(x + 5, 49, 2, 27, C["rred0"])
    im.rect(51, 49, 23, 27, C["win0"])
    for i in range(4):                                                        # のれん
        im.rect(52 + i * 6, 49, 5, 10, C["noren0"])
    for x in (57, 63, 69):
        steam(im, x, 62, 13, WHITE)
    im.rect(40, 31, 45, 6, C["gold"])
    big(im, 62, 78, "北大門", C["gold"], 2)


def gunma(im):
    """サウナ だるま湯: だるまがサウナハットをかぶる。"""
    cx = 62
    im.elli(cx - 40, 28, 81, 80, C["red"])
    im.elli(cx - 37, 78, 75, 28, C["rred0"])
    im.elli(cx - 40, 26, 81, 74, C["red"])
    im.elli(cx - 28, 36, 57, 36, C["skin0"])
    for s in (-1, 1):
        im.circ(cx + s * 12, 53, 7, WHITE)
        im.circ(cx + s * 11, 53, 3, INK)
        for i in range(4):                                                    # まゆ
            im.line(cx + s * 5, 44 + i, cx + s * 22, 39 + i, INK)
        im.tri(cx + s * 3, 63, cx + s * 23, 61, cx + s * 21, 68, INK)          # ひげ
    im.elli(cx - 4, 56, 9, 6, C["skin1"])
    im.line(cx - 5, 69, cx + 5, 69, C["rred0"])
    big(im, cx, 74, "湯", C["gold"], 2, bold=1)
    for s in (-1, 1):
        for r in (12, 9):
            im.circb(cx + s * 27, 84, r - 3, C["gold"])
    im.elli(cx - 24, 6, 49, 44, C["felt1"])                                   # ハット
    im.elli(cx - 28, 36, 57, 36, KEY)
    im.elli(cx - 28, 36, 57, 36, C["skin0"])
    for s in (-1, 1):
        im.circ(cx + s * 12, 53, 7, WHITE)
        im.circ(cx + s * 11, 53, 3, INK)
        for i in range(4):
            im.line(cx + s * 5, 45 + i, cx + s * 22, 41 + i, INK)
        im.tri(cx + s * 3, 63, cx + s * 23, 61, cx + s * 21, 68, INK)
    im.elli(cx - 4, 57, 9, 5, C["skin1"])
    im.line(cx - 5, 70, cx + 5, 70, C["rred0"])
    im.elli(cx - 34, 27, 69, 13, C["felt0"])
    im.elli(cx - 34, 25, 69, 12, C["felt1"])
    im.line(cx - 9, 12, cx - 11, 28, C["felt0"])
    im.line(cx + 9, 12, cx + 11, 28, C["felt0"])


def saitama(im):
    """サウナ大関: 軍配の形。"""
    cx = 62
    im.rect(cx - 4, 76, 9, 36, C["cedar1"])
    im.rect(cx + 2, 76, 3, 36, C["cedar0"])
    im.rect(cx - 6, 106, 13, 5, C["gold"])
    im.elli(cx - 50, 6, 58, 76, C["noren0"])
    im.elli(cx - 7, 6, 58, 76, C["noren0"])
    im.rect(cx - 26, 8, 53, 72, C["noren0"])
    im.ellib(cx - 47, 9, 95, 70, C["gold"])
    im.ellib(cx - 46, 10, 93, 68, C["gold"])
    big(im, cx - 1, 15, "大", WHITE, 3, SMALL, bold=1)
    big(im, cx - 1, 45, "関", WHITE, 3, SMALL, bold=1)
    im.circ(cx - 33, 40, 7, C["red"])
    im.circ(cx + 33, 40, 7, C["gold"])
    im.line(cx + 1, 86, cx + 16, 98, C["red"])                                # 房
    im.line(cx + 1, 87, cx + 16, 99, C["red"])
    im.rect(cx + 14, 98, 6, 12, C["red"])


def chiba(im):
    """スパ モリッツァ: 森とオオワシ。盾の形。"""
    im.rect(14, 8, 96, 62, C["soda0"])
    im.tri(14, 69, 109, 69, 62, 108, C["soda0"])
    im.circ(62, 38, 24, C["cap"])
    for x, h, k in ((24, 34, "tree1"), (100, 34, "tree1"), (38, 28, "tree0"), (86, 28, "tree0")):
        for i in range(3):
            w = 7 + i * 3
            im.tri(x - w, 72 - h + 14 + i * 10, x + w, 72 - h + 14 + i * 10, x, 72 - h + i * 8, C[k])
    for q in (-1, 1):                                                         # 羽（先が指のように分かれる）
        for i, (dx, ty) in enumerate(((44, 18), (42, 26), (37, 33), (30, 39))):
            im.tri(62 + q * 4, 33 + i * 2, 62 + q * 4, 43 + i * 2, 62 + q * dx, ty, C["cedar1" if i % 2 else "cedar0"])
        im.tri(62, 31, 62, 46, 62 + q * 24, 29, C["cedar0"])
    im.elli(54, 30, 17, 31, C["cedar0"])
    for i in range(3):
        im.tri(56 + i * 4, 56, 60 + i * 4, 56, 58 + i * 4, 67, WHITE)
    im.circ(62, 27, 7, WHITE)
    im.rect(57, 30, 11, 5, WHITE)
    im.tri(59, 27, 65, 27, 62, 34, C["gold"])
    im.rect(57, 24, 3, 2, INK), im.rect(65, 24, 3, 2, INK)
    im.rect(8, 71, 108, 17, C["tree0"])
    big(im, 62, 74, "SPA MORIZZA", C["cap"], 1, FONT, bold=1)


def tokyo(im):
    """渋谷SAUNAZ: 夜の街とネオンの Z。"""
    im.rect(10, 8, 104, 98, C["night0"])
    for i in range(11):                                                       # 音の波
        h = (12, 26, 18, 38, 24, 46, 30, 40, 16, 28, 14)[i]
        im.rect(17 + i * 8, 78 - h, 6, h, C["night2"] if i % 2 else C["night1"])
    for off, k in ((3, "neon0"), (0, "neon1")):
        x, y = 34 + off, 16 + off
        im.rect(x, y, 54, 9, C[k])
        im.rect(x, y + 48, 54, 9, C[k])
        for i in range(12):
            im.line(x + 53 - i, y + 9, x + 11 - i, y + 48, C[k])
    big(im, 62, 82, "SAUNAZ", WHITE, 1, FONT, bold=1)
    im.rect(20, 96, 85, 2, C["neon0"])


def kanagawa(im):
    """ソラスパ ヨコハマ: 港の夜景と観覧車。横長。"""
    im.rect(2, 20, 120, 78, C["night1"])
    im.rect(2, 20, 120, 20, C["night0"])
    im.circ(24, 34, 7, C["glow"])
    im.circ(27, 32, 6, C["night0"])
    for x, y in ((44, 26), (58, 33), (74, 25), (112, 28), (12, 48)):
        im.pset(x, y, WHITE)
    for i, (x, w, h) in enumerate(((6, 12, 20), (19, 10, 30), (30, 14, 42), (45, 11, 26), (57, 9, 18), (110, 10, 24))):
        im.rect(x, 76 - h, w, h, C["bldg1"] if i % 2 else C["bldg2"])
        for yy in range(79 - h, 74, 5):
            for xx in range(x + 2, x + w - 2, 4):
                if (xx * 7 + yy * 3) % 5:
                    im.rect(xx, yy, 2, 2, C["win0"])
    cx, cy, r = 86, 53, 21
    im.circb(cx, cy, r, C["neon1"]), im.circb(cx, cy, r - 3, C["neon1"])
    for a in range(0, 360, 30):
        x, y = cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))
        im.line(cx, cy, x, y, C["water1"])
        im.circ(x, y, 2, C[("pink", "gold", "lime")[a // 30 % 3]])
    im.line(cx, cy, cx - 11, 76, WHITE), im.line(cx, cy, cx + 11, 76, WHITE)
    im.rect(2, 76, 120, 22, C["water0"])
    big(im, 62, 81, "ソラスパ ヨコハマ", WHITE, 1, FONT)
    im.rect(2, 76, 120, 1, C["water2"])


HOLO = ("pink", "fire1", "gold", "lime", "neon1", "water2", "sofa1")


def hokuou(im, frame=0):
    """サウナ北王（名店）: 北の王さまの冠と、オーロラ色のホログラム。"""
    cx, cy = 62, 57
    for y in range(CH):                                                       # 光の帯が、まわりを流れる
        for x in range(CW):
            d = math.hypot(x - cx, y - cy)
            a = math.degrees(math.atan2(y - cy, x - cx)) % 360
            if d <= 44 + (9 if int(a / 11.25) % 2 else 0):
                im.pset(x, y, C[HOLO[int((a + d * 2.5 + frame * 12) / 26) % len(HOLO)]])
    im.circ(cx, cy, 39, C["gold"])
    im.circ(cx, cy, 36, C["noren0"])
    im.circb(cx, cy, 33, C["gold"])
    for x, y in ((38, 47), (86, 47), (34, 62), (90, 62), (44, 34), (80, 34)):  # 雪
        im.line(x - 1, y, x + 1, y, WHITE), im.line(x, y - 1, x, y + 1, WHITE)
    for i in (-1, 0, 1):                                                      # 冠
        im.tri(cx + i * 11 - 7, 37, cx + i * 11 + 7, 37, cx + i * 13, 24 - (i == 0) * 3, C["gold"])
        im.circ(cx + i * 13, 23 - (i == 0) * 3, 2, C["glow"])
    im.rect(cx - 17, 36, 35, 5, C["gold"])
    for i, k in enumerate(("red", "water2", "red")):
        im.rect(cx - 11 + i * 10, 37, 3, 3, C[k])
    big(im, cx, 43, "北王", WHITE, 2, FONT, bold=1)
    im.rect(cx - 25, 70, 51, 1, C["gold"])
    big(im, cx, 73, "サウナ", C["glow"], 1, FONT, bold=1)


STICKERS = (("茨城", "つくばロケットサウナ", ibaraki), ("栃木", "グランドスパ北大門", tochigi), ("群馬", "だるま湯サウナ", gunma),
            ("埼玉", "サウナ大関", saitama), ("千葉", "スパ モリッツァ", chiba), ("東京", "渋谷SAUNAZ", tokyo),
            ("神奈川", "ソラスパ ヨコハマ", kanagawa), ("名店", "サウナ北王", hokuou))


def cut(draw):
    """台紙に描いて、形に合わせた白いふちを付ける。"""
    im = pyxel.Image(CW + 8, CH + 8)
    src = pyxel.Image(CW, CH)
    src.cls(KEY), im.cls(KEY)
    draw(src)
    solid = [(x, y) for y in range(CH) for x in range(CW) if src.pget(x, y) != KEY]
    for x, y in solid:
        im.circ(x + 4, y + 4, 3, WHITE)
    im.blt(4, 4, src, 0, 0, CW, CH, KEY)
    return im


def paste(im, x, y):
    for yy in range(im.height):                                               # 影
        for xx in range(im.width):
            if im.pget(xx, yy) != KEY:
                pyxel.pset(x + xx + 2, y + yy + 2, C["wall0"])
    pyxel.blt(x, y, im, 0, 0, im.width, im.height, KEY)


def label(cx, y, s, col, font=SMALL):
    pyxel.text(cx - font.text_width(s) // 2, y, s, col, font)


def save(name):
    pal = list(pyxel.colors)
    img = Image.new("RGB", (512, 288))
    img.putdata([((v := pal[pyxel.pget(x, y)]) >> 16, v >> 8 & 255, v & 255) for y in range(288) for x in range(512)])
    img.resize((1536, 864), Image.NEAREST).save(os.path.join(OUT, name))


ims = [cut(d) for _, _, d in STICKERS]
pyxel.cls(C["wall2"])
for i, ((pref, name, _), im) in enumerate(zip(STICKERS, ims)):
    x, y = (i % 4) * 128, (i // 4) * 144
    paste(im, x - 2, y)
    label(x + 64, y + 121, pref, C["muted"])
    label(x + 64, y + 131, name, INK)
save("stickers_kanto.png")

pyxel.cls(C["deck1"])
pyxel.rect(8, 6, 496, 276, C["tree0"])
for x in (12, 257):
    pyxel.rect(x, 10, 243, 268, C["cap"])
    label(x + 121, 14, "査証　STICKERS　関東", C["muted"])
pyxel.rect(255, 10, 2, 268, C["wall0"])
for i, (x, y) in enumerate(((8, 24), (118, 28), (62, 146), (250, 24), (368, 24), (-200, 0), (364, 150), (250, 146))):
    if x > -100:
        paste(ims[i], x, y)
for i in range(0, 80, 4):                                                     # まだの場所（東京）
    for x, y in ((182 + i // 2, 170), (182 + i // 2, 250), (182, 170 + i), (222, 170 + i)):
        pyxel.pset(x, y, C["muted"])
label(202, 204, "?", C["muted"], FONT)
save("stickers_kanto_page.png")
print("saved")
pyxel.quit()
