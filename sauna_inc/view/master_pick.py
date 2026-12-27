"""熱波師が 2 人いるときに、イベント・練習の担当をえらぶ画面（宣伝と、熱波師の画面から開く）。部品の座標で描く。"""

import const as c
import text_ja as t
from view import gfx as ui
from view import iso as isov
from view import uikit
from view.layout import hit


class MasterPick:
    def __init__(self, game, lay, font):
        self.game, self.lay, self.font = game, lay, font
        self.what = None      # えらんでいるところ（"event" / "practice"）
        self.chosen = None    # えらんだあとに呼ぶもの（席の名前を渡す）

    def ask(self, what, chosen):
        """担当をきめて chosen(席) を呼ぶ。1 人しかいなければ、聞かずにその人。"""
        if self.game.staff["aufguss2"]:
            self.what, self.chosen = what, chosen
        else:
            chosen("aufguss")

    def close(self):
        self.what = None

    def rect(self):
        return self.lay.ox + 6, c.HUD_H + 1, c.CORE_W - 12, c.BAR_Y - c.HUD_H - 2

    def back_button(self):
        x, y, w, h = self.rect()
        return x + w - 40, y + 2, 36, 12

    def cards(self):
        x, y, w, h = self.rect()
        cw = (w - 16) // 2
        return [(x + 6 + i * (cw + 4), y + 20, cw, h - 26) for i in range(2)]

    def tap(self, px, py):
        """開いているあいだのタップ。札のどこを押しても、その人にきまる。"""
        if hit(self.back_button(), px, py) or not hit(self.rect(), px, py):
            return self.close()
        for seat, card in zip(c.MASTER_SEATS, self.cards()):
            if hit(card, px, py):
                self.close()
                return self.chosen(seat)

    def _text(self, x, y, s, col):
        ui.text(x, y, s, col, self.font)

    def draw(self):
        g = self.game
        x, y, w, h = self.rect()
        uikit.panel((x, y, w, h), border="gold")
        self._text(x + 6, y + 3, t.ONEMORE_PICK[self.what], c.YELLOW)
        uikit.button(self.back_button(), t.BTN_BACK, self.font.font, "normal")
        for seat, (cx, cy, cw, ch) in zip(c.MASTER_SEATS, self.cards()):
            s = g.staff[seat]
            uikit.panel((cx, cy, cw, ch), shadow=False)
            isov.master_portrait((cx + cw - 30) * c.UI_SCALE, (cy + 6) * c.UI_SCALE, s.get("nick", 0))
            self._text(cx + 6, cy + 6, t.master_name(s), c.YELLOW)
            self._text(cx + 6, cy + 19, t.STAFF_LEVEL.format(level=s["level"]), c.WHITE)
            self._text(cx + 6, cy + 32, t.ONEMORE_PICK_MORALE.format(n=round(s["morale"])), c.LBLUE)
            if self.what == "practice" and g.practiced(seat):  # 練習はできるが、やる気はもう動かない
                self._text(cx + 6, cy + 45, t.ONEMORE_PICK_DONE, c.GRAY)
            uikit.button((cx + 6, cy + ch - 21, cw - 12, 16), t.BTN_CHOOSE, self.font.font, "primary")
