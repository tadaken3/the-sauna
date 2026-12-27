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
    """みなとスパ（名店）: 港の赤い塔と、つめたい波。"""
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
    big(im, cx, 69, "みなとスパ", WHITE, 1, bold=1)


# --- 九州・沖縄 第 1 弾 ------------------------------------------------------------
def yokabee(im):
    """サウナ ヨカビー: サウナハットをかぶった、ごきげんな蜂。"""
    cx = 62
    for s in (-1, 1):                                                         # 羽
        im.elli(cx + s * 38 - 17, 26, 35, 25, C["water2"]), im.elli(cx + s * 38 - 15, 28, 31, 21, C["sky3"])
        im.elli(cx + s * 34 - 12, 47, 25, 17, C["water2"]), im.elli(cx + s * 34 - 10, 49, 21, 13, C["sky3"])
    im.tri(cx - 5, 80, cx + 5, 80, cx, 90, INK)
    im.elli(cx - 25, 18, 51, 66, C["bottle0"]), im.elli(cx - 23, 18, 47, 63, C["towel4"])
    for y in list(range(57, 64)) + list(range(70, 77)):                       # しま
        w = int(23 * math.sqrt(max(0, 1 - ((y - 49.5) / 32) ** 2)))
        im.rect(cx - w, y, w * 2 + 1, 1, C["floor0"])
    for s in (-1, 1):
        im.circ(cx + s * 9, 41, 3, INK), im.rect(cx + s * 9 - 1, 39, 2, 2, WHITE)
        im.elli(cx + s * 16 - 4, 45, 8, 5, C["pink"])
    im.elli(cx - 5, 44, 11, 9, C["rred0"]), im.rect(cx - 5, 43, 11, 4, C["towel4"])
    im.elli(cx - 15, 6, 31, 34, C["felt1"]), im.rect(cx - 15, 28, 31, 12, C["towel4"])  # ハット
    for s in (-1, 1):
        im.circ(cx + s * 9, 41, 3, INK), im.rect(cx + s * 9 - 1, 39, 2, 2, WHITE)
        im.line(cx + s * 12, 13, cx + s * 19, 5, INK), im.circ(cx + s * 19, 5, 2, INK)
    im.elli(cx - 22, 24, 45, 9, C["felt0"]), im.elli(cx - 22, 23, 45, 8, C["felt1"])
    ribbon(im, 88, "サウナ ヨカビー", "floor0", "glow", w=100)


def rakugan(im):
    """楽岩の湯: 苔むした大岩の中の、あかりのともる湯。"""
    for x, y, r in ((41, 42, 19), (59, 30, 27), (82, 40, 20)):                # 岩（細身。1 ページに 5 枚貼るため）
        im.circ(x, y, r, C["rock0"])
    im.rect(22, 42, 81, 34, C["rock0"])
    for x, y, r in ((41, 39, 15), (59, 27, 22), (81, 37, 16)):
        im.circ(x, y, r, C["rock1"])
    im.rect(26, 39, 72, 36, C["rock1"])
    for x, y, w in ((26, 21, 18), (43, 3, 32), (76, 18, 22)):                 # 苔
        im.elli(x, y, w, 10, C["tree2"]), im.elli(x + 4, y, w - 10, 5, C["plant1"])
    for x, y in ((92, 46), (94, 60), (26, 58)):
        im.line(x, y, x + 5, y + 4, C["rock0"])
    im.circ(61, 50, 28, C["dark0"]), im.rect(33, 50, 57, 26, C["dark0"])      # 洞くつ
    im.circ(61, 52, 22, C["floor1"]), im.rect(39, 52, 45, 24, C["floor1"])
    for x in (45, 77):                                                        # あかり
        im.circ(x, 48, 6, C["accent1"]), im.circ(x, 48, 4, C["glow"]), im.rect(x - 1, 46, 3, 4, WHITE)
    im.rect(33, 65, 57, 11, C["water0"]), im.rect(33, 65, 57, 2, C["water2"])
    for x in (43, 75):
        im.rect(x, 69, 7, 1, C["glow"]), im.rect(x + 1, 72, 4, 1, C["glow"])
    for x in (55, 61, 67):
        steam(im, x, 45, 16, WHITE)
    ribbon(im, 74, "楽岩の湯", "tree0", w=76)


def sansan(im):
    """サウナサンサン: 海の上の、まぶしい顔のお日さま。"""
    cx, cy = 62, 47
    for i in range(12):                                                       # 光
        a = math.radians(i * 30 + 15)
        x, y = cx + 45 * math.cos(a), cy + 45 * math.sin(a)
        dx, dy = 9 * math.sin(a), -9 * math.cos(a)
        bx, by = cx + 29 * math.cos(a), cy + 29 * math.sin(a)
        im.tri(bx + dx, by + dy, bx - dx, by - dy, x, y, C["fire0" if i % 2 else "fire1"])
    im.circ(cx, cy, 32, C["fire1"]), im.circ(cx, cy, 30, C["gold"])
    for s in (-1, 1):                                                         # サングラス
        im.rect(cx + s * 12 - 9, 38, 19, 9, INK), im.rect(cx + s * 12 - 7, 47, 15, 3, INK)
        im.line(cx + s * 12 - 5, 44, cx + s * 12 - 1, 40, C["water2"]), im.line(cx + s * 12 - 4, 44, cx + s * 12, 40, C["water2"])
        im.elli(cx + s * 21 - 4, 52, 8, 5, C["pink"])
    im.rect(cx - 4, 39, 9, 2, INK)
    im.elli(cx - 9, 50, 19, 15, C["rred0"]), im.rect(cx - 9, 49, 19, 6, C["gold"])
    im.rect(cx - 6, 55, 13, 2, WHITE)
    im.rect(cx - 18, 14, 37, 10, C["towel0"]), im.rect(cx - 18, 20, 37, 2, C["towel1"])  # タオル
    for i in range(10):                                                       # 波
        im.circ(12 + i * 11, 80, 7, C["water1"]), im.circ(12 + i * 11, 81, 4, C["water3"])
    ribbon(im, 82, "サウナサンサン", "water0", w=112)


def asobokka(im):
    """あそぼっか: もくもくと湯気を出す火の山。"""
    for x, y, r in ((62, 26, 13), (48, 20, 11), (77, 18, 12), (62, 12, 11), (38, 27, 7), (90, 26, 7)):
        im.circ(x, y, r, C["white2"])
    for x, y, r in ((62, 23, 12), (48, 18, 10), (77, 16, 11), (62, 11, 10), (38, 25, 6), (90, 24, 6)):
        im.circ(x, y, r, WHITE)
    for y in range(36, 92):                                                   # 山
        w = 14 + round((y - 36) ** 1.25 / 3.6)
        im.rect(62 - w, y, w * 2 + 1, 1, C["tree1" if y > 62 else "cedar0"])
        im.rect(62 + w // 3, y, w - w // 3 + 1, 1, C["tree0" if y > 62 else "floor1"])
    for i in range(9):                                                        # 草原のふち
        im.tri(24 + i * 9, 64, 34 + i * 9, 64, 29 + i * 9, 56 + i % 2 * 3, C["tree1" if i < 5 else "tree0"])
    im.elli(48, 32, 29, 9, C["rred0"]), im.elli(51, 34, 23, 5, C["fire1"])     # 火口
    for x, h in ((54, 14), (62, 22), (69, 11)):
        im.rect(x, 38, 4, h, C["fire0"]), im.circ(x + 1, 38 + h, 2, C["fire0"]), im.rect(x + 1, 38, 1, h, C["glow"])
    for s in (-1, 1):                                                         # 顔
        im.circ(62 + s * 12, 70, 3, INK), im.rect(62 + s * 12 - 1, 68, 2, 2, WHITE)
        im.elli(62 + s * 20 - 4, 74, 8, 5, C["pink"])
    for i, w in enumerate((5, 5, 4, 3)):
        im.rect(62 - w, 74 + i, w * 2 + 1, 1, C["rred0"])
    ribbon(im, 88, "あそぼっか", "rred0", "glow", w=104)


def beppuppu(im):
    """べっぷっぷ: 蒸し籠から顔を出した、湯けむりの子。"""
    cx = 62
    for grow, k in ((0, "water2"), (-2, "white0")):                           # 湯けむり
        for x, y, r in ((cx, 34, 25), (cx - 22, 42, 16), (cx + 22, 42, 16), (cx - 10, 17, 13), (cx + 9, 13, 11), (cx + 17, 24, 12)):
            im.circ(x, y, r + grow, C[k])
    for s in (-1, 1):
        im.circ(cx + s * 12, 34, 3, INK), im.rect(cx + s * 12 - 1, 32, 2, 2, WHITE)
        im.circ(cx + s * 21, 42, 6, C["petal"]), im.circ(cx + s * 21, 42, 4, C["pink"])  # ふくらんだほお
    im.circ(cx, 42, 3, C["rred0"]), im.circ(cx, 42, 1, INK)                   # ぷっ
    im.rect(cx - 36, 54, 73, 24, C["cedar2"])                                 # 蒸し籠
    for x in range(cx - 36, cx + 36, 8):
        im.rect(x, 54, 4, 24, C["cedar3"])
    im.rect(cx - 38, 52, 77, 5, C["cedar1"]), im.rect(cx - 37, 66, 75, 3, C["cedar1"])
    ribbon(im, 76, "べっぷっぷ", "accent1", w=72)


def haniwa(im):
    """はにわサウナ: 手をあげて、タオルを肩にかけた埴輪。"""
    cx = 60
    a, b, d = C["cedar2"], C["cedar1"], C["floor0"]
    for i in range(12):                                                       # 腕（右は上、左は腰）
        im.circ(cx + 20 + i, 60 - i * 2, 6, b), im.circ(cx + 19 + i, 59 - i * 2, 5, a)
        im.circ(cx - 19 - (6 - abs(i - 6)) * 1.6, 56 + i * 2, 5, a)
    im.elli(cx - 21, 8, 43, 50, b), im.elli(cx - 21, 7, 40, 50, a)            # 頭
    im.rect(cx - 21, 32, 43, 66, b), im.rect(cx - 21, 32, 39, 66, a)
    im.rect(cx - 21, 3, 43, 8, b), im.rect(cx - 21, 3, 43, 5, C["cedar3"])     # まげ
    im.rect(cx - 7, 8, 15, 5, b)
    im.rect(cx - 23, 17, 47, 5, C["cap"])                                     # はちまき
    for i in range(6):
        im.tri(cx - 21 + i * 8, 20, cx - 17 + i * 8, 20, cx - 19 + i * 8, 18, C["red"])
    for s in (-1, 1):                                                         # みずら
        for y in (28, 38):
            im.elli(cx + s * 25 - 5, y, 11, 12, b), im.elli(cx + s * 25 - 4, y, 8, 10, C["cedar3"])
        im.rect(cx + s * 25 - 4, 37, 9, 3, C["red"])
    for s in (-1, 1):
        im.elli(cx + s * 9 - 4, 25, 9, 11, d)
    im.elli(cx - 4, 42, 9, 10, d)
    im.rect(cx - 21, 56, 43, 7, C["towel0"]), im.rect(cx - 21, 60, 43, 2, C["towel2"])  # タオル
    im.rect(cx + 6, 60, 12, 20, C["towel0"]), im.rect(cx + 6, 74, 12, 2, C["towel2"])
    for y in range(76, 94):                                                   # すそ
        w = 21 + (y - 76) // 2
        im.rect(cx - w, y, w * 2 + 1, 1, C["cedar3"] if y in (79, 80) else b if y > 86 else a)
    ribbon(im, 92, "はにわサウナ", "accent0", w=78)


def nishidon(im):
    """ニューニシドン: 電球のならぶ、昔ながらの看板。"""
    im.rect(8, 10, 100, 78, C["rred0"]), im.tri(108, 24, 108, 74, 123, 49, C["rred0"])
    im.rect(12, 14, 92, 70, C["towel4"]), im.rect(16, 18, 84, 62, C["night0"])
    for i in range(12):                                                       # 電球
        for y in (12, 85):
            im.circ(13 + i * 8, y, 2, C["cap" if i % 2 else "gold"])
    for i in range(8):
        for x in (10, 105):
            im.circ(x, 20 + i * 8, 2, C["cap" if i % 2 else "gold"])
    big(im, 38, 19, "ニュー", C["neon0"], 1, bold=1)
    for i in range(3):                                                        # 湯のしるし
        steam(im, 71 + i * 7, 20, 9, C["fire1"])
    im.ellib(66, 24, 23, 11, C["fire1"]), im.rect(70, 22, 15, 5, C["night0"])
    for i in range(3):
        steam(im, 71 + i * 7, 20, 9, C["fire1"])
    im.rect(20, 37, 76, 1, C["neon0"]), im.rect(20, 73, 76, 1, C["neon0"])
    for i, ch in enumerate("ニシドン"):                                       # 2 倍の字を、つめて並べる
        big(im, 31 + i * 18, 42, ch, C["neon1"], 2, bold=1)
    im.rect(50, 88, 6, 20, C["metal2"]), im.rect(62, 88, 6, 20, C["metal1"])
    im.rect(40, 106, 38, 5, C["metal1"])


def shisa(im):
    """シーサーウナ: サウナハットの守り神。"""
    cx = 62
    for i in range(16):                                                       # たてがみ
        a = math.radians(i * 22.5)
        im.circ(cx + 35 * math.cos(a), 55 + 30 * math.sin(a), 11, C["rred0"])
        im.circ(cx + 34 * math.cos(a), 54 + 29 * math.sin(a), 7, C["accent1"])
    im.elli(cx - 34, 26, 69, 60, C["red"])
    for s in (-1, 1):
        im.circ(cx + s * 15, 47, 9, C["gold"]), im.circ(cx + s * 15, 47, 7, WHITE), im.circ(cx + s * 13, 48, 3, INK)
        for k in range(4):                                                    # まゆ
            im.line(cx + s * 5, 40 + k, cx + s * 26, 32 + k, C["tree1"])
    im.elli(cx - 10, 52, 21, 12, C["rred0"]), im.rect(cx - 6, 57, 4, 3, INK), im.rect(cx + 3, 57, 4, 3, INK)
    im.elli(cx - 25, 62, 51, 23, INK), im.rect(cx - 25, 62, 51, 6, C["red"])  # 口
    im.elli(cx - 10, 73, 21, 11, C["pink"])
    for i in range(6):
        im.rect(cx - 20 + i * 7, 68, 5, 5, WHITE)
    for s in (-1, 1):                                                         # きば
        im.tri(cx + s * 22 - 4, 68, cx + s * 22 + 4, 68, cx + s * 21, 79, WHITE)
    im.elli(cx - 10, 52, 21, 12, C["rred0"]), im.rect(cx - 6, 57, 4, 3, INK), im.rect(cx + 3, 57, 4, 3, INK)
    im.elli(cx - 21, 3, 43, 38, C["felt1"]), im.rect(cx - 21, 27, 43, 14, C["red"])  # ハット
    for s in (-1, 1):
        for k in range(4):
            im.line(cx + s * 5, 38 + k, cx + s * 26, 31 + k, C["tree1"])
    im.elli(cx - 30, 21, 61, 11, C["felt0"]), im.elli(cx - 30, 20, 61, 10, C["felt1"])
    ribbon(im, 90, "シーサーウナ", "soda0", w=96)


def yururix_ring(im):
    """名店のまわりの、しぶきの形のホログラム。"""
    cx, cy = 62, 57
    for y in range(CH):
        for x in range(CW):
            d = math.hypot(x - cx, y - cy)
            a = math.degrees(math.atan2(y - cy, x - cx)) % 360
            if d <= 42 + 13 * abs(math.cos(math.radians(a * 5))) ** 1.5:
                im.pset(x, y, C[HOLO[int((a * 2 + d * 3) / 40) % len(HOLO)]])


def yururix(im):
    """湯るりっくす（名店）: 底の見えない、深い水風呂。"""
    cx, cy = 62, 57
    im.circ(cx, cy, 40, C["gold"])
    for y in range(cy - 37, cy + 38):                                         # 下ほど深い青
        w = int(math.sqrt(37 * 37 - (y - cy) ** 2))
        im.rect(cx - w, y, w * 2 + 1, 1, C["cedar3" if y < 36 else "water2" if y < 48 else "water1" if y < 66 else "water0"])
    for x, h in ((52, 14), (56, 18), (66, 18), (70, 14)):                     # 打たせ水
        im.rect(x, 21, 2, h, C["water3"])
    im.rect(cx - 13, 20, 27, 3, C["metal1"])
    for i in range(8):
        im.circ(34 + i * 8, 36, 2, C["water3"])
    im.elli(cx - 13, 47, 27, 14, C["skin1"]), im.rect(cx - 13, 53, 27, 9, C["water1"])  # 肩までつかる人
    im.circ(cx, 42, 8, C["skin0"]), im.rect(cx - 9, 32, 19, 6, C["towel0"]), im.rect(cx - 9, 36, 19, 1, C["towel2"])
    for s in (-1, 1):
        im.rect(cx + s * 4 - 1, 42, 3, 1, INK), im.rect(cx + s * 6 - 1, 44, 2, 1, C["pink"])
    im.rect(cx - 1, 46, 3, 1, C["rred0"])
    for i in range(5):                                                        # 深さの目盛り
        im.rect(cx - 33, 42 + i * 5, 7 if i % 2 else 4, 1, WHITE)
    for x, y in ((50, 54), (66, 56), (74, 53)):
        im.rect(x, y, 6, 1, C["water3"])
    for x, y, r in ((84, 58, 2), (88, 50, 3), (44, 60, 1), (92, 60, 1), (83, 44, 1)):
        im.circb(x, y, r, C["water3"])
    im.rect(cx - 47, 66, 95, 22, C["night0"])
    im.rectb(cx - 46, 67, 93, 20, C["gold"])
    big(im, cx, 71, "湯るりっくす", WHITE, 1, bold=1)


# --- 北海道・東北 第 1 弾 ----------------------------------------------------------
def nikkori(im):
    """ニッコリフレ: タオルを首にかけて、にっこり笑うヒグマ。"""
    cx = 62
    for s in (-1, 1):
        im.circ(cx + s * 27, 20, 11, C["floor1"]), im.circ(cx + s * 27, 21, 6, C["skin2"])
    im.elli(cx - 38, 12, 77, 70, C["floor1"]), im.elli(cx - 35, 13, 71, 64, C["floor2"])
    im.elli(cx - 18, 42, 37, 30, C["hinoki0"])
    im.elli(cx - 8, 43, 17, 11, INK), im.rect(cx - 4, 45, 5, 2, C["metal2"])
    im.elli(cx - 11, 54, 23, 15, C["rred0"]), im.rect(cx - 11, 53, 23, 6, C["hinoki0"]), im.elli(cx - 5, 63, 11, 5, C["pink"])
    im.line(cx, 54, cx, 58, INK), im.line(cx - 12, 58, cx + 12, 58, INK)
    for s in (-1, 1):                                                         # 笑った目
        for k in range(3):
            im.line(cx + s * 12, 36 + k, cx + s * 17, 31 + k, INK), im.line(cx + s * 17, 31 + k, cx + s * 22, 36 + k, INK)
        im.elli(cx + s * 27 - 5, 43, 10, 7, C["pink"])
    im.rect(cx - 33, 74, 67, 12, C["towel0"]), im.rect(cx - 33, 82, 67, 2, C["towel1"])  # タオル
    im.line(cx - 6, 74, cx, 84, C["towel1"]), im.line(cx + 6, 74, cx, 84, C["towel1"])
    ribbon(im, 86, "ニッコリフレ", "noren1", "glow", w=100)


def ringoron(im):
    """りんごろん温泉: ひしゃくで水をかけてもらって、湯気を出すりんご。"""
    cx = 60
    for s in (-1, 1):
        im.circ(cx + s * 15, 52, 24, C["rred0"]), im.circ(cx + s * 13, 50, 23, C["red"])
    im.elli(cx - 37, 38, 75, 54, C["rred0"]), im.elli(cx - 35, 36, 69, 54, C["red"])
    im.elli(cx - 8, 28, 17, 8, C["rred0"])
    for k in range(3):                                                        # へたと葉
        im.line(cx + k, 33, cx + 3 + k, 20, C["cedar0"])
    im.elli(cx - 22, 17, 24, 11, C["plant1"]), im.line(cx - 19, 22, cx, 23, C["tree1"])
    im.elli(cx - 30, 38, 8, 15, C["petal"])
    for s in (-1, 1):
        im.circ(cx + s * 11, 56, 3, INK), im.rect(cx + s * 11 - 1, 54, 2, 2, WHITE)
        im.elli(cx + s * 20 - 4, 61, 9, 6, C["pink"])
    im.elli(cx - 6, 60, 13, 10, INK), im.rect(cx - 6, 59, 13, 4, C["red"])
    for k in range(4):                                                        # ひしゃく
        im.line(cx + 34, 12 + k, cx + 60, 2 + k, C["cedar3"])
    im.rect(cx + 17, 8, 20, 13, C["cedar2"]), im.rect(cx + 17, 8, 20, 3, C["cedar4"]), im.rect(cx + 17, 16, 20, 2, C["cedar1"])
    for x, y in ((19, 23), (24, 28), (17, 31)):                               # しずく
        im.circ(cx + x, y, 2, C["water2"])
    ribbon(im, 86, "りんごろん温泉", "tree1", w=100)


def wanko(im):
    """ゆわんこ: おわんの湯につかる子犬。"""
    cx = 62
    for s in (-1, 1):                                                         # 耳
        im.tri(cx + s * 9, 22, cx + s * 27, 5, cx + s * 27, 34, C["cedar1"]), im.tri(cx + s * 15, 21, cx + s * 24, 12, cx + s * 24, 29, C["pink"])
    im.elli(cx - 28, 15, 57, 48, C["cedar3"])
    im.elli(cx - 20, 36, 41, 26, C["cap"])
    for s in (-1, 1):
        im.circ(cx + s * 12, 35, 3, INK), im.rect(cx + s * 12 - 1, 33, 2, 2, WHITE)
        im.elli(cx + s * 13 - 3, 25, 7, 4, C["cap"])
        im.elli(cx + s * 21 - 4, 42, 8, 5, C["pink"])
    im.elli(cx - 4, 40, 9, 6, INK), im.line(cx, 45, cx - 4, 48, INK), im.line(cx, 45, cx + 4, 48, INK)
    im.rect(cx - 13, 11, 27, 9, C["towel0"]), im.rect(cx - 13, 16, 27, 2, C["towel2"])  # 頭のタオル
    im.elli(cx - 46, 47, 93, 14, C["rred0"]), im.elli(cx - 42, 49, 85, 10, C["cap"])  # おわんと、そば
    for i in range(9):
        im.ellib(cx - 40 + i * 8, 50 + i % 2 * 2, 16, 6, C["concrete1"])
    for y in range(54, 88):
        w = int(46 * math.sqrt(max(0, 1 - ((y - 54) / 40) ** 2)))
        if y > 60:
            im.rect(cx - w, y, w * 2 + 1, 1, C["red"])
            im.rect(cx + w - w // 5, y, w // 5, 1, C["rred0"])
        else:
            im.rect(cx - w, y, 5, 1, C["red"]), im.rect(cx + w - 4, y, 5, 1, C["rred0"])
    for s in (-1, 1):                                                         # ふちにかけた前足
        im.elli(cx + s * 17 - 7, 55, 14, 11, C["cap"]), im.line(cx + s * 17 - 2, 62, cx + s * 17 - 2, 65, C["cedar3"]), im.line(cx + s * 17 + 2, 62, cx + s * 17 + 2, 65, C["cedar3"])
    im.circb(cx, 74, 6, C["gold"]), im.circb(cx, 74, 3, C["gold"])
    ribbon(im, 86, "ゆわんこ", "floor0", "glow", w=76)


def mikazuki(im):
    """キュア三日月: 大きな三日月をつけた、黒いかぶと。"""
    cx = 62
    for y in range(4, 46):                                                    # 三日月（左が低く、右が高い）
        for x in range(2, 122):
            if (x - 60) ** 2 + (y - 2) ** 2 <= 54 ** 2 and (x - 56) ** 2 + (y + 11) ** 2 > 54 ** 2:
                im.pset(x, y, C["gold"])
    for s in (-1, 1):                                                         # しころ
        for i in range(4):
            im.tri(cx + s * 24, 52 + i * 8, cx + s * (45 + i * 2), 60 + i * 8, cx + s * 24, 64 + i * 8, C["noren0" if i % 2 else "noren1"])
            im.line(cx + s * 24, 64 + i * 8, cx + s * (45 + i * 2), 60 + i * 8, C["gold"])
    im.elli(cx - 32, 33, 65, 52, C["metal0"])                                 # 鉢
    for i in range(-3, 4):
        im.line(cx + i * 3, 34, cx + i * 9, 58, C["metal1"])
    im.rect(cx - 36, 56, 73, 6, C["steel0"]), im.rect(cx - 36, 56, 73, 1, C["metal2"])
    im.elli(cx - 5, 47, 11, 11, C["gold"]), im.circ(cx, 52, 2, C["rred0"])
    im.elli(cx - 24, 58, 49, 32, C["skin0"]), im.rect(cx - 24, 58, 49, 5, C["steel0"])
    for s in (-1, 1):
        im.line(cx + s * 6, 66, cx + s * 16, 64, INK), im.line(cx + s * 6, 67, cx + s * 16, 65, INK)
        im.rect(cx + s * 11 - 4, 72, 9, 2, INK)
        im.elli(cx + s * 17 - 3, 76, 7, 4, C["pink"])
    im.line(cx - 4, 81, cx + 4, 81, C["rred0"])
    ribbon(im, 86, "キュア三日月", "night0", "gold", w=100)


def yukiland(im):
    """ユキランド: 雪の夜に、明かりのもれるかまくら。"""
    im.rect(6, 6, 112, 96, C["night0"])
    for x, y in ((16, 14), (34, 24), (52, 11), (80, 16), (99, 12), (110, 30), (22, 40), (104, 46), (13, 56), (68, 22)):
        im.circ(x, y, 1, WHITE)
    im.rect(6, 78, 112, 10, C["sky2"]), im.rect(6, 78, 112, 2, WHITE)
    im.elli(16, 24, 93, 112, C["sky1"]), im.elli(18, 25, 84, 108, C["snow"])
    im.rect(6, 84, 112, 20, C["sky2"]), im.rect(0, 104, CW, CH - 104, KEY)
    im.circ(58, 62, 21, C["sky0"]), im.rect(37, 62, 43, 24, C["sky0"])        # 入口
    im.circ(59, 64, 18, C["win0"]), im.rect(41, 64, 37, 22, C["win0"])
    im.circ(59, 70, 11, C["fire1"]), im.rect(48, 70, 23, 16, C["fire1"])
    im.rect(50, 72, 19, 14, C["metal0"]), im.rect(53, 76, 13, 7, C["fire0"]), im.rect(55, 78, 9, 4, C["glow"])  # ストーブ
    for x in (52, 57, 62, 66):
        im.circ(x, 71, 3, C["rock1"])
    for x in (54, 60, 66):
        steam(im, x, 53, 13, WHITE)
    im.rect(83, 64, 11, 4, C["felt0"]), im.rect(85, 58, 7, 7, C["felt1"])     # 雪だるまは、ハットをかぶる
    im.circ(95, 79, 9, C["sky1"]), im.circ(94, 78, 8, WHITE), im.circ(94, 66, 6, C["sky1"]), im.circ(94, 66, 5, WHITE)
    im.rect(87, 60, 15, 2, C["felt0"]), im.rect(90, 54, 9, 6, C["felt1"])
    im.rect(92, 65, 1, 2, INK), im.rect(96, 65, 1, 2, INK), im.line(90, 71, 98, 71, C["red"]), im.line(90, 72, 98, 72, C["red"])
    im.rect(83, 58, 4, 10, C["snow"]), im.rect(6, 88, 112, 16, C["noren0"])
    im.rect(6, 88, 112, 1, WHITE)
    big(im, 62, 89, "ユキランド", WHITE, 1, bold=1)


def oute(im):
    """オウテルメ: 「王手」の将棋の駒。"""
    cx = 62
    for y in range(4, 110):                                                   # 駒の形
        w = (y - 4) * 25 // 17 if y < 21 else 25 + (y - 21) * 22 // 88
        im.rect(cx - w, y, w * 2 + 1, 1, C["hinoki1"])
        if y > 6 and y < 106:
            im.rect(cx - w + 2, y, w * 2 - 4, 1, C["hinoki0"])
    for x, y, w in ((40, 36, 9), (38, 66, 7), (74, 48, 12), (78, 74, 14), (34, 80, 10), (56, 104, 20)):  # 木目
        im.line(x, y, x + w, y - 1, C["hinoki1"])
    big(im, cx, 14, "王", INK, 3)
    big(im, cx, 50, "手", INK, 3)
    im.rect(cx - 34, 89, 69, 17, C["rred0"])
    big(im, cx, 90, "オウテルメ", WHITE, 1, bold=1)


def unazuki(im):
    """うなずきの湯: 首をふる赤い牛が、湯につかる。"""
    for s in (0, 1):
        im.tri(30 + s * 27, 20, 38 + s * 27, 20, 30 + s * 36, 7, C["cap"])
    im.elli(34, 34, 80, 56, C["rred0"]), im.elli(34, 32, 78, 54, C["red"])    # 体
    for x, y in ((82, 48), (98, 62)):                                         # 模様
        im.circ(x, y, 7, WHITE), im.circ(x, y, 5, INK), im.circ(x, y, 2, C["gold"])
    im.rect(74, 33, 26, 4, C["gold"]), im.rect(74, 37, 26, 2, INK)
    im.elli(8, 34, 16, 11, C["rred0"]), im.elli(72, 34, 14, 10, C["rred0"])   # 耳
    im.elli(18, 16, 60, 54, C["rred0"]), im.elli(18, 14, 60, 54, C["red"])    # 顔
    im.rect(43, 15, 10, 22, WHITE), im.tri(43, 37, 52, 37, 48, 43, WHITE)
    for x in (33, 62):
        im.elli(x - 6, 33, 13, 12, WHITE), im.circ(x, 39, 4, INK), im.rect(x - 2, 36, 2, 2, WHITE)
        im.line(x - 7, 30, x + 6, 28 if x < 48 else 32, INK), im.line(x - 7, 31, x + 6, 29 if x < 48 else 33, INK)
    im.elli(30, 48, 37, 18, C["cap"]), im.rect(41, 54, 3, 4, INK), im.rect(53, 54, 3, 4, INK)
    im.line(43, 62, 54, 62, C["rred0"])
    im.rect(33, 9, 31, 8, C["towel0"]), im.rect(33, 14, 31, 2, C["towel1"])   # タオル
    im.rect(4, 74, 116, 14, C["water1"])                                      # 湯
    for i in range(12):
        im.circ(8 + i * 10, 74, 5, C["water3"]), im.circ(8 + i * 10, 78, 5, C["water1"])
    ribbon(im, 86, "うなずきの湯", "cedar0", "glow", w=116)


def ginsetsu_ring(im):
    """名店のまわりの、雪の結晶の形のホログラム。"""
    cx, cy = 62, 57
    for y in range(CH):
        for x in range(CW):
            d = math.hypot(x - cx, y - cy)
            a = math.radians((math.degrees(math.atan2(y - cy, x - cx)) + 90) % 60)
            a = min(a, math.radians(60) - a)                                  # いちばん近い枝からの角度
            along, side = d * math.cos(a), d * math.sin(a)
            if d <= 45 or side <= (58 - along) * 0.8 or d * math.sin(math.radians(30) - a) <= (52 - d * math.cos(math.radians(30) - a)) * 0.6:
                im.pset(x, y, C[HOLO[int((d * 3 + math.degrees(a) * 2) / 26) % len(HOLO)]])


def ginsetsu(im):
    """銀雪荘（名店）: 白樺の森の雪に、人の形のあとがひとつ。"""
    cx, cy = 62, 57
    im.circ(cx, cy, 41, C["gold"])
    for y in range(cy - 38, cy + 39):
        w = int(math.sqrt(38 * 38 - (y - cy) ** 2))
        im.rect(cx - w, y, w * 2 + 1, 1, C["night1" if y < 47 else "snow"])
    for x, y in ((40, 34), (52, 25), (74, 24), (86, 36), (66, 34), (46, 42), (80, 43)):
        im.circ(x, y, 1, WHITE)
    for x in (34, 90):                                                        # 白樺
        im.rect(x - 2, 28, 5, 22, C["birch0"])
        for y in (31, 37, 43):
            im.rect(x - 2 + y % 2 * 2, y, 3, 1, INK)
    im.rect(48, 37, 28, 12, C["log1"]), im.tri(43, 38, 81, 38, 62, 25, C["snow"]), im.line(44, 38, 80, 38, C["sky1"])  # 山小屋
    im.rect(52, 41, 6, 5, C["win0"]), im.rect(66, 40, 6, 9, C["cedar0"])
    for dx, k in ((1, "sky3"), (0, "sky0")):                                  # 雪に飛びこんだあと
        im.circ(cx + dx, 54, 3, C[k]), im.rect(cx - 2 + dx, 56, 5, 8, C[k])
        for s in (-1, 1):
            im.line(cx + dx, 58, cx + s * 12 + dx, 53, C[k]), im.line(cx + dx, 59, cx + s * 12 + dx, 54, C[k])
    im.rect(cx - 43, 65, 87, 29, C["noren0"])
    im.rectb(cx - 42, 66, 85, 27, C["gold"])
    big(im, cx, 67, "銀雪荘", WHITE, 2)


ART = {"yuruyumu": yuruyumu, "kitadaimon": kitadaimon, "daruma": daruma, "ozeki": ozeki,
       "morizza": morizza, "saunaz": saunaz, "sora": sora, "hokuou": hokuou,
       "takeyu": takeyu, "yanen": yanen, "genki": genki, "sannomaru": sannomaru,
       "doka": doka, "taisho": taisho, "aeru": aeru, "spatt": spatt,
       "yokabee": yokabee, "rakugan": rakugan, "sansan": sansan, "asobokka": asobokka, "beppuppu": beppuppu,
       "haniwa": haniwa, "nishidon": nishidon, "shisa": shisa, "yururix": yururix,
       "nikkori": nikkori, "ringoron": ringoron, "wanko": wanko, "mikazuki": mikazuki, "yukiland": yukiland,
       "oute": oute, "unazuki": unazuki, "ginsetsu": ginsetsu}
RINGS = {"hokuou": hokuou_ring, "spatt": spatt_ring, "yururix": yururix_ring, "ginsetsu": ginsetsu_ring}   # 名店: うしろで色が流れる台紙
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
