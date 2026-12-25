"""中庭の銅像（2 つの棟がある店。設計書 7-210）: 銅像の絵と、どれを建てるかをえらぶ画面。

値段と効き目は const.STATUES、建てる決まりは sim の Game.build_statue。
"""
import math

import pyxel

import const as c
import text_ja as t
from view import gfx as ui
from view import uikit
from view.layout import hit
from view.palette import C

SPOT = 11.6              # 銅像の足もと（広間の奥の角から数えたマス。中庭のまん中あたり）
PIC_W, PIC_H = 64, 56    # えらぶ画面の絵（実際の px。2 倍にして出す）
BRONZE = ("floor0", "log0", "ui3")   # 銅の色: 影・地・明るいところ
_pictures = {}


def figure(sx, sy, kind):
    """銅像の人の形。足もとが (sx, sy)。"""
    d, m, l = (C[k] for k in BRONZE)

    def r(x, y, w, h, col):
        pyxel.rect(sx + x, sy + y, w, h, col)

    def head(x, y):
        pyxel.circ(sx + x, sy + y, 4, m)
        r(x - 3, y - 3, 3, 2, l)
        r(x + 1, y, 1, 1, d)
        r(x + 3, y, 1, 1, d)
    if kind == "think":      # イスに体をあずけて、あごに手: ととのっている人
        r(-9, -7, 16, 2, d)
        r(-9, -19, 2, 19, d)
        r(5, -7, 2, 7, d)
        r(-7, -18, 8, 12, m)
        r(-7, -18, 3, 11, l)
        r(-2, -9, 10, 4, m)   # もも・すね・足
        r(6, -9, 3, 9, m)
        r(6, -1, 6, 2, m)
        r(-6, -10, 9, 3, l)   # 腰のタオル
        head(-1, -23)
        r(2, -15, 4, 2, m)    # ひじから手
        r(4, -19, 2, 5, m)
        r(-5, -29, 8, 3, l)   # サウナハット
        r(-3, -31, 4, 2, l)
        return
    r(-3, -9, 3, 9, m)        # 立っている 2 つ: 足・体・腰のタオル・頭・上げた両うで
    r(2, -9, 3, 9, m)
    r(-5, -20, 11, 12, m)
    r(-5, -20, 3, 11, l)
    r(-5, -11, 11, 4, l)
    head(0, -25)
    r(-9, -32, 3, 14, m)
    r(7, -32, 3, 14, m)
    if kind == "pour":        # おけの水をかぶる人
        r(-7, -38, 15, 7, d)
        r(-7, -38, 15, 2, l)
    else:                     # タオルをふり上げる熱波師
        for k in range(-14, 16):
            top = -36 + round(2 * math.sin(k / 2.6))
            r(k, top, 1, 6, l)
            r(k, top + 5, 1, 1, m)


def _block(iso, half, z, h):
    iso.box(SPOT - half, SPOT - half, SPOT + half, SPOT + half, z, h, C["stone2"], C["stone1"], C["stone0"], C["stone0"])


def draw(iso, kind):
    """中庭の銅像。台ごと、毎フレーム客のあとに描く（銅像は 2 つの棟より手前にある。噴水は水が動く）。"""
    if kind not in c.STATUES:
        return
    beat = pyxel.frame_count // 4
    if kind == "pour":        # 噴水の池のまん中に立つ
        _block(iso, 2.2, 0, 5)
        iso.floor(SPOT - 1.95, SPOT - 1.95, SPOT + 1.95, SPOT + 1.95, C["water1"], 5)
        x, y = iso.p(SPOT, SPOT, 5)
        for k, (dx, dy) in enumerate(((-24, 1), (15, 4), (-9, 12), (20, -4), (-18, -5))):  # さざ波
            if (beat // 3 + k) % 3:
                pyxel.line(x + dx, y + dy, x + dx + 5, y + dy, C["water2"])
        _block(iso, 0.7, 5, 7)
        x, y = iso.p(SPOT, SPOT, 12)
        figure(x, y, kind)
        for k, dx in enumerate((-10, -7, 8, 11)):  # おけから落ちる水
            side = 1 if dx > 0 else -1
            for q in range((beat + k) % 3, 42, 3):
                pyxel.pset(x + dx + side * q // 9, y - 33 + q, C["water3" if (q + k) % 2 else "water2"])
        return
    _block(iso, 1.5, 0, 4)
    _block(iso, 1.05, 4, 11)
    a, b = iso.p(SPOT - 0.55, SPOT + 1.05, 10), iso.p(SPOT + 0.55, SPOT + 1.05, 10)
    iso.quad(a, b, (b[0], b[1] + 4), (a[0], a[1] + 4), C["gold"])  # 台の名札
    figure(*iso.p(SPOT, SPOT, 15), kind)


def touched(iso, sx, sy):
    """お店の絵の点が、銅像か、中庭の石だたみの上か。"""
    n = c.GRID_H
    x, y = iso.unplan(sx, sy)
    fx, fy = iso.p(SPOT, SPOT)
    on_figure = abs(sx - fx) <= 13 and fy - 52 <= sy <= fy
    return on_figure or (n <= x / c.CELL < n * 2 and n <= y / c.CELL < n * 2)


class StatueMenu:
    """3 つの銅像からえらぶ。1 回目のタップでえらび、もう一度で決める。"""

    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.is_open, self.armed = False, None
        self.built = False   # いま建てた（main_view が紙ふぶきを出して、もどす）

    def open(self):
        self.is_open, self.armed = True, None

    def close(self):
        self.is_open, self.armed = False, None

    def rect(self):
        return self.lay.ox + 6, c.HUD_H + 1, c.CORE_W - 12, c.BAR_Y - c.HUD_H - 2

    def _close_button(self):
        x, y, w, _ = self.rect()
        return x + w - 40, y + 2, 36, 12

    def card(self, i):
        x, y, w, h = self.rect()
        return x + 4 + i * 79, y + 16, 78, h - 19

    def tap(self, px, py):
        if not self.is_open:
            return False
        if hit(self._close_button(), px, py) or not hit(self.rect(), px, py):
            self.close()
            return True
        g = self.game
        for i, kind in enumerate(c.STATUES):
            if not hit(self.card(i), px, py):
                continue
            if kind == g.statue:
                self.flash(t.STATUE_HERE)
            elif g.funds < c.STATUES[kind]["cost"]:
                self.flash(t.MSG_NO_FUNDS)
            elif self.armed != kind:
                self.armed = kind
            elif g.build_statue(kind):
                self.close()
                self.built = True
                self.flash(t.MSG_STATUE_BUILT.format(name=t.STATUES[kind]))
        return True

    def _picture(self, kind):
        """銅像の絵。はじめての種類は、いまの画面（このあと枠を描くところ）を借りて描いて写す。"""
        if kind not in _pictures:
            x, y = (v * c.UI_SCALE for v in self.rect()[:2])
            pyxel.rect(x, y, PIC_W, PIC_H, C["ui1"])
            fx, fy = x + PIC_W // 2, y + PIC_H - 9
            pyxel.elli(fx - 20, fy - 5, 40, 12, C["water1" if kind == "pour" else "stone0"])
            pyxel.elli(fx - 14, fy - 4, 28, 8, C["stone2"])
            figure(fx, fy, kind)
            _pictures[kind] = pyxel.Image(PIC_W, PIC_H)
            _pictures[kind].blt(0, 0, pyxel.screen, x, y, PIC_W, PIC_H)
        return _pictures[kind]

    def draw(self):
        if not self.is_open:
            return
        S, g = c.UI_SCALE, self.game
        pictures = {kind: self._picture(kind) for kind in c.STATUES}
        x, y, w, h = self.rect()
        uikit.panel((x, y, w, h), border="gold")
        ui.text(x + 6, y + 3, t.STATUE_TITLE, c.YELLOW, self.font)
        ui.text(x + 36, y + 3, t.STATUE_SWAP if g.statue else t.STATUE_NOTE, c.GRAY, self.font)
        uikit.button(self._close_button(), t.SCORE_CLOSE, self.font.font, "primary")
        for i, (kind, spec) in enumerate(c.STATUES.items()):
            cx, cy, cw, ch = self.card(i)
            armed, here = self.armed == kind, g.statue == kind
            ui.rect(cx, cy, cw, ch, c.NAVY if armed else c.BLACK)
            ui.rectb(cx, cy, cw, ch, c.YELLOW if armed or here else c.DBLUE)
            left, top = (cx + (cw - PIC_W) // 2) * S, (cy + 2) * S
            pyxel.blt(left + PIC_W // 2, top + PIC_H // 2, pictures[kind], 0, 0, PIC_W, PIC_H, scale=2)
            dim = here or g.funds < spec["cost"]
            last = t.STATUE_HERE if here else t.ADS_AGAIN if armed else t.yen(spec["cost"])
            for k, (text, col) in enumerate(((t.STATUES[kind], c.WHITE), (t.STATUE_EFFECT.format(n=spec["character"]), c.LBLUE),
                                             (last, c.LIME if here else c.GRAY if dim else c.YELLOW))):
                ui.text(cx + (cw - self.font.text_width(text)) // 2, cy + 60 + k * 11, text, col, self.font)
