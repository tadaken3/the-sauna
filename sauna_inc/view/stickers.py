"""パスポートのステッカーの絵。1 枚ずつ透明の台紙（Image）に描き、白いふちと影は形に合わせて自動で付ける。

- 1 枚作るのに少し時間がかかるので、使うときに作って取っておく（get）。先に作っておくときは warm を毎フレーム呼ぶ
- 名店はまわりのホログラムを別の台紙にして、色を流しながら描く
- 座標は実際の画面のもの。描くときは枠の左上（draw）か、絵の真ん中（draw_center）をわたす
"""

import math

import pyxel as px

from view.palette import C

KEY = 14                      # 台紙の透明の色
CW, CH = 124, 116             # 台紙の大きさ
EDGE = 4                      # 白いふちのぶんの余白
FONT = SMALL = None           # setup で入れる
WHITE, INK = C["white0"], C["line"]


def setup(font, small):
    """12px と 10px のフォントを受け取る（app とテストから 1 回）。"""
    global FONT, SMALL
    FONT, SMALL = font, small


def big(im, cx, y, s, col, k=2, font=None, bold=0):
    """字を k 倍で、cx を真ん中にして描く。"""
    font = font or FONT
    w = font.text_width(s)
    t = px.Image(w + 2, 16)
    t.cls(KEY)
    t.text(0, 0, s, 7, font)
    x0 = cx - (w * k) // 2
    for yy in range(16):
        for x in range(w + 1):
            if t.pget(x, yy) == 7:
                im.rect(x0 + x * k, y + yy * k, k + bold, k, col)


def steam(im, x, y, h, col):
    for i in range(h):
        im.rect(x + round(2 * math.sin(i / 2.6)), y + i, 2, 1, col)


# --- 8 枚の絵 ------------------------------------------------------------------
def yuruyumu(im):
    """SPA ゆるゆむ: 上の段ほど熱い、高いタワーサウナを横から見たところ。"""
    im.rect(30, 14, 64, 76, C["cedar0"])                                      # 塔
    im.tri(24, 15, 62, 0, 100, 15, C["roof0"])
    im.rect(24, 14, 77, 3, C["cedar1"])
    for i, k in enumerate(("red", "fire0", "fire1", "glow")):                 # 上ほど赤い
        im.rect(34, 18 + i * 18, 56, 18, C[k])
    for i in range(4):                                                        # ひな壇（左から右へ上がる）
        x, y = 34 + i * 14, 80 - i * 15
        im.rect(x, y, 14, 90 - y, C["cedar2"])
        im.rect(x, y, 14, 2, C["cedar4"])
        im.rect(x, y + 2, 1, 88 - y, C["cedar1"])
        hx = x + 7                                                            # 座っている人
        im.rect(hx - 3, y - 7, 7, 7, C["towel0"])
        im.rect(hx - 3, y - 7, 7, 3, C["skin0"])
        im.circ(hx, y - 10, 3, C["skin0"])
        im.rect(hx - 3, y - 14, 7, 3, C[("felt1", "hatred", "towel1", "plant0")[i]])
        im.rect(hx - 4, y - 11, 9, 1, C[("felt1", "hatred", "towel1", "plant0")[i]])
    for x, y in ((40, 24), (50, 20), (60, 24)):                               # 湯気
        steam(im, x, y, 14, WHITE)
    im.rect(4, 88, 116, 24, C["soda0"])                                       # 名前の札
    im.rectb(6, 90, 112, 20, C["cap"])
    big(im, 62, 94, "SPA ゆるゆむ", WHITE, 1, bold=1)


def kitadaimon(im):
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


def daruma(im):
    """だるまサウナ: 名産のだるまが、サウナハットをかぶる。"""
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
        for r in (9, 6):
            im.circb(cx + s * 27, 84, r, C["gold"])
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


def ozeki(im):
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


def morizza(im):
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
    big(im, 62, 74, "SPA MORIZZA", C["cap"], 1, bold=1)


def saunaz(im):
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
    big(im, 62, 82, "SAUNAZ", WHITE, 1, bold=1)
    im.rect(20, 96, 85, 2, C["neon0"])


def sora(im):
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
    big(im, 62, 81, "ソラスパ ヨコハマ", WHITE, 1)
    im.rect(2, 76, 120, 1, C["water2"])


HOLO = ("pink", "fire1", "gold", "lime", "neon1", "water2", "sofa1")


def hokuou_ring(im):
    """名店のまわりの、オーロラ色のホログラム（描くときに色を流す）。"""
    cx, cy = 62, 57
    for y in range(CH):                                                       # 光の帯が、まわりを流れる
        for x in range(CW):
            d = math.hypot(x - cx, y - cy)
            a = math.degrees(math.atan2(y - cy, x - cx)) % 360
            if d <= 44 + (9 if int(a / 11.25) % 2 else 0):
                im.pset(x, y, C[HOLO[int((a + d * 2.5) / 26) % len(HOLO)]])


def hokuou(im):
    """サウナ北王（名店）: 北の王さまの冠。"""
    cx, cy = 62, 57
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
    big(im, cx, 43, "北王", WHITE, 2, bold=1)
    im.rect(cx - 25, 70, 51, 1, C["gold"])
    big(im, cx, 73, "サウナ", C["glow"], 1, bold=1)


# --- 近畿 第 1 弾 ----------------------------------------------------------------
def ribbon(im, y, s, bg, fg=None, w=116):
    """名前の札（下の帯）。"""
    x = 62 - w // 2
    im.rect(x, y, w, 18, C[bg])
    im.rect(x, y + 16, w, 2, C["dark0"])
    big(im, 62, y + 2, s, C[fg] if fg else WHITE, 1, bold=1)


def takeyu(im):
    """サウナの竹湯: 竹の柄の、緑ののれん。"""
    im.rect(4, 8, 116, 5, C["cedar1"])                                        # さお
    im.rect(4, 11, 116, 2, C["cedar0"])
    for i in range(3):
        im.rect(10 + i * 35, 13, 34, 82, C["tree1"])
        im.rect(10 + i * 35, 92, 34, 3, C["tree0"])
        im.rect(20 + i * 35, 5, 12, 10, C["tree1"])
    for x in (18, 32, 89, 103):                                               # 竹
        im.rect(x, 13, 5, 79, C["plant1"])
        im.rect(x + 1, 13, 1, 79, C["lime"])
        for y in range(24 + x % 9, 92, 19):
            im.rect(x - 1, y, 7, 2, C["tree0"])
    for x, y, q in ((23, 34, 1), (31, 60, -1), (94, 48, 1), (102, 28, -1), (94, 76, 1), (23, 80, 1)):
        for k in (0, 5):                                                      # 葉
            im.tri(x, y + k, x + q * 10, y + k + 4, x + q * 3, y + k + 4, C["lime"])
    big(im, 62, 20, "サウナの", C["cap"], 1)
    big(im, 62, 35, "竹", C["cap"], 2, bold=1)
    big(im, 62, 62, "湯", C["cap"], 2, bold=1)


def yanen(im):
    """大阪サウナYANEN: サウナハットをかぶった、たこ焼き。"""
    cx, cy = 62, 58
    im.line(cx + 30, 40, cx + 52, 12, C["cedar3"]), im.line(cx + 31, 40, cx + 53, 12, C["cedar3"])  # ようじ
    im.circ(cx, cy, 39, C["cedar0"])
    im.circ(cx, cy - 1, 37, C["cedar2"])
    im.elli(cx - 34, cy - 36, 69, 44, C["floor0"])                            # ソース
    for x, h in ((-27, 12), (-13, 3), (1, 5), (20, 11)):
        im.rect(cx + x, cy, 8, h, C["floor0"]), im.circ(cx + x + 4, cy + h, 4, C["floor0"])
    for i in range(6):                                                        # マヨネーズ
        x = cx - 30 + i * 10
        y0, y1 = (cy - 12, cy - 1) if i % 2 else (cy - 1, cy - 12)
        for k in range(3):
            im.line(x, y0 + k, x + 10, y1 + k, C["cap"])
    for i in range(16):                                                       # 青のり
        im.rect(cx - 28 + i * 37 % 57, cy - 17 + i * 11 % 18, 2, 1, C["plant1"])
    for s in (-1, 1):                                                         # 顔
        im.rect(cx + s * 11 - 2, cy + 12, 4, 6, INK)
        im.elli(cx + s * 20 - 4, cy + 18, 8, 5, C["pink"])
    im.elli(cx - 5, cy + 17, 11, 9, C["rred0"]), im.rect(cx - 5, cy + 16, 11, 4, C["cedar2"])
    im.elli(cx - 18, 2, 37, 34, C["felt1"])                                   # ハット
    im.rect(cx - 19, 24, 39, 12, C["floor0"])
    im.elli(cx - 26, 19, 53, 10, C["felt0"]), im.elli(cx - 26, 18, 53, 9, C["felt1"])
    ribbon(im, 92, "大阪サウナYANEN", "red")


def genki(im):
    """奈良元気ランド: タオルを頭にのせた鹿。"""
    cx = 62
    for s in (-1, 1):                                                         # つの
        for k in range(4):
            im.line(cx + s * (10 + k), 36, cx + s * (24 + k), 12, C["cedar0"])
            im.line(cx + s * 19, 21 + k, cx + s * 38, 12 + k, C["cedar0"])
            im.line(cx + s * (23 + k), 14, cx + s * (17 + k), 2, C["cedar0"])
        im.tri(cx + s * 18, 40, cx + s * 44, 33, cx + s * 22, 53, C["cedar1"])  # 耳
        im.tri(cx + s * 21, 42, cx + s * 38, 36, cx + s * 23, 49, C["pink"])
    im.elli(cx - 25, 30, 51, 48, C["cedar2"])                                 # 顔
    im.elli(cx - 18, 52, 37, 38, C["cedar2"])
    im.elli(cx - 14, 60, 29, 28, C["cap"])
    im.elli(cx - 6, 62, 13, 9, INK)
    im.line(cx, 70, cx, 76, INK), im.line(cx - 5, 78, cx, 76, INK), im.line(cx, 76, cx + 5, 78, INK)
    for s in (-1, 1):
        im.circ(cx + s * 15, 52, 4, INK), im.rect(cx + s * 15 - 1, 49, 2, 2, WHITE)
        for x, y in ((9, 39), (17, 42)):
            im.rect(cx + s * x - 1, y, 3, 3, C["cap"])
    im.rect(cx - 15, 25, 31, 10, C["towel0"])                                 # 頭のタオル
    im.rect(cx - 15, 32, 31, 1, C["towel1"]), im.rect(cx - 15, 28, 31, 1, C["towel1"])
    ribbon(im, 90, "奈良元気ランド", "plant0", w=106)


def sannomaru(im):
    """三ノ丸温泉: みかん色の日の出とお城。"""
    im.rect(6, 6, 112, 94, C["sky3"])
    im.circ(62, 48, 38, C["fire1"])                                           # みかんの日の出
    im.circ(62, 48, 34, C["bottle0"])
    im.tri(62, 11, 80, 7, 74, 16, C["plant0"])
    for i, (y, w) in enumerate(((66, 34), (71, 38), (76, 42))):               # 石垣
        im.rect(62 - w, y, w * 2, 6, C["stone0"])
        for x in range(62 - w + i * 3, 62 + w - 7, 10):
            im.rect(x + 1, y + 1, 8, 4, C["stone1"])
    for y, w, h in ((50, 27, 16), (32, 17, 12)):                              # 壁と屋根
        im.rect(62 - w, y, w * 2, h, WHITE)
        im.rect(62 - w, y + h - 3, w * 2, 3, C["white2"])
        for x in range(62 - w + 6, 62 + w - 5, 11):
            im.rect(x, y + 4, 4, 5, INK)
        im.tri(62 - w - 8, y, 62 + w + 8, y, 62, y - 15, C["roof1"])
        im.rect(62 - w - 8, y, w * 2 + 17, 3, C["sumi0"])
    im.tri(50, 50, 74, 50, 62, 41, WHITE), im.rect(60, 46, 4, 3, INK)
    im.rect(60, 14, 5, 4, C["gold"])
    im.rect(6, 81, 112, 20, C["bottle0"])
    im.rect(6, 81, 112, 1, C["cap"])
    big(im, 62, 84, "三ノ丸温泉", INK, 1, bold=1)


def doka(im):
    """DOKA SAUNA: 湖のぬしの大なまずが、タオルをのせて湯につかる。"""
    cx, cy = 62, 52
    im.circ(cx, cy, 50, C["water0"])
    im.circ(cx, cy, 47, C["sky1"])
    im.tri(18, 46, 60, 46, 38, 18, C["tree1"]), im.tri(50, 46, 104, 46, 80, 12, C["tree0"])  # 山
    im.tri(74, 21, 86, 21, 80, 12, WHITE)
    for y in range(46, 100):                                                  # 湖（丸の中だけ）
        w = int(math.sqrt(max(0, 47 * 47 - (y - cy) ** 2)))
        im.rect(cx - w, y, w * 2 + 1, 1, C["water1"])
    im.elli(cx - 33, 34, 67, 52, C["steel0"])                                 # なまず
    im.elli(cx - 30, 58, 61, 28, C["steel1"])
    for s in (-1, 1):
        im.circ(cx + s * 20, 47, 6, WHITE), im.circ(cx + s * 20, 47, 3, INK)
        for k in range(2):                                                    # ひげ
            im.line(cx + s * 24, 60 + k, cx + s * 42, 52 + k, C["steel0"])
            im.line(cx + s * 24, 64 + k, cx + s * 40, 70 + k, C["steel0"])
        im.elli(cx + s * 25 - 4, 56, 8, 5, C["pink"])
    im.line(cx - 19, 60, cx, 65, INK), im.line(cx, 65, cx + 19, 60, INK)
    im.line(cx - 19, 61, cx, 66, INK), im.line(cx, 66, cx + 19, 61, INK)
    im.rect(cx - 13, 28, 27, 9, C["towel0"]), im.rect(cx - 13, 33, 27, 2, C["towel2"])
    for i in range(4):                                                        # 水面
        im.rect(28 + i * 18, 80 + i % 2 * 4, 12, 1, C["water3"])
    ribbon(im, 86, "DOKA SAUNA", "noren0", "gold", w=96)


def taisho(im):
    """大将の湯: 金のひょうたん。"""
    cx = 62
    im.rect(cx - 5, 2, 11, 9, C["cedar1"]), im.rect(cx - 7, 2, 15, 3, C["cedar0"])
    for grow, k in ((0, "bottle0"), (-3, "towel4")):
        im.circ(cx, 29, 20 + grow, C[k])
        im.circ(cx, 77, 35 + grow, C[k])
        im.rect(cx - 13 - grow // 3, 40, 27 + grow // 2, 12, C[k])
    im.elli(cx - 12, 15, 7, 13, C["cap"]), im.elli(cx - 26, 58, 7, 18, C["cap"])  # 光
    im.rect(cx - 16, 43, 33, 5, C["red"])                                     # ひも
    for s in (-1, 1):
        im.elli(cx + s * 9 - 7, 42, 14, 8, C["red"]), im.elli(cx + s * 9 - 4, 44, 8, 4, C["towel4"])
        im.line(cx + s * 2, 48, cx + s * 8, 56, C["red"]), im.line(cx + s * 3, 48, cx + s * 9, 56, C["red"])
    big(im, cx, 57, "大将", C["rred0"], 2, bold=1)
    big(im, cx, 83, "の湯", C["rred0"], 1, bold=1)


def aeru(im):
    """AERU no MORI: 六角の札。森の池と、明かりのついた小屋。"""
    def hexa(r, k):
        q = r // 2
        im.rect(62 - r, 54 - q, r * 2 + 1, q * 2 + 1, C[k])
        im.tri(62 - r, 54 - q, 62 + r, 54 - q, 62, 54 - r, C[k])
        im.tri(62 - r, 54 + q, 62 + r, 54 + q, 62, 54 + r, C[k])
    hexa(54, "gold"), hexa(51, "night0")
    im.circ(48, 25, 8, C["glow"]), im.circ(51, 23, 7, C["night0"])            # 月
    for x, y in ((62, 12), (80, 22), (62, 28), (92, 36), (30, 36)):
        im.rect(x, y, 1, 1, WHITE)
    for x, h, k in ((22, 36, "tree1"), (102, 36, "tree1"), (36, 44, "tree0"), (89, 42, "tree0")):
        for i in range(3):
            w = 5 + i * 2
            im.tri(x - w, 66 - h + 14 + i * 11, x + w, 66 - h + 14 + i * 11, x, 66 - h + i * 8, C[k])
    im.rect(50, 46, 26, 20, C["log1"])                                        # 小屋
    for y in range(49, 66, 4):
        im.rect(50, y, 26, 1, C["log0"])
    im.tri(45, 46, 80, 46, 62, 33, C["log0"])
    im.rect(68, 34, 4, 9, C["metal2"])
    im.rect(54, 51, 8, 7, C["win0"]), im.rect(66, 51, 7, 15, C["cedar0"])
    steam(im, 69, 22, 11, WHITE)
    im.rect(11, 66, 103, 15, C["water0"])                                     # 池（青く光る）
    im.elli(24, 65, 77, 12, C["water1"])
    im.rect(54, 68, 8, 2, C["win0"]), im.rect(40, 72, 16, 1, C["water3"]), im.rect(70, 70, 14, 1, C["water3"])
    im.rect(4, 78, 116, 17, C["tree0"])
    big(im, 62, 80, "AERU no MORI", C["cap"], 1, bold=1)


def spatt_ring(im):
    """名店のまわりの、波の形のホログラム。"""
    cx, cy = 62, 57
    for y in range(CH):
        for x in range(CW):
            d = math.hypot(x - cx, y - cy)
            a = math.degrees(math.atan2(y - cy, x - cx)) % 360
            if d <= 49 + 5 * math.cos(math.radians(a * 12)):
                im.pset(x, y, C[HOLO[int((a - d * 2.5) / 26) % len(HOLO)]])


def spatt(im):
    """神戸サウナ&スパッ（名店）: 港の赤い塔と、つめたい波。"""
    cx, cy = 62, 57
    im.circ(cx, cy, 40, C["gold"])
    im.circ(cx, cy, 37, C["sky2"])
    for y in range(50, 95):                                                   # 海
        w = int(math.sqrt(max(0, 37 * 37 - (y - cy) ** 2)))
        im.rect(cx - w, y, w * 2 + 1, 1, C["water0"])
    for y in range(26, 62):                                                   # くびれた塔
        w = 4 + round(((y - 44) / 9) ** 2 * 1.4)
        im.rect(cx - w, y, w * 2 + 1, 1, C["red" if y % 6 else "white0"])
    im.rect(cx - 10, 23, 21, 4, C["rred0"]), im.rect(cx, 19, 1, 5, INK)
    for x, y in ((36, 40), (84, 36)):                                         # かもめ
        im.line(x, y, x + 3, y + 2, INK), im.line(x + 3, y + 2, x + 6, y, INK)
    for i in range(7):                                                        # 波
        im.circ(32 + i * 10, 62, 5, C["water2"]), im.circ(32 + i * 10, 65, 5, C["water0"])
    im.rect(cx - 45, 64, 91, 23, C["noren0"])
    im.rectb(cx - 44, 65, 89, 21, C["gold"])
    big(im, cx, 69, "サウナ&スパッ", WHITE, 1, bold=1)


ART = {"yuruyumu": yuruyumu, "kitadaimon": kitadaimon, "daruma": daruma, "ozeki": ozeki,
       "morizza": morizza, "saunaz": saunaz, "sora": sora, "hokuou": hokuou,
       "takeyu": takeyu, "yanen": yanen, "genki": genki, "sannomaru": sannomaru,
       "doka": doka, "taisho": taisho, "aeru": aeru, "spatt": spatt}
RINGS = {"hokuou": hokuou_ring, "spatt": spatt_ring}   # 名店: うしろで色が流れる台紙
_cache = {}


def _cut(draw):
    """台紙に描いて、形に合わせた白いふちを付ける。"""
    src, im = px.Image(CW, CH), px.Image(CW + EDGE * 2, CH + EDGE * 2)
    src.cls(KEY), im.cls(KEY)
    draw(src)
    for k in C.values():                                                      # 全部の色を白に読みかえて、まわりに押す
        im.pal(k, WHITE)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            if dx * dx + dy * dy <= 10:
                im.blt(EDGE + dx, EDGE + dy, src, 0, 0, CW, CH, KEY)
    im.pal()
    im.blt(EDGE, EDGE, src, 0, 0, CW, CH, KEY)
    return im


def _bounds(im):
    """絵のある範囲 (x0, y0, x1, y1)。"""
    w, h = im.width, im.height
    ys = [y for y in range(h) if any(im.pget(x, y) != KEY for x in range(w))]
    xs = [x for x in range(w) if any(im.pget(x, y) != KEY for y in range(ys[0], ys[-1] + 1))]
    return xs[0], ys[0], xs[-1] + 1, ys[-1] + 1


def get(key):
    """そのステッカーの (下の絵, 上の絵か None, 囲み)。名店は、下がホログラム、上が本体。"""
    if key not in _cache:
        ring = RINGS.get(key)
        base = _cut(ring or ART[key])
        top = None
        if ring:
            top = px.Image(CW, CH)
            top.cls(KEY)
            ART[key](top)
        _cache[key] = (base, top, _bounds(base))
    return _cache[key]


def warm(keys):
    """まだ作っていない絵を 1 枚だけ作る（毎フレーム呼んで、少しずつ用意する）。残っていれば True。"""
    for key in keys:
        if key not in _cache:
            get(key)
            return True
    return False


def size(key):
    x0, y0, x1, y1 = get(key)[2]
    return x1 - x0, y1 - y0


def draw(key, x, y, scale=1.0, shadow="wall0"):
    """絵の囲みの左上が (x, y) に来るように描く。scale は出てくるときの大きさ（1 = そのまま）。"""
    base, top, (x0, y0, x1, y1) = get(key)
    w, h = x1 - x0, y1 - y0
    # Pyxel の拡大は絵の真ん中が基準なので、左上は scale によらずそのままわたす
    for k in C.values():
        px.pal(k, C[shadow])
    px.blt(x + 2, y + 2, base, x0, y0, w, h, KEY, 0, scale)
    px.pal()
    if top is not None:                                                       # ホログラムの色を流す
        step = px.frame_count // 5
        for i, k in enumerate(HOLO):
            px.pal(C[k], C[HOLO[(i + step) % len(HOLO)]])
    px.blt(x, y, base, x0, y0, w, h, KEY, 0, scale)
    px.pal()
    if top is not None:
        px.blt(x, y, top, x0 - EDGE, y0 - EDGE, w, h, KEY, 0, scale)


def draw_center(key, cx, cy, scale=1.0, shadow="wall0"):
    w, h = size(key)
    draw(key, cx - w // 2, cy - h // 2, scale, shadow)
