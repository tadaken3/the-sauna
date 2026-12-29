"""THE SAUNA PASSPORT の画面: 表紙・身分事項と日本地図・ステッカーのページ・ガチャ。

ルールは sim/passport.py、ステッカーの絵は view/stickers.py。
タップの位置は部品の座標（256×144）、絵は実際の画面の解像度で描く。帳面は基準の 512 幅の中に収める。
"""

import math
import random

import pyxel as px

import const as c
import text_ja as t
from sim import hat_log, passport as rule
from view import japan, stickers, uikit
from view.layout import hit
from view.palette import C

S = c.UI_SCALE
CONFIRM_FRAMES = 90
SHAKE, DROP, OPEN = 34, 56, 74       # ガチャの演出: 回す → 落ちる → 開く（ここから先は結果）
PAGE_W, PAGE_Y, PAGE_H = 238, 8, 236   # 帳面の 1 ページ（実際の画面）
LEFT, RIGHT = 14, 260                  # 左右のページの x（基準 512 幅の左端から）

# ステッカーを貼る場所: 弾 → {ステッカー: 絵の囲みの左上（帳面の左上から）}
SPOTS = {"kanto": {
    "yuruyumu": (6, 20), "kitadaimon": (124, 28), "daruma": (18, 126), "sora": (110, 142),
    "ozeki": (252, 20), "morizza": (366, 24), "saunaz": (258, 130), "hokuou": (368, 123),
}, "kinki": {
    "takeyu": (8, 20), "yanen": (120, 20), "genki": (10, 122), "sannomaru": (118, 132),
    "doka": (252, 20), "taisho": (380, 20), "aeru": (252, 120), "spatt": (368, 121),
}, "kyushu": {  # 9 枚。左の下の段は、細身の 3 枚をならべる
    "yokabee": (2, 18), "sansan": (117, 18), "beppuppu": (-2, 130), "rakugan": (77, 136), "haniwa": (155, 118),
    "asobokka": (246, 18), "shisa": (374, 18), "nishidon": (246, 126), "yururix": (366, 121),
}, "north": {
    "nikkori": (4, 18), "ringoron": (115, 18), "yukiland": (0, 126), "oute": (128, 122),
    "wanko": (254, 18), "mikazuki": (364, 18), "unazuki": (244, 128), "ginsetsu": (368, 116),
}}
# ガチャの機械の色（地・影・つや）。弾の順に使う: 関東は赤、次の弾は青、…（8 つめのあとは、また赤から）
MACHINES = (("red", "rred0", "rred1"), ("noren1", "noren0", "towel1"), ("plant0", "tree0", "plant1"),
            ("bottle0", "accent1", "towel4"), ("sofa1", "sofa0", "sofa1"), ("soda0", "rtile0", "soda1"),
            ("towel2", "leaf1", "petal"), ("metal1", "metal0", "metal2"))
CAPSULES = ("red", "gold", "soda0", "pink", "water1", "lime", "fire1", "sofa1")
MENU_SLOTS = 8   # 台をえらぶ画面に並べる数（弾がこれより増えたら、段かページを足す）
# 表紙の題字と、地図の数字（5×7 の点）
GLYPHS = {
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "N": ("10001", "11001", "10101", "10101", "10011", "10001", "10001"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    " ": ("00000",) * 7,
    "0": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "00100", "00100", "00100"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
}


def _colors(series):
    """その弾の機械の色（地・影・つや）。"""
    return MACHINES[tuple(rule.SERIES).index(series) % len(MACHINES)]


def _dots(cx, y, s, col, k, shade=True):
    x = cx - (len(s) * 6 - 1) * k // 2
    for i, ch in enumerate(s):
        for r, row in enumerate(GLYPHS[ch]):
            for n, bit in enumerate(row):
                if bit == "1":
                    if shade:
                        px.rect(x + (i * 6 + n) * k + 1, y + r * k + 1, k, k, C["dark0"])
                    px.rect(x + (i * 6 + n) * k, y + r * k, k, k, col)


def hat(x, y, gold=False):
    """小さなサウナハット（16×12）。"""
    top, brim, line = ("glow", "gold", "accent0") if gold else ("felt1", "felt0", "cedar0")
    px.elli(x + 3, y, 11, 11, C[top])
    px.rect(x + 3, y + 7, 11, 2, C[line])
    px.rect(x, y + 9, 17, 2, C[brim])


def vihta(cx, cy, gold, green):
    """表紙の印: ヴィヒタ（白樺の若葉の束）。金の葉を、うしろから順に重ねる。"""
    bx, by = cx, cy + 14                                   # 束ねたところ
    for n, reach, spread in ((9, 38, 58), (8, 30, 52), (6, 22, 44), (4, 14, 30)):
        for i in range(n):
            a = math.radians(-90 + spread * (2 * i / (n - 1) - 1))
            x, y = bx + reach * math.cos(a), by + reach * math.sin(a)
            ux, uy, wide = math.cos(a), math.sin(a), 5
            for grow, col in ((1, green), (0, gold)):      # 葉: 先のとがったひし形。まわりを地の色でふち取る
                tip, w = 9 + grow * 2, wide + grow
                p, q = (x - uy * w, y + ux * w), (x + uy * w, y - ux * w)
                px.tri(*p, *q, x + ux * tip, y + uy * tip, col)
                px.tri(*p, *q, x - ux * (tip - 1), y - uy * (tip - 1), col)
            px.line(x - ux * 7, y - uy * 7, x + ux * 5, y + uy * 5, green)   # 葉のすじ
    for i in range(-2, 3):                                 # 持ち手の枝
        px.line(bx + i, by, bx + i * 3, by + 20, gold)
        px.line(bx + i, by, bx + i * 3 + 1, by + 20, gold)
    px.rect(bx - 5, by + 1, 11, 6, green)                  # しばったひも
    px.rect(bx - 4, by + 2, 9, 1, gold)
    px.rect(bx - 4, by + 4, 9, 1, gold)


def small_book(x, y, w, h, ready=False):
    """小さな旅券（実際の画面の座標）。タイトルと、店の画面のボタンに使う。ready: 回せるハットがある（金の点がゆれる）。"""
    px.rect(x + 2, y + 3, w, h, C["dark0"])
    px.rect(x, y, w, h, C["tree0"])
    px.rect(x, y, 3, h, C["tree1"])
    px.rectb(x, y, w, h, C["gold"])
    cx, r = x + w // 2 + 1, w * 0.27
    cy = y + h // 2 + round(r * 0.5)
    for n, reach in ((7, r), (5, r * 0.6), (3, r * 0.25)):   # ヴィヒタの葉
        for i in range(n):
            a = math.radians(-90 + 62 * (2 * i / (n - 1) - 1))
            size = 3 if w >= 40 else 2
            px.rect(round(cx + reach * math.cos(a)) - 1, round(cy + reach * math.sin(a)) - 1, size, size, C["gold"])
    px.rect(cx - 1, cy, 3, round(r * 0.8), C["gold"])
    if w >= 40:                                              # 題字のかわりの線
        px.rect(x + 11, y + 9, w - 19, 2, C["gold"])
        px.rect(x + 11, y + h - 12, w - 19, 2, C["gold"])
    if ready:
        hop = abs(round(3 * math.sin(px.frame_count / 8)))
        px.circ(x + w - 2, y + 1 - hop, 5, C["ui0"])
        px.circ(x + w - 2, y + 1 - hop, 4, C["gold"])


class Passport:
    def __init__(self, screen_w, font, small_font, state, log, shop=None, back=None, rng=None, rounds=None, today="", dev=None, chapter=False):
        self.w = screen_w
        self.X = (screen_w - c.CORE_W * S) // 2   # 基準 512 幅の左端（実際の画面）
        self.ox = self.X // S
        self.font, self.small = font, small_font
        self.state, self.log = state, log         # meta の passport と hat_log（state は書きかえる）
        self.shop = shop                          # 身分事項にのせる店（思い出の 1 件と同じ形）
        self.back = back                          # 閉じたあとにもどる画面（なければタイトル）
        self.rng = rng or random.Random()
        self.map_of = self.map_img = None         # 地図の絵と、そのときぬった県
        self.chapter = chapter                    # 第 2 章を始められる店か（始めると、また 5 回もらえる）
        self.rounds = rounds                      # いまの店で、ハットをもらえる発表があと何回か（店がなければ None）
        self.help = False                         # 「ハットのもらい方」を出している
        self.dev, self.toggle = dev, False        # 開発用のビルドの「新ガチャ」（オン・オフ。ふつうは None）と、押されたか
        self.page = "cover"
        self.open = rule.open_series(state, today)   # 回せる弾
        self.series = self.open[0]   # いま見ている弾
        self.menu = False         # 台をえらぶ画面を出している
        self.zoom = None          # 大きく見ているステッカー
        self.confirm_until = 0    # 交換の確かめの期限
        self.result = None        # ガチャの結果: (ステッカー, はじめてか, 回したハット, そろったか)
        self.t = 0                # 演出のフレーム
        self.changed = False      # 持ち物が変わった（app が保存する）
        self.sound = None         # 鳴らす音（app が見る）
        stickers.setup(font.font, small_font)

    # --- 位置（部品の座標）---------------------------------------------
    def _buttons(self):
        x = self.ox
        return {"id": (x + 6, 126, 54, 16), "visa": (x + 62, 126, 54, 16), "gacha": (x + 118, 126, 54, 16),
                "close": (x + 198, 126, 52, 16)}

    def _menu_button(self):
        """台をえらぶ画面へ（弾が 2 つ以上あるとき、ステッカーとガチャのページに出す）。"""
        return self.ox + 174, 126, 22, 16

    def _has_menu(self):
        return len(self.open) > 1 and self.page in ("visa", "gacha")

    def _cell(self, i):
        """台をえらぶ画面の、i 番めの台の枠（左右のページに 2 つずつ、2 段）。"""
        col, row = i % 4, i // 4
        return self.ox + (10 if col < 2 else 133) + col % 2 * 57, 15 + row * 53, 56, 51

    def _series_name(self, series=None):
        s = rule.SERIES[series or self.series]
        return t.PASS_SERIES.format(region=t.PASS_REGIONS[s["region"]], vol=s["vol"])

    def _draw_buttons(self):
        x = self.ox
        return {"hats": (x + 134, 72, 112, 18), "gold": (x + 134, 94, 112, 18)}

    def _dev_button(self):
        return self.ox + 3, 126, 78, 16

    def _help_button(self):
        return self.ox + 211, 9, 35, 16

    def _swap_button(self):
        return self.ox + 132, 90, 88, 18

    def _spot(self, key):
        """ステッカーのページの場所（部品の座標の四角）。"""
        x, y = SPOTS[self.series][key]
        w, h = stickers.size(key)
        return (self.X + LEFT + x) // S, (PAGE_Y + y) // S, w // S, h // S

    # --- タップ ---------------------------------------------------------
    def tap(self, tx, ty):
        """閉じるが押されたら True。"""
        if self.result:
            if self.t < OPEN:       # 演出をとばして結果へ
                self.t = OPEN
                self._reveal()
            elif self.t > OPEN + 12:  # 出たとたんに閉じてしまわないように、少し待つ
                self.result = None
            return False
        if self.page == "cover":
            if hit(self._buttons()["close"], tx, ty):
                return True
            if self.dev is not None and hit(self._dev_button(), tx, ty):
                self.toggle = True
                return False
            self.page = "id"
            return False
        if self.zoom:
            self._tap_zoom(tx, ty)
            return False
        if self.help:
            self.help = False
            return False
        for name, rect in self._buttons().items():
            if hit(rect, tx, ty):
                if name == "close":
                    return True
                self.page, self.menu = name, False
                return False
        if self._has_menu() and hit(self._menu_button(), tx, ty):
            self.menu = not self.menu
            return False
        if self.menu:  # 開いている台だけえらべる
            for i, series in enumerate(self.open):
                if hit(self._cell(i), tx, ty):
                    self.series, self.menu = series, False
            return False
        if self.page == "visa":
            for key in reversed(tuple(SPOTS[self.series])):  # 重なっているところは、上に貼ったほう
                if hit(self._spot(key), tx, ty):
                    self.zoom, self.confirm_until = key, 0
                    break
        elif self.page == "gacha":
            if hit(self._help_button(), tx, ty):
                self.help = True
                return False
            for kind, rect in self._draw_buttons().items():
                if hit(rect, tx, ty):
                    self._start(kind)
        return False

    def _tap_zoom(self, tx, ty):
        if rule.can_swap(self.state, self.zoom) and hit(self._swap_button(), tx, ty):
            if px.frame_count >= self.confirm_until:  # 2 回押して確定
                self.confirm_until = px.frame_count + CONFIRM_FRAMES
                return
            rule.swap(self.state, self.zoom)
            self.changed = True
            self.confirm_until = 0
            self.sound = "win" if rule.complete(self.state, self.series) else "goal"
            return
        self.zoom = None

    def _start(self, kind):
        got = rule.draw(self.state, self.log, self.series, kind, self.rng)
        if got is None:
            self.sound = "error"
            return
        key, first = got
        self.changed = True  # 結果はここで決まっている（演出の途中で閉じても、もらえている）
        self.result = (key, first, kind, first and rule.complete(self.state, self.series))
        self.t = 0
        self.sound = "build"

    def _reveal(self):
        key, first, _, done = self.result
        self.sound = "win" if done or (first and rule.is_star(key)) else ("goal" if first else "ok")

    def update(self):
        """毎フレーム: 演出を進める。絵は表紙を見ているうちから、1 枚ずつ用意する。"""
        if self.page == "cover" or not self.result:
            stickers.warm(rule.stickers(self.series))
        if self.result:
            self.t += 1
            if self.t == OPEN:
                self._reveal()

    # --- 描画（実際の画面の解像度）--------------------------------------
    def _text(self, x, y, s, col="line", font=None):
        px.text(x, y, s, C[col], font or self.font.font)

    def _center(self, cx, y, s, col="line", font=None):
        font = font or self.font.font
        px.text(cx - font.text_width(s) // 2, y, s, C[col], font)

    def _right(self, x, y, s, col="line", font=None):
        font = font or self.font.font
        px.text(x - font.text_width(s), y, s, C[col], font)

    def draw(self):
        self._desk()
        if self.page == "cover":
            self._cover()
            if self.dev is not None:
                uikit.button(self._dev_button(), t.PASS_DEV_OPEN.format(v="オン" if self.dev else "オフ"), self.font.font,
                             "tab_on" if self.dev else "normal")
        else:
            self._book()
            {"id": self._id_page, "visa": self._visa, "gacha": self._gacha, "menu": self._menu}["menu" if self.menu else self.page]()
        b = self._buttons()
        if self.page != "cover":
            for name, label in t.PASS_TABS.items():
                uikit.button(b[name], label, self.font.font, "tab_on" if name == self.page else "tab")
        if self._has_menu():
            uikit.button(self._menu_button(), t.PASS_MENU, self.font.font, "tab_on" if self.menu else "normal")
        uikit.button(b["close"], t.PASS_CLOSE, self.font.font, "primary")
        if self.zoom:
            self._zoom()
        if self.help:
            self._help()
        if self.result:
            self._show_result()

    def _desk(self):
        px.cls(C["deck1"])
        for y in range(0, c.SCREEN_H, 24):
            px.line(0, y, self.w, y, C["deck0"])
            for x in range((y // 24) * 37 % 90, self.w, 90):
                px.line(x, y, x, y + 23, C["deck0"])

    def _dim(self):
        """うしろを暗くする（0.5 の市松）。"""
        px.dither(0.5)
        px.rect(0, 0, self.w, c.SCREEN_H, C["dark0"])
        px.dither(1)

    def _cover(self):
        x, y, w, h = self.X + 166, 10, 180, 262
        green, gold = C["tree0"], C["gold"]
        px.rect(x + 5, y + 6, w, h, C["deck0"])
        px.rect(x, y, w, h, green)
        px.rect(x, y, 6, h, C["dark0"])
        px.line(x + 6, y, x + 6, y + h - 1, C["tree1"])
        px.rectb(x + 13, y + 9, w - 20, h - 18, C["tree1"])
        cx, cy = x + w // 2 + 3, y + 128
        _dots(cx, y + 34, "THE SAUNA", gold, 3)
        vihta(cx, cy - 8, gold, green)
        px.circb(cx, cy - 8, 46, gold)
        px.circb(cx, cy - 8, 43, gold)
        for a in range(0, 360, 30):
            px.rect(cx + round(50 * math.cos(math.radians(a))) - 1, cy - 8 + round(50 * math.sin(math.radians(a))) - 1, 2, 2, gold)
        _dots(cx, y + 198, "PASSPORT", gold, 3)
        if px.frame_count // 20 % 3:
            self._center(cx, y + 234, t.PASS_COVER_HINT, "glow")

    def _book(self):
        X = self.X
        px.rect(X + 14, PAGE_Y, 488, PAGE_H + 4, C["deck0"])
        px.rect(X + 10, PAGE_Y - 4, 492, PAGE_H + 8, C["tree0"])
        for x in (LEFT, RIGHT):
            px.rect(X + x, PAGE_Y, PAGE_W, PAGE_H, C["cap"])
        px.rect(X + LEFT + PAGE_W, PAGE_Y, RIGHT - LEFT - PAGE_W, PAGE_H, C["wall1"])
        px.line(X + 256, PAGE_Y, X + 256, PAGE_Y + PAGE_H - 1, C["wall0"])

    # --- 身分事項と日本地図 ---
    def _id_page(self):
        x, y = self.X + LEFT + 10, PAGE_Y + 8
        self._text(x, y, t.PASS_ID_TITLE)
        shop, total = self.shop or {}, hat_log.totals(self.log)
        self._photo(x, y + 20)
        none = t.PASS_ID_NONE
        title = t.TITLES.get(shop.get("title"))
        values = (str(shop.get("name") or none), t.LOCATIONS.get(shop.get("stage"), (none,))[0],
                  title[0] if title else none, None,
                  t.PASS_ID_TOTAL.format(hats=total["hats"], gold=total["gold"], stores=len(self.log)))
        rows = ((x + 78, y + 18), (x + 78, y + 46), (x, y + 104), (x + 78, y + 74), (x, y + 134))
        for (rx, ry), label, value in zip(rows, t.PASS_ID_ROWS, values):
            self._text(rx, ry, label, "muted", self.small)
            if value is not None:
                self._text(rx, ry + 11, value)
        hats = shop.get("hats") or 0
        for i in range(3):
            if i < hats:
                hat(x + 78 + i * 20, y + 87)
            else:
                px.rect(x + 78 + i * 20, y + 96, 17, 2, C["wall1"])
        px.rect(x - 4, PAGE_Y + PAGE_H - 44, PAGE_W - 12, 36, C["wall2"])  # 機械で読む行
        data = dict(hats=min(999, total["hats"]), gold=min(99, total["gold"]), got=len(self.state["got"]))
        for i, line in enumerate(t.PASS_ID_LINES):
            line = line.format(**data)
            while self.font.font.text_width(line + "<") <= PAGE_W - 20:
                line += "<"
            self._text(x, PAGE_Y + PAGE_H - 40 + i * 15, line, "sumi2")
        self._map(self.X + RIGHT)

    def _photo(self, x, y):
        """写真のかわりの、お店の絵。店のロゴつき。"""
        px.rect(x, y, 70, 78, C["sky2"])
        px.rect(x, y + 58, 70, 20, C["meadow0"])
        px.rect(x + 8, y + 30, 54, 36, C["cedar2"])
        px.tri(x + 4, y + 31, x + 35, y + 12, x + 66, y + 31, C["roof0"])
        px.rect(x + 29, y + 48, 13, 18, C["noren0"])
        for dx in (13, 47):
            px.rect(x + dx, y + 48, 10, 9, C["win0"])
        try:
            uikit.logo(x + 28, y + 30, 16, self.shop["brand"])
        except (KeyError, IndexError, TypeError):
            pass
        px.rectb(x, y, 70, 78, C["line"])

    def _map(self, x):
        """日本地図: ステッカーを 1 枚でも持っている県を、緑でぬる。"""
        got = rule.prefs(self.state)
        self._text(x + 10, PAGE_Y + 6, t.PASS_MAP_TITLE)
        px.blt(x + 8, PAGE_Y + 22, self._map_image(got), 0, 0, japan.W, japan.H, stickers.KEY)
        right = x + PAGE_W - 12
        self._right(right, PAGE_Y + 164, t.PASS_MAP_LABEL, "muted", self.small)
        n = str(len(got))
        _dots(right - (len(n) * 6 - 1) * 2, PAGE_Y + 180, n, C["tree0"], 4, shade=False)
        self._right(right, PAGE_Y + 212, t.PASS_MAP_ALL, "muted")

    def _map_image(self, got):
        """地図の絵。ぬる県が変わったときだけ描き直す。"""
        if self.map_of != got:
            self.map_of = set(got)
            im = self.map_img = px.Image(japan.W, japan.H)
            im.cls(stickers.KEY)
            for pref, runs in japan.RUNS.items():
                col = C["tree0" if pref in got else "wall1"]
                for run in runs.split():
                    a, b, w = map(int, run.split(","))
                    im.rect(a, b, w, 1, col)
            im.line(4, 58, 40, 58, C["wall1"])      # 沖縄の別枠
            im.line(40, 58, 58, 40, C["wall1"])
            im.line(58, 40, 58, 6, C["wall1"])
        return self.map_img

    # --- ステッカーのページ ---
    def _visa(self):
        X = self.X + LEFT
        left = rule.missing(self.state, self.series)
        self._text(X + 10, PAGE_Y + 5, self._series_name(), "muted")
        self._right(self.X + RIGHT + PAGE_W - 10, PAGE_Y + 5,
                    t.PASS_VISA_LEFT.format(n=len(left)) if left else t.PASS_VISA_DONE, "muted" if left else "accent0")
        for key in left:
            x, y = SPOTS[self.series][key]
            w, h = stickers.size(key)
            x, y = X + x + 6, PAGE_Y + y + 6
            w, h = w - 12, h - 12
            for i in range(0, w, 4):
                px.pset(x + i, y, C["muted"]), px.pset(x + i, y + h - 1, C["muted"])
            for i in range(0, h, 4):
                px.pset(x, y + i, C["muted"]), px.pset(x + w - 1, y + i, C["muted"])
            self._center(x + w // 2, y + h // 2 - 6, "?", "muted")   # どの県かは、取るまで分からない
        for key, (x, y) in SPOTS[self.series].items():
            if key in self.state["got"]:
                stickers.draw(key, X + x, PAGE_Y + y)

    def _zoom(self):
        key = self.zoom
        got = self.state["got"].get(key, 0)
        self._dim()
        x, y = self.X + 86, 50
        px.rect(x + 4, y + 5, 364, 184, C["dark0"])
        px.rect(x, y, 364, 184, C["cap"])
        px.rectb(x + 3, y + 3, 358, 178, C["gold" if got and rule.is_star(key) else "wall0"])
        cx = x + 88
        if got:
            stickers.draw_center(key, cx, y + 92)
        else:
            w, h = stickers.size(key)
            px.rectb(cx - w // 2, y + 92 - h // 2, w, h, C["wall0"])
            self._center(cx, y + 86, "?", "muted")
        tx = x + 178
        if got:
            pref = rule.pref_of(key)
            self._text(tx, y + 18, t.PASS_PREFS[pref] if pref else t.PASS_STAR, "muted" if pref else "accent0")
            name, line1, line2 = t.PASS_STICKERS[key]
            self._text(tx, y + 34, name)
            self._text(tx, y + 62, line1, "sumi2")
            self._text(tx, y + 77, line2, "sumi2")
            self._text(tx, y + 106, t.PASS_COUNT.format(n=got), "muted")
            return
        self._text(tx, y + 34, t.PASS_MISSING)
        self._text(tx, y + 62, t.PASS_DUPES.format(n=rule.points(self.state)), "sumi2")
        if rule.can_swap(self.state, key):
            armed = px.frame_count < self.confirm_until
            uikit.button(self._swap_button(), t.PASS_SWAP_SURE if armed else t.PASS_SWAP, self.font.font,
                         "armed" if armed else "primary")
        else:
            self._text(tx, y + 132, t.PASS_SWAP_NEED, "muted", self.small)

    # --- ガチャ ---
    def _gacha(self):
        X = self.X
        self._center(X + LEFT + PAGE_W // 2, PAGE_Y + 8, t.PASS_GACHA_TITLE.format(series=self._series_name()))
        self._machine(X + LEFT + PAGE_W // 2, PAGE_Y + 36, 0)
        x, y = X + RIGHT + 10, PAGE_Y + 10
        left = rule.balance(self.state, self.log)
        for i, (kind, label) in enumerate((("hats", t.PASS_GACHA_HATS), ("gold", t.PASS_GACHA_GOLD))):
            yy = y + i * 22
            hat(x + 2, yy, kind == "gold")
            self._text(x + 28, yy, label)
            self._right(x + 138, yy, t.PASS_GACHA_LEFT.format(n=left[kind]), "line" if left[kind] else "muted")
        n = len(rule.missing(self.state, self.series))
        status = t.PASS_VISA_LEFT.format(n=n) if n else t.PASS_GACHA_DONE
        self._text(x, y + 50, status, "accent0")
        self._text(x + 100 if n else x, y + 50 if n else y + 66, t.PASS_DUPES.format(n=rule.points(self.state)), "muted")
        for i, line in enumerate(t.PASS_GACHA_HOW if c.CHAPTER2 else t.PASS_GACHA_HOW_1):
            self._text(x - 2, y + 84 + i * 14 if n else y + 90 + i * 14, line, "muted", self.small)
        for kind, rect in self._draw_buttons().items():
            on = rule.can_draw(self.state, self.log, self.series, kind)
            odds = t.PASS_ODDS.format(p=round(rule.STAR_CHANCE[kind] * 100))
            label = t.PASS_DRAW_HATS if kind == "hats" else t.PASS_DRAW_GOLD
            uikit.button(rect, label, self.font.font, "primary" if on else "disabled", sub=odds)

        uikit.button(self._help_button(), t.PASS_HELP, self.font.font, "normal")

    # --- 台をえらぶ画面 ---
    def _menu(self):
        """開いている台と、まだの台。まだの台は、どの地方か・いつ開くかを見せない。"""
        self._text(self.X + LEFT + 10, PAGE_Y + 5, t.PASS_MENU_TITLE[self.page])
        left = rule.balance(self.state, self.log)
        x = self.X + RIGHT + PAGE_W - 10
        for kind in ("gold", "hats"):
            n = str(left[kind])
            x -= self.font.text_width(n)
            self._text(x, PAGE_Y + 5, n)
            x -= 22
            hat(x, PAGE_Y + 5, kind == "gold")
            x -= 16
        for i in range(MENU_SLOTS):
            x, y, w, h = (v * S for v in self._cell(i))
            cx = x + w // 2
            series = self.open[i] if i < len(self.open) else None
            if series == self.series:
                px.rect(x, y, w, h, C["wall2"])
                px.rectb(x, y, w, h, C["gold"])
            self._small_machine(cx, y + 5, series)
            if series is None:
                self._center(cx, y + 76, t.PASS_MENU_HIDDEN, "muted", self.small)
                self._center(cx, y + 88, t.PASS_MENU_SOON, "muted", self.small)
                continue
            total, n = len(rule.stickers(series)), len(rule.missing(self.state, series))
            self._center(cx, y + 76, self._series_name(series), "line", self.small)
            self._center(cx, y + 88, t.PASS_VISA_LEFT.format(n=n) if n else t.PASS_MENU_ALL.format(n=total),
                         "sumi2" if n else "accent0", self.small)
            if not n:
                self._tag(cx, y + 20, t.PASS_MENU_DONE, "gold", "line")
            elif n == total and series != self.open[0]:  # あとから開いて、まだ 1 枚も引いていない
                self._tag(x + w - 16, y + 2, t.PASS_MENU_NEW, "red", "text")

    def _tag(self, cx, y, s, bg, fg):
        w = self.small.text_width(s) + 8
        px.rect(cx - w // 2, y, w, 13, C[bg])
        px.text(cx - w // 2 + 4, y + 1, s, C[fg], self.small)

    def _small_machine(self, cx, y, series):
        """えらぶ画面の小さな機械（48×70）。series が None なら、まだの台（灰色で、中は空）。"""
        body, dark, light = (C[k] for k in (_colors(series) if series else ("white2", "concrete1", "white1")))
        px.rect(cx - 25, y + 66, 54, 4, C["wall1"])
        px.rect(cx - 24, y, 48, 5, dark)
        px.rect(cx - 22, y - 2, 44, 2, body)
        px.rect(cx - 23, y + 5, 46, 31, C["water3" if series else "white1"])
        for i in range(13 if series else 0):
            row, col = divmod(i, 5)
            self._capsule(cx - 18 + col * 9 - row % 2, y + 31 - row * 8, 4, CAPSULES[(i * 5 + row) % len(CAPSULES)])
        px.rectb(cx - 23, y + 5, 46, 31, C["metal2"])
        px.rect(cx - 24, y + 36, 48, 30, body)
        px.rect(cx - 24, y + 36, 48, 1, light)
        px.rect(cx - 24, y + 63, 48, 3, dark)
        px.circ(cx - 10, y + 49, 7, C["white0"])
        px.rect(cx - 14, y + 48, 9, 3, C["metal1"])
        px.rect(cx + 3, y + 42, 16, 17, dark)
        px.rect(cx + 5, y + 44, 12, 13, C["dark0" if series else "concrete1"])

    def _help(self):
        """ハットのもらい方。どこをタップしても閉じる。"""
        self._dim()
        x, y = self.X + 74, 34
        px.rect(x + 4, y + 5, 364, 214, C["dark0"])
        px.rect(x, y, 364, 214, C["cap"])
        px.rectb(x + 3, y + 3, 358, 208, C["wall0"])
        self._center(x + 182, y + 12, t.PASS_HELP_TITLE)
        for yy, (label, *lines), gold in ((y + 38, t.PASS_HELP_HATS, False), (y + 78, t.PASS_HELP_GOLD, True)):
            hat(x + 16, yy, gold)
            self._text(x + 42, yy, label)
            for i, line in enumerate(lines):
                self._text(x + 42, yy + 17 + i * 13, line, "sumi2", self.small)
        px.line(x + 16, y + 126, x + 347, y + 126, C["wall1"])
        for i, line in enumerate(t.PASS_HELP_TERM if c.CHAPTER2 else t.PASS_HELP_TERM_1):
            self._text(x + 16, y + 134 + i * 14, line, "sumi2", self.small)
        if self.rounds is not None:
            self._center(x + 182, y + 195, t.PASS_HELP_LEFT.format(n=self.rounds) if self.rounds
                         else t.PASS_HELP_CHAPTER if self.chapter else t.PASS_HELP_OVER,
                         "accent0")

    def _machine(self, cx, y, turn):
        """ガチャの機械（150×178）。turn: ハンドルの角度（度）。色は弾ごとに変わる。"""
        body, dark, light = (C[k] for k in _colors(self.series))
        px.rect(cx - 62, y + 170, 130, 8, C["wall1"])                              # 影
        px.rect(cx - 60, y, 120, 12, dark)
        px.rect(cx - 56, y - 3, 112, 4, body)
        px.rect(cx - 58, y + 12, 116, 86, C["water3"])                             # 中の見える窓
        for i in range(26):
            row, col = divmod(i, 7)
            bx = cx - 48 + col * 16 + (row % 2) * 5 - (8 if row > 2 else 0)
            by = y + 88 - row * 15 - (i * 7 % 4)
            if turn:                                                               # 回しているあいだ、カプセルがはねる
                by -= abs(round(3 * math.sin(turn / 40 + i * 1.7)))
            self._capsule(min(cx + 48, max(cx - 48, bx)), by, 8, CAPSULES[(i * 5 + row) % len(CAPSULES)])
        px.rectb(cx - 58, y + 12, 116, 86, C["metal2"])
        px.line(cx - 52, y + 18, cx - 52, y + 60, C["white0"])                      # ガラスの光
        px.rect(cx - 60, y + 98, 120, 74, body)
        px.rect(cx - 60, y + 98, 120, 3, light)
        px.rect(cx - 60, y + 166, 120, 6, dark)
        hx, hy = cx - 24, y + 130                                                  # ハンドル
        px.circ(hx, hy, 17, C["white1"])
        px.circ(hx, hy, 14, C["white0"])
        a = math.radians(turn)
        dx, dy = math.cos(a) * 12, math.sin(a) * 12
        for off in (-2, -1, 0, 1, 2):
            px.line(hx - dx - dy * off / 12, hy - dy + dx * off / 12, hx + dx - dy * off / 12, hy + dy + dx * off / 12, C["metal1"])
        px.circ(hx, hy, 4, C["metal2"])
        px.rect(cx + 8, y + 112, 42, 46, dark)                               # 出口
        px.rect(cx + 11, y + 115, 36, 40, C["dark0"])
        hat(cx - 32, y + 101)

    @staticmethod
    def _capsule(x, y, r, col):
        px.circ(x, y, r, C[col])
        px.clip(x - r, y - r, r * 2 + 1, r)
        px.circ(x, y, r, C["white0"])
        px.clip()
        px.line(x - r, y, x + r, y, C["white2"])
        px.line(x - r // 2, y - r // 2, x - r // 4, y - r // 2 - 1, C["water3"])

    def _show_result(self):
        key, first, kind, done = self.result
        cx, cy, f = self.X + 256, 130, self.t
        self._dim()
        col = "gold" if kind == "gold" else "red"
        if f < DROP:                               # 回す → 出口からカプセルが落ちる
            shake = (f % 4 < 2) * 2 - 1 if f < SHAKE else 0
            px.rect(cx - 90, 22, 180, 214, C["cap"])
            px.rectb(cx - 87, 25, 174, 208, C["wall0"])
            self._machine(cx + shake, 38, min(f, SHAKE) * 360 // SHAKE)
            if f >= SHAKE:
                k = (f - SHAKE) / (DROP - SHAKE)
                self._capsule(cx + 29, 38 + 122 + round(18 * min(1, k * 2)) + 0, 12, col)
            return
        if f < OPEN:                               # カプセルが大きくなって、ふるえる
            k = (f - DROP) / (OPEN - DROP)
            wob = round(3 * math.sin(f * 1.6))
            self._capsule(cx + wob, cy, round(14 + 40 * k), col)
            return
        # 開いた: 光の線と、ステッカー
        age = f - OPEN
        star = rule.is_star(key)
        reach = min(1.0, age / 8)
        if first:
            for i in range(16):
                a = math.radians(i * 22.5 + f * 0.8)
                r0, r1 = 70, 70 + reach * (150 if star else 70)
                px.tri(cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a - 0.07), cy + r1 * math.sin(a - 0.07),
                       cx + r1 * math.cos(a + 0.07), cy + r1 * math.sin(a + 0.07), C["gold" if i % 2 else "glow"])
        stickers.draw_center(key, cx, cy, min(1.0, 0.3 + age * 0.1), shadow="dark0")
        if age < 7:
            return
        pref = rule.pref_of(key)
        name = f"{t.PASS_PREFS[pref] if pref else t.PASS_STAR}  {t.PASS_STICKERS[key][0]}"
        head = t.PASS_NEW if first else t.PASS_DUPE + "  " + t.PASS_DUPES.format(n=rule.points(self.state))
        self._plate(cx, 30, head, "gold" if first else "text")
        self._plate(cx, 212, name, "text")
        if done:
            self._plate(cx, 234, t.PASS_SERIES_DONE.format(series=self._series_name()), "gold")
        if age > 20 and px.frame_count // 20 % 3:
            self._center(cx, 264, t.PASS_TAP, "text")

    def _plate(self, cx, y, s, col):
        w = self.font.font.text_width(s) + 20
        px.rect(cx - w // 2, y - 4, w, 20, C["ui0"])
        px.rectb(cx - w // 2, y - 4, w, 20, C["ui2"])
        self._center(cx, y, s, col)


class News:
    """「新しいガチャができました」の知らせ。うしろの画面（back）に重ねて出す。book: 見にいく先のパスポート。"""

    def __init__(self, book, series, back):
        self.book, self.series, self.back = book, series, back
        book.series = series

    def _buttons(self):
        x = self.book.ox
        return {"go": (x + 134, 78, 78, 18), "later": (x + 134, 100, 78, 14)}

    def tap(self, tx, ty):
        """"go" / "later"。ボタンの外は何もしない（気づかずに消してしまわないように）。"""
        return next((name for name, rect in self._buttons().items() if hit(rect, tx, ty)), None)

    def draw(self):
        self.back.draw()
        b = self.book
        b._dim()
        x, y = b.X + 74, 24
        px.rect(x + 4, y + 5, 364, 224, C["dark0"])
        px.rect(x, y, 364, 224, C["cap"])
        px.rectb(x + 3, y + 3, 358, 218, C["gold"])
        b._machine(x + 92, y + 28, 0)
        cx = x + 272
        b._center(cx, y + 34, t.PASS_NEWS_HEAD, "accent0")
        b._center(cx, y + 58, b._series_name())
        for i, line in enumerate(t.PASS_NEWS_BODY):
            b._center(cx, y + 88 + i * 14, line, "sumi2", b.small)
        for name, rect in self._buttons().items():
            uikit.button(rect, t.PASS_NEWS_GO if name == "go" else t.PASS_NEWS_LATER, b.font.font,
                         "primary" if name == "go" else "normal")
