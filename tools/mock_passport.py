"""企画の見本: ハットで回すガチャの帳面「THE SAUNA PASSPORT」の画面のイメージを描く（ゲームには入っていない）。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/mock_passport.py
出力: docs/mock/passport_cover.png（表紙）・passport_map.png（身分事項と日本地図）・passport_visa.png（査証のページ）
      ・passport_all.png（3 枚を縦に並べたもの）。どれも 512×288 を 2 倍にしたもの

企画書: docs/plan_long_play_2026-12.md の 3-3b・3-3c。施設の名前はすべて架空。
"""
import os
import sys

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath(os.path.join("docs", "mock"))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

from view import palette  # noqa: E402
from view.palette import C  # noqa: E402

W, H = 512, 288
pyxel.init(W, H, title="passport mock")
palette.setup()
FONT = pyxel.Font(os.path.join(ROOT, "assets", "umplus_j12r.bdf"))
SMALL = pyxel.Font(os.path.join(ROOT, "assets", "umplus_j10r.bdf"))

GREEN0, GREEN1, GREEN2 = C["tree0"], C["tree1"], C["tree2"]
PAPER, PAPER1, INK = C["cap"], C["wall2"], C["line"]
GOLD, GOLD1 = C["gold"], C["glow"]

# --- 大きな字（表紙の題字。5×7 の点を拡大する） ---------------------------------
GLYPHS = {
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    " ": ["00000"] * 7,
}


def big_text(x, y, s, k, scale, shadow=None):
    w = len(s) * 6 * scale - scale
    for i, ch in enumerate(s):
        for r, row in enumerate(GLYPHS[ch]):
            for cidx, bit in enumerate(row):
                if bit == "1":
                    X, Y = x + (i * 6 + cidx) * scale, y + r * scale
                    if shadow is not None:
                        pyxel.rect(X + 1, Y + 1, scale, scale, shadow)
                    pyxel.rect(X, Y, scale, scale, k)
    return w


def center_big(cx, y, s, k, scale, shadow=None):
    w = len(s) * 6 * scale - scale
    big_text(cx - w // 2, y, s, k, scale, shadow)


def text(x, y, s, k, font=FONT):
    pyxel.text(x, y, s, k, font)


def center_text(cx, y, s, k, font=FONT):
    pyxel.text(cx - font.text_width(s) // 2, y, s, k, font)


def checker(x, y, w, h, k):
    """0.5 の市松（決まりの網かけ）。"""
    for yy in range(y, y + h):
        for xx in range(x + (yy & 1), x + w, 2):
            pyxel.pset(xx, yy, k)


def desk():
    """机（木の板）。"""
    pyxel.cls(C["deck1"])
    for yy in range(0, H, 24):
        pyxel.line(0, yy, W, yy, C["deck0"])
        for xx in range((yy // 24) * 37 % 90, W, 90):
            pyxel.line(xx, yy, xx, yy + 23, C["deck0"])
    for i in range(40):
        x, y = (i * 97) % W, (i * 53) % H
        pyxel.line(x, y, x + 14, y, C["deck2"])


# --- 表紙のしるし: サウナハットと湯気 ---------------------------------------------
def emblem(cx, cy, k):
    # 湯気 3 本
    for dx in (-10, 0, 10):
        for t in range(14):
            ox = [0, 1, 1, 2, 2, 1, 0, -1, -1, -2, -2, -1, 0, 1][t]
            pyxel.pset(cx + dx + ox, cy - 30 + t, k)
            pyxel.pset(cx + dx + ox + 1, cy - 30 + t, k)
    # ハット: ふくらんだ頭（線）と、つば
    pyxel.elli(cx - 21, cy - 22, 43, 44, k)
    pyxel.elli(cx - 19, cy - 20, 39, 40, GREEN0)
    pyxel.rect(cx - 22, cy + 2, 45, 22, GREEN0)
    pyxel.line(cx - 7, cy - 17, cx - 4, cy + 1, k)   # フェルトの縫い目
    pyxel.line(cx + 7, cy - 17, cx + 4, cy + 1, k)
    pyxel.line(cx, cy - 20, cx, cy + 1, k)
    pyxel.elli(cx - 32, cy - 2, 65, 14, k)          # つば
    pyxel.elli(cx - 30, cy, 61, 10, GREEN0)
    pyxel.line(cx - 20, cy + 3, cx + 20, cy + 3, k)
    # まわりの輪
    pyxel.circb(cx, cy - 6, 44, k)
    pyxel.circb(cx, cy - 6, 41, k)
    for a in range(0, 360, 30):
        import math
        x = cx + int(math.cos(math.radians(a)) * 47.5)
        y = cy - 6 + int(math.sin(math.radians(a)) * 47.5)
        pyxel.rect(x - 1, y - 1, 2, 2, k)


def cover():
    desk()
    x, y, w, h = 166, 14, 180, 260
    pyxel.rect(x + 5, y + 6, w, h, C["deck0"])          # 影
    pyxel.rect(x, y, w, h, GREEN0)
    pyxel.rect(x, y, 6, h, C["dark0"])                  # 背
    pyxel.line(x + 6, y, x + 6, y + h - 1, GREEN1)
    pyxel.rectb(x + 14, y + 10, w - 22, h - 20, GREEN1)
    center_big(x + w // 2 + 3, y + 32, "THE SAUNA", GOLD, 3, C["dark0"])
    emblem(x + w // 2 + 3, y + 128, GOLD)
    center_big(x + w // 2 + 3, y + 196, "PASSPORT", GOLD, 3, C["dark0"])
    # IC のしるし
    ix, iy = x + w // 2 - 6, y + 232
    pyxel.rectb(ix, iy, 18, 10, GOLD)
    pyxel.line(ix + 4, iy + 5, ix + 13, iy + 5, GOLD)
    pyxel.circb(ix + 9, iy + 5, 2, GOLD)
    text(360, 250, "表紙: 深い緑に金の箔押し", C["cap"], SMALL)
    text(360, 262, "印はゲームのサウナハット", C["cap"], SMALL)


# --- 開いた見開き --------------------------------------------------------------
def spread(title_l, title_r):
    desk()
    pyxel.rect(18, 12, 480, 268, C["deck0"])            # 影
    pyxel.rect(12, 8, 488, 268, GREEN0)                 # 表紙のふち
    for px_, title in ((16, title_l), (258, title_r)):
        pyxel.rect(px_, 12, 238, 260, PAPER)
        # うすい透かし（市松で）
        for yy in range(40, 260, 44):
            for xx in range(px_ + 18, px_ + 230, 52):
                checker(xx, yy + 12, 10, 10, PAPER1)
        if title:
            center_text(px_ + 119, 18, title[0], C["muted"], SMALL)
            pyxel.line(px_ + 70, 30, px_ + 168, 30, C["muted"])
            center_text(px_ + 119, 32, title[1], C["muted"], SMALL)
    pyxel.line(255, 12, 255, 271, C["wall0"])           # のど
    pyxel.line(256, 12, 256, 271, C["white2"])


# --- 1 ページ目: 身分事項 ------------------------------------------------------
def id_page(x):
    y = 50
    # 写真のかわりに、店の絵（小さな店の正面）
    pyxel.rect(x + 14, y, 76, 92, C["sky2"])
    pyxel.rect(x + 14, y + 66, 76, 26, C["meadow0"])
    pyxel.rect(x + 22, y + 30, 60, 42, C["cedar2"])
    pyxel.tri(x + 18, y + 32, x + 52, y + 12, x + 86, y + 32, C["roof0"])
    pyxel.rect(x + 46, y + 50, 14, 22, C["noren0"])
    pyxel.rect(x + 28, y + 40, 12, 10, C["win0"])
    pyxel.rect(x + 66, y + 40, 12, 10, C["win0"])
    for i, dx in enumerate((40, 52, 64)):
        pyxel.circ(x + dx, y + 8 - (i % 2) * 3, 3, C["white1"])
    pyxel.rectb(x + 14, y, 76, 92, INK)
    rows = (("店の名前", "サウナ　こもれび"), ("ステージ", "都心（東京）"), ("称号", "名物熱波師の店"),
            ("最高のハット", ""), ("発行", "2026.12.21"))
    yy = y
    for label, value in rows:
        text(x + 98, yy, label, C["muted"], SMALL)
        text(x + 98, yy + 10, value, INK, SMALL)
        yy += 23
    for i in range(3):  # ハット 3 個
        hx, hy = x + 100 + i * 16, y + 3 * 23 + 11
        pyxel.ellib(hx - 1, hy + 6, 14, 4, INK)
        pyxel.rect(hx + 2, hy, 8, 7, C["felt1"])
        pyxel.ellib(hx, hy + 6, 12, 3, C["felt0"])
    # 機械で読む行（それっぽく）
    pyxel.rect(x + 8, 222, 222, 34, PAPER1)
    text(x + 12, 226, "P<JPN<THE<SAUNA<<KOMOREBI<<<<<<<<<", C["sumi2"], SMALL)
    text(x + 12, 240, "HAT3<<GOLD2<<TOKYO<<2026<<<<<<<<<<", C["sumi2"], SMALL)


# --- 2 ページ目: 日本地図（1 県 = 1 マス） ----------------------------------------
REGIONS = {  # 地方ごとの色
    "hokkaido": C["water2"], "tohoku": C["soda0"], "kanto": C["accent1"], "chubu": C["tree2"],
    "kinki": C["towel2"], "chugoku": C["sofa1"], "shikoku": C["towel4"], "kyushu": C["fire0"],
}
# (列, 行, 地方, 県の頭の字)
PREFS = [
    (12, 0, "hokkaido", "北"), (13, 0, "hokkaido", ""), (12, 1, "hokkaido", ""), (13, 1, "hokkaido", ""),
    (12, 3, "tohoku", "青"), (11, 4, "tohoku", "秋"), (12, 4, "tohoku", "岩"), (11, 5, "tohoku", "山"),
    (12, 5, "tohoku", "宮"), (11, 6, "tohoku", "福"),
    (8, 6, "chubu", "石"), (9, 6, "chubu", "富"), (10, 6, "chubu", "新"), (8, 7, "chubu", "福"),
    (9, 7, "chubu", "岐"), (10, 7, "chubu", "長"), (10, 8, "chubu", "山"), (9, 9, "chubu", "愛"), (10, 9, "chubu", "静"),
    (11, 7, "kanto", "群"), (12, 7, "kanto", "栃"), (11, 8, "kanto", "埼"), (12, 8, "kanto", "茨"),
    (11, 9, "kanto", "東"), (12, 9, "kanto", "千"), (11, 10, "kanto", "神"),
    (6, 8, "kinki", "兵"), (7, 8, "kinki", "京"), (8, 8, "kinki", "滋"), (6, 9, "kinki", "大"),
    (7, 9, "kinki", "奈"), (8, 9, "kinki", "三"), (7, 10, "kinki", "和"),
    (4, 8, "chugoku", "島"), (5, 8, "chugoku", "鳥"), (3, 9, "chugoku", "山"), (4, 9, "chugoku", "広"), (5, 9, "chugoku", "岡"),
    (4, 10, "shikoku", "愛"), (5, 10, "shikoku", "香"), (4, 11, "shikoku", "高"), (5, 11, "shikoku", "徳"),
    (0, 10, "kyushu", "佐"), (1, 10, "kyushu", "福"), (0, 11, "kyushu", "長"), (1, 11, "kyushu", "熊"),
    (2, 11, "kyushu", "大"), (1, 12, "kyushu", "鹿"), (2, 12, "kyushu", "宮"), (0, 13, "kyushu", "沖"),
]
GOT = {"北", "青", "岩", "宮", "群", "栃", "埼", "茨", "東", "千", "神", "長", "静", "京", "大", "広", "香", "福"}
GOT_PLACES = {(12, 0), (12, 3), (12, 4), (12, 5), (11, 7), (12, 7), (11, 8), (12, 8), (11, 9), (12, 9),
              (11, 10), (10, 7), (10, 9), (7, 8), (6, 9), (4, 9), (5, 10), (1, 10)}
MINE = {(11, 9), (11, 8), (10, 7)}   # 自分の店（都心・地方都市・山あい）


def map_page(x):
    T, G = 14, 1
    ox, oy = x + 14, 46
    pyxel.rect(ox - 4, oy - 4, 15 * (T + G) - 4, 14 * (T + G) + 6, C["sky3"])
    checker(ox - 4, oy - 4, 15 * (T + G) - 4, 14 * (T + G) + 6, C["sky2"])
    kanto_done = all((c_, r) in GOT_PLACES for c_, r, reg, _ in PREFS if reg == "kanto")
    hx, hy = ox + 12 * (T + G), oy   # 北海道は 2×2 を 1 つの大きなマスに
    for c_, r, reg, ch in PREFS:
        if reg == "hokkaido" and ch:
            pyxel.rect(hx, hy, 2 * T + G, 2 * T + G, REGIONS[reg])
            pyxel.line(hx, hy + 2 * T + G, hx + 2 * T, hy + 2 * T + G, C["line"])
            text(hx + 9, hy + 9, ch, C["text"], FONT)
        if reg == "hokkaido":
            continue
        X, Y = ox + c_ * (T + G), oy + r * (T + G)
        got = (c_, r) in GOT_PLACES or (reg == "hokkaido" and (12, 0) in GOT_PLACES)
        if got:
            pyxel.rect(X, Y, T, T, REGIONS[reg])
            pyxel.line(X, Y + T, X + T - 1, Y + T, C["line"])
            if reg == "kanto" and kanto_done:
                pyxel.rectb(X - 1, Y - 1, T + 2, T + 2, GOLD)
        else:
            pyxel.rect(X, Y, T, T, C["white2"])
            pyxel.rectb(X, Y, T, T, C["white1"])
        if ch:
            text(X + 1, Y + 1, ch, C["text"] if got else C["concrete1"], FONT)
        if (c_, r) in MINE:  # 自分の店の旗
            pyxel.line(X + T - 3, Y - 6, X + T - 3, Y + 3, INK)
            pyxel.tri(X + T - 2, Y - 6, X + T + 4, Y - 4, X + T - 2, Y - 2, C["red"])
    # 凡例
    text(x + 14, 22, "日本地図", INK, FONT)
    text(x + 150, 24, "18 / 47 県", INK, SMALL)
    pyxel.rect(x + 140, 236, 10, 10, REGIONS["kanto"])
    pyxel.rectb(x + 139, 235, 12, 12, GOLD)
    text(x + 154, 236, "関東 そろった", INK, SMALL)
    pyxel.tri(x + 142, 250, x + 148, 252, x + 142, 254, C["red"])
    text(x + 154, 249, "自分の店", INK, SMALL)
    text(x + 14, 256, "名物: ヴィヒタ が使える", C["accent0"], SMALL)


def map_spread():
    spread(None, None)
    id_page(16)
    text(30, 22, "身分事項", INK, FONT)
    map_page(258)


# --- 査証のページ: ステッカー -----------------------------------------------------
HOLO = (C["pink"], C["gold"], C["lime"], C["neon1"], C["water3"], C["sofa1"])


def holo_rect(x, y, w, h):
    for yy in range(h):
        for xx in range(w):
            pyxel.pset(x + xx, y + yy, HOLO[((xx + yy) // 3) % len(HOLO)])
    checker(x, y, w, h, C["white0"])


def sticker_round(cx, cy, r, bg, fg, ch, sub):
    pyxel.circ(cx + 2, cy + 2, r, C["white2"])
    pyxel.circ(cx, cy, r, C["white0"])
    pyxel.circ(cx, cy, r - 2, bg)
    pyxel.circb(cx, cy, r - 5, fg)
    w = FONT.text_width(ch)
    for dx in (0, 1):  # 太字のかわりに 2 回
        text(cx - w // 2 + dx, cy - 9, ch, fg)
    center_text(cx, cy + 6, sub, fg, SMALL)


def sticker_tall_holo(x, y, w, h):
    pyxel.rect(x + 2, y + 2, w, h, C["white2"])
    holo_rect(x, y, w, h)
    pyxel.rect(x + 4, y + 4, w - 8, h - 8, C["white0"])
    pyxel.circb(x + w // 2, y + 18, 11, C["red"])
    pyxel.circb(x + w // 2, y + 18, 9, C["red"])
    center_text(x + w // 2, y + 12, "蒸", C["red"])
    for i, ch in enumerate("湯気堂"):
        text(x + w // 2 - 6, y + 36 + i * 14, ch, INK)
        text(x + w // 2 - 5, y + 36 + i * 14, ch, INK)
    text(x + 6, y + h - 16, "サウナ", C["muted"], SMALL)


def sticker_flag(x, y):
    pyxel.tri(x + 2, y + 2, x + 92, y + 2, x + 92, y + 40, C["white2"])
    pyxel.tri(x, y, x + 90, y, x + 90, y + 38, C["towel4"])
    pyxel.tri(x - 4, y + 20, x + 40, y + 20, x + 40, y + 38, C["white0"])
    text(x + 46, y + 4, "サウナ", INK, SMALL)
    text(x + 50, y + 18, "ゆげ", INK, FONT)
    text(x + 51, y + 18, "ゆげ", INK, FONT)


def sticker_scene(x, y, w, h):
    pyxel.rect(x + 2, y + 2, w, h, C["white2"])
    pyxel.rect(x, y, w, h, C["white0"])
    pyxel.rect(x + 4, y + 4, w - 8, h - 22, C["sky1"])
    pyxel.tri(x + 4, y + h - 18, x + 30, y + 14, x + 56, y + h - 18, C["tree1"])
    pyxel.tri(x + 34, y + h - 18, x + 60, y + 20, x + w - 4, y + h - 18, C["tree0"])
    pyxel.tri(x + 26, y + 20, x + 30, y + 14, x + 34, y + 20, C["snow"])
    pyxel.rect(x + 4, y + h - 26, w - 8, 8, C["water1"])
    pyxel.rect(x + 48, y + h - 36, 14, 10, C["log1"])         # 小屋
    pyxel.tri(x + 46, y + h - 36, x + 55, y + h - 43, x + 64, y + h - 36, C["log0"])
    for i in range(3):
        pyxel.pset(x + 58 + i, y + h - 46 - i * 2, C["white1"])
    center_text(x + w // 2, y + h - 15, "MORI NO YUBA", INK, SMALL)


def sticker_diecut(x, y):
    word = "TOTONOU"
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            big_text(x + dx, y + dy, word, C["white0"], 2)
    big_text(x + 2, y + 2, word, C["white2"], 2)
    big_text(x, y, word, INK, 2)


def sticker_square(x, y):
    pyxel.rect(x + 2, y + 2, 60, 60, C["white2"])
    pyxel.rect(x, y, 60, 60, C["water0"])
    for i in range(0, 60, 6):  # 波
        pyxel.line(x, y + 40 + (i // 6) % 2, x + 59, y + 40 + (i // 6) % 2, C["water1"])
    for i in range(5):
        pyxel.circb(x + 6 + i * 12, y + 48, 6, C["water2"])
    pyxel.rect(x, y + 54, 60, 6, C["water0"])
    center_text(x + 30, y + 6, "水", C["text"])
    center_text(x + 31, y + 6, "水", C["text"])
    center_text(x + 30, y + 22, "14度", C["water3"], SMALL)


def empty_slot(x, y, w, h):
    for i in range(0, w, 4):
        pyxel.pset(x + i, y, C["white2"])
        pyxel.pset(x + i, y + h - 1, C["white2"])
    for i in range(0, h, 4):
        pyxel.pset(x, y + i, C["white2"])
        pyxel.pset(x + w - 1, y + i, C["white2"])
    center_text(x + w // 2, y + h // 2 - 6, "?", C["white2"])


def visa_spread():
    spread(("査証", "STICKERS　関東"), ("査証", "STICKERS　関東"))
    L, R = 16, 258
    sticker_round(L + 52, 92, 34, C["white0"], INK, "熱", "NETSU-YA")
    sticker_tall_holo(L + 104, 44, 46, 104)
    sticker_flag(L + 140, 160)
    sticker_square(L + 26, 150)
    sticker_diecut(L + 96, 222)
    text(L + 10, 254, "金（名店）はホログラム: 色が流れて光る", C["accent0"], SMALL)
    sticker_scene(R + 20, 46, 96, 74)
    sticker_round(R + 172, 84, 30, C["accent1"], C["text"], "炭", "SUMI")
    empty_slot(R + 20, 140, 70, 60)
    empty_slot(R + 110, 132, 50, 80)
    empty_slot(R + 172, 140, 50, 50)
    text(R + 14, 222, "あと 3 枚で 関東 がそろう", INK, SMALL)
    text(R + 14, 236, "そろうと、名物「ヴィヒタ」が自分の店で使える", C["muted"], SMALL)
    text(R + 14, 254, "名前はすべて架空の店", C["muted"], SMALL)


def grab():
    img = Image.new("RGB", (W, H))
    pal = pyxel.colors.to_list()
    px = img.load()
    for y in range(H):
        for x in range(W):
            v = pal[pyxel.pget(x, y)]
            px[x, y] = ((v >> 16) & 255, (v >> 8) & 255, v & 255)
    return img.resize((W * 2, H * 2), Image.NEAREST)


shots = []
for name, draw in (("cover", cover), ("map", map_spread), ("visa", visa_spread)):
    draw()
    pyxel.flip()
    img = grab()
    img.save(os.path.join(OUT, f"passport_{name}.png"))
    shots.append(img)
allimg = Image.new("RGB", (W * 2, H * 2 * len(shots) + 8 * (len(shots) - 1)), (40, 30, 24))
for i, img in enumerate(shots):
    allimg.paste(img, (0, i * (H * 2 + 8)))
allimg.save(os.path.join(OUT, "passport_all.png"))
print("saved", OUT)
pyxel.quit()
