"""経営メニュー（全画面）: せってい / 損益 / スタッフ / 銀行。開いている間は時間が止まる。"""

from view import gfx as pyxel

import audio
import const as c
import device
import text_ja as t
from sim import economy as eco
from sim import goals
from sim import sameshi
from view import goods_art
from view import iso as isov
from view import naming
from view import uikit
from view.layout import hit
from view.master_pick import MasterPick
from view.palette import C

SETTING_ICONS = {"price": "coin", "sauna_temp": "thermo", "water_temp": "water", "bath_temp": "bath",
                 "loyly": "ladle", "aufguss": "guest"}

TAB_WIDTHS = (44, 26, 26, 38, 26, 38, 26)  # 料金・温度 / 方針 / 損益 / スタッフ / 銀行 / ブランド / その他
TAB_FEATURES = {"方針": "policy", "スタッフ": "staff", "ブランド": "brand"}  # 目標を進めると開くタブ（sim/goals.FEATURES）
CLOSE_W = 20
BRAND_ROW = 14
GOODS_ROW = 24
GOODS_VIEW_ROW = 16  # グッズの画面の 1 行（2 行の字とボタン）
ROW_H = 16
GOODS_CHART_ROW = 18  # グッズのグラフの 1 品
SAMESHI_ROW = 44  # サ飯の画面の 1 品（4 行の字とボタン）
PL_ROW = 8   # 損益の 1 行（売上 3 行・費用 8 行・利益を 1 画面に収める）
STAFF_ROW_H = 27
TOP = c.HUD_H + 2


class Manage:
    def __init__(self, game, lay, font, flash):
        self.game, self.lay, self.font, self.flash = game, lay, font, flash
        self.is_open = False
        self.tab = 0
        self.fresh = set()   # 目標を進めて開いたばかりで、まだ見ていない機能（黄色い点を出す）
        self.armed = None  # 2 タップで確定するボタン（研修・解雇）のうち、1 回押されたもの
        self.to_title = False  # 「タイトルにもどる」が押された（app が見て処理する）
        self.dish_more = False         # サ飯の一覧で、3 品目を出しているか
        self.chapter_requested = False  # その他 →「第2章」: 始める画面か、進みぐあいを開く
        self.share_requested = False  # 「お店をシェア」が押された（MainView が見て、閉じてから画像を作る）
        self.show_achievements = False  # 「実績」が押された（app が見て、実績の画面を出す）
        self.show_licenses = False    # 「ライセンス」が押された（app が見て、ライセンスの画面を出す）
        self.replay_tutorial = False  # 「研修」が押された（MainView が見て、研修をはじめからする）
        self.instagram_result = None  # 「公式Instagram」を押した結果（同じ）
        self.contact_result = None    # 「お問い合わせ」を押した結果（開けた True / だめ False。MainView が見て知らせる）
        self.sound_changed = False    # 音・画面を消さない の設定が変わった（App が見て、保存する）
        self.go_room = None           # 空いている席の「つくる→」: その役職をやとうのに要る部屋へ（役職。main_view が見て、建てる画面を開く）
        self.pick = None              # 応募者をえらんでいる役職（スタッフのタブ）
        self.masters = False          # 熱波師 2 人の画面（スタッフのタブ）
        self.person = None            # 1 人の画面を開いている役職（スタッフのタブ。時給・研修・解雇はここ）
        self.moves = False            # その熱波師の技と道具をえらぶ画面（1 人の画面から）
        self.picking = MasterPick(game, lay, font)  # 「もう一杯！」の練習をする人をえらぶ
        self.can_practice = lambda: False           # 練習ができるか / 始める（main_view が入れる。seat を渡す）
        self.on_practice = None
        self.lot = "normal"           # グッズを仕入れる量（少なめ・ふつう・大量）
        self.goods = False            # グッズの仕入れ・売れ行きの画面を開いている（ブランドのタブ）
        self.goods_view = None        # 大きな見本を出しているグッズ（見本をタップで開く。どこかをタップで閉じる）
        self.guests = False           # 客層の内わけの画面を開いている（方針のタブ）
        self.chart = False            # グッズの画面: 仕入れのかわりに、月ごとの売れた数のグラフを出している
        self.meal = None              # サ飯の画面: None（閉じている）/ "list" / 開発中の {"slot", "main", "taste", "extra"}
        self.bill = False             # 損益のタブ: 先月の損益のかわりに、今月末の支払いの見こみを出している

    def open(self):
        self.is_open, self.armed, self.pick, self.goods, self.meal = True, None, None, False, None
        self.masters, self.person, self.moves = False, None, False
        self.picking.close()
        self.guests, self.goods_view = False, None

    def open_sameshi(self):
        """サ飯の画面を開く（食事処のパネル・『サ飯の開発』のカードから）。"""
        self.open()
        self.meal = "list"

    def close(self):
        self.is_open = False

    # --- 位置 ---------------------------------------------------------
    def _tab_rect(self, i):
        x = self.lay.ox + 2 + sum(TAB_WIDTHS[:i]) + i
        return x, c.BAR_Y, TAB_WIDTHS[i], c.BAR_H

    def _other_buttons(self):
        """左: 設定（オン・オフ）、右: この店のこと、下: 遊び方と問い合わせ。"""
        x = self.lay.ox
        half = self._has_chapter()  # 「第2章」が出る店では、実績と半分ずつ
        b = {key: (x + 82, TOP + 12 + i * 18, 40, 16) for i, key in enumerate(("bgm", "se", "awake"))}
        b.update(achievements=(x + 134, TOP + 12, 57 if half else 118, 16), share=(x + 134, TOP + 30, 118, 16),
                 title=(x + 134, TOP + 48, 118, 16))
        if half:
            b["chapter"] = (x + 195, TOP + 12, 57, 16)
        helps = ["tutorial"] + (["contact"] if c.CONTACT_LINE_URL else []) \
            + (["instagram"] if c.INSTAGRAM_URL else []) + ["licenses"]
        w = (248 - 4 * (len(helps) - 1)) // len(helps)
        b.update({key: (x + 4 + i * (w + 4), TOP + 78, w, 16) for i, key in enumerate(helps)})
        return b

    def _close_rect(self):
        return self.lay.ox + c.CORE_W - CLOSE_W - 2, c.BAR_Y, CLOSE_W, c.BAR_H

    def _stepper(self, row):
        """設定 1 行の [−] と [＋]。"""
        x, y = self.lay.ox, TOP + row * ROW_H
        return (x + 110, y, 18, ROW_H), (x + 196, y, 18, ROW_H)

    def _staff_buttons(self, row):
        """スタッフの一覧の 1 行: 札ぜんたいと、右の「ひらく」（いなければ「えらぶ」）。"""
        x, y = self.lay.ox, TOP + 1 + row * STAFF_ROW_H
        return {"row": (x + 4, y, 248, 25), "hire": (x + 206, y + 4, 42, 17)}

    def _masters_buttons(self):
        """熱波師 2 人の画面: 練習・もどる、2 人の札とその中のボタン、出番の分け方の [<] [>]。"""
        x, y = self.lay.ox, TOP + 83
        cards = [(x + 4 + i * 126, TOP + 18, 122, 62) for i in range(2)]
        return {"back": (x + 206, TOP + 1, 48, 15), "practice": (x + 154, TOP + 1, 48, 15), "cards": cards,
                "open": [(cx + 5, cy + 45, 112, 14) for cx, cy, _, _ in cards],
                "minus": (x + 46, y + 4, 18, 17), "plus": (x + 230, y + 4, 18, 17)}

    def _person_buttons(self):
        """1 人の画面: もどる・時給の [−] [＋]・研修・解雇。"""
        x = self.lay.ox
        return {"back": (x + 206, TOP + 1, 48, 15), "minus": (x + 46, TOP + 60, 20, 17), "plus": (x + 112, TOP + 60, 20, 17),
                "train": (x + 142, TOP + 85, 64, 17), "fire": (x + 212, TOP + 85, 38, 17),
                "moves": (x + 162, TOP + 36, 88, 17)}  # 熱波師は「技と道具」、清掃は「オート修繕」

    def _moves_buttons(self):
        """技と道具をえらぶ画面: もどる、左に技ごとの行とボタン、右に道具の札と [<] [>]。"""
        x = self.lay.ox
        rows = [(x + 4, TOP + 19 + i * 23, 166, 22) for i in range(len(c.MOVES))]
        return {"back": (x + 206, TOP + 1, 48, 15), "rows": rows, "set": [(rx + 116, ry + 3, 46, 16) for rx, ry, _, _ in rows],
                "tool": (x + 173, TOP + 19, 79, 91), "minus": (x + 176, TOP + 80, 16, 16), "plus": (x + 233, TOP + 80, 16, 16)}

    def _pick_buttons(self):
        """応募者をえらぶ画面: もどる と、応募者ごとの札・やとうボタン。"""
        x = self.lay.ox
        cards = [(x + 4 + i * 126, TOP + 18, 122, c.BAR_Y - TOP - 22) for i in range(c.CANDIDATES_MAX)]
        return {"back": (x + 206, TOP + 1, 48, 15), "jobs": (x + 100, TOP + 1, 102, 15), "cards": cards,
                "hire": [(cx + 6, cy + ch - 24, cw - 12, 20) for cx, cy, cw, ch in cards]}

    def _bank_buttons(self):
        x = self.lay.ox
        return (x + 6, TOP + 88, 118, 20), (x + 132, TOP + 88, 118, 20)

    def _shark_buttons(self):
        x = self.lay.ox
        return (x + 150, TOP + 66, 48, 16), (x + 202, TOP + 66, 48, 16)

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        if self.goods_view:  # グッズの大きな見本: どこをタップしても閉じる
            self.goods_view = None
            return
        if self.picking.what:
            return self.picking.tap(px, py)
        if hit(self._close_rect(), px, py):
            return self.close()
        for i in range(len(t.TABS)):
            if hit(self._tab_rect(i), px, py):
                feature = TAB_FEATURES.get(t.TABS[i])
                if feature and not goals.is_open(self.game, feature):  # まだ開いていないタブ
                    return self.flash(t.MSG_FEATURE_LOCKED.format(goal=t.GOALS[goals.needs(feature)]))
                self.tab, self.armed, self.pick, self.goods, self.meal = i, None, None, False, None
                self.masters, self.person, self.moves = False, None, False
                self.guests = False
                self.fresh.discard(feature)
                return
        if self.meal:
            return self._tap_sameshi(px, py)
        (self._tap_settings, self._tap_policy, self._tap_pl, self._tap_staff, self._tap_bank,
         self._tap_brand, self._tap_other)[self.tab](px, py)

    def _pl_button(self):
        """損益のタブ: 先月の損益 ⇄ 今月末の支払い の切りかえ。"""
        return self.lay.ox + 138, TOP + 97, 112, 15

    def _tap_pl(self, px, py):
        if hit(self._pl_button(), px, py):
            self.bill = not self.bill

    # --- 方針（客層・営業時間・マナーのルール）--------------------------
    POLICY_ROWS = ("lean", "hours") + c.RULES

    def _pstep(self, row):
        """方針タブの 1 行の [−] と [＋]（右に一言を出すので、設定タブより左に置く）。"""
        x, y = self.lay.ox, TOP + row * ROW_H
        return (x + 80, y, 18, ROW_H), (x + 152, y, 18, ROW_H)

    def _guests_button(self):
        return self.lay.ox + 204, TOP + len(self.POLICY_ROWS) * ROW_H, 50, 13

    def _guests_back(self):
        return self.lay.ox + 206, TOP + 1, 48, 15

    def _draw_guests(self):
        """どんなお客さんが多かったか（先月。客層と慣れごとの割合・人数・★の平均）。"""
        ox, rep = self.lay.ox, self.game.guest_report()
        self._text(ox + 6, TOP + 3, t.GUESTS_TITLE[rep["month"]].format(n=rep["total"]), c.WHITE)
        self._button(self._guests_back(), t.BTN_BACK)
        if not rep["total"]:
            self._text(ox + 6, TOP + 24, t.GUESTS_EMPTY, c.GRAY)
            return self._text(ox + 6, TOP + 100, self._lean_why(), c.GRAY)
        left = [(t.CUSTOMER_TYPES[k], n, share, stars) for k, n, share, stars in rep["types"]]
        left += [None] + [(t.GUESTS_VISITS[k], n, share, stars) for k, n, share, stars, _ in rep["visits"]]
        right = [(t.SKILLS[k], n, share, stars) for k, n, share, stars in rep["skills"]]
        for x, rows in ((ox + 6, left), (ox + 134, right)):  # 左: 客層と 新規・リピーター、右: 慣れ
            y = TOP + 19
            for row in rows:
                if row is None:
                    y += 5
                    continue
                name, n, share, stars = row
                self._text(x, y, name, c.WHITE if n else c.GRAY)
                uikit.bar((x + 42, y + 2, 34, 6), share, "gold")
                self._text(x + 79, y, f"{round(share * 100)}%", c.YELLOW if n else c.GRAY)
                if n:
                    self._text(x + 100, y, t.GUESTS_STARS.format(v=stars), c.LIME if stars >= 4 else (c.WHITE if stars >= 3 else c.PINK))
                y += 11
        for i, (k, n, _, _, back) in enumerate(rep["visits"]):  # リピーターになるハードル: また来たいと思った割合
            if n:
                self._text(ox + 134, TOP + 68 + i * 11, t.GUESTS_BACK[k].format(v=round(back * 100), n=c.RETURN_STARS[k]),
                           c.LIME if back >= 0.5 else c.PINK)
        y = TOP + 96
        self._text(ox + 6, y + 3, self._lean_why(), c.GRAY)

    def _lean_why(self):
        """客層がかたむいている理由（効き目の大きいものから 3 つ）。"""
        g = self.game
        lean = g.guest_lean()
        if abs(lean) <= c.LEAN_NAME:
            return t.LEAN_WHY_NONE
        parts = sorted((p for p in g.guest_lean_parts() if p[2] * lean > 0), key=lambda p: -abs(p[2]))[:3]
        return t.LEAN_WHY.format(name=t.LEAN_NAMES[2 if lean > 0 else 0],
                                 parts="・".join(t.LEAN_PARTS[k].format(v=v) for k, v, _ in parts))

    def _tap_policy(self, px, py):
        g = self.game
        if self.guests:
            if hit(self._guests_back(), px, py):
                self.guests = False
            return
        if hit(self._guests_button(), px, py):
            self.guests = True
            return
        for row, name in enumerate(self.POLICY_ROWS):
            minus, plus = self._pstep(row)
            if name == "lean":  # 客層のかたむきは、見るだけ（店の中身で決まる）
                continue
            if name == "hours":
                step = -1 if hit(minus, px, py) else (1 if hit(plus, px, py) else 0)
                if step:
                    g.change_hours(step)
            elif hit((minus[0], minus[1], plus[0] + plus[2] - minus[0], ROW_H), px, py):
                g.toggle_rule(name)

    def _draw_policy(self):
        g, ox = self.game, self.lay.ox
        if self.guests:
            return self._draw_guests()
        for row, name in enumerate(self.POLICY_ROWS):
            y = TOP + row * ROW_H
            minus, plus = self._pstep(row)
            if name == "lean":  # 左がビギナー寄り、右がガチ勢寄り
                lean = g.guest_lean()
                i = 0 if lean < -c.LEAN_NAME else (2 if lean > c.LEAN_NAME else 1)
                self._text(ox + 6, y + 3, t.LEAN_LABEL, c.WHITE)
                uikit.bar((minus[0], y + 5, plus[0] + plus[2] - minus[0], 6), (lean + 1) / 2, "gold")
                self._text(ox + 176, y + 3, t.LEAN_NAMES[i] + t.LEAN_HINTS[i], c.YELLOW)
                continue
            if name == "hours":
                label, value, hint = t.HOURS_LABEL, t.HOURS_NAMES[g.hours], t.HOURS_HINTS[g.hours]
                self._text(ox + 6, y + 3, label, c.WHITE)
                self._button(minus, "-")
                self._button(plus, "+")
                self._center((ox + 98, y, 54, ROW_H), value, c.YELLOW)
            else:
                on = g.rules[name]
                off_on = t.RULE_STATES.get(name, (t.OFF, t.ON))
                self._text(ox + 6, y + 3, t.RULE_NAMES[name], c.WHITE)
                self._button((minus[0], minus[1] + 1, plus[0] + plus[2] - minus[0], ROW_H - 2), off_on[on],
                             enabled=on)
                hint = t.RULE_HINTS[name]
            if hint:
                self._text(ox + 176, y + 3, hint, c.GRAY)
        y = TOP + len(self.POLICY_ROWS) * ROW_H + 2  # いまのマナー
        self._text(ox + 6, y, t.MANNERS_LABEL.format(v=round(g.manners)), c.WHITE)
        m = g.manners / 100
        uikit.bar((ox + 60, y + 2, 136, 6), m, "lime" if m >= 0.6 else ("gold" if m >= 0.4 else "red"))
        self._button(self._guests_button(), t.GUESTS_OPEN)

    # --- ブランド（店名・ロゴ・グッズ）-----------------------------------
    def _brand_buttons(self, row):
        x, y = self.lay.ox, TOP + 30 + row * BRAND_ROW
        return (x + 46, y, 14, BRAND_ROW - 1), (x + 106, y, 14, BRAND_ROW - 1)

    def _name_button(self):
        return self.lay.ox + 34, TOP + 14, 64, 13

    def _tap_brand(self, px, py):
        g = self.game
        if self.goods:
            return self._tap_goods(px, py)
        if device.can_type() and hit(self._name_button(), px, py):
            note = naming.ask_name(g)
            if note:
                self.flash(note)
            return
        for row, (part, _) in enumerate(t.BRAND_PARTS):
            minus, plus = self._brand_buttons(row)
            if hit(minus, px, py):
                g.change_brand(part, -1)
            elif hit(plus, px, py):
                g.change_brand(part, 1)
        if hit(self._goods_open_button(), px, py):
            self.goods, self.armed = True, None
        for row, item in enumerate(c.GOODS_ORDER):  # 見本をタップ: 大きな絵で見る
            if hit(self._goods_icon_rect(row), px, py):
                self.goods_view = item

    def _goods_icon_rect(self, row):
        """見本をタップできる範囲（見本と名前）。ブランドのタブと、仕入れの画面でちがう。"""
        if self.goods:
            return self.lay.ox + 4, TOP + 31 + row * GOODS_VIEW_ROW, 66, GOODS_VIEW_ROW
        return self.lay.ox + 130, TOP + 2 + row * 20, 122, 19

    def _draw_goods_view(self):
        """グッズの大きな見本: 自分の店の色とロゴで作ったドット絵と、売値・人気の客層・在庫。"""
        g, ox, item, S = self.game, self.lay.ox, self.goods_view, c.UI_SCALE
        rect = (ox + 30, TOP + 6, 196, 94)
        uikit.panel(rect, border="gold")
        x, y = rect[0] + 6, rect[1] + 6
        pyxel.rect(x, y, 82, 82, C["wall2"])           # 生成りの台紙（暗い色の品でも形が見える）
        pyxel.rectb(x, y, 82, 82, C["ui3"])
        goods_art.draw(item, g.brand, (x + 9) * S, (y + 9) * S, 2)
        tx = x + 90
        self._text(tx, y + 2, t.GOODS_ART_BY.format(shop=isov.store_name(g)), c.LBLUE)
        self._text(tx, y + 13, t.GOODS_NAMES[item], c.YELLOW)
        self._text(tx, y + 30, t.GOODS_ART_PRICE.format(price=c.GOODS[item]["price"]), c.WHITE)
        self._text(tx, y + 41, t.GOODS_STOCK.format(n=f"{g.stock[item]:,}"), c.WHITE if g.stock[item] else c.GRAY)
        self._text(tx, y + 52, t.GOODS_FANS[item], c.LIME)
        self._text(tx, y + 72, t.GOODS_ART_CLOSE, c.GRAY)

    def _goods_open_button(self):
        return self.lay.ox + 132, TOP + 88, 122, 20

    def _goods_buttons(self):
        """グッズの画面: もどる・グラフ、仕入れる量の 3 つ、品ごとの発注と毎月の発注。"""
        x = self.lay.ox
        rows = [TOP + 32 + row * GOODS_VIEW_ROW for row in range(len(c.GOODS_ORDER))]
        return {"back": (x + 206, TOP + 1, 48, 15), "chart": (x + 156, TOP + 1, 48, 15),
                "lots": [(x + 52 + i * 34, TOP + 17, 33, 13) for i in range(len(c.GOODS_LOTS))],
                "order": [(x + 156, y, 52, GOODS_VIEW_ROW - 2) for y in rows],
                "auto": [(x + 210, y, 44, GOODS_VIEW_ROW - 2) for y in rows]}

    def _tap_goods(self, px, py):
        g, b = self.game, self._goods_buttons()
        if hit(b["back"], px, py):
            self.goods, self.armed, self.chart = False, None, False
            return
        if hit(b["chart"], px, py):  # 仕入れ ⇔ グラフ
            self.chart, self.armed = not self.chart, None
            return
        if self.chart:
            return
        for (size, _, _), rect in zip(c.GOODS_LOTS, b["lots"]):
            if hit(rect, px, py):
                self.lot, self.armed = size, None
                return
        for row, item in enumerate(c.GOODS_ORDER):  # 見本をタップ: 大きな絵で見る
            if hit(self._goods_icon_rect(row), px, py):
                self.goods_view, self.armed = item, None
                return
        for row, item in enumerate(c.GOODS_ORDER):
            if hit(b["auto"][row], px, py):  # 毎月の発注: 押すたびに OFF → 8 割 → 同じ → 1.2 倍 → OFF
                self.armed = None
                modes = [""] + [row[0] for row in c.GOODS_AUTO]
                mode = modes[(modes.index(g.goods_auto[item]) + 1) % len(modes)]
                if mode and "shop" not in g.kinds:
                    return self.flash(t.MSG_GOODS_NO_SHOP)
                g.set_goods_auto(item, mode)
                if mode:
                    self.flash(t.MSG_AUTO_ON.format(name=t.GOODS_NAMES[item], mode=t.GOODS_AUTO[mode]))
                else:
                    self.flash(t.MSG_AUTO_OFF.format(name=t.GOODS_NAMES[item]))
                return
            if not hit(b["order"][row], px, py):
                continue
            cost = g.order_cost(item, self.lot)
            if cost is None:
                return
            if cost > g.funds:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS)
            if self.armed != ("order", item):  # 1 回目: えらぶだけ
                self.armed = ("order", item)
                return
            self.armed = None
            new = item in c.GOODS_SEASONAL and g.new_season_goods()
            if g.order(item, self.lot):
                self.flash((t.MSG_ORDERED_NEW if new else t.MSG_ORDERED).format(name=t.GOODS_NAMES[item]))
            return
        self.armed = None

    def _goods_hint(self, item):
        """その品の、いま気をつけること（品切れ・型落ち・期限切れ・あと何か月ぶん）と色。"""
        g = self.game
        new = item in c.GOODS_SEASONAL and g.new_season_goods()  # 2 月・3 月: いま仕入れるぶんは来年度の新作
        if g.stock[item] == 0:
            return (t.GOODS_EMPTY_NEW if new else t.GOODS_EMPTY), c.PINK
        if new:
            old = g.goods_old(item)
            return (t.GOODS_SEASONAL_OLD.format(n=old), c.PINK) if old else (t.GOODS_NEW, c.LIME)
        if item in c.GOODS_SEASONAL:
            left = 12 - g.month % 12
            if left <= 3:
                return t.GOODS_SEASONAL.format(n=left), c.PINK
        if g.goods_auto[item]:  # 毎月の発注: 来月とどく数と値段（今月の売れ行きで変わるので、先月の数での見こみ）
            units = g.auto_units(item)
            if units == 0:
                return t.GOODS_AUTO_NONE, c.GRAY
            return t.GOODS_AUTO_NEXT.format(n=units, cost=t.yen_short(g.auto_cost(item))), c.YELLOW
        months = g.goods_months_left(item)
        if item in c.GOODS_SPOIL and (months is None or months > 3):
            return t.GOODS_SPOIL, c.PINK
        if months is None:
            return (t.GOODS_SEASONAL.format(n=12 - g.month % 12), c.GRAY) if item in c.GOODS_SEASONAL else (t.GOODS_FANS[item], c.GRAY)
        return t.GOODS_MONTHS.format(v=f"{months:.1f}" if months < 10 else "10"), c.LBLUE

    def _draw_goods(self):
        g, ox = self.game, self.lay.ox
        b = self._goods_buttons()
        self._text(ox + 6, TOP + 3, t.GOODS_TITLE, c.WHITE)
        if "shop" in g.kinds:
            self._text(ox + 34, TOP + 3, t.GOODS_APPEAL.format(v=round(g.goods_appeal() * 100)), c.YELLOW)
            storage = g.goods_storage()
            self._text(ox + 96, TOP + 3, t.GOODS_STORAGE.format(cost=t.yen_short(storage)), c.PINK if storage else c.GRAY)
        else:
            self._text(ox + 40, TOP + 3, t.GOODS_NO_SHOP, c.PINK)
        self._button(b["back"], t.BTN_BACK)
        self._button(b["chart"], t.GOODS_CHART_OFF if self.chart else t.GOODS_CHART_ON)
        if self.chart:
            return self._draw_goods_chart()
        self._text(ox + 6, TOP + 20, t.GOODS_LOT_LABEL, c.WHITE)
        for (size, _, _), rect in zip(c.GOODS_LOTS, b["lots"]):
            uikit.button(rect, t.GOODS_LOTS[size], self.font.font, "tab_on" if size == self.lot else "tab")
        self._text(ox + 158, TOP + 20, t.GOODS_LOT_NOTES[self.lot], c.LBLUE)
        for row, item in enumerate(c.GOODS_ORDER):
            y = TOP + 32 + row * GOODS_VIEW_ROW
            uikit.goods_icon(item, (ox + 5) * c.UI_SCALE, y * c.UI_SCALE, 28, g.brand)  # 自分の店のデザイン
            self._text(ox + 22, y - 1, t.GOODS_NAMES[item], c.WHITE)
            self._text(ox + 22, y + 7, t.GOODS_STOCK.format(n=f"{g.stock[item]:,}"), c.LBLUE if g.stock[item] else c.GRAY)
            price, sold = c.GOODS[item]["price"], g.goods_last[item]
            wanted = g.goods_wanted_last[item]
            if wanted > sold:  # 品切れで買えなかった人がいた: ほしがられた数を出す
                self._text(ox + 72, y - 1, t.GOODS_LAST_WANTED.format(n=sold, w=wanted), c.PINK)
            elif sold:
                self._text(ox + 72, y - 1, t.GOODS_LAST.format(price=price, n=sold), c.LIME)
            else:
                self._text(ox + 72, y - 1, t.GOODS_LAST_NONE.format(price=price), c.GRAY)
            hint, col = self._goods_hint(item)
            self._text(ox + 72, y + 7, hint, col)
            cost = g.order_cost(item, self.lot)
            armed = self.armed == ("order", item)
            if cost is None:
                self._button(b["order"][row], t.GOODS_FULL, enabled=False)
            else:
                label = t.BTN_AGAIN if armed else t.BTN_ORDER.format(n=g.order_units(item, self.lot), cost=t.yen_short(cost))
                self._button(b["order"][row], label, cost <= g.funds, armed)
            auto = g.goods_auto[item]
            uikit.button(b["auto"][row], t.GOODS_AUTO[auto] if auto else t.BTN_AUTO_OFF, self.font.font, "tab_on" if auto else "tab")
        y = TOP + 99
        if g.goods_missed_last:
            self._text(ox + 6, y, t.GOODS_MISSED.format(n=g.goods_missed_last), c.PINK)
        if self.goods_view:
            self._draw_goods_view()

    def _sameshi_buttons(self):
        x = self.lay.ox
        out = {"back": (x + 206, TOP + 1, 48, 15), "more": (x + 150, TOP + 1, 48, 15),
               "new": [(x + 130, TOP + 34 + i * SAMESHI_ROW, 124, 18) for i in range(2)],
               "redo": [(x + 200, TOP + 23 + i * SAMESHI_ROW, 54, 16) for i in range(2)],
               "name": [(x + 200, TOP + 41 + i * SAMESHI_ROW, 54, 14) for i in range(2)],
               "develop": (x + 124, TOP + 92, 130, 18)}
        for key in ("new", "redo", "name"):  # 品の番号 → ボタン（一覧に出している 2 品だけ）
            out[key] = dict(zip(self._dish_rows(), out[key]))
        for row, (part, _) in enumerate(t.SAMESHI_ROWS):
            out[part] = [(x + 46 + i * 52, TOP + 18 + row * 17, 50, 15) for i in range(4)]
        return out

    def _dish_rows(self):
        """サ飯の一覧に、いま出している品の番号（2 品ずつ。蔵の横丁で 3 品持てる店は、ボタンでずらす）。"""
        return (1, 2) if self.dish_more and self._three_dishes() else (0, 1)

    def _three_dishes(self):
        return "kura" in self.game.kinds or len(self.game.sameshi) > 2

    @staticmethod
    def _sameshi_choices(part):
        return {"main": c.SAMESHI_MAINS, "taste": c.SAMESHI_TASTES, "extra": c.SAMESHI_EXTRAS}[part]

    def _tap_sameshi(self, px, py):
        g, b = self.game, self._sameshi_buttons()
        if hit(b["back"], px, py):
            self.armed = None
            if self.meal == "list":
                return self.close()  # 店の画面から開いたので、店にもどる
            self.meal = "list"
            return
        if self.meal == "list":
            if self._three_dishes() and hit(b["more"], px, py):
                self.dish_more = not self.dish_more
                return
            for slot in self._dish_rows():
                if slot < len(g.sameshi):
                    if hit(b["redo"][slot], px, py) and slot < g.sameshi_slots():
                        d = g.sameshi[slot]
                        self.meal = {"slot": slot, "main": d["main"], "taste": d["taste"], "extra": d["extra"]}
                    elif hit(b["name"][slot], px, py) and device.can_type():
                        d = g.sameshi[slot]
                        answer = device.ask_name(t.SAMESHI_PROMPT.format(n=c.SAMESHI_NAME_MAX), d["name"])
                        if answer is not None:
                            kept, dropped = naming.fit_font(g.clean_name(answer))
                            g.rename_sameshi(slot, kept)
                            if dropped:
                                self.flash(t.NAMING_DROPPED)
                elif slot == len(g.sameshi) and slot < g.sameshi_slots() and hit(b["new"][slot], px, py):
                    self.meal = {"slot": slot, "main": c.SAMESHI_MAINS[0], "taste": c.SAMESHI_TASTES[0], "extra": "none"}
            return
        m = self.meal
        for part, _ in t.SAMESHI_ROWS:
            for key, rect in zip(self._sameshi_choices(part), b[part]):
                if hit(rect, px, py):
                    if part == "extra" and key != "none" and not g.sameshi_extras_open():
                        return self.flash(t.SAMESHI_EXTRA_LOCKED.format(level=c.SAMESHI["extra_level"]))
                    m[part], self.armed = key, None
                    return
        if hit(b["develop"], px, py):
            block = g.sameshi_block(m["slot"], m["main"], m["taste"], m["extra"])
            if block:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS if block == "funds" else t.SAMESHI_SAME)
            if self.armed != "sameshi":  # 1 回目: えらぶだけ
                self.armed = "sameshi"
                return
            self.armed = None
            if g.develop_sameshi(m["slot"], m["main"], m["taste"], m["extra"]):
                self.flash(t.MSG_SAMESHI_DONE.format(name=t.sameshi_name(g.sameshi[m["slot"]])))
                self.meal = "list"
            return
        self.armed = None

    def _dish_icon(self, x, y, dish):
        """サ飯の小さな絵（16×12）: 主役で器が、味で具の色が変わる。"""
        food = {"spicy": c.RED, "salty": c.WHITE, "light": c.LIME, "rich": c.ORANGE}[dish["taste"]]
        main = dish["main"]
        if main == "curry":  # 皿にごはんとルー
            pyxel.rect(x, y + 8, 16, 3, c.GRAY)
            pyxel.rect(x + 1, y + 4, 7, 4, c.WHITE)
            pyxel.rect(x + 8, y + 4, 7, 4, c.BROWN)
            pyxel.rect(x + 10, y + 5, 2, 1, food)
        elif main == "teishoku":  # お盆に、ごはん・汁・おかず
            pyxel.rect(x, y + 2, 16, 10, c.BROWN)
            pyxel.rect(x + 1, y + 7, 5, 4, c.WHITE)
            pyxel.rect(x + 7, y + 7, 4, 4, c.RED)
            pyxel.rect(x + 2, y + 3, 12, 3, food)
        else:  # ラーメン・丼: どんぶり
            pyxel.rect(x + 1, y + 4, 14, 5, c.RED if main == "ramen" else c.NAVY)
            pyxel.rect(x + 3, y + 9, 10, 2, c.RED if main == "ramen" else c.NAVY)
            pyxel.rect(x + 2, y + 3, 12, 2, c.YELLOW if main == "ramen" else c.WHITE)
            pyxel.rect(x + 5, y + 2, 6, 2, food)
        if dish["extra"] == "cold":  # 冷やし: 氷
            pyxel.rect(x + 13, y, 3, 3, c.LBLUE)
        elif dish["extra"] == "large":  # 大盛り: 湯気
            pyxel.rect(x + 7, y, 2, 2, c.WHITE)
        elif dish["extra"] == "local":  # ご当地: 葉
            pyxel.rect(x + 13, y, 3, 2, c.TEAL)

    def _sameshi_marks(self, dish):
        """客層ごとの頼まれやすさの印（◎○△×。まだ数が少なければ ？）。"""
        out = []
        for ctype in sameshi.TYPES:
            rate = sameshi.order_rate(dish, ctype)
            mark = t.SAMESHI_MARK_UNKNOWN if rate is None else next(m for low, m in t.SAMESHI_MARKS if rate >= low)
            out.append(t.SAMESHI_TYPES[ctype] + mark)
        return " ".join(out)

    def _draw_sameshi(self):
        g, ox = self.game, self.lay.ox
        b = self._sameshi_buttons()
        self._text(ox + 6, TOP + 3, t.SAMESHI_TITLE, c.YELLOW)
        self._button(b["back"], t.BTN_BACK)
        if self.meal != "list":
            return self._draw_sameshi_editor(b)
        k, level = c.SAMESHI, g.cook_level()
        self._text(ox + 30, TOP + 3, t.SAMESHI_SUB, c.LBLUE)
        if "restaurant" not in g.kinds:
            self._text(ox + 6, TOP + 13, t.SAMESHI_NO_RESTAURANT, c.PINK)
        elif level == 0:
            self._text(ox + 6, TOP + 13, t.SAMESHI_WEAK if g.sameshi else t.SAMESHI_NO_COOK.format(level=k["level"]), c.PINK)
        elif level < k["level"]:
            self._text(ox + 6, TOP + 13, t.SAMESHI_WEAK if g.sameshi
                       else t.SAMESHI_NEED_LEVEL.format(level=k["level"], now=level), c.PINK)
        if self._three_dishes():
            self._button(b["more"], t.SAMESHI_MORE[self.dish_more])
        for row, slot in enumerate(self._dish_rows()):
            y = TOP + 23 + row * SAMESHI_ROW
            pyxel.line(ox + 4, y - 2, ox + c.CORE_W - 5, y - 2, c.NAVY)
            if slot < len(g.sameshi):
                d = g.sameshi[slot]
                stage = sameshi.stage(d)
                self._dish_icon(ox + 6, y + 2, d)
                name = t.sameshi_name(d)
                self._text(ox + 26, y, name, c.YELLOW)
                self._text(ox + 30 + self.font.text_width(name), y, t.SAMESHI_STAGES[stage], c.LIME)
                self._right(ox + 196, y, t.SAMESHI_PRICE.format(price=t.yen(g.sameshi_price(d))), c.WHITE)
                left = sameshi.to_next(d)
                if left is None:
                    self._text(ox + 26, y + 10, t.SAMESHI_TOP, c.YELLOW)
                else:
                    self._text(ox + 26, y + 10, t.SAMESHI_NEXT.format(stage=t.SAMESHI_STAGES[stage + 1], n=f"{left:,}"), c.LBLUE)
                if d["last"]:
                    sales = t.yen(d["last"] * g.sameshi_price(d))
                    self._text(ox + 26, y + 20, t.SAMESHI_LAST.format(n=f"{d['last']:,}", sales=sales), c.LIME)
                else:
                    self._text(ox + 26, y + 20, t.SAMESHI_LAST_NONE, c.GRAY)
                self._text(ox + 6, y + 30, self._sameshi_marks(d), c.WHITE)
                self._button(b["redo"][slot], t.SAMESHI_REDO, slot < g.sameshi_slots())
                if device.can_type():
                    self._button(b["name"][slot], t.SAMESHI_RENAME)
            elif slot < g.sameshi_slots():
                self._text(ox + 6, y + 15, t.SAMESHI_SLOT.format(n=slot + 1), c.WHITE)
                cost = g.sameshi_cost()
                self._button(b["new"][slot], t.SAMESHI_NEW.format(cost=t.yen(cost)), cost <= g.funds)
            elif slot >= 1:
                self._text(ox + 6, y + 15, t.SAMESHI_SLOT_LOCKED.format(level=k["second_level"], n=slot + 1), c.GRAY)
            elif "restaurant" in g.kinds:
                self._text(ox + 6, y + 15, t.SAMESHI_SLOT.format(n=1), c.GRAY)

    def _draw_sameshi_editor(self, b):
        g, ox, m = self.game, self.lay.ox, self.meal
        names = {"main": t.SAMESHI_MAINS, "taste": t.SAMESHI_TASTES, "extra": t.SAMESHI_EXTRAS}
        for row, (part, label) in enumerate(t.SAMESHI_ROWS):
            self._text(ox + 6, TOP + 21 + row * 17, label, c.WHITE)
            for key, rect in zip(self._sameshi_choices(part), b[part]):
                locked = part == "extra" and key != "none" and not g.sameshi_extras_open()
                uikit.button(rect, names[part][key], self.font.font,
                             "disabled" if locked else ("tab_on" if m[part] == key else "tab"))
        for i, ctype in enumerate(sameshi.TYPES):  # 好みのヒント（味だけ。主役は、頼まれ方から探る）
            self._text(ox + 6 + (i % 2) * 124, TOP + 70 + (i // 2) * 10, t.SAMESHI_HINTS[ctype], c.LBLUE)
        dish = sameshi.new(m["main"], m["taste"], m["extra"])
        self._dish_icon(ox + 6, TOP + 94, dish)
        self._text(ox + 26, TOP + 92, t.sameshi_name(dish), c.YELLOW)
        if not g.sameshi_extras_open():
            note, col = t.SAMESHI_EXTRA_NOTE.format(level=c.SAMESHI["extra_level"]), c.GRAY
        else:
            note, col = "", c.GRAY
        if m["slot"] < len(g.sameshi):
            note, col = t.SAMESHI_REDO_NOTE, c.PINK
        self._text(ox + 26, TOP + 102, note, col)
        cost = g.sameshi_cost()
        armed = self.armed == "sameshi"
        block = g.sameshi_block(m["slot"], m["main"], m["taste"], m["extra"])
        label = t.BTN_AGAIN if armed else (t.SAMESHI_SAME if block == "same" else t.SAMESHI_DEVELOP.format(cost=t.yen(cost)))
        self._button(b["develop"], label, block is None, armed)

    def _draw_goods_chart(self):
        """グッズの売れ行きのグラフ: 品ごとに、月ごとの売れた数の棒（左が古い月。右はしの明るい棒が今月の途中）。"""
        g, ox = self.game, self.lay.ox
        months = g.goods_history[-c.GOODS_HISTORY:]
        self._text(ox + 6, TOP + 17, t.GOODS_CHART_NOTE.format(n=c.GOODS_HISTORY), c.LBLUE)
        gx, bw = ox + 66, 9   # 棒の左はし、1 か月の幅
        total_profit = 0
        for row, item in enumerate(c.GOODS_ORDER):
            y = TOP + 27 + row * GOODS_CHART_ROW
            values = [m[item] for m in months]
            now = g.goods_month[item]
            top = max(values + [now, 1])
            self._text(ox + 6, y, t.GOODS_NAMES[item], c.WHITE)
            self._text(ox + 6, y + 8, t.GOODS_CHART_SUM.format(n=sum(values)), c.LBLUE if sum(values) else c.GRAY)
            base, height = y + GOODS_CHART_ROW - 4, GOODS_CHART_ROW - 6
            pyxel.line(gx, base, gx + (c.GOODS_HISTORY + 1) * bw - 1, base, c.NAVY)
            first = c.GOODS_HISTORY - len(values)  # 月がまだ少ないときは、右に寄せる
            for i, v in enumerate(values):
                h = round(height * v / top)
                if v and not h:
                    h = 1
                col = c.YELLOW if v == max(values) and v else c.ORANGE
                pyxel.rect(gx + (first + i) * bw, base - h, bw - 2, h, col)
            h = round(height * now / top)
            pyxel.rect(gx + c.GOODS_HISTORY * bw, base - h, bw - 2, h, c.CYAN)  # 今月（途中）
            profit = sum(values) * g.goods_margin(item)
            total_profit += profit
            last = values[-1] if values else 0
            self._right(ox + c.CORE_W - 4, y, t.GOODS_CHART_LAST.format(n=last), c.LIME if last else c.GRAY)
            self._right(ox + c.CORE_W - 4, y + 8, t.GOODS_CHART_BEST.format(n=max(values + [0])), c.YELLOW if values else c.GRAY)
        y = TOP + 28 + 4 * GOODS_CHART_ROW
        if months:
            self._text(ox + 6, y, t.GOODS_CHART_PROFIT.format(profit=t.yen(total_profit)), c.LIME)
        else:
            self._text(ox + 6, y, t.GOODS_CHART_EMPTY, c.GRAY)

    def _brand_value(self, part):
        b = self.game.brand
        return {"mark": t.LOGO_MARKS, "frame": t.LOGO_FRAMES, "name_a": t.NAME_A, "name_b": t.NAME_B}.get(
            part, [f"{i + 1}" for i in range(len(c.LOGO_COLORS))])[b[part]]

    def _draw_brand(self):
        g, ox, S = self.game, self.lay.ox, c.UI_SCALE
        if self.goods:
            return self._draw_goods()
        uikit.logo((ox + 6) * S, (TOP + 2) * S, 48, g.brand)  # 見本
        self._text(ox + 34, TOP + 4, isov.store_name(g), c.YELLOW)
        if device.can_type():
            self._button(self._name_button(), t.NAMING_INPUT)
        for row, (part, label) in enumerate(t.BRAND_PARTS):
            minus, plus = self._brand_buttons(row)
            y = minus[1]
            self._text(ox + 6, y + 2, label, c.WHITE)
            self._button(minus, "-")
            self._button(plus, "+")
            if part == "color":  # 色は見本の四角で見せる
                fg, bg = c.LOGO_COLORS[g.brand["color"]]
                pyxel.rect(ox + 74, y + 2, 10, 9, C[bg])
                pyxel.rect(ox + 84, y + 2, 10, 9, C[fg])
            else:
                self._center((ox + 60, y, 46, BRAND_ROW - 1), self._brand_value(part), c.YELLOW)
        pyxel.line(ox + 126, TOP, ox + 126, c.BAR_Y - 4, c.NAVY)
        for row, item in enumerate(c.GOODS_ORDER):  # グッズ: 在庫と、先月の売れた数だけ。くわしくは下のボタンから
            y = TOP + 2 + row * 20
            on = g.stock[item] > 0
            uikit.goods_icon(item, (ox + 131) * S, (y + 1) * S + 1, 32, g.brand)  # いまのロゴで作ると、こうなる
            self._text(ox + 150, y + 1, t.GOODS_NAMES[item], c.WHITE if on else c.GRAY)
            brief = t.GOODS_BRIEF.format(n=g.stock[item], sold=g.goods_last[item]) if on else t.GOODS_BRIEF_EMPTY
            self._text(ox + 150, y + 10, brief, c.LBLUE if on else c.PINK)
        self._button(self._goods_open_button(), t.GOODS_OPEN)
        if self.goods_view:
            self._draw_goods_view()

    def _has_chapter(self):
        """「第2章」のボタンを出すか（始められるか、もう始めた店）。"""
        return bool(self.game.chapter) or self.game.can_start_chapter()

    def _tap_other(self, px, py):
        b = self._other_buttons()
        if hit(b["bgm"], px, py):
            audio.bgm_on = not audio.bgm_on
            self.sound_changed = True
        elif hit(b["se"], px, py):
            audio.se_on = not audio.se_on
            self.sound_changed = True
        elif hit(b["awake"], px, py):  # 画面を消さない（放っておいても店を眺めていられる）
            device.set_keep_awake(not device.awake_on)
            self.sound_changed = True
        elif "chapter" in b and hit(b["chapter"], px, py):
            self.chapter_requested = True
        elif hit(b["share"], px, py):
            self.share_requested = True
        elif hit(b["title"], px, py):
            self.to_title = True
        elif hit(b["licenses"], px, py):
            self.show_licenses = True
        elif hit(b["achievements"], px, py):
            self.show_achievements = True
        elif hit(b["tutorial"], px, py):
            self.replay_tutorial = True
        elif "contact" in b and hit(b["contact"], px, py):  # お問い合わせ: LINE を開く
            self.contact_result = device.open_url(c.CONTACT_LINE_URL)
        elif "instagram" in b and hit(b["instagram"], px, py):
            self.instagram_result = device.open_url(c.INSTAGRAM_URL)

    def _tap_settings(self, px, py):
        for row, (name, _) in enumerate(t.SETTINGS):
            minus, plus = self._stepper(row)
            if hit(minus, px, py):
                self.game.change(name, -1)
            elif hit(plus, px, py):
                self.game.change(name, 1)

    def _tap_staff(self, px, py):
        game = self.game
        if self.pick:  # 応募者をえらぶ画面
            b = self._pick_buttons()
            cands = game.applicants(self.pick)
            if hit(b["back"], px, py) or game.staff[self.pick] or not cands:
                self.pick = None
                return
            if hit(b["jobs"], px, py) and goals.is_open(game, "ads"):  # 気に入らない: 求人広告で入れかえる
                if not game.can_run_ad("jobs"):
                    self.armed = None
                    self.flash(t.BTN_JOBS_AD_RUNNING if "jobs" in game.ads else t.MSG_NO_FUNDS)
                elif self.armed != ("jobs", self.pick):
                    self.armed = ("jobs", self.pick)
                elif game.run_ad("jobs"):
                    self.armed = None
                    self.flash(t.MSG_JOBS_AD)
                return
            self.armed = None
            for i in range(len(cands)):
                if hit(b["hire"][i], px, py) and game.hire(self.pick, i):
                    self.pick = None
            return
        if self.person:
            return self._tap_person(px, py)
        if self.masters:  # 熱波師 2 人の画面
            b = self._masters_buttons()
            if hit(b["back"], px, py) or not game.staff["aufguss"]:
                self.masters = False
                return
            if self.can_practice() and hit(b["practice"], px, py):
                return self.picking.ask("practice", self.on_practice)
            if game.staff["aufguss2"]:
                if hit(b["minus"], px, py):
                    game.change_share(-1)
                elif hit(b["plus"], px, py):
                    game.change_share(1)
            rows = tuple(zip(c.MASTER_SEATS, b["cards"]))
        else:
            rows = tuple((role, self._staff_buttons(row)["row"]) for row, role in enumerate(c.STAFF_ROLES))
        for role, rect in rows:  # 札のどこを押しても開く
            if not hit(rect, px, py):
                continue
            was, self.armed = self.armed, None
            if not game.staff[role]:
                fix = self.vacant_fix(role)
                if fix == "room":
                    self.close()
                    self.go_room = role
                elif fix == "jobs":  # 応募がない: その場で求人広告を出して、来た人をえらぶ画面へ
                    if not game.can_run_ad("jobs"):
                        self.flash(t.BTN_JOBS_AD_RUNNING if "jobs" in game.ads else t.MSG_NO_FUNDS)
                    elif was != ("jobs", role):
                        self.armed = ("jobs", role)
                    elif game.run_ad("jobs"):
                        self.flash(t.MSG_JOBS_AD_NEW)
                        self.pick = role
                elif game.applicants(role):
                    self.pick = role  # 応募者の特徴を見て、えらぶ
            elif role == "aufguss" and not self.masters:
                self.masters = True
            else:
                self.person = role
            return

    def _tap_person(self, px, py):
        """1 人の画面。研修と解雇は、2 回押すときまる。"""
        game, role, b = self.game, self.person, self._person_buttons()
        if role == "clean" and hit(b["moves"], px, py):  # オート修繕（店ぜんぶの設定）: お金は直すときに払うので、1 回で変える
            self.armed = None
            game.cycle_repair_auto()
            v = game.repair_auto
            return self.flash(t.MSG_REPAIR_AUTO_ON.format(v=v) if v else t.MSG_REPAIR_AUTO_OFF)
        if self.moves and game.staff[role]:
            return self._tap_moves(px, py)
        if role in c.MASTER_SEATS and hit(b["moves"], px, py):
            self.moves, self.armed = True, None
            return
        if hit(b["back"], px, py) or not game.staff[role]:
            self.person, self.armed = None, None
            return
        if hit(b["minus"], px, py):
            game.change_wage(role, -1)
        elif hit(b["plus"], px, py):
            game.change_wage(role, 1)
        for action in ("train", "fire"):
            if not hit(b[action], px, py):
                continue
            if action == "train":
                cost = game.train_cost(role)
                if cost is None:
                    return
                if cost > game.funds:
                    self.armed = None
                    return self.flash(t.MSG_NO_FUNDS)
            if self.armed != (action, role):
                self.armed = (action, role)
                n = int(game.master_fans(role))
                loses = [text.format(n=n) for text, own in zip(t.FIRE_LOSES, (n, game.staff[role].get("moves"))) if own]
                if action == "fire" and loses:  # 失うものを、決める前に見せる
                    self.flash(t.MSG_FIRE_MASTER.format(what="と".join(loses)))
                return
            self.armed = None
            if action == "train":
                game.train(role)
            else:
                game.fire(role)
                self.person = None
            return

    def _tap_moves(self, px, py):
        """技と道具をえらぶ画面: お金がかかる技は、2 回押すと習う。覚えた技と道具は、押すとすぐ変わる。"""
        game, seat, b = self.game, self.person, self._moves_buttons()
        if hit(b["back"], px, py):
            self.moves, self.armed = False, None
            return
        for key, step in (("minus", -1), ("plus", 1)):
            if hit(b[key], px, py):
                self.armed = None
                return game.change_tool(seat, step)
        for key, rect in zip(c.MOVES, b["rows"]):
            if not hit(rect, px, py) or key == game.master_move(seat) or not game.move_ready(seat, key):
                continue
            cost = game.move_price(seat, key)
            if cost > game.funds:
                self.armed = None
                return self.flash(t.MSG_NO_FUNDS)
            if cost and self.armed != ("move", key):
                self.armed = ("move", key)
                return
            self.armed = None
            if game.set_master_move(seat, key):
                self.flash(t.MSG_MOVE_SET.format(name=t.master_name(game.staff[seat]), move=t.MOVES[key]))
            return
        self.armed = None

    def _tap_bank(self, px, py):
        g = self.game
        s_borrow, s_repay = self._shark_buttons()
        if g.bank_refuses() or g.shark:
            if hit(s_borrow, px, py):
                return self.flash(t.MSG_SHARK if g.borrow_shark() else t.MSG_SHARK_LIMIT)
            if hit(s_repay, px, py):
                return None if g.repay_shark() else self.flash(t.MSG_NO_LOAN)
        borrow, repay = self._bank_buttons()
        if hit(borrow, px, py) and not self.game.borrow():
            self.flash(t.MSG_LOAN_LIMIT)
        elif hit(repay, px, py) and not self.game.repay():
            self.flash(t.MSG_NO_LOAN)

    # --- 描画 ---------------------------------------------------------
    def _text(self, x, y, s, col):
        pyxel.text(x, y, s, col, self.font)

    def _right(self, x, y, s, col):
        self._text(x - self.font.text_width(s), y, s, col)

    def _center(self, rect, s, col, dy=0):
        x, y, w, h = rect
        self._text(x + (w - self.font.text_width(s)) // 2, y + (h - 10) // 2 + dy, s, col)

    def _button(self, rect, label, enabled=True, armed=False, label2=None):
        style = "armed" if armed else ("normal" if enabled else "disabled")
        uikit.button(rect, label, self.font.font, style, sub=label2)

    def draw(self, message, look=("pink", c.PINK)):
        """look: 知らせの (わくの色, 字の色)。メイン画面の知らせの重さに合わせる。"""
        g, ox = self.game, self.lay.ox
        pyxel.cls(C["ui4"])
        pyxel.rect(0, 0, self.lay.w, c.HUD_H, c.BLACK)
        pyxel.line(0, c.HUD_H, self.lay.w, c.HUD_H, c.DBLUE)
        self._text(ox + 3, 2, t.MENU_TITLE, c.WHITE)
        uikit.icon("coin", (ox + 76) * c.UI_SCALE, 6)
        self._text(ox + 84, 2, t.HUD_FUNDS.format(funds=t.yen(g.funds)), c.YELLOW)
        self._right(ox + c.CORE_W - 3, 2, t.date(g), c.LBLUE)
        if self.meal:
            self._draw_sameshi()
        else:
            (self._draw_settings, self._draw_policy, self._draw_pl, self._draw_staff, self._draw_bank,
             self._draw_brand, self._draw_other)[self.tab]()
        pyxel.rect(0, c.BAR_Y, self.lay.w, c.BAR_H, c.BLACK)
        for i, name in enumerate(t.TABS):
            x, y, w, h = self._tab_rect(i)
            feature = TAB_FEATURES.get(name)
            locked = bool(feature) and not goals.is_open(g, feature)
            uikit.button((x, y + 1, w, h - 1), name, self.font.font,
                         "disabled" if locked else ("tab_on" if i == self.tab and not self.meal else "tab"))
            if feature in self.fresh:  # 開いたばかりのタブ: 黄色い点
                pyxel.circ(x + w - 3, y + 4, 2, c.YELLOW)
        x, y, w, h = self._close_rect()
        uikit.button((x, y + 1, w, h - 1), t.TAB_CLOSE, self.font.font, "primary")
        if self.picking.what:
            self.picking.draw()
        if message:  # 資金不足などの知らせ
            tw = self.font.text_width(message)
            mx, my = ox + (c.CORE_W - tw) // 2, 1  # 上の帯に出す（ボタンや数字にかぶらない）
            uikit.panel((mx - 5, my - 2, tw + 10, 14), border=look[0], shadow=False)
            self._text(mx, my, message, look[1])

    def _draw_other(self):
        ox = self.lay.ox
        b = self._other_buttons()
        for x, y, head in ((4, 1, t.OTHER_SETTINGS), (134, 1, t.OTHER_SHOP), (4, 67, t.OTHER_HELP)):
            self._text(ox + x, TOP + y, head, c.LBLUE)
        for key, label, on in (("bgm", t.OTHER_BGM, audio.bgm_on), ("se", t.OTHER_SE, audio.se_on),
                               ("awake", t.OTHER_AWAKE, device.awake_on)):
            self._text(ox + 8, b[key][1] + 3, label, c.WHITE)
            self._button(b[key], t.ON if on else t.OFF, enabled=on)
        for key, label in (("achievements", t.BTN_ACHIEVEMENTS), ("chapter", t.CHAPTER_CARD), ("share", t.BTN_SHARE),
                           ("title", t.BTN_TO_TITLE), ("tutorial", t.TUTORIAL_BUTTON), ("contact", t.BTN_CONTACT_SHORT if "instagram" in b else t.BTN_CONTACT),
                           ("instagram", t.BTN_INSTAGRAM),
                           ("licenses", t.LICENSES_BUTTON)):
            if key in b:
                self._button(b[key], label)
        self._text(ox + 4, TOP + 97, t.OTHER_NOTE, c.GRAY)

    def _value_text(self, name):
        g = self.game
        if name == "price":
            return t.FMT_PRICE.format(v=g.price)
        if name == "loyly":
            minutes = c.LOYLY_MINUTES[g.loyly]
            return t.FMT_LOYLY.format(v=minutes) if minutes else t.LOYLY_OFF
        if name == "aufguss":
            times = c.AUFGUSS_TIMES[g.aufguss]
            return t.FMT_AUFGUSS.format(v=times) if times else t.LOYLY_OFF
        return t.FMT_TEMP.format(v=getattr(g, name))

    def _draw_settings(self):
        g, ox = self.game, self.lay.ox
        kinds = g.world.kinds()
        used = {"price": True, "sauna_temp": bool(kinds & {"sauna", "loyly", "tent", "theater", "smoke"}), "water_temp": bool(kinds & {"water", "sky"}),
                "bath_temp": any(k in kinds for k in ("bath", "open_bath", "soda", "jet")),
                "loyly": g.auto_loyly_room(), "aufguss": bool(g.loyly_room() and g.staff["aufguss"])}
        for row, (name, label) in enumerate(t.SETTINGS):
            y = TOP + row * ROW_H
            minus, plus = self._stepper(row)
            col = c.WHITE if used[name] else c.GRAY  # いまの店で効かない設定は灰色
            uikit.icon(SETTING_ICONS[name], (ox + 6) * c.UI_SCALE, (y + 3) * c.UI_SCALE + 3)
            self._text(ox + 16, y + 3, label, col)
            self._button(minus, "-")
            self._button(plus, "+")
            self._center((ox + 128, y, 68, ROW_H), self._value_text(name),
                         c.YELLOW if used[name] else c.GRAY)
        self._text(ox + 218, TOP + 3, t.FAIR_HINT.format(v=round(g.guide_price())), c.LBLUE)
        if used["aufguss"]:  # 熱波師の育ち方: いまの回数で、次のレベルまであと何か月か
            row = [name for name, _ in t.SETTINGS].index("aufguss")
            left = g.master_months_left()
            tired = g.master_tired() > 0
            hint = t.AUFGUSS_TIRED if tired else (t.AUFGUSS_NEXT.format(n=left) if left else "")
            self._text(ox + 218, TOP + row * ROW_H + 3, hint, c.PINK if tired else c.LBLUE)

        y = TOP + len(t.SETTINGS) * ROW_H + 4
        pyxel.line(ox + 4, y - 2, ox + c.CORE_W - 5, y - 2, c.DBLUE)
        latest = g.latest_comment()  # 最新の口コミだけ（★と不満のまとめは、上の帯 → 店の評価にある）
        if latest is None:
            self._text(ox + 6, y + 4, t.REVIEW_NONE, c.GRAY)
            return
        self._text(ox + 6, y + 4, t.REVIEW_LATEST.format(text=t.COMMENTS[latest[1]]), c.WHITE)

    def _cost_rows(self, costs):
        """支出の行 [(名前, キー, 額)]。ハードモードは税金の行がふえるので、電気・ガス・水道をまとめる。"""
        rows = [(label, key, costs.get(key, 0)) for key, label in t.PL_COSTS]
        if not self.game.tough:
            return rows
        merged = ("electric", "gas", "water")
        total = (t.PL_UTILITIES, "utilities", sum(costs.get(k, 0) for k in merged))
        return [total if key == "electric" else (label, key, v) for label, key, v in rows if key not in merged[1:]]

    def _draw_bill(self):
        """今月末に払う見こみ: 内訳・合計・払ったあとの資金（建てる・雇う前の目安）。"""
        g, ox = self.game, self.lay.ox
        self._text(ox + 6, TOP, t.PL_BILL_TITLE, c.LBLUE)
        bill = g.month_bill()
        y = TOP + 10
        for label, key, value in self._cost_rows(bill):
            if key in ("ads", "goods") or (key in ("repay", "tax") and not value):  # 広告費・仕入れは払ったときに引いてある
                continue
            self._text(ox + 10, y, label, c.WHITE)
            self._right(ox + 126, y, t.yen(-value), c.PINK)
            y += PL_ROW
        pyxel.line(ox + 6, y + 1, ox + 126, y + 1, c.GRAY)
        total = sum(bill.values())
        self._text(ox + 10, y + 2, t.PL_BILL_TOTAL, c.YELLOW)
        self._right(ox + 126, y + 2, t.yen(-total), c.YELLOW)
        after = g.funds - total
        self._text(ox + 10, y + 11, t.PL_BILL_AFTER, c.WHITE)
        self._right(ox + 126, y + 11, t.yen(after), c.WHITE if after >= 0 else c.RED)
        forecast = g.month_forecast()  # 売上も入れた、月末の着地（いまのペースが続いたら）
        self._text(ox + 10, y + 20, t.PL_FORECAST_SALES, c.WHITE)
        self._right(ox + 126, y + 20, "+" + t.yen(forecast["sales"]), c.LIME)
        self._text(ox + 10, y + 29, t.PL_FORECAST_AFTER, c.YELLOW)
        self._right(ox + 126, y + 29, t.yen(forecast["after"]), c.YELLOW if forecast["after"] >= 0 else c.RED)
        self._text(ox + 6, y + 38, t.PL_BILL_NOTE, c.GRAY)

    def _draw_pl(self):
        g, ox = self.game, self.lay.ox
        self._button(self._pl_button(), t.BTN_PL_LAST if self.bill else t.BTN_PL_BILL)
        if self.bill:
            self._draw_bill()
        else:
            self._draw_last_month()

        # 売上のグラフ（過去の月 + 今月）
        gx, gy, gw, gh = ox + 138, TOP + 14, 112, 68
        if g.history:  # 先月の来店（実際の人数。客の絵 1 人 = GROUP 人）
            guests = g.history[-1].get("guests", 0)
            self._right(gx + gw, gy + gh + 3, t.PL_GUESTS.format(n=guests, d=guests // c.DAYS_PER_MONTH), c.GRAY)
        self._right(gx + gw, TOP, t.PL_THIS_MONTH.format(v=t.yen(sum(g.sales.values()))), c.YELLOW)
        pyxel.line(gx, gy + gh, gx + gw, gy + gh, c.GRAY)
        bars = [m["sales_total"] for m in g.history] + [sum(g.sales.values())]
        top = max(max(bars), 1)
        bw = gw // (c.SALES_HISTORY + 1)
        for i, v in enumerate(bars):
            h = round(v / top * (gh - 2))
            col = c.YELLOW if i == len(bars) - 1 else c.LBLUE  # 今月だけ金色
            pyxel.rect(gx + i * bw + 1, gy + gh - h, bw - 2, h, col)
        for i, month in enumerate(g.history):  # 過去の月の利益: 黒字は棒の中に緑の線、赤字は軸の下に赤い印
            profit = month["profit"]
            if profit >= 0:
                py = gy + gh - round(min(profit, top) / top * (gh - 2))
                pyxel.rect(gx + i * bw + 1, py - 1, bw - 2, 2, c.LIME)
            else:
                pyxel.rect(gx + i * bw + 1, gy + gh + 1, bw - 2, 2, c.RED)
        if g.history:
            self._text(gx, TOP, t.PL_PROFIT_MARK, c.LIME)

    def _draw_last_month(self):
        g, ox = self.game, self.lay.ox
        self._text(ox + 6, TOP, t.PL_TITLE, c.LBLUE)
        if not g.history:
            self._text(ox + 6, TOP + 14, t.PL_NONE, c.GRAY)
        else:
            last = g.history[-1]
            y = TOP + 10
            rows = []  # (名前, 額, 色)。ない月は行を出さない（画面に収める）
            for key, label in t.PL_SALES:
                value = last['sales'].get(key, 0)  # サ飯ができる前の月には、サ飯の行がない
                if value or key in ("bath", "meal"):
                    rows.append((label, value, c.WHITE))
            for label, key, value in self._cost_rows(last["costs"]):
                if key in ("ads", "repay", "goods", "tax") and not value:
                    continue
                rows.append((label, -value, c.PINK))
            pitch = min(PL_ROW, (c.BAR_Y - 11 - y) // len(rows))  # 行が多い月は、少し詰める
            for label, value, col in rows:
                self._text(ox + 10, y, label, c.WHITE)
                self._right(ox + 126, y, t.yen(value), col)
                y += pitch
            pyxel.line(ox + 6, y + 1, ox + 126, y + 1, c.GRAY)
            profit = last["profit"]
            self._text(ox + 10, y + 2, t.PL_PROFIT, c.YELLOW)
            self._right(ox + 126, y + 2, t.yen(profit), c.YELLOW if profit >= 0 else c.RED)

    def _draw_pick(self):
        """応募者をえらぶ画面: 1 人ずつの札に、特徴・腕・希望の時給・効き目。"""
        g, ox = self.game, self.lay.ox
        b = self._pick_buttons()
        role = "aufguss" if self.pick in c.MASTER_SEATS else self.pick
        self._text(ox + 6, TOP + 3, t.STAFF_PICK_TITLE.format(role=t.ROLES[role]), c.WHITE)
        self._button(b["back"], t.BTN_BACK)
        if goals.is_open(g, "ads"):  # 気に入らなければ、求人広告で入れかえられる（宣伝が開いてから）
            armed = self.armed == ("jobs", self.pick)
            label = t.BTN_AGAIN if armed else t.BTN_JOBS_AD.format(cost=t.yen_short(g.ad_cost("jobs")))
            self._button(b["jobs"], label, g.can_run_ad("jobs"), armed)
        for i, cand in enumerate(g.applicants(self.pick)):
            x, y, w, h = b["cards"][i]
            uikit.panel((x, y, w, h), shadow=False)
            name, effect = t.TRAITS.get(cand.get("trait"), (t.STAFF_NO_TRAIT, ""))
            who = cand.get("who")
            monthly = t.STAFF_MONTHLY.format(v=t.yen(g.staff_monthly(cand["ask"])))  # 雇うと毎月いくらかかるか
            if who is not None and self.pick not in c.MASTER_SEATS:  # 受付・清掃・調理: 名前と顔、腕と時給、特徴
                isov.staff_portrait((x + w - 28) * c.UI_SCALE, (y + 4) * c.UI_SCALE, self.pick, who)
                self._text(x + 6, y + 4, t.staff_name(self.pick, who), c.YELLOW)
                self._text(x + 6, y + 16, t.STAFF_CANDIDATE.format(**cand), c.WHITE)
                self._text(x + 6, y + 27, monthly, c.GRAY)
                self._text(x + 6, y + 38, name, c.LBLUE)
                self._text(x + 6, y + 49, effect, c.LBLUE)
            elif who is None:
                self._text(x + 6, y + 5, name, c.YELLOW)
                self._text(x + 6, y + 17, t.STAFF_CANDIDATE.format(**cand), c.WHITE)
                self._text(x + 6, y + 28, monthly, c.GRAY)
                self._text(x + 6, y + 39, effect, c.LBLUE)
            else:  # 熱波師: 名前・人となり・腕と時給・特徴
                isov.master_portrait((x + w - 28) * c.UI_SCALE, (y + 4) * c.UI_SCALE, who)  # 顔の絵（右上）
                self._text(x + 6, y + 4, t.MASTER_NAMES[who], c.YELLOW)
                self._text(x + 6, y + 15, t.MASTER_PROFILES[who], c.GRAY)
                self._text(x + 6, y + 26, t.STAFF_CANDIDATE.format(**cand), c.WHITE)
                self._text(x + 6, y + 37, monthly, c.GRAY)
                self._text(x + 6, y + 48, t.STAFF_TRAIT_LINE.format(name=name, effect=effect), c.LBLUE)
            self._button(b["hire"][i], t.BTN_HIRE)

    def _draw_staff(self):
        g, ox = self.game, self.lay.ox
        if self.pick and (g.staff[self.pick] or not g.applicants(self.pick)):
            self.pick = None  # 月が変わって応募者がいなくなった
        if self.pick:
            return self._draw_pick()
        if self.person and not g.staff[self.person]:
            self.person, self.armed, self.moves = None, None, False  # やめてしまった
        if self.masters and not g.staff["aufguss"]:
            self.masters = False  # 熱波師がいなくなった
        if self.person:
            return self._draw_moves() if self.moves else self._draw_person()
        if self.masters:
            return self._draw_masters()
        for row, role in enumerate(c.STAFF_ROLES):
            b, s = self._staff_buttons(row), g.staff[role]
            y = b["row"][1]
            uikit.panel(b["row"], shadow=False)
            self._text(ox + 10, y + 7, t.ROLES[role], c.WHITE)
            if not s:
                self._draw_vacant(role, ox + 46, y + 2, 11)
                self._vacant_button(role, b["hire"])
                continue
            self._text(ox + 46, y + 2, self._staff_name(role), c.YELLOW)
            self._text(ox + 100, y + 2, t.STAFF_LEVEL.format(level=s["level"]), c.WHITE)
            self._text(ox + 46, y + 13, t.STAFF_MORALE, c.GRAY)
            self._morale_bar(ox + 68, y + 15, 50, s["morale"])
            note, col = self._staff_note(role)
            self._text(ox + 126, y + 7, note, col)
            self._button(b["hire"], t.BTN_OPEN)

    def _staff_name(self, role):
        s = self.game.staff[role]
        if role in c.MASTER_SEATS:
            return t.master_name(s)
        return t.staff_name(role, s.get("nick", 0))  # はじめからいる受付と、名前がなかったころの人は 0 番の人

    def _morale_bar(self, x, y, w, m):
        uikit.bar((x, y, w, 6), m / 100, "lime" if m >= 50 else ("gold" if m >= 30 else "red"))

    def _staff_note(self, role):
        """一覧の右に出すひと言 (文, 色)。手を打ったほうがよいことが先。"""
        g = self.game
        people = [g.staff[seat] for seat in (c.MASTER_SEATS if role == "aufguss" else (role,)) if g.staff[seat]]
        if any(s["wage"] < s["ask"] for s in people):
            return t.STAFF_NOTE_WAGE, c.PINK
        if any(s["morale"] < 30 for s in people):
            return t.STAFF_NOTE_MORALE, c.PINK
        if role == "clean":
            return t.repair_auto_label(g.repair_auto), c.LIME if g.repair_auto else c.GRAY
        if role != "aufguss":
            return "", c.GRAY
        if g.masters_clean():  # アウフグースをする部屋がないあいだ
            return t.STAFF_CLEANING, c.LBLUE
        if g.star_master():
            return t.ONEMORE_STAR_FULL, c.YELLOW
        return (t.STAFF_NOTE_TWO if len(people) == 2 else ""), c.GRAY

    def vacant_fix(self, role):
        """空いている席を、いますぐやとえないとき、次にすること: "room"（要る部屋を建てる）/ "jobs"（求人広告）。やとえるなら None。"""
        g = self.game
        if not g.can_recruit(role):
            return "room"
        return "jobs" if not g.applicants(role) and goals.is_open(g, "ads") else None

    def _vacant_button(self, role, rect):
        g, fix = self.game, self.vacant_fix(role)
        able = {"room": True, "jobs": g.can_run_ad("jobs")}.get(fix, bool(g.applicants(role)))
        armed = fix == "jobs" and self.armed == ("jobs", role)
        uikit.button(rect, t.BTN_AGAIN if armed else t.STAFF_FIX.get(fix, t.BTN_CHOOSE), self.font.font,
                     "armed" if armed else ("disabled" if not able else ("normal" if fix else "primary")))  # 赤は、すぐやとえる席だけ

    def _draw_vacant(self, role, x, y, pitch, short=False):
        """空いている席の 2 行: 応募のようすか、やとうのに要るもの。"""
        g = self.game
        cands = g.applicants(role)
        self._text(x, y, t.STAFF_VACANT, c.GRAY)
        if not g.can_recruit(role):  # 調理は食事処、熱波師はロウリュサウナが建ってから
            self._text(x, y + pitch, t.STAFF_NEEDS[role], c.GRAY)
        elif not cands:  # 人の集まりにくいステージでは、応募のない月がある
            hint = not short and self.vacant_fix(role) == "jobs"
            self._text(x, y + pitch, t.STAFF_JOBS_HINT.format(cost=t.yen_short(g.ad_cost("jobs"))) if hint else t.STAFF_NO_APPLICANT, c.GRAY)
        else:
            self._text(x, y + pitch, t.STAFF_APPLICANTS.format(n=len(cands)), c.LIME)

    def _draw_fans(self, seat, x, y):
        """その熱波師の人気: 看板熱波師になるまではゲージ、なったら人数。"""
        g = self.game
        if g.star_master(seat):
            self._text(x, y, t.MASTERS_STAR.format(n=int(g.master_fans(seat))), c.YELLOW)
        else:
            n = g.master_fans(seat)
            self._text(x, y, t.MASTERS_FANS, c.GRAY)
            uikit.star_gauge((x + 26) * c.UI_SCALE, (y + 2) * c.UI_SCALE, n, n)

    def _draw_masters(self):
        """熱波師 2 人の画面: 上に練習・もどる、まん中に 2 人の札（人気も）、下に出番の分け方。"""
        g, ox = self.game, self.lay.ox
        b = self._masters_buttons()
        self._text(ox + 6, TOP + 3, t.ROLES["aufguss"], c.WHITE)
        self._text(ox + 40, TOP + 3, t.MASTERS_STAR_NOTE, c.GRAY)
        self._button(b["back"], t.BTN_BACK)
        if self.can_practice():
            uikit.button(b["practice"], t.ONEMORE_PRACTICE, self.font.font, "practice")
        for seat, (x, y, w, h), rect in zip(c.MASTER_SEATS, b["cards"], b["open"]):
            s = g.staff[seat]
            uikit.panel((x, y, w, h), shadow=False)
            if not s:
                self._text(x + 6, y + 3, t.MASTER_SEATS[1], c.WHITE)
                self._draw_vacant(seat, x + 6, y + 14, 12, short=True)
                self._vacant_button(seat, rect)
                continue
            isov.master_portrait((x + w - 32) * c.UI_SCALE, (y + 5) * c.UI_SCALE, s.get("nick", 0))
            trait = (t.STAFF_CLEANING,) if g.masters_clean() else t.TRAITS.get(s.get("trait"), ("",))
            self._text(x + 6, y + 3, t.master_name(s), c.YELLOW)
            self._text(x + 6, y + 13, t.STAFF_LEVEL.format(level=s["level"]), c.WHITE)
            self._text(x + 24, y + 13, trait[0], c.LBLUE)
            rest = g.master_rest(seat)  # 出番が少なくて休めている
            self._text(x + 6, y + 23, t.MASTERS_REST if rest else t.STAFF_MORALE, c.LIME if rest else c.GRAY)
            self._morale_bar(x + 32, y + 25, 50, s["morale"])
            self._draw_fans(seat, x + 6, y + 33)
            self._button(rect, t.BTN_OPEN)
        y = TOP + 83
        uikit.panel((ox + 4, y, 248, 25), shadow=False)
        two = bool(g.staff["aufguss2"])
        self._text(ox + 10, y + 2, t.MASTERS_SHARE, c.WHITE if two else c.GRAY)
        times = c.AUFGUSS_TIMES[g.aufguss]
        self._text(ox + 10, y + 13, t.FMT_AUFGUSS.format(v=times) if times else t.STATUS_AUFGUSS_OFF, c.GRAY)
        if not two:
            self._text(ox + 60, y + 7, t.MASTERS_SOLO, c.GRAY)
            return
        self._button(b["minus"], "<")  # 矢印のほうの人の出番がふえる
        self._button(b["plus"], ">")
        for i, seat in enumerate(c.MASTER_SEATS):
            self._center((ox + 66 + i * 82, y + 7, 80, 12), t.MASTERS_SHOWS.format(name=t.master_name(g.staff[seat]), n=round(g.master_shows(seat))), c.WHITE)

    def _draw_person(self):
        """スタッフ 1 人の画面: 顔と特徴、やる気、時給、研修と解雇。"""
        g, ox, role = self.game, self.lay.ox, self.person
        b, s = self._person_buttons(), g.staff[role]
        who = s.get("nick", 0)
        at = (ox + 10) * c.UI_SCALE, (TOP + 3) * c.UI_SCALE
        if role in c.MASTER_SEATS:
            isov.master_portrait(*at, who)
        else:
            isov.staff_portrait(*at, role, who)
        name = self._staff_name(role)
        self._text(ox + 46, TOP + 3, name, c.YELLOW)
        self._text(ox + 54 + self.font.text_width(name), TOP + 3,
                   t.STAFF_TITLE.format(role=t.ROLES["aufguss" if role in c.MASTER_SEATS else role], level=s["level"]), c.WHITE)
        trait = t.TRAITS.get(s.get("trait"))
        if role in c.MASTER_SEATS and g.masters_clean():  # 部屋がないあいだは、いまの仕事
            self._text(ox + 46, TOP + 17, t.STAFF_CLEANING, c.LBLUE)
        elif trait:
            self._text(ox + 46, TOP + 17, t.STAFF_TRAIT_LINE.format(name=trait[0], effect=trait[1]), c.LBLUE)
        self._button(b["back"], t.BTN_BACK)
        for i, label in enumerate((t.STAFF_MORALE, t.STAFF_WAGE, t.BTN_TRAIN)):
            y = TOP + 32 + i * 25
            pyxel.line(ox + 6, y, ox + c.CORE_W - 7, y, c.NAVY)
            self._text(ox + 10, y + 7, label, c.WHITE)
        cheap = s["wage"] < s["ask"]
        master = role in c.MASTER_SEATS
        y = TOP + (36 if master or role == "clean" else 39)
        self._morale_bar(ox + 46, y + 2, 86, s["morale"])
        self._text(ox + 142, y, str(round(s["morale"])), c.WHITE)
        note, col = ((t.STAFF_FEEL_CHEAP, c.PINK) if cheap else (t.STAFF_FEEL_REST, c.LIME) if role in c.MASTER_SEATS and g.master_rest(role)
                     else (t.MASTERS_NOTE, c.GRAY) if role in c.MASTER_SEATS and not g.masters_clean() else ("", c.GRAY))
        if master:  # 右は「技と道具」のボタン。ひと言は、やる気の下に
            self._text(ox + 46, y + 10, note, col)
            self._button(b["moves"], t.BTN_MOVES)
        elif role == "clean":  # 右は「オート修繕」。オンのときは緑のわく
            self._text(ox + 46, y + 10, note, col)
            self._button(b["moves"], t.repair_auto_label(g.repair_auto))
            if g.repair_auto:
                rx, ry, rw, rh = b["moves"]
                pyxel.rectb(rx, ry, rw, rh, c.LIME)
        else:
            self._text(ox + 160, y, note, col)
        self._button(b["minus"], "-")
        self._button(b["plus"], "+")
        self._center((ox + 66, TOP + 62, 46, 12), f"¥{s['wage']:,}", c.PINK if cheap else c.YELLOW)
        self._text(ox + 142, TOP + 59, (t.STAFF_ASK_LOW if cheap else t.STAFF_ASK_OK).format(v=s["ask"]), c.PINK if cheap else c.LIME)
        self._text(ox + 142, TOP + 70, t.STAFF_MONTHLY.format(v=t.yen(g.staff_monthly(s["wage"]))), c.GRAY)
        cost = g.train_cost(role)
        months = g.master_months_left(role) if role in c.MASTER_SEATS else None
        line = (t.STAFF_TRAINED if cost is None else t.STAFF_TRAIN_MONTHS.format(level=s["level"] + 1, n=months) if months
                else t.STAFF_TRAIN_NEXT.format(level=s["level"] + 1))
        self._text(ox + 46, TOP + 89, line, c.GRAY)
        armed_train, armed_fire = self.armed == ("train", role), self.armed == ("fire", role)
        label = t.BTN_TRAIN_MAX if cost is None else t.BTN_AGAIN if armed_train else t.BTN_TRAIN_COST.format(cost=t.yen(cost))
        self._button(b["train"], label, cost is not None and cost <= g.funds, armed_train)
        self._button(b["fire"], t.BTN_AGAIN if armed_fire else t.BTN_FIRE, True, armed_fire)

    def _draw_moves(self):
        """熱波師 1 人の技（性能）と道具（見た目だけ）: 技ごとに、喜ぶ人と、習う費用か「使う」。右は、道具を持ったすがた。"""
        g, ox, seat = self.game, self.lay.ox, self.person
        b, s, now = self._moves_buttons(), g.staff[seat], g.master_move(seat)
        title = t.MOVE_TITLE.format(name=t.master_name(s))
        self._text(ox + 6, TOP + 4, title, c.WHITE)
        self._text(ox + 14 + self.font.text_width(title), TOP + 4, t.MOVE_NOTE, c.GRAY)
        self._button(b["back"], t.BTN_BACK)
        for key, (x, y, w, h), rect in zip(c.MOVES, b["rows"], b["set"]):
            ready, cost = g.move_ready(seat, key), g.move_price(seat, key)
            uikit.panel((x, y, w, h), shadow=False)
            self._text(x + 6, y + 2, t.MOVES[key], c.YELLOW if key == now else c.WHITE if ready else c.GRAY)
            if c.MOVES[key].get("character"):
                self._text(x + 50, y + 2, t.MOVE_CHARACTER.format(n=c.MOVES[key]["character"]), c.LIME if ready else c.GRAY)
            self._text(x + 6, y + 12, t.MOVE_HINTS[key], c.LBLUE if ready else c.GRAY)
            if key == now:
                self._center(rect, t.MOVE_NOW, c.LIME)
                continue
            armed = self.armed == ("move", key)
            label = (t.MOVE_LEVEL.format(n=c.MOVES[key]["level"]) if not ready else t.BTN_AGAIN if armed
                     else t.yen(cost) if cost else t.MOVE_USE)
            self._button(rect, label, ready and cost <= g.funds, armed)
        x, y, w, h = b["tool"]
        uikit.panel((x, y, w, h), shadow=False)
        k = c.UI_SCALE
        pyxel.clip(x + 1, y + 1, w - 2, 58)
        isov.master_with_tool((x + w // 2) * k, (y + 55) * k, g.master_tool(seat), s.get("nick", 0), pyxel.frame_count, g)
        pyxel.clip()
        self._button(b["minus"], "<")
        self._button(b["plus"], ">")
        self._center((x + 16, b["minus"][1] + 2, w - 32, 12), t.TOOLS[g.master_tool(seat)], c.YELLOW)
        self._center((x, y + 79, w, 10), t.TOOL_NOTE, c.GRAY)

    def _draw_bank(self):
        g, ox = self.game, self.lay.ox
        principal, interest = eco.loan_payment(g.loan, g.loan_interest)
        rows = ((t.BANK_LOAN, t.yen(g.loan), c.YELLOW if g.loan else c.WHITE),
                (t.BANK_LIMIT, t.yen(g.loan_limit()), c.WHITE),
                (t.BANK_MONTHLY, f"{t.yen(principal)} + 利息 {t.yen(interest)}", c.WHITE))
        for i, (label, value, col) in enumerate(rows):
            self._text(ox + 6, TOP + 4 + i * 14, label, c.LBLUE)
            self._right(ox + c.CORE_W - 8, TOP + 4 + i * 14, value, col)
        self._text(ox + 6, TOP + 44, t.BANK_NOTE_2 if g.debt_months else t.BANK_NOTE_1.format(v=f"{g.loan_interest * 100:g}"), c.GRAY)
        if g.debt_months:
            self._right(ox + c.CORE_W - 8, TOP + 44, t.BANK_DEBT.format(n=g.debt_months), c.RED)
        else:  # 借りる前に、月末にいくら残るか（損益の「月末の着地」と同じ数）
            landing = g.month_forecast()["after"]
            self._right(ox + c.CORE_W - 8, TOP + 44, t.BANK_LANDING.format(v=t.yen_short(landing)),
                        c.YELLOW if landing >= 0 else c.RED)
        if g.bank_refuses() or g.shark:  # 銀行がもう貸さない: まちかど金融が出てくる
            pyxel.rectb(ox + 4, TOP + 54, c.CORE_W - 8, 33, c.RED)
            if g.bank_refuses():
                self._text(ox + 8, TOP + 56, t.BANK_REFUSE, c.GRAY)
            self._text(ox + 8, TOP + 66, t.SHARK_NAME + "  " + t.SHARK_DEBT.format(v=t.yen(g.shark)), c.PINK)
            self._text(ox + 8, TOP + 76, t.SHARK_NOTE, c.GRAY)
            s_borrow, s_repay = self._shark_buttons()
            self._button(s_borrow, t.BTN_SHARK_BORROW, g.can_borrow_shark())
            self._button(s_repay, t.BTN_SHARK_REPAY, 0 < min(c.SHARK["unit"], g.shark) <= g.funds)
        borrow, repay = self._bank_buttons()
        self._button(borrow, t.BTN_BORROW, g.loan + c.LOAN_UNIT <= g.loan_limit())
        self._button(repay, t.BTN_REPAY, 0 < min(c.LOAN_UNIT, g.loan) <= g.funds)
