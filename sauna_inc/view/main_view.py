"""メイン画面: 店（奥行きのある断面図）・HUD・操作バーの描画と、タップの処理。

店の絵は実際の画面の解像度（512×288）で pyxel に直接描く（view/iso.py）。
HUD・操作バー・パネルなどの部品は 256×144 の座標で書き、gfx（ui）が 2 倍にして描く。
"""

import math
import pyxel

import audio
import const as c
import text_ja as t
from sim import facilities as fa
from sim import goals, hat_log, judging
from sim import location as loc
from view import gfx as ui
from view import iso as isov
from view import landmark
from view import onemore
from view import share as sharev
from view import statue as statuev
from view.ads import AdsMenu
from view.scorecard import Scorecard
from view import title as titlev
from view import tutorial as tutorialv
from view import uikit
from view.layout import Layout, hit
from view.focus import Focus
from view.manage import Manage, TAB_FEATURES
from view.panel import Panel
from view.passport import small_book
from sim.world import room_side


_ERROR_MESSAGES = (t.MSG_NO_FUNDS, t.MSG_CANNOT_DEMOLISH, t.MSG_LOAN_LIMIT, t.MSG_NO_LOAN,
                   t.MSG_EVENT_NO_STAFF, t.MSG_EVENT_NO_ROOM, t.MSG_EVENT_NO_APPLICANT,
                   *(t.MSG_EVENT_BUSY.format(what=what, n=n) for what in t.EVENT_BUSY.values() for n in range(1, 5)))
_GOOD_ENDINGS = ("完成！", "完了！", "広げた！", "できた！")
# 知らせの重さ: (わくの色, 字の色)。good 成功・完成 / info ふつう / warn 注意 / bad 危険・失敗
TOAST_KINDS = {"good": ("lime", c.LIME), "info": ("ui3", c.WHITE), "warn": ("gold", c.YELLOW), "bad": ("red", c.PINK)}
GLOW_FRAMES = 45  # 建てた・広げた部屋が光る長さ
CONFIRM_FRAMES = 90   # 「もう一度タップ」を待つ長さ
TOAST_FRAMES = 75
GOAL_SWITCH_FRAMES = 90  # 操作バーで「業態と順位」と「いまの目標」を切り替える間隔
PHOTO_LOGO_DOT = 3  # 撮影・眺めるモードのロゴの、1 ドットの大きさ（画面のドット）
CLOCK_DOT = 3  # 眺めるモードの時計の、1 ドットの大きさ
CLOCK_FONT = {  # その数字（3×5。離れても読めるように、部品の字より大きく描く）
    ch: rows.split() for ch, rows in {
        "0": "### #.# #.# #.# ###", "1": ".#. ##. .#. .#. ###", "2": "### ..# ### #.. ###", "3": "### ..# ### ..# ###",
        "4": "#.# #.# ### ..# ..#", "5": "### #.. ### ..# ###", "6": "### #.. ### #.# ###", "7": "### ..# ..# ..# ..#",
        "8": "### #.# ### #.# ###", "9": "### #.# ### ..# ###", ":": ". # . # ."}.items()}
WATCH_MENU_FRAMES = 4 * c.FPS  # 眺めるモードで「もどる」を見せておく長さ
NOTICE_FRAMES = 8 * c.FPS  # 「できるようになった」の帯を見せる長さ



def _wrap(text, font, width):
    """幅に収まるように、字の単位で折り返す。"""
    lines, line = [], ""
    for ch in text:
        if font.text_width(line + ch) > width:
            lines.append(line)
            line = ""
        line += ch
    return lines + [line] if line else lines


def _draw_popup(sx, sy, text, col, font):
    tw = font.text_width(text)
    pyxel.rect(sx - tw // 2 - 3, sy, tw + 6, 12, isov.C["ui1"])
    pyxel.text(sx - tw // 2, sy + 1, text, col, font)

def _draw_flow_tag(sx, sy, text, font, fg, bg):
    """建てる・動かす枠の上の、動線の札（「8マス やや遠い」）。ほかの札をよける（_arrange_labels）。"""
    isov._draw_sign(sx, sy, text, font, fg, bg)


def _label_rect(fn, sx, sy, args):
    """札の四角（画面の px）: 左・上・幅・高さ。知らない札は None。"""
    if fn is isov._draw_store_sign:          # (店名, ロゴ, 字)
        tw = args[2].text_width(args[0])
        return sx - tw - 18, sy - 2, tw + 22, 16
    if fn in (isov._draw_extension_sign, isov._draw_statue_sign):  # (文, 字, 色)
        tw = args[1].text_width(args[0])
        return sx - tw // 2 - 3, sy - 6, tw + 6, 12
    if fn in (isov._draw_sign, _draw_flow_tag):  # (文, 字, 字の色, 地の色)
        tw = args[1].text_width(args[0])
        return sx - tw // 2 - 3, sy, tw + 6, 12
    if fn is _draw_popup:                    # (文, 色, 字)
        tw = args[2].text_width(args[0])
        return sx - tw // 2 - 3, sy, tw + 6, 12
    return None


def _overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def _arrange_labels(placed):
    """札どうしが重ならないように並べなおす。[描く関数, x, y, 引数] の列を、描く順に返す。

    - 「待ち n」や温度の札（_draw_sign）が、店の看板・増築の札に重なるときは、その上へよける（動かない札なので、ずらしてもちらつかない）
    - 店の看板は最後に描く。浮かんでいく金額の札は、看板の後ろを通る（店名が読めなくならない）
    """
    fixed = [_label_rect(*p) for p in placed if p[0] in (isov._draw_store_sign, isov._draw_extension_sign)]
    for p in placed:
        if p[0] is not isov._draw_sign:
            continue
        for _ in range(len(fixed)):  # よけた先が別の札に重なったら、もう一度よける
            r = _label_rect(*p)
            hit = next((f for f in fixed if _overlap(r, f)), None)
            if hit is None:
                break
            p[2] = hit[1] - r[3] - 1
            if p[2] < c.HUD_H * c.UI_SCALE:  # 上に場所がなければ、下へ
                p[2] = hit[1] + hit[3] + 1
    for p in placed:  # 動線の札は指について動くので、こちらがほかの札（温度・待ち・看板）の上へよける
        if p[0] is not _draw_flow_tag:
            continue
        others = [_label_rect(*q) for q in placed if q is not p and q[0] is not _draw_popup]
        for _ in range(len(others)):
            r = _label_rect(*p)
            hit = next((o for o in others if o is not None and _overlap(r, o)), None)
            if hit is None:
                break
            p[2] = hit[1] - r[3] - 1
    last = (isov._draw_store_sign, _draw_flow_tag)
    return [p for p in placed if p[0] not in last] + \
        [p for p in placed if p[0] is isov._draw_store_sign] + [p for p in placed if p[0] is _draw_flow_tag]


FIT_OVER = 1.15       # はじめの拡大: 建物が見せる範囲から、たてにこれだけはみ出してよい（主役の店を大きく見せる）
PINCH_JUMP = 1.35     # ピンチの開き具合が 1 コマでこれ以上変わったら、指の取りちがえとみなす
QUEUE_SHOWN = 2       # 行列で描く人数（残りは「待ち n」の札）
CROWD_CELL = 12       # 廊下でこの幅（平面図の px）に描く人数をしぼる
PAY_MERGE_FRAMES = 45  # 倍速のとき、金額の札をまとめる間隔
WORLD_KEY = 0  # お店の絵のすき間（背景を見せるところ）の色の番号。お店の絵では使わない

WALL_LIFTS = (6, 12, 18, 24)  # 奥の壁・上の段をタップしたとき、下にずらして部屋をさがす幅（画面の px）
GUEST_HIT_W, GUEST_HIT_H = 5, 20  # 客の体の当たり（画面の px。足もとから左右と上）


def _empty_shop(game):
    """店をだれもいないことにする（客もスタッフも）。開いたロッカー・波紋・丼など、人に合わせて動く絵も、まとめて止まる。もとにもどす関数を返す。

    お湯の湯気・水面・ストーブの蒸気は動いたまま。熱波師がかけていたロウリュの蒸気は、オートロウリュとして立てる。
    """
    kept = game.customers, game.staff, [(fac, fac.occupants, fac.queue) for fac in game.world.facilities], game.loyly
    if game.staff["aufguss"] and game.aufguss and not game.loyly:
        game.loyly = 2
    game.customers, game.staff = [], {role: None for role in game.staff}
    for fac, seats, _ in kept[2]:
        fac.occupants, fac.queue = [None] * len(seats), []

    def restore():
        game.customers, game.staff = kept[:2]
        game.loyly = kept[3]
        for fac, seats, queue in kept[2]:
            fac.occupants, fac.queue = seats, queue
    return restore


class MainView:
    def __init__(self, game, screen_w, font, small_font):
        self.game = game
        t.set_stage(bool(game.stage.get("rooftop")))  # 階の呼び名（都心は 2 階が屋上）
        self.font = font              # 部品用（gfx.UIFont）
        self.small = small_font       # 店の中の札（10px）
        self.lay = Layout(screen_w // c.UI_SCALE)
        self.screen_w = screen_w
        self.share_pending = False    # 次に描くときに、シェアの画像を作る
        self.sparkles = []            # ととのった人のきらめき [平面図 x, y, 高さ, 残りフレーム, 階]
        self.confetti = []            # 紙ふぶき [x, y, vx, vy, 色, 残りフレーム]（実際の px）
        self.full_month = -1          # 「満員御礼」を出した月（月に 1 回）

        self.watch = None             # 眺めるモード {"game": 店の写し, "menu": ボタンを見せる残りフレーム, "still": 客も止める, "banner"・"guests": うつすもの, "shoot": 撮る}
        self.tutorial = None          # 研修（view/tutorial.Tutorial）。していなければ None
        self.zoom_index = None        # 拡大の段階（c.ZOOMS の何番目か）。None なら建物が画面に収まる段階
        self.bg_img, self.bg_key = None, None  # 背景（拡大しない）
        self.bg_ground = "meadow0"             # 背景のいちばん下の色（背景をずらしたときに、下をうめる）
        self.pay_sum, self.pay_next, self.pay_at, self.totonou_next = 0, 0, None, 0  # 倍速のときにまとめる金額の札
        self.scene_labels = []        # お店の絵にのせる札（温度・看板）。拡大のあとで等倍に描く
        import device
        self.show_passport = False    # 旅券のボタンが押された（app が見て、パスポートの画面を出す）
        self.hats_ready = False       # ガチャを回せるハットがある（app が入れる。旅券に金の点が付く）
        self.zoom_buttons = True      # ［＋］［－］［もどす］。ピンチがうまく効かないときのために、指で触る端末にも出す
        self.zoom_free = None         # ピンチで決めた拡大（段階の間の値）。None なら段階どおり
        self.pinch_last = None        # 前のコマのピンチ (何回目か, 開き具合, 指の真ん中 x, y)。急な飛びを見つける
        self.pinching = None          # ピンチ中: (何回目か, 始めの拡大, 始めに指の真ん中にあったお店の絵の点)
        self.drag_mode = "pan"        # なぞっているもの: pan（絵）/ strip（建てる一覧）/ ghost（建てる枠）
        self.drag_ghost = None
        self.center = None            # 画面の真ん中に見せる、お店の絵の点（実際の px）。None なら建物の真ん中
        self.view_x = 0               # お店の絵の、いま描いている左はし（_window）
        self.world_img = None         # 拡大する前のお店の絵（毎フレーム描いて、拡大して写す）
        self.guests_hidden = False    # 右はしのボタンで客をうすくしている（タップは部屋だけに当たる）
        self.moving = None            # 長押しで持ち上げた部屋 {"id", "x", "side", "ok"}
        self._project()
        self.scene = None             # 動かない部分の絵（変わったときだけ描き直す）
        self.scene_key = None
        self.floor = 0            # 表示している階（2 つの棟がある店では、いま触っている棟。絵には両方出る）
        self.selected = None      # えらんだ部屋の id
        self.speed_index = 0
        self.message = None       # 画面に一時的に出す知らせ
        self.message_until = 0
        self.message_kind = "info"  # 知らせの重さ（TOAST_KINDS）
        self.glow = None          # 建てた・広げた部屋を光らせる {"id", "left"}
        self.confirm = None       # (ボタン名, 期限のフレーム): 1 回押されて確定待ち
        self.overlay = None       # "win" / "over" / "ceremony" / "ending": 画面全体に重ねる知らせ
        self.overlay_key, self.overlay_age = None, 0  # いまの知らせと、出てからのフレーム数
        self.overlay_data = None  # ceremony なら発表の結果、ending ならエンディングのキー
        self.overlay_queue = []   # 重ねる順番を待っている知らせ [(種類, データ)]
        self.notice = None        # 「できるようになった」の帯 {"feature", "left": 見せる残りフレーム}（時間は止めない）
        self.notice_queue = []    # 帯の順番を待っている機能
        self.popups = []          # [x, y, 文, 色, 残りフレーム, 階]
        self.panel = Panel(game, self.lay, font, self.flash)
        self.panel.on_move = self.start_move
        self.panel.on_sameshi = self.open_sameshi
        self.panel.on_cleaner = self.open_cleaner
        self.panel.on_landmark = self.open_landmark
        self.panel.on_floor = lambda floor: setattr(self, "floor", floor)
        self.bar_chapter = False       # 下の帯に、いま第 2 章の知らせが出ているか
        self.bar_master = False        # 下の帯に、いま「熱波師にロウリュを」が出ているか
        self.landmark_back = False     # 名物設備の画面を、建てる一覧から開いたか
        self.manage = Manage(game, self.lay, font, self.flash)
        self.focus = Focus(game, self.lay, font)
        self.scorecard = Scorecard(game, self.lay, font)  # 上の帯をタップすると出る、店の評価
        self.statue = statuev.StatueMenu(game, self.lay, font, self.flash)  # 中庭の銅像
        self.ads = AdsMenu(game, self.lay, font, self.flash)  # 操作バーの「宣伝」
        self.ads.on_event = self._start_show
        self.manage.can_practice, self.manage.on_practice = self._can_show, self._start_practice
        audio.hush(False)             # 「もう一杯！」の途中でやめたお店のあとでも、BGM を鳴らす
        self.show = None              # 「もう一杯！」の画面
        if game.can_start_chapter() and not game.chapter_asked:  # 5 年目をもう終えた店を開いた: 第 2 章の案内を 1 回だけ
            self.overlay, self.overlay_data = "chapter", "offer"
        elif game.can_pledge():  # 宣言をえらぶ前に閉じた店を開いた: もう一度きく
            self.overlay = "pledge"

    @property
    def speed(self):
        """1 フレームに進めるティック数。パネルや知らせを開いている間は止まる。"""
        if (self.panel.is_open or self.manage.is_open or self.overlay or self.scorecard.is_open
                or self.ads.is_open or self.statue.is_open or self.watch or self.show):
            return 0
        if self.tutorial is not None and self.tutorial.pausing:  # 研修の説明を読んでいるあいだ
            return 0
        if self.moving is not None:  # 部屋を動かしているあいだ
            return 0
        return c.SPEEDS[self.speed_index]

    # --- 入力 ---------------------------------------------------------
    def tap(self, px, py):
        """タップを処理する（実際の画面の座標）。最初からやり直すときだけ "restart" を返す。"""
        lay = self.lay
        raw = hx, hy = px, py
        px, py = px // c.UI_SCALE, py // c.UI_SCALE  # 部品の座標
        self._sync_panel_side()
        if self.show:  # 「もう一杯！」
            self.show.tap(px, py)
            if self.show.over:
                self.game.finish_show(self.show.show)
                if self.show.show.result == "clear" and not self.show.show.practice:
                    self.celebrate(60)
                again, seat = self.show.again, self.show.show.seat
                self.show = None
                if again:  # 練習を、同じ人でもう一回
                    self._start_practice(seat)
            return None
        if self.watch:  # 眺めるモード: タップで「もどる」を出す・しまう
            key = next((k for k, rect in self._watch_buttons().items() if self.watch["menu"] and hit(rect, px, py)), None)
            if key == "back":
                self.stop_watch()
            elif key:
                self.watch["menu"] = WATCH_MENU_FRAMES
                self._tap_watch_option(key)
            else:
                self.watch["menu"] = 0 if self.watch["menu"] else WATCH_MENU_FRAMES
            return None
        # 経営メニューを開いているあいだは、待っている知らせを受けない（メニューの裏にあって見えない。
        # 資金の知らせの「銀行へ」で銀行を開いたとき、次の知らせがタップをぜんぶ取ってしまっていた）。閉じたら出る
        showing = None if self.manage.is_open else self.overlay
        if showing == "incident" and "result" not in self.overlay_data:  # 対応を 2 つから選ぶ
            for i, rect in enumerate(self._incident_buttons()):
                if hit(rect, px, py):
                    self.overlay_data["result"] = self.game.resolve_incident(i)
                    audio.play("ok")
            return None
        if showing == "report" and hit(self._report_share_button(), px, py):
            self._share_report()
            return None
        if showing == "chapter" and self.overlay_data == "offer" and hit(self._chapter_start_button(), px, py):
            self.overlay, self.overlay_data = self.overlay_queue.pop(0) if self.overlay_queue else (None, None)
            if self.game.start_chapter():
                self._show_overlay("chapter", "started")
                if self.game.can_pledge():
                    self._show_overlay("pledge")
            return None
        if showing == "pledge":  # 点の宣言: 3 つのボタンのどれかをえらぶまで閉じない
            for n, rect in self._pledge_buttons().items():
                if hit(rect, px, py):
                    self.overlay, self.overlay_data = self.overlay_queue.pop(0) if self.overlay_queue else (None, None)
                    if self.game.make_pledge(n) and n:
                        audio.play("goal")
                        self.flash(t.MSG_PLEDGE.format(v=self.game.pledge_target(n)), 180, "good")
                    break
            return None
        if showing:
            if hit(self._overlay_button(), px, py):
                kind = self.overlay
                if kind == "chapter" and self.overlay_data == "offer":  # あとで: もう自分からは出さない（下の帯から始められる）
                    self.game.chapter_asked = True
                    self.flash(t.MSG_CHAPTER_LATER, 240)
                self.overlay, self.overlay_data = self.overlay_queue.pop(0) if self.overlay_queue else (None, None)
                if kind == "debt":  # 「銀行へ」: 経営メニューの銀行を開く
                    self.manage.open()
                    self.manage.tab = t.TABS.index("銀行")
                elif kind == "landmark" and self.landmark_back and not self.overlay:
                    self._open_star()
                elif kind == "quit" and not self.overlay:  # 「スタッフへ」: 新しい人をやとう画面へ（続きの知らせがあれば、そちらが先）
                    self.manage.open()
                    self.manage.tab = t.TABS.index("スタッフ")
                return "restart" if kind == "over" else None
            return None
        if self._notice_shown() and hit(self._notice_rect(), px, py):  # 帯をタップ: その機能の画面へ
            feature = self.notice["feature"]
            self.notice = None
            self._open_feature(feature)
            return None
        if self.tutorial is not None and self.tutorial.tap(self, px, py):
            return None
        if self.tutorial is not None and not self.tutorial.done:  # 研修のあいだは、枠の中しか押せない
            if self.tutorial.gate(self, px, py, hx, hy) != "pass":
                return None
        if self.scorecard.tap(px, py) or self.ads.tap(px, py) or self.statue.tap(px, py):
            if self.statue.built:
                self.statue.built = False
                self.celebrate(90)
            if self.ads.go:  # 熱波師イベントに足りないものを、そろえる画面へ
                fix, self.ads.go = self.ads.go, None
                if fix == "room":
                    self._open_master_room()
                else:
                    self.open_hire("aufguss")
            if self.scorecard.go:  # やることの行: 直せるところへ
                place, self.scorecard.go = self.scorecard.go, None
                self._go_fix(place)
            if self.scorecard.share_quote:  # 迷言のシェア: いまの画面（迷言の一覧）を画像にする
                import device
                key, stars = self.scorecard.share_quote
                self.scorecard.share_quote = None
                text = t.QUOTE_SHARE_TEXT.format(name=isov.store_name(self.game), quote=t.QUOTES[key], stars=stars)
                outcome = device.share(sharev.capture_png(), text)
                self.flash({"shared": t.MSG_SHARED, "saved": t.MSG_SHARE_SAVED}.get(outcome, t.MSG_SHARE_FAILED))
            return None
        if py < c.HUD_H and not self.manage.is_open:  # 上の帯（資金・客・★）: 店の評価
            self._close_panels()
            self.scorecard.open()
            return None
        if self.manage.is_open:
            result = self.manage.tap(px, py)
            if self.manage.go_room:  # スタッフの空いている席の「つくる→」: 要る部屋を建てる画面へ
                role, self.manage.go_room = self.manage.go_room, None
                if role == "cook":
                    self.open_build()
                    self.panel.point(("build", c.ROLE_NEEDS[role][0]))
                    self.flash(t.STAFF_NEEDS[role], 240)
                else:
                    self._open_master_room()
            if self.manage.replay_tutorial:  # 経営 → その他 →「研修」: いまのお店のまま、もう一度
                self.manage.replay_tutorial = False
                self.manage.close()
                self.start_tutorial(1, replay=True)
            if self.manage.contact_result is not None:  # 経営 → その他 →「お問い合わせ」
                self.flash(t.MSG_CONTACT if self.manage.contact_result else t.MSG_CONTACT_FAILED)
                self.manage.contact_result = None
            if self.manage.instagram_result is not None:  # 経営 → その他 →「公式Instagram」
                self.flash(t.MSG_INSTAGRAM if self.manage.instagram_result else t.MSG_INSTAGRAM_FAILED)
                self.manage.instagram_result = None
            if self.manage.chapter_requested:  # 経営 → その他 →「第2章」
                self.manage.chapter_requested = False
                self.manage.close()
                self._open_chapter()
            if self.manage.share_requested:  # 経営メニューを閉じて、お店の絵でシェアの画像を作る
                self.manage.share_requested = False
                self.manage.close()
                self._close_panels()
                self.start_watch()  # 眺める・撮影
            return result
        if self.panel.tap(px, py):
            return None
        zb = self._zoom_buttons()
        if self.zoom_buttons and hit(zb["in"], px, py):
            return self.change_zoom(1)
        if self.zoom_buttons and hit(zb["out"], px, py):
            return self.change_zoom(-1)
        if self.zoom_buttons and hit(zb["reset"], px, py):
            return self.reset_zoom()
        if self.zoom_buttons and hit(zb["guests"], px, py):  # 客をうすくする ⇔ もどす
            self.guests_hidden = not self.guests_hidden
            if self.guests_hidden:
                self.focus.close()
            return self.flash(t.MSG_GUESTS_HIDDEN if self.guests_hidden else t.MSG_GUESTS_SHOWN, 90)
        if self.zoom_buttons and hit(self._passport_button(), px, py):
            self.show_passport = True
            return None
        room_button = self.focus.room_button() if self.focus.is_open else None
        if room_button and hit(room_button, px, py):  # 客のカードの「（部屋）をひらく」
            self.open_room(self.focus.customer.lot.id)
            return None
        if c.HUD_H * c.UI_SCALE <= hy < c.BAR_Y * c.UI_SCALE:  # お店の絵の上: 拡大する前の点にもどす
            hx, hy = self.to_world(hx, hy)
            self._touch_wing(hx, hy)
        g_wings = len(self.isos) > 1 and self.tutorial is None
        sign = next((f for f, rect in self.extend_signs if hit(rect, *raw)), None)  # 札は絵の上に出ているので、札が先
        if sign is not None and self.tutorial is None:
            self._tap_extend(sign)
        elif hit(lay.btn_speed, px, py):
            if self.game.preopen:  # 開店前: このボタンで開店する
                self.game.open_shop()
                self.flash(t.MSG_OPENED)
            else:
                self.speed_index = (self.speed_index + 1) % len(c.SPEEDS)
        elif hit(lay.btn_manage, px, py):
            self._close_panels()
            self.manage.open()
        elif hit(lay.btn_build, px, py):  # 建てる: 一覧を開く（もう一度で閉じる）
            if self.panel.empty is not None:
                self._close_panels()
            else:
                self.open_build()
        elif hit(lay.btn_event, px, py):  # 宣伝メニュー（目標を進めると開く）
            if not goals.is_open(self.game, "ads"):
                self.flash(t.MSG_FEATURE_LOCKED.format(goal=t.GOALS[goals.needs("ads")]))
            else:
                self._close_panels()
                self.manage.fresh.discard("ads")
                self.ads.open()
        elif hit(lay.btn_floor, px, py):
            self._tap_floor()
        elif hit(lay.msg_area, px, py) and not self.panel.is_open:  # 下の帯の目標: やり方を出して、そこへ
            if self.bar_chapter:  # 第 2 章のこと: 始める画面か、いまの進みぐあい
                self._open_chapter()
            elif self.bar_master:
                self._open_master_room()
            else:
                self.goal_guide()
        elif g_wings and not self.panel.is_open and statuev.touched(self.isos[0], hx, hy):  # 中庭: 銅像
            self._close_panels()
            self.statue.open()
        elif not self.panel.is_open and not self.guests_hidden and self._tap_guest(hx, hy):
            pass  # 体をタップした客をえらぶ（部屋の中の人も）。部屋へは、客のカードの「…をひらく」から
        elif (not self.panel.is_open and not self.guests_hidden and not self._room_under(hx, hy)
              and self._pick_customer(hx, hy)):
            self.selected = None  # 廊下では、近くをタップしただけでもえらぶ
        elif self._on_extension(hx, hy):
            self._tap_extend(self.floor if self.game.wings else 0)
        else:
            self.focus.close()
            self._tap_floor_cell(hx, hy)
        return None

    # --- 投影と、見えている階（2 つの棟がある店は、両方の棟が同時に見える）---------
    def _project(self):
        self.extend_signs = []        # 増築の札 [(階, 画面の範囲)]。描いたときに控える
        self.isos = isov.projections(self.screen_w, self.game)
        for iso in self.isos:
            iso.animated = True

    @property
    def iso(self):
        """いまの階（棟）の投影。"""
        return self.iso_at(self.floor)

    @iso.setter
    def iso(self, value):
        self.isos = [value]

    def iso_at(self, floor):
        return self.isos[floor if len(self.isos) > 1 else 0]

    def _shown(self, floor):
        """その階が、いま画面に見えているか。"""
        return floor == self.floor or len(self.isos) > 1

    def _shown_floors(self):
        return (1, 0) if len(self.isos) > 1 else (self.floor,)

    def _can_show(self):
        """「もう一杯！」ができるか。熱波師と、ロウリュのできるサウナが要る。"""
        return (self.tutorial is None and self.game.loyly_room() is not None
                and self.game.staff["aufguss"] is not None)

    def _start_practice(self, seat="aufguss"):
        """練習: 無料で何度でも。ファンや話題は増えず、1 人につき月に 1 回だけ、熱波師のやる気が動く。"""
        import random
        self.show = onemore.OneMore(self.game, self.lay, self.font, self.screen_w, self.game.start_show(random.random(), seat))

    def _start_show(self, seat="aufguss"):
        """熱波師イベントのあとに「もう一杯！」を始める。"""
        if not self._can_show():
            return False
        self.show = onemore.OneMore(self.game, self.lay, self.font, self.screen_w, self.game.start_show(seat=seat))
        return True

    def _touch_wing(self, hx, hy):
        """2 つの棟がある店: 触った点（お店の絵の座標）のある棟を、いまの棟にする。建てる枠も、その棟へ移る。"""
        if len(self.isos) < 2 or self.moving is not None:
            return
        px, py = self.isos[0].unplan(hx, hy)
        self.floor = loc.wing_at(px / c.CELL, py / c.CELL)
        if self.panel.empty is not None:
            self.panel.empty = (self.floor,) + tuple(self.panel.empty[1:])

    def _open_chapter(self):
        """第 2 章の画面: 始める前なら案内、始めたあとは進みぐあい。"""
        self._show_overlay("chapter", "offer" if self.game.can_start_chapter() else "progress")

    def _tap_guest(self, hx, hy):
        """客の体をタップしたら、その人をえらぶ（部屋の中の人も）。"""
        cu = self._customer_on(hx, hy)
        if cu is None:
            return False
        self.focus.select(cu)
        self.selected = None
        return True

    def _on_extension(self, hx, hy):
        """建物の右どなりの、増築できる区画をタップしたか（1 階を見ていて、建てる枠を出していないとき）。"""
        g = self.game
        if (self.floor != 0 and not g.wings) or self.panel.place or g.extend_cost(self.floor if g.wings else 0) is None:
            return False
        if not c.HUD_H * c.UI_SCALE <= hy < c.BAR_Y * c.UI_SCALE:
            return False
        px, py = self.iso.unplan(hx, hy)
        cx, cy = px / c.CELL, py / c.CELL
        return g.width_of(self.floor) <= cx < g.width_of(self.floor) + g.extend_step(self.floor) and 0 <= cy < c.GRID_H

    def _tap_extend(self, floor=0):
        g = self.game
        cost = g.extend_cost(floor)
        self._close_panels()
        if g.funds < cost:
            self.flash(t.MSG_NO_FUNDS)
        elif self._confirmed(f"extend{floor}", (t.MSG_EXTEND_WING if g.wings else t.MSG_EXTEND_CONFIRM).format(
                wing=t.BTN_WING[min(floor, 1)], n=g.extend_step(floor), cost=t.yen(cost))) and g.extend(floor):
            self.flash(t.MSG_EXTENDED)

    def _confirmed(self, name, prompt):
        """2 タップで確定するボタン。1 回目は確認を出して False、期限内の 2 回目で True。"""
        if self.confirm and self.confirm[0] == name and ui.frame_count < self.confirm[1]:
            self.confirm = None
            return True
        self.confirm = (name, ui.frame_count + CONFIRM_FRAMES)
        self.flash(prompt, CONFIRM_FRAMES)
        return False

    def _tap_floor(self):
        g = self.game
        if g.has_2f:
            self._close_panels()
            self.floor = (self.floor + 1) % g.floors
            if g.wings:  # もう片方の棟を、画面のまん中へ
                self.center = self.iso.plan((loc.HALL + g.width_of(self.floor)) / 2 * c.CELL, c.GRID_H / 2 * c.CELL)
            if self.floor == fa.SKY:
                self._show_sky()
        elif g.funds < c.SECOND_FLOOR_COST:
            self.flash(t.MSG_FLOOR_CONFIRM.split(" もう")[0] + " " + t.MSG_NO_FUNDS)
        elif self._confirmed("floor", t.MSG_FLOOR_CONFIRM) and g.buy_second_floor():
            self._close_panels()
            self.floor = 1
            self.flash(t.MSG_FLOOR_BUILT)

    def _show_sky(self):
        """天空（3 階）のまん中を、画面に入れる。"""
        w = fa.default_size("sky")[0]
        self._bring_into_view(((self.game.width - w) * c.CELL, 2 * c.CELL, self.game.width * c.CELL, c.GRID_H * c.CELL))

    def _sync_floor(self):
        """天空の水風呂の場所を見せるあいだは、まだない 3 階を出す。やめたら（とりこわしたら）屋上にもどす。"""
        p = self.panel
        if p.place and p.place["kind"] == "sky":
            if self.floor != fa.SKY:
                self.floor = fa.SKY
                self._show_sky()
            return
        top = self.game.floors - 1
        self.floor = min(self.floor, top)
        if p.empty is not None and p.empty[0] > top:
            p.empty = (top,) + tuple(p.empty[1:])

    def menu_open(self):
        """画面をおおうメニュー（経営・店の評価・宣伝）を開いているか。開いている間は時間が止まる。"""
        return self.manage.is_open or self.scorecard.is_open or self.ads.is_open or self.statue.is_open or self.show is not None

    def open_build(self, cx=None, side=None):
        """建てる一覧を開く。枠は cx（なければいま画面の真ん中に見えている列）の近くに出す。"""
        self._close_panels()
        tapped = cx is not None
        if cx is None:
            _, top, w, h = self._view_area()
            mid = self.to_world(w / 2, top + h / 2)
            self._touch_wing(*mid)
            cell = self._cell_at(*mid)
            cx = cell[0] if cell else self.game.width_of(self.floor) // 2
        self.panel.open_empty(self.floor, cx, side, tapped)

    def open_landmark(self, back=False, kind=None):
        """名物設備の目標の画面を出す。出せないとき（研修中・もう建てた）は False。back: 閉じたら建てる一覧にもどる。kind: どの名物か（なければ、次のもの）。"""
        goal = self.game.landmark_goal(kind)
        if goal is None or self.tutorial is not None:
            return False
        landmark.picture(goal[0], self.small)
        self.landmark_back = back
        self._show_overlay("landmark", goal)
        return True

    def _open_star(self):
        """建てる一覧の「名物」のタブを開く。"""
        self.open_build()
        if "star" in self.panel.genres():
            self.panel.set_genre("star")

    def _open_master_room(self):
        """熱波師はいるのに、アウフグースをする部屋がない: サウナ室があれば改修のカード、なければ建てる一覧のロウリュサウナへ。"""
        g = self.game
        self._close_panels()
        room = next((r for r in g.rooms if g.convert_cost(r["id"]) is not None), None)
        if room:
            self.floor = room["floor"]
            self.panel.open_room(room["id"])
            self.selected = room["id"]
            self.panel.point(("convert", room["kind"]))
        else:
            self.open_build()
            self.panel.point(("build", "loyly"))
        self.flash(t.MSG_MASTER_ROOM, 240)

    def goal_guide(self):
        """いまの目標のやり方とごほうびを知らせて、それができる所（部屋のカード・建てる一覧・スタッフ…）を開く。"""
        g = self.game
        goal, where = goals.current(g), goals.guide(g)
        if goal is None:  # 目標をぜんぶ終えた: 次は名物設備
            left = g.landmark_goal()
            if g.sky_bare():  # 天空の奥の列に、外気浴のイスを
                self.floor = fa.SKY
                self._show_sky()
                self.open_build()
                self.panel.set_genre("rest")
            elif left and all(row[3] for row in left[1]):  # そろっている: 建てる一覧へ
                self.floor = min(fa.hall_floor(left[0]), g.floors - 1)
                self._open_star()
            else:
                self.open_landmark()
            return
        hint = t.GOAL_HINTS[goal[0]]
        self._close_panels()
        short = goals.tight(g)
        if short:  # お金を使う目標でも、月末に足りない見こみなら、銀行（もう貸さないなら損益の「月末の支払い」）を見せる
            self.manage.open()
            if g.bank_refuses():
                self.manage.tab = t.TABS.index("損益")
                self.manage.bill = True
            else:
                self.manage.tab = t.TABS.index("銀行")
            self.flash(t.MSG_GOAL_TIGHT.format(v=t.yen_short(short)), 240, "warn")
            return
        if where[0] == "card":
            room = g.room(where[1])
            if room["floor"] != self.floor and g.has_2f:
                self.floor = room["floor"]
            self.panel.open_room(where[1])
            self.selected = where[1]
            self.panel.point(where[2])
        elif where[0] == "build":
            self.open_build()
            if where[1]:
                self.panel.point(where[1])
        elif where[0] == "staff":
            self.manage.open()
            self.manage.tab = t.TABS.index("スタッフ")
            self.manage.fresh.discard("staff")
        elif where[0] == "score":
            self.scorecard.open()
        self.flash(t.MSG_GOAL_GUIDE.format(hint=hint, reward=t.yen(goal[2])) if goal[2] else hint, 240)

    def _go_fix(self, place):
        """店の評価の「やること」から、直せるところ（scorecard.fix_place）を開く。"""
        what = place[0]
        if what == "score":
            return
        self.scorecard.close()
        if what == "goal":
            return self.goal_guide()
        self._close_panels()
        if what == "room":
            room = self.game.room(place[1])
            if room["floor"] != self.floor and self.game.has_2f:
                self.floor = room["floor"]
            self.panel.open_room(place[1])
            self.selected = place[1]
            self.panel.point(place[2])
        elif what == "build":
            self.open_build()
            if place[1]:
                self.panel.point(("build", place[1]))
        elif what == "tab":
            feature = TAB_FEATURES.get(place[1])
            if feature and not goals.is_open(self.game, feature):  # まだ開いていないタブへは飛ばさない
                return self.flash(t.MSG_FEATURE_LOCKED.format(goal=t.GOALS[goals.needs(feature)]))
            self.manage.open()
            self.manage.tab = t.TABS.index(place[1])

    def _close_panels(self):
        self.selected = None
        self.panel.close()
        self.focus.close()

    def flash(self, text, frames=TOAST_FRAMES, kind=None):
        """知らせを出す。kind（TOAST_KINDS）を渡さなければ、文から決める（失敗の文 → bad、完成の文 → good）。"""
        if text in _ERROR_MESSAGES:
            audio.play("error")
        elif text.endswith(_GOOD_ENDINGS):
            audio.play("build")
        if kind is None:
            if text in _ERROR_MESSAGES or t.MSG_NO_FUNDS in text:
                kind = "bad"
            elif text.endswith(_GOOD_ENDINGS) or text.startswith(t.MSG_GOAL) or text.endswith("にした！"):
                kind = "good"
            else:
                kind = "info"
        self.message, self.message_kind = text, kind
        self.message_until = ui.frame_count + frames

    def on_events(self, events):
        """sim で起きたことを画面の演出にする。"""
        for kind, x, y, amount in events:
            if kind == "pay" and c.SPEEDS[self.speed_index] >= 2:
                # 倍速: 金額の札を 1 人ずつ出すとちらつくので、しばらくぶんをまとめて 1 枚にする
                self.pay_sum += amount
                self.pay_at = (x, y)
                if ui.frame_count >= self.pay_next:
                    self.popups = [p for p in self.popups if p[3] != c.YELLOW]
                    self.popups.append([x - 8, y - 8, t.POP_PAY.format(amount=t.yen(self.pay_sum)), c.YELLOW, 40, 0])
                    self.pay_sum, self.pay_next = 0, ui.frame_count + PAY_MERGE_FRAMES
            elif kind == "totonou" and c.SPEEDS[self.speed_index] >= 2:
                if ui.frame_count >= self.totonou_next:  # 倍速では「ととのった！」も間をあける
                    self.popups.append([x - 20, y - 12, t.POP_TOTONOU, c.WHITE, 40, 0])
                    self.totonou_next = ui.frame_count + PAY_MERGE_FRAMES
            elif kind == "pay":
                # 同じ階の金額表示は 1 つだけ。速度を上げても重なって読めなくならないように
                floor = next((cu.floor for cu in self.game.customers if cu.floor and abs(cu.x - x) < 1 and abs(cu.y - y) < 1), 0)
                self.popups = [p for p in self.popups if p[3] != c.YELLOW or p[5] != floor]
                self.popups.append([x - 8, y - 8, t.POP_PAY.format(amount=t.yen(amount)), c.YELLOW, 30, floor])
            elif kind == "totonou":
                floor = next((cu.floor for cu in self.game.customers if cu.floor and abs(cu.x - x) < 1 and abs(cu.y - y) < 1), 0)
                self.popups.append([x - 20, y - 12, t.POP_TOTONOU, c.WHITE, 60, floor])
                self._sparkle(x + 4, y + 4, floor)
            elif kind == "business":
                self.flash(t.MSG_BUSINESS.format(name=t.BUSINESS[amount]), 90, "good")
            elif kind == "quit":  # スタッフがやめた: 月末のほかの知らせに流されないように、止めて見せる
                audio.play("error")
                self._show_overlay("quit", {"role": amount, "rival": None})
            elif kind == "fans":
                name = t.master_name(self.game.staff[c.MASTER_SEATS[x]])  # x: 何人目か
                fmt = t.MSG_FANS_STAR if amount == c.FANS["star"] else t.MSG_FANS
                self.flash(fmt.format(name=name, n=amount), 150, "good")
            elif kind == "master_up":  # 熱波師のレベルが上がった（出番の経験か、研修）。覚えた流儀と技も
                s = self.game.staff[c.MASTER_SEATS[x]]  # x: 何人目か
                if s:
                    learned = "・".join((t.MOVES if part == "move" else t.STYLE_NAMES[part])[key] for part, key in self.game.master_learned(amount))
                    fmt = t.MSG_MASTER_UP_LEARN if learned else t.MSG_MASTER_UP
                    self.flash(fmt.format(name=t.master_name(s), n=amount, learned=learned), 180, "good")
            elif kind == "fans_stuck":
                tips = "・".join(t.FANS_TIPS[k] for k in self.game.fans_tips())
                self.flash(t.MSG_FANS_STUCK.format(name=t.master_name(self.game.staff[c.MASTER_SEATS[x]]), n=amount, tips=tips), 180)
            elif kind == "debt":
                self._show_overlay("debt", amount)
            elif kind == "incident":
                self._show_overlay("incident", {"key": amount})
            elif kind == "event" and amount == "aufguss":  # 熱波師イベントの開幕
                self.celebrate(50)
            elif kind == "quote":
                self.flash(t.MSG_QUOTE.format(quote=t.QUOTES[amount]), 180)
            elif kind == "built":  # 建てた・広げた・グレードを上げた: 部屋を光らせて、小さな紙ふぶき
                self.glow = {"id": x, "left": GLOW_FRAMES}
                self._burst(x)
            elif kind == "landmark_open":  # 二つめの名物の工事が終わった
                self.glow = {"id": x, "left": GLOW_FRAMES}
                self.celebrate(90)
                self.flash(t.MSG_SKY_OPEN if self.game.sky_bare() else t.MSG_LANDMARK_BUILT.format(name=t.FACILITIES[amount][0]), 240, "good")
            elif kind == "extended":  # 建物を右へ広げた: 広がった列を光らせて、紙ふぶき
                area = (x * c.CELL, 0, amount * c.CELL, c.GRID_H * c.CELL)
                if self.game.wings:
                    self.floor = y  # どちらの館か
                self.glow = {"area": area, "floor": self.floor, "left": GLOW_FRAMES}
                self._bring_into_view(area)  # 広がったところが画面の外なら、見えるところへ
                self._burst_at(area, 36)
            elif kind == "floor2":  # 2 階ができた: 2 階のふちを光らせて、大きめの紙ふぶき
                area = (0, 0, self.game.lot_width * c.CELL, c.GRID_H * c.CELL)
                self.glow = {"area": area, "floor": 1, "left": GLOW_FRAMES * 2}
                self.celebrate(40)
            elif kind == "cash_low":
                self.flash(t.MSG_CASH_LOW.format(cost=t.yen(amount)), 180, "bad")
            elif kind == "low_morale":
                self.flash(t.MSG_LOW_MORALE.format(role=t.ROLES[amount]), 120, "warn")
            elif kind == "shikishi":
                who = t.SHIKISHI_FROM.get(amount) or t.JUDGES[amount].split("・", 1)[-1]
                self.flash(t.MSG_SHIKISHI.format(who=who), 150)
            elif kind == "breakdown":
                self.flash(t.MSG_BREAKDOWN.format(cost=t.yen(amount)), 120, "bad")
            elif kind == "goal":
                reward = next(r for k, _, r in goals.GOALS if k == amount)
                text = t.MSG_GOAL_REWARD.format(reward=t.yen(reward)) if reward else t.MSG_GOAL
                nxt = goals.current(self.game)
                done = [k for k, _, _ in goals.GOALS].index(amount) + 1  # いくつめの目標を達成したか
                opened = goals.opened_by(done) if self.game.guided else []
                if opened:  # できることが増えた
                    self.manage.fresh.update(opened)
                    if self.tutorial is None:  # 上の帯で知らせる（研修の途中は、じゃましないように 1 行で）
                        for feature in opened:
                            self._notify_feature(feature)
                    else:
                        text += " " + t.MSG_FEATURE_OPEN.format(name="・".join(t.FEATURES[f] for f in opened))
                elif nxt:  # 次にやることを続けて知らせる
                    text += " " + t.MSG_GOAL_NEXT.format(name=t.GOALS[nxt[0]])
                self.flash(text, 180, "good")
            elif kind == "rank":
                old, new = x, y
                fmt = t.MSG_RANK_UP if new < old else (t.MSG_RANK_DOWN if new > old else t.MSG_RANK_SAME)
                self.flash(fmt.format(old=old, new=new), 120, "good" if new < old else ("warn" if new > old else "info"))
            elif kind == "stove":
                fac = self.game.world.by_id.get(x)
                name = t.FACILITIES[fac.kind][0] if fac else ""
                self.flash(t.MSG_STOVE.format(name=name, cost=t.yen(amount)), 150, "bad")
            elif kind == "worn":
                room = self.game.room(x)
                name = t.FACILITIES[room["kind"]][0] if room else ""
                self.flash(t.MSG_WORN.format(name=name, cost=t.yen(amount)), 150, "bad")
            elif kind == "prices":  # ハードモード: 4 月の値上がり
                self.flash(t.MSG_PRICES.format(v=amount), 180, "warn")
            elif kind == "chapter_step":  # 第 2 章: きびしさが 1 段上がった
                self.flash(t.MSG_CHAPTER_STEP.format(y=amount + 1, v=round(c.CHAPTER_TAX[amount] * 100)), 240, "warn")
            elif kind == "noise":
                self.flash(t.MSG_NOISE.format(cost=t.yen(amount)), 150, "warn")
            elif kind == "sameshi_open":  # 調理スタッフが育って、サ飯でできることが増えた
                k = c.SAMESHI
                if amount == k["level"]:
                    if self.tutorial is None:  # 上の帯で知らせる（研修はスタッフのタブで行うので 1 行で）
                        self._notify_feature("sameshi")
                    else:
                        self.flash(t.MSG_FEATURE_OPEN.format(name=t.FEATURES["sameshi"]), 180)
                else:
                    self.flash(t.MSG_SAMESHI_EXTRA if amount == k["extra_level"] else t.MSG_SAMESHI_SECOND, 180)
            elif kind == "sameshi_stage":
                dish = self.game.sameshi[x] if x < len(self.game.sameshi) else None
                if dish:
                    self.flash(t.MSG_SAMESHI_STAGE.format(name=t.sameshi_name(dish), stage=t.SAMESHI_STAGES[amount],
                                                          price=t.yen(self.game.sameshi_price(dish))), 180)
                    self.celebrate(30)
            elif kind == "sold_out":
                auto = self.game.goods_auto.get(amount)  # 毎月の発注にしている品は、次にいつとどくかも知らせる
                self.flash((t.MSG_SOLD_OUT_AUTO if auto else t.MSG_SOLD_OUT).format(name=t.GOODS_NAMES[amount]), 150 if auto else 120, "warn")
            elif kind == "clearance":
                self.flash(t.MSG_CLEARANCE.format(cost=t.yen(amount)), 180, "warn")
            elif kind == "auto_repaired":
                self.flash(t.MSG_AUTO_REPAIRED.format(n=x, cost=t.yen(amount)), 150)
            elif kind == "auto_repair_stopped":
                self.flash(t.MSG_REPAIR_AUTO_STOPPED, 240, "warn")
            elif kind == "auto_repair_failed":
                self.flash(t.MSG_AUTO_REPAIR_FAILED.format(n=amount), 180, "warn")
            elif kind == "auto_ordered":
                self.flash(t.MSG_AUTO_ORDERED.format(cost=t.yen(amount)), 150)
            elif kind == "auto_order_failed":
                self.flash(t.MSG_AUTO_FAILED, 180, "warn")
            elif kind == "goods_report":
                self.flash(t.MSG_GOODS_REPORT.format(name=t.GOODS_NAMES[amount], n=x, profit=t.yen(y)), 150)
            elif kind == "viral":
                self.flash(t.MSG_VIRAL, 120, "good")
            elif kind == "tv_cm_seen":  # サウナ室のテレビに、自分の店の CM が映った
                room = self.game.room(x)
                name = t.FACILITIES[room["kind"]][0] if room else t.FACILITIES["sauna"][0]
                self.flash(t.MSG_TV_CM_SEEN.format(name=name), 180, "good")
            elif kind == "inspector":
                self.flash(t.MSG_INSPECTOR, 150)
            elif kind == "win":
                self._show_overlay("win")
            elif kind == "judging":
                result = self.game.judgments[amount]
                if result.get("selected"):  # 11 施設に選ばれた: 大きな紙ふぶき
                    self.celebrate(160)
                elif result["hats"] or result["awards"]:
                    self.celebrate(40 + 40 * result["hats"])
                if result["hats"] or result["awards"] or result.get("selected"):  # 受賞: まず大きくお祝い
                    self._show_overlay("trophy", result)
                if result["awards"]:  # 部門賞: どの賞で、何がほめられたか
                    self._show_overlay("awards", result)
                self._show_overlay("ceremony", result)
                if result.get("panel"):  # 審査員の協議
                    self._show_overlay("panel", result)
                if result.get("rivals"):  # 発表のあとに、ライバルとの比べ合い
                    self._show_overlay("rivals", result)
                if result.get("report"):  # さいごに、年間レポート（シェアできる）
                    self._show_overlay("report", result)
            elif kind == "rival":
                from sim import rivals
                spec = rivals.roster(self.game.location)[x]
                name = t.RIVALS[spec["key"]]
                role = t.ROLES.get(y, "") if amount == "poach" else ""
                if amount == "poach":  # 引き抜かれた: やめたときと同じく、止めて見せる
                    audio.play("error")
                    self._show_overlay("quit", {"role": y, "rival": name})
                else:
                    self.flash(t.RIVAL_NEWS[amount].format(name=name, role=role), 150)
            elif kind == "ending":
                self._show_overlay("ending", amount)
            elif kind == "finale":
                self._show_overlay("finale", amount)
            elif kind == "chapter":  # 5 回目の発表のあと: 第 2 章へ進むか（ハードは、もう始まっている）
                self._show_overlay("chapter", "started" if amount else "offer")
            elif kind == "pledge":  # 発表のあと: 来年の点を宣言するか
                self._show_overlay("pledge")
            elif kind == "unlock":
                self.flash(t.MSG_UNLOCKED.format(v=c.UNLOCK_RATING[amount], name=t.FACILITIES[amount][0]), 150, "good")

    def _show_overlay(self, kind, data=None):
        self._close_panels()
        self.manage.close()
        if self.overlay:
            self.overlay_queue.append((kind, data))
        else:
            self.overlay, self.overlay_data = kind, data

    def show_game_over(self):
        self.overlay_queue.clear()
        self.overlay = None
        self._show_overlay("over")

    # --- 描画 ---------------------------------------------------------
    def _sync_panel_side(self):
        """建てる枠がパネルに隠れないよう、枠が画面の下半分ならパネルを上に出す。"""
        tut = self.tutorial
        self.panel.force_top = self.focus.force_top = tut.panel_side(self) if tut is not None else None
        p = self.panel.place
        if not p:
            self.panel.prefer_top = None
            return
        y = self.game.place_y(p["side"], p["d"])
        sx, sy = self.to_screen(*self.iso.plan((p["x"] + p["w"] / 2) * c.CELL, (y + p["d"] / 2) * c.CELL))
        _, top, _, h = self._view_area()
        self.panel.prefer_top = sy > top + h / 2

    def draw(self):
        if self.show:
            self.show.update()
            return self.show.draw()
        self._sync_floor()
        self._sync_panel_side()
        if self.tutorial is not None:
            self.tutorial.update(self)
        if self.manage.is_open:
            showing = self.message and ui.frame_count < self.message_until
            self.manage.draw(self.message if showing else None, TOAST_KINDS[self.message_kind])
            self._draw_tutorial()
            return
        if self.watch:
            return self._draw_watch()
        if self.share_pending:
            self.share_pending = False
            self._share()
        self._draw_scene()
        isov.LABELS = []  # このフレームの札（増築・金額）。拡大のあとで等倍に描く
        self.extend_signs = []
        for f in (self._shown_floors() if not self.panel.place else ()):
            cost = self.game.extend_cost(f) if f == 0 or self.game.wings else None
            if cost is not None:
                isov.draw_extension(self.iso_at(f), self.game.width_of(f), self.game.extend_step(f),
                                    t.EXTEND_SIGN.format(cost=t.yen(cost)), self.small, f)
        if self.game.wings and not self.game.statue and not self.panel.place:
            isov.draw_statue_sign(self.isos[0], t.STATUE_SIGN, self.small)
        self._draw_steam()
        self._draw_guests()
        self._draw_scenery()
        self._draw_sparkles()
        self._draw_broken()
        self._draw_popups()
        if self.selected is not None and self.panel.room_id == self.selected:
            self._draw_selection(self.selected)
        self._draw_glow()
        ghost = self.panel.ghost()
        if ghost is not None:
            if not self.panel.place["kind"].startswith("decor:"):
                for f in self._shown_floors():
                    isov.draw_zone_hint(self.iso_at(f), self.game, f, self.panel.place["kind"])
            self._draw_spot_names()
            isov.draw_ghost(self.iso, *ghost)
            p = self.panel.place
            self._draw_flow(p["kind"], self.panel.empty[0], p["x"], p["side"], p["w"], p["d"])
        self._draw_focus_mark()
        self._draw_moving()
        if ghost is not None or self.moving is not None:  # 置けない場所の暗がりが、煙突にかからないように
            isov.chimneys(self.iso, self.game, self.floor)
        frame_labels, isov.LABELS = isov.LABELS, None
        self._present_world()  # ここまでがお店の絵。拡大して写す
        placed = []
        for fn, x, y, args in self.scene_labels + frame_labels:  # 字のある札は拡大せずに描く（にじまない）
            sx, sy = self.to_screen(x, y)
            if fn is isov._draw_sign_above:  # ここから先は、ふつうの札と同じにあつかう
                fn, sy = isov._draw_sign, sy - isov.SIGN_H
            if fn is isov._draw_extension_sign:  # 増築の札は、画面の外でもはしに見せる（右に続きがあるとわかる）
                half = self.small.text_width(args[0]) // 2 + 6
                right = self.screen_w
                if self.zoom_buttons and self.tutorial is None:  # 右はしのボタンの下に、もぐらないように
                    right = min(self._passport_button()[0], self._zoom_buttons()["in"][0]) * c.UI_SCALE - 4
                sx = max(half, min(right - half, sx))
                sy = max(c.HUD_H * c.UI_SCALE + 10, min(c.BAR_Y * c.UI_SCALE - 10, sy))
            placed.append([fn, round(sx), round(sy), args])
        for fn, sx, sy, args in _arrange_labels(placed):
            if fn is isov._draw_extension_sign:  # 札そのものを押しても増築できるように、出した場所を控える
                x, y, w, h = _label_rect(fn, sx, sy, args)
                self.extend_signs.append((args[3], (x - 4, y - 8, w + 8, h + 16)))  # 指で押せるように、少し広く
            fn(sx, sy, *args)
        self._draw_zoom_buttons()
        self._draw_banner()
        self._draw_debt_badge()
        self._draw_notice()
        self.panel.draw()
        self.focus.draw()
        self._draw_hud()
        self._draw_bar()
        self.scorecard.draw()
        self.ads.draw()
        self.statue.draw()
        self._draw_toast()
        if self.overlay:
            self._draw_overlay()
        else:
            self._draw_tutorial()
        if not self.overlay and not self.menu_open():
            self._check_full_house()
        self._draw_confetti()

    def _draw_steam(self):
        for f in self._shown_floors():
            isov.steam(self.iso_at(f), self.game, f)

    def _draw_scenery(self):
        for f in self._shown_floors():
            isov.scenery(self.iso_at(f), self.game, f)
        statuev.draw(self.isos[0], self.game.statue)

    def _draw_tutorial(self):
        if self.tutorial is not None and not self.overlay:
            self.tutorial.draw(self)

    # --- 拡大と、画面の点 ⇔ お店の絵の点 ------------------------------
    def _bounds(self, cols=None):
        """建物の範囲（お店の絵の実際の px）: 左・上・右・下。cols を渡すと、左からその列数ぶんだけ。"""
        if self.game.wings:  # 2 つの棟は、はじめから両方の端まで見せる
            cols = None
        iso, gw = self.isos[0], min(self.game.width if self.game.wings else self.game.full_width, cols or self.game.full_width)
        left, right = (iso.p(0, isov.GD) if len(self.isos) == 1 else self.isos[1].p(self.game.west_width, 0))[0] - 10, iso.p(gw, 0)[0] + 10
        roof = 24 if self.game.facade == "sento" else 0  # 銭湯の破風の上の看板
        top, bottom = iso.p(0, 0, isov.WALL_H + roof)[1] - 4, iso.p(max(gw, self.game.west_width) if self.game.wings else gw, isov.GD)[1] + 8
        return left, top, right, bottom

    def _view_area(self):
        """お店の絵を見せる範囲（HUD と操作バーのあいだ）: 左・上・幅・高さ（実際の px）。"""
        S = c.UI_SCALE
        return 0, c.HUD_H * S, self.screen_w, (c.BAR_Y - c.HUD_H) * S

    def fit_index(self):
        """建物が見せる範囲に収まる、いちばん大きな拡大の段階。"""
        left, top, right, bottom = self._bounds(c.VIEW_COLS)  # 広い建物は、左から VIEW_COLS 列が収まる大きさ。残りは指でなぞって見る
        _, _, w, h = self._view_area()
        fit = min(w / (right - left), h / (bottom - top)) * FIT_OVER  # 少しはみ出してよい（奥の壁の上と、手前の角）
        return max(i for i, z in enumerate(c.ZOOMS) if z <= max(1.0, fit))

    @property
    def zoom(self):
        if self.zoom_free is not None:
            return self.zoom_free
        return c.ZOOMS[self.fit_index() if self.zoom_index is None else self.zoom_index]

    def pinch(self, pid, scale, nx, ny):
        """2 本指で広げる・つまむ。指の真ん中にあった点が、指の真ん中にあり続けるように拡大する。"""
        if self.show or self.tutorial is not None:  # 研修のあいだは拡大しない（頼んだ場所が画面の外に出ないように）
            return
        mx, my = nx * self.screen_w, ny * c.SCREEN_H
        last = self.pinch_last
        jumped = last is not None and last[0] == pid and (
            not 1 / PINCH_JUMP <= scale / max(last[1], 1e-6) <= PINCH_JUMP
            or abs(mx - last[2]) > self.screen_w * 0.25 or abs(my - last[3]) > c.SCREEN_H * 0.25)
        self.pinch_last = (pid, scale, mx, my)
        if self.pinching is None or self.pinching[0] != pid or jumped:
            # 新しいピンチ。または 1 コマで急に飛んだ（指の取りちがえ）: いまの見え方を起点にやり直す。画面は飛ばない
            self.pinching = (pid, self.zoom / max(scale, 1e-6), self.to_world(mx, my))
        _, z0, (wx, wy) = self.pinching
        z = max(c.ZOOMS[0], min(c.ZOOMS[-1], z0 * scale))
        self.zoom_free = z
        ax, ay = self._anchor()
        left, top, right, bottom = self._bounds()
        self.center = (max(left, min(right, wx - (mx - ax) / z)), max(top, min(bottom, wy - (my - ay) / z)))

    def pinch_end(self):
        """指をはなした: いちばん近い段階を「いまの段階」にする（［＋］［－］がそこから動く）。"""
        self.pinch_last = None
        if self.pinching is None:
            return
        self.pinching = None
        z = self.zoom
        self.zoom_index = min(range(len(c.ZOOMS)), key=lambda i: abs(c.ZOOMS[i] - z))

    def _focus_point(self):
        if self.center is not None:
            return self.center
        left, top, right, bottom = self._bounds(c.VIEW_COLS if self.zoom_index is None else None)
        return (left + right) / 2, (top + bottom) / 2

    def _anchor(self):
        x, y, w, h = self._view_area()
        return x + w / 2, y + h / 2

    def to_world(self, sx, sy):
        """画面の点 → お店の絵の点（拡大する前の座標）。"""
        z, (cx, cy), (ax, ay) = self.zoom, self._focus_point(), self._anchor()
        return cx + (sx - ax) / z, cy + (sy - ay) / z

    def to_screen(self, wx, wy):
        """お店の絵の点 → 画面の点。"""
        z, (cx, cy), (ax, ay) = self.zoom, self._focus_point(), self._anchor()
        return ax + (wx - cx) * z, ay + (wy - cy) * z

    def pan(self, dx, dy):
        """指でなぞって、見るところを動かす（画面の px）。建物から離れすぎない。
        建てる一覧の上なら一覧をすべらせ、建てる枠の上からなら枠を動かす。"""
        if self.drag_mode == "strip":
            return self.panel.scroll_by(dx / c.UI_SCALE)
        if self.drag_mode == "ghost":
            gx, gy, grab = self.drag_ghost
            gx, gy = gx + dx, gy + dy
            self.drag_ghost = (gx, gy, grab)
            self._touch_wing(*self.to_world(gx, gy))
            cell = self._cell_at(*self.to_world(gx, gy))
            if cell:
                self.panel.move_place(cell[0], self._zone_of(cell[1]), grab)
            return
        z = self.zoom
        cx, cy = self._focus_point()
        left, top, right, bottom = self._bounds()
        self.center = (max(left, min(right, cx - dx / z)), max(top, min(bottom, cy - dy / z)))

    def can_pan(self, sx, sy):
        """そこからなぞれるか。研修のあいだは、建てる枠と建てる一覧だけ（画面は動かさない）。"""
        if self.show:
            return False
        ok = self._can_drag(sx, sy)
        if ok and self.tutorial is not None and not self.tutorial.allows_drag(self.drag_mode):
            return False
        return ok

    def _can_drag(self, sx, sy):
        """そこからなぞって絵を動かせるか: お店の絵の上で、パネルや知らせを開いていないとき。"""
        S = c.UI_SCALE
        self.drag_mode = "pan"
        if self.watch:  # 眺めるモード: 帯もボタンもないので、どこからでも
            return True
        self._sync_panel_side()
        if self.panel.strip_open() and not self.panel.place and not self.panel.look \
                and hit(self.panel._pick_area(), sx // S, sy // S):
            self.drag_mode = "strip"  # 建てる一覧をすべらせる
            return True
        if self.overlay or self.manage.is_open or not c.HUD_H * S <= sy < c.BAR_Y * S:
            return False
        p = self.panel.place
        if p and not hit(self.panel.rect(), sx // S, sy // S):
            wing = self.floor
            self._touch_wing(*self.to_world(sx, sy))
            if self.floor != wing:  # もう片方の棟をなぞった: 枠はそのまま、絵を動かす
                self.floor = wing
                self.panel.empty = (wing,) + tuple(self.panel.empty[1:])
                return True
            cell = self._cell_at(*self.to_world(sx, sy))
            if cell and p["x"] - 1 <= cell[0] <= p["x"] + p["w"] and self._zone_of(cell[1]) == p["side"]:
                self.drag_mode = "ghost"  # 枠をつまんで動かす
                self.drag_ghost = (sx, sy, max(0, min(p["w"] - 1, cell[0] - p["x"])))
                return True
        if self.panel.is_open and hit(self.panel.rect(), sx // S, sy // S):
            return False
        return not (self.focus.is_open and hit(self.focus.rect(), sx // S, sy // S))

    # --- 長押しで部屋を動かす --------------------------------------------
    def _room_at_screen(self, sx, sy):
        if not self.can_pan(sx, sy):
            return None
        self._touch_wing(*self.to_world(sx, sy))
        cell = self._cell_at(*self.to_world(sx, sy))
        return self.game.room_at(self.floor, *cell) if cell else None

    def begin_move(self, sx, sy):
        """長押し: 指の下の部屋を持ち上げる。持ち上げたら True。"""
        if self.tutorial is not None or self.watch:  # 研修・眺めるモードのあいだは持ち上げない
            return False
        room = self._room_at_screen(sx, sy)
        if room is None:
            return False
        if fa.landmark(room["kind"]):  # 名物設備は、建てた場所から動かせない
            self.flash(t.MSG_LANDMARK_FIXED)
            return False
        self._close_panels()
        side = room_side(room)
        self.moving = {"id": room["id"], "x": room["x"], "side": side, "ok": False}
        self.flash(t.MSG_MOVE_HINT.format(cost=t.yen(self.game.move_cost(room["id"]))), 120)
        return True

    def open_hire(self, role):
        """その役職をやとう画面へ: 応募者がいればえらぶ画面、いなければスタッフの一覧（求人広告のボタンがある）。"""
        self._go_fix(("tab", "スタッフ"))
        if self.manage.is_open and not self.game.staff[role] and self.game.can_recruit(role) and self.game.applicants(role):
            self.manage.pick = role

    def open_cleaner(self):
        """清掃スタッフの画面へ（オート修繕の切りかえがある）。いなければ、やとう画面へ。"""
        self.open_hire("clean")
        if self.manage.is_open and self.game.staff["clean"]:
            self.manage.person = "clean"

    def open_sameshi(self):
        """サ飯の画面へ（食事処のパネル・『サ飯の開発』のカードから）。"""
        self._close_panels()
        self.manage.open_sameshi()

    def start_move(self, room_id):
        """部屋のパネルの「場所を動かす」: 持ち上げておく。次に画面をなぞると動き、指をはなすと決まる。"""
        room = self.game.room(room_id)
        if room is None:
            return
        if fa.landmark(room["kind"]):  # 名物設備は、建てた場所から動かせない
            return self.flash(t.MSG_LANDMARK_FIXED)
        self._close_panels()
        self.moving = {"id": room_id, "x": room["x"], "side": room_side(room), "ok": False}
        self.flash(t.MSG_MOVE_ARMED.format(cost=t.yen(self.game.move_cost(room_id))), 180)

    def drag_move(self, sx, sy):
        """持ち上げた部屋を、指の下へ（大きさはそのまま。左右と、上か下か）。"""
        m, g = self.moving, self.game
        room = g.room(m["id"])
        cell = self._cell_at(*self.to_world(sx, sy))
        if room is None or cell is None:
            return
        side = "full" if m["side"] == "full" else (self._zone_of(cell[1]) or m["side"])  # 更衣室は左右にだけ動く
        m["x"] = max(0, min(g.width_of(room["floor"]) - room["w"], cell[0] - room["w"] // 2))
        m["side"] = side
        m["ok"] = g.can_move(m["id"], m["x"], side)

    def end_move(self):
        """指をはなした: 置けるなら動かす。"""
        m, g, self.moving = self.moving, self.game, None
        if m is None:
            return
        room = g.room(m["id"])
        if room is None or (room["x"] == m["x"] and room_side(room) == m["side"]):
            return  # 動かしていない
        cost = g.move_cost(m["id"])
        if not m["ok"]:
            self.flash(t.MSG_MOVE_BLOCKED)
        elif g.funds < cost:
            self.flash(t.MSG_NO_FUNDS)
        elif g.move_room(m["id"], m["x"], m["side"]):
            self.flash(t.MSG_MOVED.format(cost=t.yen(cost)) if cost else t.MSG_MOVED_FREE)

    def _draw_moving(self):
        m = self.moving
        room = self.game.room(m["id"]) if m else None
        if room is None:
            return
        y = self.game.place_y(m["side"], room["d"])
        isov.draw_zone_hint(self.iso, self.game, self.floor, room["kind"], room["id"])
        self._draw_spot_names()
        isov.draw_ghost(self.iso, m["x"], y, room["w"], room["d"], m["ok"])
        self._draw_flow(room["kind"], room["floor"], m["x"], m["side"], room["w"], room["d"], room["id"])

    def _draw_spot_names(self):
        """建てる・動かすあいだ、地形（ボイラー室・川・森）に名前の札を出す。置けないわけがわかるように。"""
        if self.floor != 0:
            return
        for art, side, x0, x1 in self.game.spots():
            if x1 > x0:
                top, bottom = c.ZONES[side]
                isov._sign(self.iso, (x0 + x1) / 2 * c.CELL, (top + bottom) / 2 * c.CELL, 18, t.SPOTS[art],
                           self.small, "text", "line")

    def _draw_flow(self, kind, floor, x, side, w, d, ignore=None):
        """建てる・動かす枠に、動線の目安を出す: 相手（サウナ・水風呂）から歩くマスの札と、遠いときは道すじの点線。

        下がらない距離は緑、少し下がるあいだは金、口コミで「遠い」と言われる距離は赤。
        """
        found = self.game.flow_preview(kind, floor, x, w, ignore)
        if found is None:
            return
        fac, cells, factor = found
        level = 0 if factor >= 1.0 else (1 if factor >= c.FLOW_COMPLAINT else 2)
        col = ("lime", "gold", "red")[level]
        if level and fac.floor == floor == self.floor:
            half = c.SPRITE / 2
            isov.draw_flow_path(self.iso, fac.door_x + half, fac.side, (x + w / 2) * c.CELL, side, col)
        text = t.FLOW_TAGS[level].format(n=round(cells))
        sx, sy = self.iso.plan((x + w / 2) * c.CELL, self.game.place_y(side, d) * c.CELL, 30)
        isov.label(_draw_flow_tag, sx, sy, text, self.small, "text" if col == "red" else "line", col)

    def change_zoom(self, step):
        self.zoom_free = None
        i = self.fit_index() if self.zoom_index is None else self.zoom_index
        self.zoom_index = max(0, min(len(c.ZOOMS) - 1, i + step))
        if c.ZOOMS[self.zoom_index] <= 1.0:  # いちばん小さくしたら、建物の真ん中にもどす
            self.center = None

    def reset_zoom(self):
        """拡大と見る場所を、はじめ（建物が画面に収まる大きさ・建物の真ん中）にもどす。"""
        self.zoom_free = self.zoom_index = self.center = None
        self.pinching = self.pinch_last = None

    def zoom_changed(self):
        """はじめの見え方から、拡大か見る場所を変えているか。"""
        return self.zoom_free is not None or self.zoom_index is not None or self.center is not None

    def _zoom_buttons(self):
        """右はしの［＋］［－］［もどす］［客］（部品の座標）。"""
        x = self.lay.ox + c.CORE_W - 19
        return {"in": (x, c.HUD_H + 4, 16, 16), "out": (x, c.HUD_H + 22, 16, 16), "reset": (x, c.HUD_H + 40, 16, 16),
                "guests": (x, c.HUD_H + 58, 16, 16)}  # いちばん下は、客をうすくする切り替え

    def _passport_button(self):
        """［客］の下の、旅券（部品の座標）。"""
        return self.lay.ox + c.CORE_W - 20, c.HUD_H + 77, 18, 23

    def _window(self):
        """お店の絵のうち、このフレームに描く左はし。画面より広い店（2 つの棟）では、見ているところに合わせて動く。"""
        left, _, right, _ = self._bounds()
        W = self.screen_w
        if left >= 0 and right <= W:
            return 0
        x = max(-(W // 2), min(W // 2, round(self._focus_point()[0] - W / 2)))
        return x // 2 * 2  # 市松の網かけが、動かすたびにちらつかないように偶数で

    def _present_world(self):
        """描いたお店の絵を、拡大して見せる範囲に写す。"""
        W, H = self.screen_w, c.SCREEN_H
        pyxel.camera()
        self.world_img = self.world_img or pyxel.Image(W, H)
        self.world_img.blt(0, 0, pyxel.screen, 0, 0, W, H)
        z, (cx, cy), (ax, ay) = self.zoom, self._focus_point(), self._anchor()
        pyxel.cls(isov.C["ui4"])
        if self.bg_img is not None:  # 背景は拡大しない（横にずらしても切れない）
            dy = self._bg_shift()
            if dy:  # 湖の桟橋: 桟橋の先が湖に入るように、背景をたてにずらす。あいたところは空と草地の色でうめる
                pyxel.rect(0, 0, W, max(0, dy), isov.C["sky1"])
                pyxel.rect(0, H + min(0, dy), W, max(0, -dy), isov.C[self.bg_ground])
            pyxel.blt(0, dy, self.bg_img, 0, 0, W, H)
        # blt の拡大は写す範囲の真ん中が基準: 画面 = (W/2, H/2) + (絵 - (W/2, H/2)) × z + (tx, ty)
        tx = ax - W / 2 - (cx - self.view_x - W / 2) * z
        ty = ay - H / 2 - (cy - H / 2) * z
        pyxel.blt(round(tx), round(ty), self.world_img, 0, 0, W, H, WORLD_KEY, scale=z)

    def _bg_lake(self):
        """湖の桟橋がある店の、背景の湖のたての幅（いまの拡大に合わせる。拡大は 0.25 きざみに丸める）。なければ None。"""
        lake = isov.pier_lake(self.iso, self.game) if self.floor == 0 else None
        return None if lake is None else round(lake[1] * max(1.0, round(self.zoom * 4) / 4))

    def _bg_shift(self):
        """背景をたてにずらす量（実際の px）。湖の手前の岸が、桟橋の先のすこし手前に来るように。"""
        h = self._bg_lake()
        if h is None:
            return 0
        mid = self.iso.p(0, 0)[0]
        target = self.to_screen(mid, isov.pier_lake(self.iso, self.game)[0])[1]
        return round(target - (isov.BG_SHORE + h))

    def _draw_zoom_buttons(self):
        if not self.zoom_buttons or self.tutorial is not None:  # 研修のあいだは出さない（押せない）
            return
        b = self._zoom_buttons()
        i = self.fit_index() if self.zoom_index is None else self.zoom_index
        uikit.button(b["in"], "+", self.font.font, "normal" if i < len(c.ZOOMS) - 1 else "disabled")
        uikit.button(b["out"], "-", self.font.font, "normal" if i > 0 else "disabled")
        style = "normal" if self.zoom_changed() else "disabled"
        uikit.button(b["reset"], "", self.font.font, style)
        # もどすの印: 四すみのかぎ（全体を画面に収める）
        col = uikit.C[uikit.STYLES[style][3]]
        x, y = b["reset"][0] * c.UI_SCALE + 9, b["reset"][1] * c.UI_SCALE + 8
        for cx, cy, dx, dy in ((x, y, 1, 1), (x + 13, y, -1, 1), (x, y + 13, 1, -1), (x + 13, y + 13, -1, -1)):
            pyxel.rect(min(cx, cx + dx * 4), cy if dy > 0 else cy - 1, 5, 2, col)
            pyxel.rect(cx if dx > 0 else cx - 1, min(cy, cy + dy * 4), 2, 5, col)
        # 客の切り替え: 人の印。うすくしている間は、ボタンを明るくして印を市松に
        uikit.button(b["guests"], "", self.font.font, "tab_on" if self.guests_hidden else "normal")
        col = uikit.C[uikit.STYLES["tab_on" if self.guests_hidden else "normal"][3]]
        x, y = b["guests"][0] * c.UI_SCALE + 16, b["guests"][1] * c.UI_SCALE + 7
        if self.guests_hidden:
            pyxel.dither(0.5)
        pyxel.rect(x - 3, y, 6, 6, col)        # 頭
        pyxel.rect(x - 5, y + 7, 10, 10, col)  # 体
        pyxel.dither(1.0)
        x, y, w, h = self._passport_button()
        small_book(x * c.UI_SCALE + 3, y * c.UI_SCALE + 3, 30, 40, self.hats_ready)

    def start_tutorial(self, index=0, replay=False):
        self.tutorial = tutorialv.Tutorial(self, index, replay)

    def tutorial_reset(self, keep_focus=False, keep_manage=False, show=None):
        """研修の章の始まり: 画面をはじめの見え方にもどす（1 階・拡大なし・パネルやメニューは閉じる）。
        show に部屋を渡すと、その部屋が画面に入るように寄せる（広い店で、はじめの見え方に入らないとき）。"""
        self.reset_zoom()
        self.floor = 0
        self.guests_hidden = False
        self.moving = None
        self.selected = None
        self.panel.close()
        if not keep_focus:
            self.focus.close()
        if not keep_manage:
            self.manage.close()
        self.scorecard.close()
        self.ads.close()
        self.statue.close()
        if show is not None:
            self._bring_into_view(isov.room_rect(show))

    def _bring_into_view(self, area):
        """平面図の範囲（px）のまん中が、画面のはしに寄りすぎ・画面の外なら、そこへ寄せる。"""
        x0, y0, x1, y1 = area
        wx, wy = self.iso.plan((x0 + x1) / 2, (y0 + y1) / 2, 12)
        sx, sy = self.to_screen(wx, wy)
        _, top, w, h = self._view_area()
        if not (40 <= sx <= w - 40 and top + 30 <= sy <= top + h - 30):
            left, up, right, down = self._bounds()
            self.center = (max(left, min(right, wx)), max(up, min(down, wy)))

    def select_nearest_guest(self, sx, sy):
        """研修: タップした点にいちばん近いお客さんをえらぶ（部屋の中の人も。遠くてもえらぶ）。"""
        wx, wy = self.to_world(sx, sy)

        def far(cu):
            gx, gy = self.iso_at(cu.floor).plan(*isov.feet(cu), isov.customer_pose(cu)[1])
            return (gx - wx) ** 2 + (gy - 10 - wy) ** 2
        best = min(self._visible_guests(), key=far, default=None)
        if best is not None:
            self.focus.select(best)
            self.selected = None

    def open_room(self, room_id):
        """部屋のパネルを開く（研修と、客のカードの「…をひらく」から）。"""
        self.focus.close()
        self.selected = room_id
        self.panel.open_room(room_id)

    def _sparkle(self, px, py, floor):
        """ととのった瞬間: その人のまわりに、きらめきが立ちのぼる（お店の絵の座標）。"""
        import random
        rng = random.Random(ui.frame_count + int(px))
        for _ in range(10):
            self.sparkles.append([px + rng.uniform(-8, 8), py + rng.uniform(-6, 6), rng.uniform(8, 22),
                                  rng.randrange(30, 55), floor])
        self.sparkles = self.sparkles[-120:]

    def _draw_sparkles(self):
        for s in self.sparkles:
            s[2] += 0.5   # 上へ
            s[3] -= 1
            if not self._shown(s[4]):
                continue
            sx, sy = self.iso_at(s[4]).plan(s[0], s[1], s[2])
            col = isov.C["gold" if s[3] % 6 < 3 else "towel0"]
            pyxel.pset(sx, sy, col)
            if s[3] % 8 < 4:  # 十字にまたたく
                pyxel.pset(sx - 1, sy, col)
                pyxel.pset(sx + 1, sy, col)
                pyxel.pset(sx, sy - 1, col)
                pyxel.pset(sx, sy + 1, col)
        self.sparkles = [s for s in self.sparkles if s[3] > 0]

    def celebrate(self, n=60):
        """紙ふぶきを降らせる（受賞・実績・イベント・満員御礼）。"""
        import random
        rng = random.Random(ui.frame_count)
        cols = ("gold", "pink", "lime", "water2", "text", "fire1")
        for _ in range(n):
            self.confetti.append([rng.uniform(0, self.screen_w), rng.uniform(-60, 0), rng.uniform(-0.6, 0.6),
                                  rng.uniform(1.2, 2.6), isov.C[rng.choice(cols)], rng.randrange(90, 150)])
        self.confetti = self.confetti[-240:]

    def _burst(self, room_id, n=24):
        """部屋の上に小さな紙ふぶき（建てた・広げたとき）。"""
        import random
        room = self.game.room(room_id)
        if room is None or not self._shown(room["floor"]):
            return
        self._burst_at(isov.room_rect(room), n, room["floor"])

    def _burst_at(self, area, n=24, floor=None):
        """平面図の範囲（px）の上に、小さな紙ふぶき。"""
        import random
        x0, y0, x1, y1 = area
        sx, sy = self.to_screen(*self.iso_at(self.floor if floor is None else floor).plan((x0 + x1) / 2, (y0 + y1) / 2))
        rng = random.Random(ui.frame_count + int(x0))
        cols = ("gold", "pink", "lime", "water2", "text")
        for _ in range(n):
            self.confetti.append([sx + rng.uniform(-20, 20), sy - rng.uniform(20, 40), rng.uniform(-1.0, 1.0),
                                  rng.uniform(0.6, 1.6), isov.C[rng.choice(cols)], rng.randrange(30, 50)])

    def _draw_glow(self):
        """建てた・広げた部屋（建物を広げた列・できた 2 階）のふちを、金色で数回光らせる（お店の絵の上）。"""
        if self.glow is None:
            return
        self.glow["left"] -= 1
        if "area" in self.glow:  # 広げた列・2 階ぜんぶ
            area, floor = self.glow["area"], self.glow["floor"]
        else:
            room = self.game.room(self.glow["id"])
            area, floor = (isov.room_rect(room), room["floor"]) if room is not None else (None, None)
        if self.glow["left"] <= 0 or area is None:
            self.glow = None
            return
        if not self._shown(floor) or (self.glow["left"] // 6) % 2:
            return
        x0, y0, x1, y1 = area
        iso = self.iso_at(floor)
        corners = [iso.plan(x0, y0), iso.plan(x1, y0), iso.plan(x1, y1), iso.plan(x0, y1)]
        col = isov.C["gold"]
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            for d in (0, 1, 2):
                pyxel.line(a[0], a[1] + d, b[0], b[1] + d, col)

    def _draw_confetti(self):
        f = ui.frame_count
        for p in self.confetti:
            p[0] += p[2] + math.sin((f + p[5]) / 7) * 0.8
            p[1] += p[3]
            p[5] -= 1
            w = 3 if (f + p[5]) // 4 % 2 else 2  # ひらひら
            pyxel.rect(p[0], p[1], w, 5 - w, p[4])
        self.confetti = [p for p in self.confetti if p[5] > 0 and p[1] < c.SCREEN_H]

    def _check_full_house(self):
        """席の 8 割が埋まったら「満員御礼」（月に 1 回）。"""
        g = self.game
        if g.month == self.full_month or g.month < 1:
            return
        seats = sum(f.capacity for f in g.world.facilities if not f.building and f.group not in ("reception", "locker", "wash"))
        used = sum(f.used for f in g.world.facilities if f.group not in ("reception", "locker", "wash"))
        if seats >= 8 and used >= seats * 0.8:  # 入れかわりがあるので、8 割で「満員」
            self.full_month = g.month
            self.flash(t.MSG_FULL_HOUSE, 150, "good")
            self.celebrate(50)

    # --- 眺めるモード（7-234）: UI を消して、店の写しの中で客だけが動く。撮影もここ ------------
    def _watch_buttons(self):
        """眺めるモードのボタン: 上の段に もどる・とめる・撮る、下の段に うつすものの切りかえ（text_ja.PHOTO_OPTIONS の順）。"""
        ox, y = self.lay.ox, 1  # 上のはし（下には帯が出るので）
        b = {"back": (ox + 2, y, 40, c.BAR_H), "still": (ox + c.CORE_W - 112, y, 46, c.BAR_H), "shoot": (ox + c.CORE_W - 62, y, 60, c.BAR_H)}
        b.update({key: (ox + 2 + i * 51, y + c.BAR_H + 2, 48, c.BAR_H) for i, key in enumerate(t.PHOTO_OPTIONS)})
        return b

    def _tap_watch_option(self, key):
        """とめる・撮る・うつすものの切りかえ。帯と客は眺めているあいだだけ、時計・日付・ロゴは覚えておく。"""
        if key == "shoot":  # 見えているまま写真にする（ボタンは写さない）
            self.watch["shoot"] = True
        elif key in self.watch:  # still / banner / guests
            self.watch[key] = not self.watch[key]
        else:
            import device
            setattr(device, key + "_on", not getattr(device, key + "_on"))
            self.manage.sound_changed = True  # app.py が設定を残す

    def start_watch(self):
        import device
        self.watch = {"game": self.game.watch_copy(), "menu": WATCH_MENU_FRAMES, "still": False, "banner": False, "guests": True, "shoot": False}
        self.sparkles = []
        self.flash(t.MSG_WATCH, 120)  # 店の画面の知らせは、ここで消える
        device.hold_awake(True)

    def stop_watch(self):
        """写しを捨てて、店の画面にもどる。"""
        import device
        self.watch = None
        self.sparkles = []
        device.hold_awake(False)

    def step_watch(self):
        """毎フレーム: 写しを ×1 の速さで進める。「とめる」のあいだは、構図を決められるように、客も止めてボタンも出したままにする。"""
        if self.watch["still"]:
            return
        g = self.watch["game"]
        self.watch["menu"] = max(0, self.watch["menu"] - 1)
        g.watch_step()
        for kind, x, y, _ in g.events:
            if kind == "totonou":  # 札は出さず、きらめきだけ
                floor = 1 if any(cu.floor == 1 and abs(cu.x - x) < 1 and abs(cu.y - y) < 1 for cu in g.customers) else 0
                self._sparkle(x + 4, y + 4, floor)

    def _draw_watch(self):
        real, self.game = self.game, self.watch["game"]  # 描くあいだだけ、写しの店を見る
        people = self.watch["guests"]
        hidden = None if people else _empty_shop(self.game)
        try:
            self._draw_scene()
            isov.LABELS = []
            self._draw_steam()
            self._draw_guests(solid=True)
            self._draw_scenery()
            if people:
                self._draw_sparkles()
            isov.LABELS = None
            self._present_world()
            for fn, x, y, args in self.scene_labels:  # 温度などの札は消す。店の看板とのれんの字は、建物の一部なので残す
                if fn not in (isov._draw_sign, isov._draw_sign_above):
                    sx, sy = self.to_screen(x, y)
                    fn(round(sx), round(sy), *args)
        finally:
            if hidden:
                hidden()
            self.game = real
        self._draw_watch_extras()
        self._draw_toast()
        if self.watch["menu"]:
            self._draw_watch_buttons()

    def _draw_watch_extras(self):
        """店の絵にのせるもの（帯・時計・日付・ロゴ）を描き、「撮る」が押されていれば、ボタンを描く前のこの絵を写真にする。

        ボタンが出ているあいだ、ロゴはその下へよける（写真では、すみに写す）。
        """
        import device
        mode = self.watch
        name = isov.store_name(self.game)
        if mode["banner"]:
            sharev.draw_banner(self.game, name, self.font, self.screen_w)
        if device.clock_on or device.date_on:
            self._draw_clock(*device.clock(), clock=device.clock_on, date=device.date_on, bottom=c.BAR_Y - 12 if mode["banner"] else c.CORE_H)
        if device.logo_on:
            w, _ = titlev.logo_size(PHOTO_LOGO_DOT)
            y = 80 if mode["menu"] and not mode["shoot"] else 20
            titlev.edged_logo(self.screen_w - w - 20, y, PHOTO_LOGO_DOT, ui.col(c.WHITE), ui.col(c.BLACK))
        if mode["shoot"]:
            mode["shoot"] = False
            outcome = device.share(sharev.capture_png(), sharev.share_text(self.game, name))
            self.flash({"shared": t.MSG_SHARED, "saved": t.MSG_SHARE_SAVED}.get(outcome, t.MSG_SHARE_FAILED))

    def _draw_watch_buttons(self):
        import device
        b, w = self._watch_buttons(), self.watch
        self._button(b["back"], t.PHOTO_BACK)
        self._button(b["still"], t.WATCH_STILL[0 if w["still"] else 1])
        self._button(b["shoot"], t.PHOTO_SHOOT, "primary")
        for key, labels in t.PHOTO_OPTIONS.items():
            on = w[key] if key in w else getattr(device, key + "_on")
            self._button(b[key], labels[0 if on else 1])
        x = b["back"][0] + b["back"][2] + 4
        ui.rect(x, b["back"][1] + 1, self.font.text_width(t.PHOTO_HINT) + 8, c.BAR_H - 2, c.BLACK)
        self._text(x + 4, b["back"][1] + 3, t.PHOTO_HINT, c.WHITE)

    def _draw_clock(self, year, month, day, week, hour, minute, clock=True, date=False, bottom=c.CORE_H):
        """いまの時刻（24 時間）と日付を、左下のすみに大きめのドットの数字で（店は右下へのびるので、左下は客と重ならない）。bottom: 絵の下のはし（帯があれば、その上）。昼でも夜でも読めるように、黒くふちどる。日付と曜日は、その上に小さく。"""
        if date:
            text = t.WATCH_TODAY.format(y=year, m=month, d=day, w=t.WATCH_WEEK[week])
            x, y = 10, bottom - 10 - (5 * CLOCK_DOT + 14 if clock else 11)
            for dx, dy in ((-0.5, 0), (0.5, 0), (0, -0.5), (0, 0.5)):  # 画面の 1 ドットぶん。太いと字がつぶれる
                self._text(x + dx, y + dy, text, c.BLACK)
            self._text(x, y, text, c.WHITE)
        if not clock:
            return
        text = f"{hour:02d}:{minute:02d}"
        x, y = 10, bottom - 5 * CLOCK_DOT - 10
        dots = []
        for ch in text:
            dots += [(x + i * CLOCK_DOT, y + j * CLOCK_DOT) for j, row in enumerate(CLOCK_FONT[ch]) for i, on in enumerate(row) if on == "#"]
            x += (len(CLOCK_FONT[ch][0]) + 1) * CLOCK_DOT
        for dx, dy in dots:
            ui.rect(dx - 1, dy - 1, CLOCK_DOT + 2, CLOCK_DOT + 2, c.BLACK)
        for dx, dy in dots:
            ui.rect(dx, dy, CLOCK_DOT, CLOCK_DOT, c.WHITE)

    def _share(self):
        """お店の絵（客も）に店名と成績の帯をのせて画像にし、文といっしょにシェアする。描き直しはこのあと。"""
        import device
        g = self.game
        self._draw_scene()
        self._draw_steam()
        self._draw_guests(solid=True)
        self._draw_scenery()
        keep = (self.zoom_free, self.center)
        self.zoom_free, self.center = 1.0, None  # シェアの絵は等倍・建物を真ん中に。背景も敷く
        self._present_world()
        for fn, x, y, args in self.scene_labels:
            sx, sy = self.to_screen(x, y)
            fn(round(sx), round(sy), *args)
        self.zoom_free, self.center = keep
        name = isov.store_name(g)
        sharev.draw_banner(g, name, self.font, self.screen_w)
        result = device.share(sharev.capture_png(), sharev.share_text(g, name))
        self.flash({"shared": t.MSG_SHARED, "saved": t.MSG_SHARE_SAVED}.get(result, t.MSG_SHARE_FAILED))

    def _text(self, x, y, s, col):
        ui.text(x, y, s, col, self.font)

    # --- 店の絵（実際の画面の解像度）------------------------------------
    def _draw_scene(self):
        g = self.game
        staff = (g.staff["front"] is not None, g.staff["aufguss"] is not None)
        rooms = tuple(tuple(sorted(r.items())) for r in g.rooms)
        winter = g.season == 3 and g.stage.get("outdoor")  # 山あいの冬は雪景色
        key = (rooms, g.has_2f, g.location, (g.lot_width, g.west_width) if g.wings else self.floor, g.sauna_temp, g.water_temp, g.bath_temp, tuple(sorted(g.water_temps.items())), staff,
               tuple(sorted(g.brand.items())), winter, tuple(g.items), tuple(g.shikishi), g.finale, tuple(g.works),
               tuple(sorted((k, tuple(sorted(v.items()))) for k, v in g.styles.items())),
               self.panel.preview() or (g.theme, g.facade), tuple(tuple(sorted(d.items())) for d in g.decor))
        if self.iso.gw != g.full_width:  # 増築したら、建物が画面の真ん中に来るように描き直す
            self._project()
            self.scene_key = None
        lake_h = self._bg_lake()
        bg_key = (g.location, bool(winter), self.iso.w, self.iso.ox, lake_h)
        if bg_key != self.bg_key or self.bg_img is None:  # 背景は別の絵にして、拡大せずに画面いっぱいに敷く
            lake = None if lake_h is None else (isov.BG_SHORE + lake_h, lake_h)
            self.bg_ground = isov.background(self.iso, g.location, c.SCREEN_H, winter, lake)
            self.bg_img = self.bg_img or pyxel.Image(self.screen_w, c.SCREEN_H)
            self.bg_img.blt(0, 0, pyxel.screen, 0, 0, self.screen_w, c.SCREEN_H)
            self.bg_key = bg_key
        if key != self.scene_key or self.scene is None:
            isov.LABELS = []
            W, H = self.iso.w, c.SCREEN_H
            if not g.wings:
                isov.draw_shop(self.isos, g, self.floor, self.small, self.panel.preview(), clear=WORLD_KEY)
                self.scene_labels = isov.LABELS
                self.scene = self.scene or pyxel.Image(W, H)
                self.scene.blt(0, 0, pyxel.screen, 0, 0, W, H)
            else:  # 画面より広くなる店: 左半分と右半分に分けて描いて、画面 2 つぶんの絵にする
                self.scene = self.scene or pyxel.Image(W * 2, H)
                for k in (0, 1):
                    isov.LABELS = []
                    pyxel.camera(k * W - W // 2, 0)
                    isov.draw_shop(self.isos, g, self.floor, self.small, self.panel.preview(), clear=WORLD_KEY)
                    self.scene.blt(k * W, 0, pyxel.screen, 0, 0, W, H)
                self.scene_labels = isov.LABELS
            isov.LABELS = None
            self.scene_key = key
            drawn = not g.wings
        else:
            drawn = False
        self.view_x = self._window() if g.wings else 0
        pyxel.camera(self.view_x, 0)  # このあと _present_world までは、お店の絵の座標のまま描ける
        if not drawn:
            pyxel.blt(self.view_x, 0, self.scene, self.view_x + (self.iso.w // 2 if g.wings else 0), 0, self.iso.w, c.SCREEN_H)

    def _draw_broken(self):
        """故障や改装の工事で使えない部屋に札を出す。"""
        for fac in self.game.world.facilities:
            if not fac.broken or not self._shown(fac.floor):
                continue
            x0, y0, x1, y1 = isov.room_rect(fac)
            sx, sy = self.iso_at(fac.floor).plan((x0 + x1) / 2, (y0 + y1) / 2, 30)
            label = t.RENEWING if fac.renewing else t.BROKEN
            if fac.building:
                label = t.WORK_LEFT.format(n=math.ceil(fac.broken / c.TICKS_PER_MONTH))
            tw = self.small.text_width(label)
            if (pyxel.frame_count // 20) % 2:
                pyxel.rect(sx - tw // 2 - 3, sy, tw + 6, 12, isov.C["ui2" if fac.renewing else "red"])
                pyxel.text(sx - tw // 2, sy + 1, label, c.WHITE, self.small)

    def _guests_here(self):
        return [cu for cu in self.game.customers if self._shown(cu.floor) and cu.x > 0]

    def _visible_guests(self):
        """描くお客さん。人が重なってごちゃごちゃしないように、見た目だけ間引く（数や動きは変えない）。

        - 行列は先頭の QUEUE_SHOWN 人だけ描き、残りは「待ち n」の札にまとめる
        - 廊下を歩く人は、同じ場所（CROWD_CELL px ごと）に 1 人まで（等速は 2 人まで）
        部屋の席にいる人は、席が決まっていて重ならないので、みんな描く。
        """
        fast = c.SPEEDS[self.speed_index] >= 2
        hidden = set()
        for fac in self.game.world.facilities:
            if not self._shown(fac.floor) or len(fac.queue) <= QUEUE_SHOWN:
                continue
            hidden.update(id(cu) for cu in fac.queue[QUEUE_SHOWN:])
            head = fac.queue[0]
            sx, sy = self.iso_at(head.floor).plan(*isov.feet(head))
            isov.label(isov._draw_sign, sx, sy - 36, t.QUEUE_BADGE.format(n=len(fac.queue)), self.small, "text", "accent0")
        queued = {id(cu) for fac in self.game.world.facilities for cu in fac.queue}
        shown, cells = [], {}
        for cu in self._guests_here():
            if id(cu) in hidden or (self.floor == 0 and isov.behind_hall(self.game, *isov.feet(cu))):
                continue  # 行列の後ろの人と、名物の部屋の高い壁のかげの人は描かない
            seated = cu.lot is not None and not cu.path
            if not seated and id(cu) not in queued and cu is not self.focus.customer:
                key = (cu.floor, int(cu.x // CROWD_CELL), int(cu.y // 6))
                cells[key] = cells.get(key, 0) + 1
                if cells[key] > (1 if fast else 2):
                    continue
            shown.append(cu)
        return shown

    def arranging(self):
        """建てる・動かす作業の最中か（建てる一覧を開いている、枠を出している、部屋を持ち上げている）。

        この間は客を半透明に描いて床を見やすくし、客はタップでえらばない。
        """
        return self.panel.empty is not None or bool(self.panel.place) or self.moving is not None

    def _draw_guests(self, solid=False):
        """solid: 撮影・シェアの絵（うすくしない）。"""
        here = self._visible_guests()
        faint = (self.arranging() or self.guests_hidden) and not solid
        if faint:  # 床と部屋が見えるように、客は市松で半透明に
            pyxel.dither(0.5)
        self._draw_guest_list(here)
        if faint:
            pyxel.dither(1.0)

    def _draw_guest_list(self, here):
        """奥の人から順に描く（熱波師も、客のあいだに）。蒸気と熱波は、いちばん手前に重ねる。"""
        queue = [(sum(isov.feet(cu)), cu) for cu in here]
        for f in self._shown_floors():
            queue += isov.masters_here(self.iso_at(f), self.game, f)
        for _, cu in sorted(queue, key=lambda entry: entry[0]):
            if callable(cu):
                cu()
                continue
            pose, z, hat = isov.customer_pose(cu)
            iso = self.iso_at(cu.floor)
            sx, sy = iso.plan(*isov.feet(cu), z)
            nxt = cu.path[0] if cu.path else None
            face = -1 if nxt and isinstance(nxt[0], (int, float)) and nxt[0] < cu.x else 1
            face = -face if iso.flip else face
            own = isov.customer_goods(self.game, cu)
            if own.get("hat") is not None and pose in ("sit", "stand", "walk") and cu.facility is not None \
                    and cu.facility.group == "warm" and cu.state == "use":
                hat = True  # 店のハットを持っている人は、サウナでかぶる
            isov.person(sx, sy, cu.look, pose, hat, face, clothed=not getattr(cu, "changed", True),
                        kind=cu.ctype, mood=isov.customer_mood(cu), own=own,
                        wear=isov.customer_wear(self.game, cu))
            bought = getattr(cu, "bought", None)
            if bought and pose in ("stand", "walk"):
                isov.shopping_bag(sx, sy, self.game, bought)
        for f in self._shown_floors():
            isov.heat(self.iso_at(f), self.game, f)

    def _customer_on(self, hx, hy):
        """指の下に体がある客（部屋の中の人もふくむ）。手前に描かれている人を優先。いなければ None。"""
        best, best_key = None, None
        for cu in self._visible_guests():
            _, z, _ = isov.customer_pose(cu)
            sx, sy = self.iso_at(cu.floor).plan(*isov.feet(cu), z)
            if abs(hx - sx) <= GUEST_HIT_W and sy - GUEST_HIT_H <= hy <= sy + 2:
                key = sum(isov.feet(cu))
                if best is None or key > best_key:
                    best, best_key = cu, key
        return best

    def _pick_customer(self, hx, hy):
        """廊下を歩いている客のうち、タップに近い人をえらぶ。施設の中の客は区画のタップを優先。"""
        best, best_d = None, 14 ** 2 + 1
        for cu in self._guests_here():
            if cu.lot is not None and not cu.path:
                continue
            sx, sy = self.iso_at(cu.floor).plan(*isov.feet(cu))
            d = (sx - hx) ** 2 + (sy - 10 - hy) ** 2
            if d < best_d:
                best, best_d = cu, d
        if best is None:
            return False
        self.focus.select(best)
        return True

    def _cell_at(self, hx, hy):
        """画面の点の下の床のマス (列, 行)。建物の外なら None。床の高さで判定する。"""
        if not c.HUD_H * c.UI_SCALE <= hy < c.BAR_Y * c.UI_SCALE:
            return None
        px, py = self.iso.unplan(hx, hy)
        cx, cy = int(px // c.CELL), int(py // c.CELL)
        if self.floor == fa.SKY and cx < self.game.width - fa.default_size("sky")[0]:
            return None  # 天空: 左がわは、下の屋上が見えているだけ
        if 0 <= cx < (self.game.full_width if self.game.hall_on(self.floor) else self.game.width_of(self.floor)) and 0 <= cy < c.GRID_H:
            return cx, cy  # 名物の部屋がある階は、右どなりまで
        return None

    def _tap_floor_cell(self, hx, hy):
        """部屋をタップ → その部屋のパネル。空いているマス → 建てるもののパネル。廊下や外 → 閉じる。"""
        g = self.game
        if self.panel.place:  # 建てる枠を出している間は、床のタップで枠をそこへ動かす
            cell = self._cell_at(hx, hy)
            side = self._zone_of(cell[1]) if cell else None
            if side:
                self.panel.move_place(cell[0], side, self.panel.place["w"] // 2)
                return
        cell = self._cell_at(hx, hy)
        if cell is None:  # 建物の奥の外: 奥の部屋の壁や、上の段をタップしたのかもしれない（絵は床より上にある）
            for lift in WALL_LIFTS:
                behind = self._cell_at(hx, hy + lift)
                if behind and g.room_at(self.floor, *behind) is not None:
                    cell = behind
                    break
        room = g.room_at(self.floor, *cell) if cell else None
        side = self._zone_of(cell[1]) if cell else None
        decor = g.decor_at(self.floor, *cell) if cell else None
        if decor is not None:  # 飾り: 片づけるパネル
            self.selected = None
            self.panel.open_decor(decor)
        elif room is not None:
            self.selected = room["id"]
            self.panel.open_room(room["id"])
        elif side is not None:
            self.selected = None
            self.open_build(cell[0], side)
        else:
            self.selected = None
            self.panel.close()

    def _room_under(self, hx, hy):
        cell = self._cell_at(hx, hy)
        return cell is not None and self.game.room_at(self.floor, *cell) is not None

    @staticmethod
    def _zone_of(cy):
        for side, (top, bottom) in c.ZONES.items():
            if top <= cy < bottom:
                return side
        return None

    def _draw_focus_mark(self):
        cu = self.focus.customer
        if cu is None or not self._shown(cu.floor) or cu.x <= 0:
            return
        pose, z, _ = isov.customer_pose(cu)
        sx, sy = self.iso_at(cu.floor).plan(*isov.feet(cu), z)
        col = c.WHITE if (pyxel.frame_count // 8) % 2 else c.YELLOW
        pyxel.tri(sx - 4, sy - 34, sx + 4, sy - 34, sx, sy - 28, col)

    def _draw_popups(self):
        for p in self.popups:
            x, y, text, col, left, floor = p
            if self._shown(floor):
                sx, sy = self.iso_at(floor).plan(x + 4, y + 8)
                isov.label(_draw_popup, sx, sy - 34, text, col, self.small)
            p[1] -= 0.3
            p[4] = left - 1
        self.popups = [p for p in self.popups if p[4] > 0]

    def _draw_selection(self, room_id):
        room = self.game.room(room_id)
        if room is None or not self._shown(room["floor"]):
            return
        x0, y0, x1, y1 = isov.room_rect(room)
        col = c.WHITE if (pyxel.frame_count // 15) % 2 else c.YELLOW
        iso = self.iso_at(room["floor"])
        corners = [iso.plan(x0, y0), iso.plan(x1, y0), iso.plan(x1, y1), iso.plan(x0, y1)]
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            pyxel.line(*a, *b, col)
            pyxel.line(a[0], a[1] + 1, b[0], b[1] + 1, col)

    def _draw_hud(self):
        g, ox, S = self.game, self.lay.ox, c.UI_SCALE
        ui.rect(0, 0, self.lay.w, c.HUD_H, c.BLACK)
        ui.line(0, c.HUD_H, self.lay.w, c.HUD_H, c.DBLUE)
        uikit.logo((ox + 2) * S, 3, 22, g.brand)  # 自分の店のロゴ
        date = t.date(g)
        self._text(ox + 16, 1, date, c.WHITE)
        dw = self.font.text_width(date)  # 日付の下に、今月の進み具合（4 週の目盛りつき）
        done = dw * g.tick // c.TICKS_PER_MONTH
        ui.rect(ox + 16, c.HUD_H - 2, dw, 1, c.NAVY)
        ui.rect(ox + 16, c.HUD_H - 2, done, 1, c.YELLOW)
        for k in range(1, t.WEEKS_PER_MONTH):
            pyxel.pset((ox + 16 + dw * k // t.WEEKS_PER_MONTH) * S, (c.HUD_H - 2) * S, isov.C["ui0"])
        fx = max(ox + 66, ox + 16 + dw + 5)
        uikit.icon("coin", fx * S, 7)
        self._text(fx + 8, 2, t.HUD_FUNDS.format(funds=t.yen(g.funds)), c.PINK if g.funds < 0 else c.YELLOW)
        uikit.icon("guest", (ox + 160) * S, 7)
        self._text(ox + 168, 2, t.HUD_GUESTS.format(guests=g.guests), c.WHITE)
        rating = f"{g.rating:.1f}"
        rx = ox + c.CORE_W - 10 - self.font.text_width(rating)
        tx = ox + c.CORE_W - 6  # 小さな三角: ここをタップすると店の評価が開く
        ui.tri(tx - 2, 6, tx + 2, 6, tx, 9, c.LBLUE)
        uikit.icon("star", (rx - 8) * S, 7)
        self._text(rx, 2, rating, c.YELLOW)
        for i in range(3):  # これまでの最高のハット
            uikit._hat((ox + 196 + i * 8) * S, 6, "gold" if i < g.best_hats else "ui1")

    def _button(self, rect, label, style="normal"):
        x, y, w, h = rect
        uikit.button((x + 1, y + 2, w - 2, h - 3), label or "", self.font.font, style)

    def _draw_bar(self):
        lay = self.lay
        ui.rect(0, c.BAR_Y, lay.w, c.BAR_H, c.BLACK)
        ui.line(0, c.BAR_Y, lay.w, c.BAR_Y, c.DBLUE)
        self._button(lay.btn_manage, t.BTN_MANAGE)
        self._button(lay.btn_build, t.BTN_BUILD_MODE, "armed" if self.panel.empty is not None else "primary")
        self._button(lay.btn_event, t.BTN_EVENT, "normal" if goals.is_open(self.game, "ads") else "disabled")
        fresh = self.manage.fresh  # 開いたばかりの機能があるボタンに、黄色い点
        for rect, on in ((lay.btn_manage, fresh & set(TAB_FEATURES.values())), (lay.btn_event, "ads" in fresh)):
            if on:
                ui.circ(rect[0] + rect[2] - 3, rect[1] + 4, 2, c.YELLOW)
        if self.game.has_2f:
            self._button(lay.btn_floor, (t.BTN_WING if self.game.wings else t.BTN_FLOOR)[self.floor], "primary" if self.floor else "normal")
        else:
            self._button(lay.btn_floor, t.BTN_ADD_FLOOR, "disabled")

        x, y, w, h = lay.btn_speed
        if self.game.preopen:  # 開店前: 速さのボタンが『開店』になる
            self._button(lay.btn_speed, t.BTN_OPEN, "armed" if (ui.frame_count // 20) % 2 else "primary")
        elif c.SPEEDS[self.speed_index] == 0:
            self._button(lay.btn_speed, None, "primary")
            ui.rect(x + 6, y + 6, 2, 6, c.WHITE)
            ui.rect(x + 10, y + 6, 2, 6, c.WHITE)
            self._text(x + 16, y + 3, t.BTN_PAUSED, c.WHITE)
        else:
            self._button(lay.btn_speed, None)
            ui.tri(x + 8, y + 5, x + 8, y + 12, x + 14, y + 8, c.WHITE)
            self._text(x + 20, y + 3, f"×{c.SPEEDS[self.speed_index]}", c.WHITE)

        mx, my, mw, _ = lay.msg_area
        g = self.game
        # 「業態と順位」「いまの目標」「ムシュランまでの残り」を順に切り替えて出す
        shown = [(t.BAR_RANK.format(business=t.BUSINESS[g.business], rank=g.rank), c.LIME)]
        goal = goals.current(g)
        if g.years_left > 1:
            shown.append((t.BAR_DEADLINE.format(n=g.years_left), c.PINK))
        elif g.years_left == 1:
            shown.append((t.BAR_DEADLINE_LAST, c.PINK))
        chapter = None
        if g.can_start_chapter():
            chapter = (t.BAR_CHAPTER_OPEN, c.PINK)
        elif g.chapter_left:
            chapter = (t.BAR_CHAPTER.format(n=g.chapter_left) if g.chapter_left > 1 else t.BAR_CHAPTER_LAST, c.PINK)
        if chapter:
            shown.append(chapter)
        if g.pledge:
            shown.append((t.BAR_PLEDGE.format(v=g.pledge_target(g.pledge)), c.YELLOW))
        if goal:  # 目標は長めに出す（ほかの知らせと交互に）。タップすると、やり方が出てそこへ連れていく
            text = t.BAR_GOAL.format(name=t.GOALS[goal[0]])
            if self.font.text_width(text) > mw - 2:
                text = t.GOALS[goal[0]]
            item = (t.BAR_GOAL_TIGHT, c.PINK) if goals.tight(g) else (text, c.YELLOW)  # 足りないときは投資をすすめない
            shown = [x for other in shown for x in (item, other)]
        else:  # 目標をぜんぶ終えたあとは、名物設備をめざす（タップすると、何が足りないかが出る）
            left = g.landmark_goal()
            if g.sky_bare():
                shown.append((t.BAR_SKY_CHAIRS, c.YELLOW))
            if left:
                name = t.BAR_LANDMARK_NAMES.get(left[0], t.FACILITIES[left[0]][0])
                shown.append(((t.BAR_LANDMARK_READY if all(r[3] for r in left[1]) else t.BAR_LANDMARK).format(name=name), c.YELLOW))
        master = (t.BAR_MASTER_ROOM, c.YELLOW)
        if g.masters_clean() and g.landing() >= 0:  # 月末に足りない見こみのときは、投資をすすめない
            shown.append(master)
        self.bar_master = False
        self.bar_chapter = False
        if self.panel.is_open:
            text = self.panel.description()
            col = c.PINK if self.panel.shortage() else c.WHITE  # 買うと月末に足りなくなる
        elif g.preopen:
            text, col = t.BAR_PREOPEN, c.YELLOW
        else:
            item = shown[(ui.frame_count // GOAL_SWITCH_FRAMES) % len(shown)]
            self.bar_chapter, self.bar_master = item is chapter, item is master
            text, col = item
        self._text(mx + (mw - self.font.text_width(text)) // 2, my + 3, text, col)

    def _draw_debt_badge(self):
        """資金がマイナスの間、上の帯のすぐ下に赤い札: 倒産まであと何か月か（点滅）。"""
        g = self.game
        if g.funds >= 0 and g.debt_months == 0:
            return
        left = c.DEBT_MONTHS_LIMIT - g.debt_months
        text = t.DEBT_BADGE.format(n=left) if g.debt_months else t.DEBT_BADGE_NOW
        if g.funds >= 0:  # 先月はマイナスだったが、いまは戻している
            return
        tw = self.font.text_width(text)
        x, y = self.lay.ox + 4, c.HUD_H + 3
        uikit.panel((x, y, tw + 10, 13), border="red" if (ui.frame_count // 15) % 2 else "pink", shadow=False)
        self._text(x + 5, y + 1, text, c.PINK)

    def _draw_banner(self):
        """開催中のイベントを上に出す（ムービーの「熱波師イベント開催中！」）。"""
        boost = self.game.boost
        if boost is None:
            return
        text = t.EVENTS[boost["name"]]
        tw = self.font.text_width(text)
        x = self.lay.ox + (c.CORE_W - tw) // 2
        uikit.panel((x - 6, c.HUD_H + 2, tw + 12, 13), border="gold", bg="accent0")
        self._text(x, c.HUD_H + 3, text, c.WHITE)

    def _draw_toast(self):
        if not self.message or ui.frame_count >= self.message_until:
            return
        border, col = TOAST_KINDS[self.message_kind]
        mark = self.message_kind != "info"  # 成功・注意・危険は、左に丸い印
        tw = self.font.text_width(self.message) + (10 if mark else 0)
        x = self.lay.ox + (c.CORE_W - tw) // 2
        # パネルが下に出ているときは上、それ以外は操作バーのすぐ上に出す
        bottom_panel = (self.panel.is_open and self.panel.rect()[1] > c.HUD_H) or \
                       (self.focus.is_open and self.focus.rect()[1] > c.HUD_H)
        y = c.HUD_H + 16 if bottom_panel else c.BAR_Y - 15
        if self.scorecard.is_open or self.ads.is_open or self.statue.is_open:  # 重ねた画面の中身にかぶらないよう、上の帯に出す
            y = 1
        if self.watch:  # 時計とボタンにかぶらないよう、ボタンのすぐ下に出す
            y = c.BAR_H * 2 + 8
        uikit.panel((x - 6, y - 1, tw + 12, 13), border=border)
        if mark:
            self._toast_mark(x + 3, y + 5, self.message_kind, col)
            x += 10
        self._text(x, y, self.message, col)

    def _toast_mark(self, cx, cy, kind, col):
        """知らせの印: 成功はチェック、注意と危険は「!」。"""
        ui.circ(cx, cy, 4, col)
        if kind == "good":
            ui.line(cx - 2, cy, cx - 1, cy + 2, c.BLACK)
            ui.line(cx - 1, cy + 2, cx + 2, cy - 2, c.BLACK)
        else:
            ui.rect(cx, cy - 3, 1, 4, c.BLACK)
            ui.rect(cx, cy + 2, 1, 1, c.BLACK)

    # --- 画面全体に重ねる知らせ（1 位 / 倒産 / ムシュランの発表 / エンディング）------
    def _report_share_button(self):
        x, y, w, h = self._overlay_rect()
        return x + 10, y + h - 22, 70, 18

    def _report_rows(self, result):
        """年間レポートの行 [(見出し, 値)]。"""
        r = result["report"]
        master = t.REPORT_NO_MASTER
        if r.get("master"):
            name = r["master"][1] or t.MASTER_NAMES[r["master"][0] % len(t.MASTER_NAMES)]
            master = t.REPORT_MASTER.format(name=name, n=r["fans"])
        rank = t.REPORT_RANK.format(total=result["total"], rank=f"{result['rank']:,}") if "rank" in result else f"{result['total']}点"
        values = {"guests": r["guests"], "totonou": r["totonou"], "sales": t.yen(r["sales"]), "profit": t.yen(r["profit"]),
                  "top_room": t.FACILITIES[r["top_room"]][0] if r.get("top_room") in t.FACILITIES else "-",
                  "master": master, "incidents": r["incidents"], "rank": rank}
        return [(t.REPORT_ROWS[k][0], t.REPORT_ROWS[k][1].format(v=values[k])) for k in t.REPORT_ROWS]

    def _draw_report(self, x, y, w, h, result):
        g, r = self.game, result["report"]
        title = t.REPORT_TITLE.format(name=isov.store_name(g), year=result["year"])
        uikit.logo((x + 8) * c.UI_SCALE, (y + 5) * c.UI_SCALE, 28, g.brand)
        self._text(x + 26, y + 6, title, c.YELLOW)
        badge = t.SHARE_TITLE.format(title=t.TITLES.get(r.get("title"), t.TITLES["newcomer"])[0])
        self._text(x + w - 8 - self.font.text_width(badge), y + 6, badge, c.LIME)
        ui.line(x + 6, y + 20, x + w - 7, y + 20, c.DBLUE)
        rows = self._report_rows(result)
        col_w = (w - 20) // 2
        for i, (label, value) in enumerate(rows):
            cx, cy = x + 8 + (i % 2) * (col_w + 4), y + 24 + (i // 2) * 18
            self._text(cx, cy, label, c.GRAY)
            self._text(cx + col_w - self.font.text_width(value), cy + 7, value,
                       c.PINK if label == t.REPORT_ROWS["profit"][0] and r["profit"] < 0 else c.WHITE)
            ui.line(cx, cy + 17, cx + col_w, cy + 17, c.NAVY)
        uikit.button(self._report_share_button(), t.REPORT_SHARE, self.font.font, "normal")

    def _share_report(self):
        """年間レポートを画像にしてシェアする（いま出ているレポートの画面をそのまま）。"""
        import device
        result, g = self.overlay_data, self.game
        r = result["report"]
        rank = t.REPORT_RANK.format(total=result["total"], rank=f"{result['rank']:,}") if "rank" in result else f"{result['total']}点"
        text = t.REPORT_SHARE_TEXT.format(year=result["year"], name=isov.store_name(g), guests=r["guests"], rank=rank,
                                         title=t.TITLES.get(r.get("title"), t.TITLES["newcomer"])[0])
        outcome = device.share(sharev.capture_png(), text)
        self.flash({"shared": t.MSG_SHARED, "saved": t.MSG_SHARE_SAVED}.get(outcome, t.MSG_SHARE_FAILED))

    def _incident_buttons(self):
        x, y, w, h = self._overlay_rect()
        return (x + 10, y + h - 24, (w - 26) // 2, 20), (x + 16 + (w - 26) // 2, y + h - 24, (w - 26) // 2, 20)

    def _draw_incident(self, x, y, w, h, data):
        from sim import incidents
        from view import incident_art as art
        key = data["key"]
        title, line1, line2, options, results = t.INCIDENTS[key]
        kind = incidents.INCIDENTS[key]["kind"]
        self._text(x + 10, y + 5, t.INCIDENT_KIND[kind], c.PINK if kind == "trouble" else c.LBLUE)
        self._text(x + (w - self.font.text_width(title)) // 2, y + 17, title, c.YELLOW)
        art.draw(key, (x + (w - art.W) // 2) * ui.S, (y + 31) * ui.S, data.get("result"))  # 一枚絵（題の下。結果が出たら結果の絵）
        if "result" in data:
            text = results.get(data["result"]) or results.get(data["result"][0], "")
            for i, line in enumerate(_wrap(text, self.font, w - 20)):
                self._text(x + (w - self.font.text_width(line)) // 2, y + 77 + i * 11, line, c.WHITE)
            return t.INCIDENT_NEXT
        self._text(x + (w - self.font.text_width(line1)) // 2, y + 77, line1, c.WHITE)
        self._text(x + (w - self.font.text_width(line2)) // 2, y + 88, line2, c.WHITE)
        for rect, label in zip(self._incident_buttons(), options):
            uikit.button(rect, label, self.font.font, "normal")
        return None

    def _open_feature(self, feature):
        """開いたばかりの機能の画面へ（いまの目標がその機能なら、目標の案内で）。"""
        if feature == "ads":
            self.manage.fresh.discard("ads")
            self.ads.open()
        elif feature == "sameshi":
            self.open_sameshi()
        elif feature in ("policy", "brand"):
            self.manage.open()
            self.manage.tab = t.TABS.index(t.FEATURES[feature])
            self.manage.fresh.discard(feature)
        else:
            self.goal_guide()

    # --- 「できるようになった」の帯（画面の上。時間は止めず、タップでその画面へ）--------
    def _notify_feature(self, feature):
        if self.notice is None:
            self.notice = {"feature": feature, "left": NOTICE_FRAMES}
        else:
            self.notice_queue.append(feature)

    def _notice_shown(self):
        """帯を見せているか。メニューやパネル・重ねる知らせが開いている間は隠す（残りの時間も減らさない）。"""
        return self.notice is not None and not (self.menu_open() or self.overlay or self.panel.is_open
                                                or self.focus.is_open or self.watch)

    def _notice_rect(self):
        g = self.game
        y = c.HUD_H + 2
        if g.boost is not None or g.funds < 0 or g.debt_months:  # イベントの帯・倒産の札の下に出す
            y += 15
        return self.lay.ox + 14, y, c.CORE_W - 44, 26  # 右はしの拡大のボタンにかからない幅

    def _draw_notice(self):
        if not self._notice_shown():
            return
        self.notice["left"] -= 1
        if self.notice["left"] <= 0:
            self.notice = None
            if self.notice_queue:
                self._notify_feature(self.notice_queue.pop(0))
            return
        feature = self.notice["feature"]
        x, y, w, h = self._notice_rect()
        uikit.panel((x, y, w, h), border="gold")
        self._text(x + 6, y + 2, t.FEATURE_TITLE.format(name=t.FEATURES[feature]), c.YELLOW)
        self._text(x + 6, y + 13, t.FEATURE_NOTES[feature][0], c.WHITE)
        bw = self.font.text_width(t.FEATURE_TRY) + 10
        uikit.button((x + w - bw - 3, y + 4, bw, h - 8), t.FEATURE_TRY, self.font.font, "primary")

    def _overlay_rect(self):
        if self.overlay == "incident":  # 題の下に一枚絵が入るぶん、縦に長い
            return self.lay.ox + 18, 12, 220, 126
        if self.overlay in ("ceremony", "rivals", "panel", "report", "trophy", "awards", "ending", "landmark", "finale", "chapter", "pledge"):
            return self.lay.ox + 8, 12, 240, 120
        return self.lay.ox + 28, 30, 200, 84

    def _overlay_button(self):
        x, y, w, h = self._overlay_rect()
        if self.overlay == "chapter" and self.overlay_data == "offer":  # 左が「あとで」、右が「第2章へ」
            return x + 14, y + h - 22, 96, 18
        if self.overlay in ("rivals", "panel", "ceremony", "report", "trophy", "awards", "landmark", "chapter"):
            return x + w - 106, y + h - 22, 96, 18
        return x + (w - 100) // 2, y + h - 24, 100, 18

    def _pledge_buttons(self):
        """宣言のボタン {届いたときの倍率: 四角}。0 は「しない」。100 点をこえる宣言は出さない。"""
        x, y, w, h = self._overlay_rect()
        return {n: (x + 8 + i * 76, y + h - 24, 72, 20) for i, n in enumerate((0, *c.PLEDGES))
                if not n or self.game.pledge_target(n) <= 100}

    def _draw_pledge(self, x, y, w, h):
        """点の宣言: 今年の結果と、宣言ごとのめざす点・見返り。"""
        g, last = self.game, self.game.judgments[-1]
        times = hat_log.rate(g, len(g.judgments))

        def mid(dy, s, col):
            self._text(x + (w - self.font.text_width(s)) // 2, y + dy, s, col)
        mid(5, t.PLEDGE_TITLE, c.YELLOW)
        mid(17, t.PLEDGE_SUB, c.WHITE)
        mid(29, t.PLEDGE_LAST.format(total=last["total"], hats=last["hats"]), c.LBLUE)
        for i, n in enumerate(c.PLEDGES):
            ry = y + 43 + i * 19
            uikit.panel((x + 8, ry, w - 16, 17), border="ui3", shadow=False)
            self._text(x + 14, ry + 5, t.PLEDGE_ROWS[n], c.WHITE)
            self._text(x + 82, ry + 5, t.PLEDGE_POINT.format(v=g.pledge_target(n)), c.YELLOW)
            self._text(x + 118, ry + 5, t.PLEDGE_WIN.format(v=n * times), c.LIME)
        mid(82, t.PLEDGE_NONE.format(v=times), c.GRAY)
        for n, rect in self._pledge_buttons().items():
            uikit.button(rect, t.PLEDGE_BTN.format(v=g.pledge_target(n)) if n else t.PLEDGE_SKIP, self.font.font, "primary" if n else "normal")

    def _chapter_start_button(self):
        x, y, w, h = self._overlay_rect()
        return x + w - 110, y + h - 22, 96, 18

    def _draw_overlay(self):
        g = self.game
        x, y, w, h = self._overlay_rect()
        good = self.overlay in ("win", "ceremony", "ending", "rivals", "panel", "report", "trophy", "awards", "landmark", "finale", "chapter", "pledge")
        key = (self.overlay, id(self.overlay_data))  # 出てからのフレーム数（お祝いの動き用）
        self.overlay_age = self.overlay_age + 1 if key == self.overlay_key else 0
        self.overlay_key = key
        uikit.panel((x, y, w, h), border="gold" if good else "red")
        label = t.WIN_CONTINUE
        if self.overlay == "trophy":
            self._draw_trophy(x, y, w, h, self.overlay_data)
            label = t.TROPHY_NEXT
            uikit.button(self._overlay_button(), label, self.font.font, "primary")
            return
        if self.overlay == "pledge":
            self._draw_pledge(x, y, w, h)
            return
        if self.overlay == "landmark":
            landmark.draw((x, y, w, h), self.overlay_data, self.font)
            uikit.button(self._overlay_button(), t.LANDMARK_CLOSE, self.font.font, "primary")
            return
        if self.overlay == "ending":
            self._draw_ending(x, y, w, h, self.overlay_data)
            uikit.button(self._overlay_button(), label, self.font.font, "primary")
            return
        if self.overlay == "chapter":
            offer = self.overlay_data == "offer"
            started = self.overlay_data == "started"
            (self._draw_chapter_card if started else self._draw_chapter)(x, y, w, h, self.overlay_data)
            uikit.button(self._overlay_button(), t.CHAPTER_LATER if offer else (t.CHAPTER_GO if started else label), self.font.font, "normal" if offer else "primary")
            if offer:
                uikit.button(self._chapter_start_button(), t.CHAPTER_START, self.font.font, "primary")
            return
        if self.overlay == "finale":
            self._draw_ending(x, y, w, h, self.overlay_data, chapter=True)
            uikit.button(self._overlay_button(), label, self.font.font, "primary")
            return
        if self.overlay == "incident":
            label = self._draw_incident(x, y, w, h, self.overlay_data)
            if label is None:  # まだ選んでいない: ボタンは 2 つの対応
                return
        elif self.overlay == "ceremony":
            self._draw_ceremony(x, y, w, h, self.overlay_data)
        elif self.overlay == "awards":
            self._draw_awards(x, y, w, h, self.overlay_data)
        elif self.overlay == "rivals":
            self._draw_rivals(x, y, w, h, self.overlay_data)
        elif self.overlay == "report":
            self._draw_report(x, y, w, h, self.overlay_data)
        elif self.overlay == "panel":
            self._draw_panel(x, y, w, h, self.overlay_data)
        else:
            if self.overlay == "win":
                tx, ty = x + 14, y + 12  # トロフィー
                ui.rect(tx, ty, 14, 10, c.YELLOW)
                ui.rect(tx - 3, ty + 1, 3, 5, c.ORANGE)
                ui.rect(tx + 14, ty + 1, 3, 5, c.ORANGE)
                ui.rect(tx + 5, ty + 10, 4, 4, c.ORANGE)
                ui.rect(tx + 2, ty + 14, 10, 3, c.YELLOW)
                ui.rect(tx + 2, ty + 1, 2, 6, c.WHITE)
                title, sub = t.WIN_TITLE, t.WIN_SUB.format(business=t.BUSINESS[g.business])
            elif self.overlay == "quit":
                data, label = self.overlay_data, t.QUIT_STAFF
                role = t.ROLES[data["role"]]
                title = t.RIVAL_NEWS["poach"].format(name=data["rival"], role=role) if data["rival"] else t.QUIT_TITLE.format(role=role)
                sub = t.QUIT_SUB_POACH if data["rival"] else t.QUIT_SUB
                advice = (t.QUIT_ADVICE[0], t.QUIT_REPAIR) if data["role"] == "clean" and self.game.repair_auto else t.QUIT_ADVICE
                for i, line in enumerate(advice):
                    self._text(x + (w - self.font.text_width(line)) // 2, y + 40 + i * 10, line, c.GRAY)
            elif self.overlay == "debt":
                title, label = t.DEBT_TITLE, t.DEBT_BANK
                sub = t.DEBT_SUB.format(n=self.overlay_data)
                for i, line in enumerate(t.DEBT_ADVICE):
                    self._text(x + (w - self.font.text_width(line)) // 2, y + 40 + i * 10, line, c.GRAY)
            else:
                title, label = t.OVER_TITLE, t.OVER_RETRY
                sub = t.OVER_SUB.format(year=g.year, season=t.SEASONS[g.season], rank=g.rank)
                reason = t.OVER_REASON.format(n=c.DEBT_MONTHS_LIMIT)
                self._text(x + (w - self.font.text_width(reason)) // 2, y + 42, reason, c.GRAY)
            cx = x + w // 2 + (12 if self.overlay == "win" else 0)
            self._text(cx - self.font.text_width(title) // 2, y + 12, title, c.YELLOW if good else c.PINK)
            self._text(cx - self.font.text_width(sub) // 2, y + 28, sub, c.WHITE)
        uikit.button(self._overlay_button(), label, self.font.font, "primary" if good else "normal")

    @staticmethod
    def _hat(x, y, col):
        """サウナハット（部品の座標で 16×13 の場所に、実際の画面の解像度で描く）。"""
        uikit.big_hat(x * c.UI_SCALE, y * c.UI_SCALE, col == c.YELLOW)

    def _draw_rivals(self, x, y, w, h, result):
        """ライバルとの比べ合い: 観点ごとの点。ライバルの点は、こちらが勝っていれば緑、負けていれば桃色。"""
        title = t.RIVALS_TITLE
        self._text(x + (w - self.font.text_width(title)) // 2, y + 6, title, c.YELLOW)
        cols = list(judging.ASPECTS) + ["total"]
        cx0, cw = x + 80, 14
        for i, key in enumerate(cols):
            label = t.ASPECTS_SHORT.get(key, "計")
            self._text(cx0 + i * cw + (cw - self.font.text_width(label)) // 2, y + 20, label, c.GRAY)
        mine = dict(result["scores"], total=result["total"])
        rows = [(t.RIVALS_YOU, mine, None)] + [(t.RIVALS[r["key"]], dict(r["scores"], total=r["total"]), r)
                                                for r in result["rivals"]]
        for row, (name, scores, rival) in enumerate(rows):
            ry = y + 33 + row * 14
            if rival is None:
                ui.rect(x + 6, ry - 1, w - 12, 13, c.NAVY)
            self._text(x + 10, ry, name, c.YELLOW if rival is None else c.WHITE)
            for i, key in enumerate(cols):
                v = scores[key]
                if rival is None:
                    col = c.WHITE
                else:
                    col = c.LIME if mine[key] >= v else c.PINK
                s = str(v)
                self._text(cx0 + i * cw + (cw - self.font.text_width(s)) // 2, ry, s, col)
            hats = result["hats"] if rival is None else rival["hats"]
            for k in range(hats):
                hx = x + 12 + self.font.text_width(name) + k * 7  # 名前のすぐ右
                uikit._hat(hx * c.UI_SCALE, ry * c.UI_SCALE + 2, "gold")
        rivals_ = result["rivals"]
        if rivals_:  # ライバルの特徴を、順に 1 店ずつ
            r = rivals_[(ui.frame_count // 90) % len(rivals_)]
            tag = f"{t.RIVALS[r['key']]}: {t.RIVAL_TAGS[r['key']]}"
            self._text(x + 10, min(y + 36 + len(rows) * 14, y + h - 35), tag, c.LBLUE)  # 表の下、ボタンの上
        self._text(x + 10, y + h - 16, t.RIVALS_NOTE, c.GRAY)

    def _zoom(self, x, y, w, h, draw, zoom=2, dy=0):
        """draw() が (x, y, w, h)（部品の座標）に描いたものを、その場で zoom 倍にして置く（大きな字・大きなハット用）。"""
        S = c.UI_SCALE
        X, Y, W, H = x * S, y * S, w * S, h * S
        self.zoom_img = getattr(self, "zoom_img", None) or pyxel.Image(256, 48)
        self.zoom_keep = getattr(self, "zoom_keep", None) or pyxel.Image(256, 48)
        self.zoom_keep.blt(0, 0, pyxel.screen, X, Y, W, H)    # 描く場所の絵をとっておく
        pyxel.rect(X, Y, W, H, isov.C["line"])                # 抜き色の地に描いて、写し取る
        draw()
        self.zoom_img.blt(0, 0, pyxel.screen, X, Y, W, H)
        pyxel.blt(X, Y, self.zoom_keep, 0, 0, W, H)           # もとに戻して、大きくして置く
        pyxel.blt(X, Y + dy * S, self.zoom_img, 0, 0, W, H, isov.C["line"], scale=zoom)

    def _draw_trophy(self, x, y, w, h, result):
        """受賞のお祝い: 光の筋・大きな見出し・ハットが 1 つずつ飛びこむ・来年のごほうび。紙ふぶきは出ているあいだ降りつづく。"""
        g, age, S = self.game, self.overlay_age, c.UI_SCALE
        hats, awards = result["hats"], result["awards"]
        if age == 0:
            audio.play("win")
        if age % 12 == 0:
            self.celebrate(10)
        # 光の筋（ゆっくり回る）
        pyxel.clip((x + 2) * S, (y + 2) * S, (w - 4) * S, (h - 4) * S)
        cx, cy = (x + w // 2) * S, (y + 46) * S
        for i in range(12):
            a0 = age * 0.012 + i * math.pi / 6
            a1 = a0 + math.pi / 12
            r = 400
            pyxel.tri(cx, cy, cx + math.cos(a0) * r, cy + math.sin(a0) * r, cx + math.cos(a1) * r, cy + math.sin(a1) * r,
                      isov.C["ui4"])
        pyxel.clip()
        # 大きな見出し（2 倍の字）
        title = t.TROPHY_TITLES["selected" if result.get("selected") else ("hats" if hats else "awards")]
        tw = self.font.text_width(title)
        tx = x + (w - tw) // 2
        pulse = c.YELLOW if age // 8 % 2 == 0 else c.WHITE
        head = t.TROPHY_HEAD.format(n=result["year"])
        self._text(x + (w - self.font.text_width(head)) // 2, y + 2, head, c.GRAY)
        self._zoom(tx, y + 15, tw, 10, lambda: self._text(tx, y + 15, title, pulse if age < 64 else c.YELLOW))
        # ハット: 取れた数だけ、1 つずつ上から飛びこむ
        if hats:
            pyxel.clip((x + 2) * S, (y + 29) * S, (w - 4) * S, (h - 31) * S)  # 見出しの下から出てくる（字にかぶらない）
            for i in range(3):
                hx, hy = x + w // 2 - 54 + i * 38, y + 33
                start = 16 + i * 22
                if i >= hats:
                    self._zoom(hx + 8, hy + 6, 16, 13, lambda hx=hx, hy=hy: self._hat(hx + 8, hy + 6, c.NAVY))
                    continue
                if age < start:
                    continue
                k = age - start
                drop = max(0, 10 - k) * 3 if k < 10 else (2 if k < 13 else 0)   # 落ちてきて、少しはねる
                if k == 0:
                    audio.play("goal" if i == hats - 1 else "ok")
                    self.celebrate(40)
                self._zoom(hx + 8, hy + 6, 16, 13, lambda hx=hx, hy=hy: self._hat(hx + 8, hy + 6, c.YELLOW), dy=-drop)
            pyxel.clip()
        ty = y + 68 if hats else y + 36
        done = 16 + hats * 22 + 6
        if age >= done or not hats:
            before = max((r["hats"] for r in g.judgments if r is not result), default=0)
            earlier = any(r["hats"] for r in g.judgments if r is not result)
            if hats:
                note = t.TROPHY_FIRST if not earlier else (t.TROPHY_MORE if hats > before else t.TROPHY_KEEP).format(n=hats)
                self._text(x + (w - self.font.text_width(note)) // 2, ty, note, c.YELLOW)
            if "rank" in result:
                line = t.TROPHY_SCORE.format(total=result["total"], rank=f"{result['rank']:,}")
                self._text(x + (w - self.font.text_width(line)) // 2, ty + 10, line, c.WHITE)
            names = "・".join(t.AWARDS[k] for k in awards[:2]) + (t.CEREMONY_MORE.format(n=len(awards) - 2) if len(awards) > 2 else "")
            nx = x + (w - self.font.text_width(names)) // 2
            if names and not hats and len(awards) == 1:  # 部門賞 1 つだけ: 賞の名前を大きく
                self._zoom(nx, ty + 30, self.font.text_width(names), 10, lambda: self._text(nx, ty + 30, names, c.LIME))
            elif names:
                self._text(nx, ty + 20, names, c.LIME)
            bonus = t.TROPHY_BONUS.format(n=round((judging.fame(result) - 1) * 100))
            self._text(x + 8, y + h - 17, bonus, c.LBLUE)

    def _fireworks(self, n=18):
        """花火: 画面のどこかから、紙ふぶきが丸く広がる。"""
        import random
        rng = random.Random(ui.frame_count)
        fx, fy = rng.uniform(40, self.screen_w - 40), rng.uniform(30, c.SCREEN_H * 0.6)
        col = isov.C[rng.choice(("gold", "pink", "lime", "water2", "fire1"))]
        for i in range(n):
            a, v = i * 2 * math.pi / n, rng.uniform(1.6, 2.6)
            self.confetti.append([fx, fy, math.cos(a) * v, math.sin(a) * v, col, rng.randrange(22, 34)])
        self.confetti = self.confetti[-320:]

    def _draw_chapter_card(self, x, y, w, h, _mode):
        """第 2 章の始まり: のれんが下りて、大きな章の名前。これからの 3 段のきびしさと、目標。"""
        g, age, S = self.game, self.overlay_age, c.UI_SCALE
        if age == 0:
            audio.play("win")
            self.celebrate(80)
        pyxel.clip((x + 2) * S, (y + 2) * S, (w - 4) * S, (h - 4) * S)
        drop = min(1.0, (age + 1) / 24)  # のれん: 上から下りて、すそがゆれる
        for i in range(8):
            sway = round(2 * math.sin(age / 14 + i * 0.8))
            left = (x + 4) * S + i * 58
            pyxel.rect(left, (y + 2) * S, 56, round((44 + sway) * drop) * S, isov.C["noren1" if i % 2 else "noren0"])
        pyxel.rect((x + 2) * S, (y + 2) * S, (w - 4) * S, 4, isov.C["cedar2"])
        pyxel.clip()
        tw = self.font.text_width(t.CHAPTER_CARD)
        tx = x + (w - tw) // 2
        self._zoom(tx, y + 11, tw, 10, lambda: self._text(tx, y + 11, t.CHAPTER_CARD, c.YELLOW))
        self._text(x + (w - self.font.text_width(t.CHAPTER_CARD_SUB)) // 2, y + 29, t.CHAPTER_CARD_SUB, c.WHITE)
        line = t.CHAPTER_CARD_LINE.format(v=c.HAT_RATE_HARD if g.hard else c.HAT_RATE_CHAPTER)
        self._text(x + (w - self.font.text_width(line)) // 2, y + 49, line, c.WHITE)
        if g.hard:
            self._text(x + 12, y + 61, t.CHAPTER_HARDER_HARD, c.PINK)
            for i, line in enumerate(t.CHAPTER_HARD_RULES):
                self._text(x + 16, y + 70 + i * 8, line, c.WHITE)
            return
        for i, name in enumerate(t.CHAPTER_CARD_YEARS):
            ry = y + 60 + i * 9
            self._text(x + 12, ry, name, c.LBLUE)
            self._text(x + 52, ry, t.CHAPTER_CARD_TAX.format(v=round(c.CHAPTER_TAX[i] * 100)), c.PINK)
            self._text(x + 104, ry, t.CHAPTER_CARD_RIVAL[i], c.WHITE)
        self._text(x + 12, y + 88, t.CHAPTER_CARD_ALWAYS, c.GRAY)

    def _draw_chapter(self, x, y, w, h, mode):
        """第 2 章の画面。offer: 始める前 / progress: 進みぐあい（年ごとの点と、目標）。"""
        g = self.game
        self._text(x + (w - self.font.text_width(t.CHAPTER_TITLE)) // 2, y + 3, t.CHAPTER_TITLE, c.YELLOW)
        if mode == "progress":
            for i in range(c.CHAPTER_YEARS):  # 5 年ぶんの札
                cx = x + 8 + i * 46
                done = g.chapter_results[i] if i < len(g.chapter_results) else None
                uikit.panel((cx, y + 17, 42, 42), border="gold" if done and done.get("selected") else "ui3", shadow=False)

                def mid(dy, s, col, left=cx):
                    self._text(left + (42 - self.font.text_width(s)) // 2, y + 17 + dy, s, col)
                mid(2, t.CHAPTER_YEAR.format(y=g.chapter["from"] + i + 1), c.WHITE if done else c.GRAY)
                if done:
                    red = (done.get("report") or {}).get("profit", 0) < 0
                    mid(12, t.CHAPTER_POINTS.format(v=done["total"]), c.WHITE)
                    mid(21, t.CHAPTER_SELECTED if done.get("selected") else "-", c.YELLOW if done.get("selected") else c.GRAY)
                    mid(31, t.CHAPTER_RED if red else t.CHAPTER_BLACK, c.PINK if red else c.LIME)
        else:
            sub = t.CHAPTER_SUB.format(v=c.HAT_RATE_CHAPTER)
            self._text(x + (w - self.font.text_width(sub)) // 2, y + 14, sub, c.WHITE)
            self._text(x + 8, y + 26, t.CHAPTER_HARDER, c.PINK)
            for i, line in enumerate(t.CHAPTER_RULES):
                self._text(x + 12, y + 34 + i * 8, line.format(v=round(c.HARD_INFLATION * 100)), c.WHITE)
        gy = y + (64 if mode == "progress" else 69)
        self._text(x + 8, gy, t.CHAPTER_GOALS, c.LIME)
        if mode == "progress" and g.chapter_left:  # 点の宣言: いまの宣言か、次にできる時期
            state = (t.PLEDGE_STATE.format(v=g.pledge_target(g.pledge), n=g.pledge) if g.pledge else t.PLEDGE_STATE_NEXT)
            self._text(x + w - 8 - self.font.text_width(state), gy, state, c.YELLOW if g.pledge else c.GRAY)
        goals_ = [t.CHAPTER_GOAL_HALL.format(n=c.CHAPTER_STREAK), t.CHAPTER_GOAL_BLACK]
        for i, line in enumerate(goals_):
            step = 18 if mode == "progress" else 9
            self._text(x + 12, gy + (9 + i * step if mode == "progress" else 9 + i * 8), line, c.WHITE)
        if mode == "progress":
            n, red = g.chapter_streak(), g.chapter_red_years()
            hall = n >= c.CHAPTER_STREAK
            for i, (s, col) in enumerate(((t.CHAPTER_HALL_DONE if hall else t.CHAPTER_STREAK.format(v=n), c.YELLOW if hall else c.LBLUE),
                                          (t.CHAPTER_BLACK_NG.format(v=red) if red else t.CHAPTER_BLACK_OK, c.PINK if red else c.LIME))):
                self._text(x + 20, gy + 18 + i * 18, s, col)

    def _draw_ending(self, x, y, w, h, key, chapter=False):
        """5 年の区切り: 光の筋・大きな見出し・ハットが飛びこむ・5 年の数字が数え上がる・花火と紙ふぶき。

        「まだ道なかば」は静かに出す（光も花火もなし）。chapter: 第 2 章の結末（数字は第 2 章の 5 年ぶん）。
        """
        g, age, S = self.game, self.overlay_age, c.UI_SCALE
        title, sub = (t.FINALES if chapter else t.ENDINGS)[key]
        head, note, stats = ((t.FINALE_HEAD, t.FINALE_NOTE, t.FINALE_STATS) if chapter
                             else (t.ENDING_HEAD, t.ENDING_NOTE_LANDMARK if len(g.landmarks()) > 1 else t.ENDING_NOTE, t.ENDING_STATS))
        results = g.chapter_results if chapter else g.judgments[:c.DEADLINE_YEARS]
        party = key not in ("struggle", "close")
        grand = key in ("legend", "listed", "popular", "hall")
        if party:
            if age == 0:
                audio.play("win")
                self.celebrate(80)
            if age % (8 if grand else 20) == 0:
                self.celebrate(12 if grand else 6)
            if grand and age % 16 == 4:
                self._fireworks()
            pyxel.clip((x + 2) * S, (y + 2) * S, (w - 4) * S, (h - 4) * S)  # 光の筋（ゆっくり回る）
            cx, cy = (x + w // 2) * S, (y + 22) * S
            for i in range(12):
                a0 = age * 0.012 + i * math.pi / 6
                a1 = a0 + math.pi / 12
                pyxel.tri(cx, cy, cx + math.cos(a0) * 400, cy + math.sin(a0) * 400,
                          cx + math.cos(a1) * 400, cy + math.sin(a1) * 400, isov.C["ui4"])
            pyxel.clip()
        self._text(x + (w - self.font.text_width(head)) // 2, y + 2, head, c.GRAY)
        tw = self.font.text_width(title)
        tx = x + (w - tw) // 2
        col = (c.YELLOW if age // 8 % 2 == 0 or age >= 64 else c.WHITE) if party else c.PINK
        self._zoom(tx, y + 15, tw, 10, lambda: self._text(tx, y + 15, title, col))
        self._text(x + (w - self.font.text_width(sub)) // 2, y + 33, sub, c.WHITE)
        hats = max((r["hats"] for r in results), default=0)  # この 5 年の最高のハット: 1 つずつ上から飛びこむ
        pyxel.clip((x + 2) * S, (y + 43) * S, (w - 4) * S, (h - 45) * S)
        for i in range(3):
            hx, hy = x + w // 2 - 27 + i * 19, y + 46
            start = 20 + i * 16
            if i >= hats:
                self._hat(hx, hy, c.NAVY)
            elif age >= start:
                k = age - start
                drop = max(0, 8 - k) * 3 if k < 8 else (2 if k < 11 else 0)
                if k == 0:
                    audio.play("goal" if i == hats - 1 else "ok")
                    if party:
                        self.celebrate(40)
                self._hat(hx, hy - drop, c.YELLOW)
        pyxel.clip()
        # 5 年の数字: 数え上がる
        reports = [r.get("report") or {} for r in results]
        values = (sum(r.get("guests", 0) for r in reports) / 10_000, sum(r.get("totonou", 0) for r in reports) / 10_000,
                  max((r["total"] for r in results), default=0), sum(r.get("profit", 0) for r in reports))
        begin = 20 + hats * 16 + 8
        k = max(0.0, min(1.0, (age - begin) / 50))
        if age == begin + 50 and party:
            audio.play("goal")
        for i, value in enumerate(values):
            shown = value * k
            text = (t.yen(int(shown)) if i == 3 else f"{shown:.1f}" if i < 2 else str(round(shown)))
            line = stats[i].format(v=text)
            lx = x + 16 + (i % 2) * 112
            self._text(lx, y + 63 + (i // 2) * 11, line, c.LIME if k >= 1 else c.LBLUE)
        self._text(x + (w - self.font.text_width(note)) // 2, y + 86, note, c.GRAY)

    def _draw_awards(self, x, y, w, h, result):
        """部門賞の一覧: 10 の賞と、何がほめられる賞か。ことし取れた賞は金色（点は出さない）。"""
        got = set(result["awards"])
        title = t.AWARDS_TITLE.format(n=len(got))
        self._text(x + (w - self.font.text_width(title)) // 2, y + 4, title, c.YELLOW)
        rows = (len(judging.AWARDS) + 1) // 2
        for i, key in enumerate(judging.AWARDS):
            ax, ay = x + 8 + (i // rows) * 116, y + 16 + (i % rows) * 16
            on = key in got
            uikit._hat((ax) * c.UI_SCALE, ay * c.UI_SCALE + 4, "gold" if on else "ui1")
            self._text(ax + 10, ay - 1, t.AWARDS[key], c.YELLOW if on else c.GRAY)
            self._text(ax + 10, ay + 7, t.AWARD_NOTES[key], c.WHITE if on else c.GRAY)
        self._text(x + 8, y + h - 17, t.AWARDS_NOTE, c.GRAY)

    def _draw_ceremony(self, x, y, w, h, result):
        title = t.CEREMONY_TITLE.format(n=result["year"])
        self._text(x + (w - self.font.text_width(title)) // 2, y + 6, title, c.YELLOW)
        uikit.logo((x + 8) * c.UI_SCALE, (y + 4) * c.UI_SCALE, 24, self.game.brand)  # 自分の店
        bar_w = 56
        scores = result["scores"]
        for i, key in enumerate(judging.ASPECTS):  # 観点ごとの点（各 20 点満点。古い結果にない観点は出さない）
            ry = y + 19 + i * 8
            score = scores.get(key, 0)
            self._text(x + 8, ry, t.ASPECTS[key], c.WHITE)
            uikit.bar((x + 32, ry + 2, bar_w, 5), score / c.ASPECT_MAX,
                      "gold" if score >= c.AWARD_ASPECT else "ui3")
            self._text(x + 36 + bar_w, ry, str(score), c.WHITE)
        self._text(x + 8, y + 102, t.CEREMONY_TOTAL.format(total=result["total"]), c.WHITE)

        rx = x + 116
        for i in range(3):
            self._hat(rx + i * 20, y + 20, c.YELLOW if i < result["hats"] else c.NAVY)
        hats = t.CEREMONY_HATS.format(n=result["hats"]) if result["hats"] else t.CEREMONY_NO_HAT
        self._text(rx, y + 37, hats, c.YELLOW if result["hats"] else c.GRAY)
        year = next((i for i, r in enumerate(self.game.judgments) if r is result), 0)
        times = hat_log.rate(self.game, year)
        pledge = self.game.pledges.get(str(year), 0) if times else 0
        if pledge or (result["hats"] and times > 1):  # 第 2 章とハードは、ガチャのハットが多くもらえる
            got = hat_log.gacha_hats(self.game, year)
            self._text(rx + 62, y + 24, t.CEREMONY_GACHA.format(n=got), c.LIME if got else c.PINK)
            if pledge:
                ok = hat_log.kept(self.game, year)
                self._text(rx + 62, y + 37, t.CEREMONY_KEPT if ok else t.CEREMONY_BROKEN, c.YELLOW if ok else c.PINK)
        if "rank" in result:  # 全国順位と選出（11 月発表になる前の結果にはない）
            self._text(rx, y + 48, t.CEREMONY_RANK.format(rank=f"{result['rank']:,}"), c.WHITE)
            if result["selected"]:
                self._text(rx, y + 58, t.CEREMONY_SELECTED, c.YELLOW)
            else:
                self._text(rx, y + 58, t.CEREMONY_NOT_SELECTED.format(n=f"{result['rank'] - c.SELECT_COUNT:,}"), c.GRAY)
        top = y + 71 if "rank" in result else y + 50
        awards = result["awards"] or [None]
        room = 2 if "rank" in result else 5  # 多いときは入るだけ出して、残りはまとめる
        shown = awards if len(awards) <= room + 1 else awards[:room]
        for i, key in enumerate(shown):
            text, col = (t.AWARDS[key], c.LIME) if key else (t.CEREMONY_NO_AWARD, c.GRAY)
            self._text(rx, top + i * 9, text, col)
        if len(awards) > len(shown):
            self._text(rx, top + len(shown) * 9, t.CEREMONY_MORE.format(n=len(awards) - len(shown)), c.LIME)

    def _draw_panel(self, x, y, w, h, result):
        """審査員の協議: 5 人それぞれの推すハットの数・点・講評。まん中の審査員の推す数がハットになる。"""
        title = t.CEREMONY_PANEL
        self._text(x + (w - self.font.text_width(title)) // 2, y + 6, title, c.YELLOW)
        middle = result["hats"]
        for row, p in enumerate(result.get("panel", [])):
            ry = y + 20 + row * 15
            self._text(x + 8, ry, t.JUDGES[p["judge"]], c.WHITE)
            for k in range(3):
                uikit._hat((x + 100 + k * 8) * c.UI_SCALE, ry * c.UI_SCALE + 4,
                           "gold" if k < p["hats"] else "ui1")
            kind, key = p["comment"]
            words = t.judge_words(p["judge"], kind, key)
            col = c.LIME if kind == "high" else (c.PINK if kind == "low" else (c.ORANGE if kind == "none" else c.GRAY))
            self._text(x + 128, ry, words, col)
        self._text(x + 8, y + h - 18, t.CEREMONY_PANEL_NOTE, c.GRAY)
