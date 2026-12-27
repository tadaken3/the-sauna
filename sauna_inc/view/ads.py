"""宣伝メニュー（操作バーの「宣伝」）: 熱波師イベントと、チラシ・地域情報誌・SNS 広告・求人広告・テレビ CM。部品の座標で描く。

行をタップすると選び、もう一度タップで決める。効き目（来店がおよそ何 % ふえるか）はステージの集客の経路で変わる。
"""

import math

import const as c
import text_ja as t
from view import gfx as ui
from view import iso as isov
from view import uikit
from view.layout import hit

ROW_H = 16    # 6 行ぶん。行のあいだは 1px（押せる高さは 16px のまま）
NAME_W = 66   # 名前の欄の幅（この右に効き目の文）
ROWS = ("event",) + c.ADS_ORDER


class AdsMenu:
    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.is_open = False
        self.armed = None
        self.picking = None   # 熱波師が 2 人いるとき、担当をえらんでいるところ（"event" / "practice"）
        self.can_practice = lambda: False   # 「もう一杯！」の練習ができるか / 始める（main_view が入れる）
        self.on_practice = None
        self.on_event = None  # 熱波師イベントを開いたあと（「もう一杯！」。main_view が入れる）

    def open(self):
        self.is_open, self.armed, self.picking = True, None, None

    def close(self):
        self.is_open, self.armed, self.picking = False, None, None

    def rect(self):
        return self.lay.ox + 6, c.HUD_H + 1, c.CORE_W - 12, c.BAR_Y - c.HUD_H - 2

    def _close_button(self):
        x, y, w, h = self.rect()
        return x + w - 40, y + 2, 36, 12

    def _row(self, i):
        x, y, w, h = self.rect()
        return x + 4, y + 16 + i * ROW_H, w - 8, ROW_H - 1

    def _practice_button(self):
        """熱波師イベントの行の中の「練習」。右の「もう一度で決定」にも、左の効き目の文にもかからない所。"""
        x, y, w, h = self._row(0)
        return x + w - 85, y + 1, 36, h - 2

    # --- 担当の熱波師 ----------------------------------------------------
    def _begin(self, what):
        """イベント・練習を始める。熱波師が 2 人いれば、先に担当をえらぶ。"""
        if self.game.staff["aufguss2"] and self.can_practice():
            self.picking = what
        else:
            self._start(what, "aufguss")

    def _start(self, what, seat):
        self.picking = None
        if what == "practice":
            self.on_practice(seat)
            self.close()
        elif self.game.hold_event():
            if self.on_event and self.on_event(seat):
                self.close()
            else:
                self.flash(t.ADS_DONE.format(name=t.ADS_NAMES["event"]))

    def _pick_cards(self):
        x, y, w, h = self.rect()
        cw = (w - 16) // 2
        return [(x + 6 + i * (cw + 4), y + 20, cw, h - 26) for i in range(2)]

    def _draw_pick(self):
        g = self.game
        x, y, w, h = self.rect()
        self._text(x + 6, y + 3, t.ONEMORE_PICK[self.picking], c.YELLOW)
        uikit.button(self._close_button(), t.BTN_BACK, self.font.font, "normal")
        for seat, (cx, cy, cw, ch) in zip(c.MASTER_SEATS, self._pick_cards()):
            s = g.staff[seat]
            uikit.panel((cx, cy, cw, ch), shadow=False)
            isov.master_portrait((cx + cw - 30) * c.UI_SCALE, (cy + 6) * c.UI_SCALE, s.get("nick", 0))
            self._text(cx + 6, cy + 6, t.master_name(s), c.YELLOW)
            self._text(cx + 6, cy + 19, t.STAFF_LEVEL.format(level=s["level"]), c.WHITE)
            self._text(cx + 6, cy + 32, t.ONEMORE_PICK_MORALE.format(n=round(s["morale"])), c.LBLUE)
            if self.picking == "practice" and g.practiced(seat):  # 練習はできるが、やる気はもう動かない
                self._text(cx + 6, cy + 45, t.ONEMORE_PICK_DONE, c.GRAY)
            uikit.button((cx + 6, cy + ch - 21, cw - 12, 16), t.BTN_CHOOSE, self.font.font, "primary")

    # --- 行の中身 --------------------------------------------------------
    def _info(self, key):
        """(名前, 効き目の文, 費用, 出せない理由 or None)。"""
        g = self.game
        if key == "event":
            why = None
            if g.boost is not None and g.boost["name"] == "aufguss":
                why = t.ADS_RUNNING
            elif g.boost is not None:
                week = c.TICKS_PER_MONTH / 4
                why = t.MSG_EVENT_BUSY.format(what=t.EVENT_BUSY[g.boost["name"]], n=math.ceil(g.boost["ticks"] / week))
            elif g.staff["aufguss"] is None:
                why = t.MSG_EVENT_NO_STAFF
            elif g.loyly_room() is None:
                why = t.MSG_EVENT_NO_ROOM
            effect = t.ADS_EFFECTS["event_soon" if g.event_wait else "event"].format(v=g.event_arrival(), n=g.event_wait)
            return t.ADS_NAMES["event"], effect, g.event_cost(), why
        cost = g.ad_cost(key)
        why = t.ADS_RUNNING_FOR.format(n=g.ads[key]) if key in g.ads else None
        if key == "jobs":
            effect = t.ADS_EFFECTS["jobs"]
        else:
            effect = t.ADS_EFFECTS[key].format(p=g.ad_effect(key))
        return t.ADS_NAMES[key], effect, cost, why

    def tap(self, px, py):
        if not self.is_open:
            return False
        if self.picking:  # 札のどこを押しても、その人にきまる
            if hit(self._close_button(), px, py) or not hit(self.rect(), px, py):
                self.picking = None
                return True
            for seat, card in zip(c.MASTER_SEATS, self._pick_cards()):
                if hit(card, px, py):
                    self._start(self.picking, seat)
                    break
            return True
        if hit(self._close_button(), px, py) or not hit(self.rect(), px, py):
            self.close()
            return True
        g = self.game
        if self.can_practice() and hit(self._practice_button(), px, py):
            self._begin("practice")
            return True
        for i, key in enumerate(ROWS):
            if not hit(self._row(i), px, py):
                continue
            _, _, cost, why = self._info(key)
            if why:
                self.flash(why)
            elif g.funds < cost:
                self.flash(t.MSG_NO_FUNDS)
            elif self.armed != key:  # 1 回目: えらぶだけ
                self.armed = key
            else:
                self.armed = None
                if key == "event":
                    self._begin("event")
                elif g.run_ad(key):
                    self.flash(t.ADS_DONE.format(name=t.ADS_NAMES[key]))
        return True

    def _text(self, x, y, s, col):
        ui.text(x, y, s, col, self.font)

    def draw(self):
        if not self.is_open:
            return
        g = self.game
        x, y, w, h = self.rect()
        uikit.panel((x, y, w, h), border="gold")
        if self.picking:
            return self._draw_pick()
        self._text(x + 6, y + 3, t.ADS_TITLE, c.YELLOW)
        if g.is_crowded():  # 満員の店に客を呼んでも、入れない客と不満がふえるだけ
            self._text(x + 56, y + 3, t.ADS_CROWDED, c.PINK)
        else:
            self._text(x + 56, y + 3, t.ADS_NOTE, c.GRAY)
        uikit.button(self._close_button(), t.SCORE_CLOSE, self.font.font, "primary")
        for i, key in enumerate(ROWS):
            rx, ry, rw, rh = self._row(i)
            name, effect, cost, why = self._info(key)
            armed = self.armed == key
            ui.rect(rx, ry, rw, rh, c.NAVY if armed else c.BLACK)
            ui.rectb(rx, ry, rw, rh, c.YELLOW if armed else c.DBLUE)
            dim = why is not None or g.funds < cost
            # 1 行に「名前・効き目・費用」。2 行にすると、下の行が枠の線にかかって読めない
            ty = ry + (rh - 10) // 2
            self._text(rx + 4, ty, name, c.GRAY if dim else c.WHITE)
            self._text(rx + NAME_W, ty, why or effect, c.PINK if why else c.LBLUE)
            right = t.ADS_AGAIN if armed else t.yen(cost)
            self._text(rx + rw - 4 - self.font.text_width(right), ty, right,
                       c.YELLOW if not dim else c.GRAY)
        if self.can_practice():
            uikit.button(self._practice_button(), t.ONEMORE_PRACTICE, self.font.font, "normal")
