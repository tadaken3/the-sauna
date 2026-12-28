"""「もう一杯！」の画面（設計書 7-212）。決まりは sim/onemore.py。

目標の杯数に近づくほど緊張を上げる（部屋が赤くなる・BGM が消える・鼓動が速くなる・ふちが脈打つ）。クリアしたら、
部屋の中で拍手を受けてから、外気浴へ一気に解放して、ご褒美を見せる。おひらきなら、熱波師がひざをつく。
"""
import math
import random

import pyxel

import audio
import const as c
import text_ja as t
from sim import onemore
from view import iso as isov
from view import uikit
from view.layout import hit
from view.palette import C

LOW_H = 144              # 部屋は半分の大きさで描いて 2 倍にする
POUR, SHOW_AT = 84, 50   # 1 杯のフレーム数と、顔が変わる・人が出ていくフレーム
LADLE, STOVE_SIDE = 30, 146  # 1 杯のはじめの、水をかけるフレーム数と、そのとき立つ所（ストーブのとなり）
WALK = 70                # 出ていく人が、とびらまで歩くフレーム数
AIM_MAX = 3              # 針がこの回数だけ行って帰ったら、ふつうの出来で注ぐ（止められない人のため）
RESTERS = 6              # クリアのあとの外気浴に描く人数（残った人ぜんぶだと、混みすぎて見える）
CLAP = 78                # クリアの、部屋の中の拍手のフレーム数（タップで先へ）
HOLD = 26                # 目標に届いたあと、解放するまでの「間」
HEART = (".##.##.", "#######", "#######", ".#####.", "..###..", "...#...")
WALLS = ("log0", "log0", "cedar0", "accent0", "leaf1")


class OneMore:
    def __init__(self, game, lay, font, screen_w, show):
        self.game, self.lay, self.font, self.w, self.show = game, lay, font, screen_w, show
        self.lw = screen_w // 2
        self.dx = (self.lw - 256) // 2
        self.low = pyxel.Image(self.lw, LOW_H)
        self.goals = onemore.goals_of(game.cup_best, show.practice)  # えらべる目標の杯数
        self.f, self.phase, self.at = 0, "goal" if len(self.goals) > 1 else "intro", 0  # goal 目標をえらぶ / intro 遊び方を読んでいる / pour 注ぐ / choose えらぶ / aim 針を止める / hold 間 / clap 拍手 / end 結果
        self.own = [isov.goods_worn(game, g["look"]) for g in show.guests]  # 身につけて来た、店のグッズ
        self.beat = 0
        self.cheers = 0          # 上の帯に出す歓声
        self.walkers = []        # 出ていく人 [番号, 歩きはじめたフレーム]
        self.faces = [show.face(i) for i in range(len(show.guests))]
        self.graded = None       # いまの一杯の出来
        self.gone = []
        self.over = False        # 見終わった（main_view が閉じる）
        self.again = False       # 練習を、同じ人でもう一回（main_view が始める）
        self.help = not game.show_seen  # 遊び方を出しているか（はじめてのときと、「？」を押したとき）
        audio.hush(True)
        if self.phase == "intro" and not self.help:
            self._start()

    # --- 進行 ---------------------------------------------------------
    def tension(self):
        """緊張 0～1: 目標への近さと、出ていった人の多さ。"""
        s = self.show
        return min(1.0, max((s.cups - 1) / max(1, s.goal - 1), s.count("out") / s.lives))

    def _start(self):
        """1 杯目を注ぐ（1 杯目だけは、針を止めなくてよい）。"""
        self.gone = self.show.pour()
        self._go("pour")
        audio.play("pour")

    def cards(self):
        """目標の札 [(杯数, 場所)]（部品の座標）。まだえらべないものも出す。"""
        return [(n, (self.lay.ox + 6 + i * 62, 28, 58, 84)) for i, n in enumerate(t.ONEMORE_GOALS)]

    def _choose_goal(self, n):
        self.show.set_goal(n)
        self.faces = [self.show.face(i) for i in range(len(self.show.guests))]
        audio.play("tap")
        self._go("intro")
        if not self.help:
            self._start()

    def _go(self, phase):
        self.phase, self.at = phase, self.f

    def _release(self):
        """拍手のあと、外気浴へ。"""
        self._go("end")
        audio.play("release")

    def _clapping(self):
        """お客さんが拍手しているか（クリアのあとの部屋の中と、自分で締めたあとの少しの間）。"""
        return self.phase == "clap" or self.phase == "end" and self.show.result == "close" and self.f - self.at < CLAP

    def needle(self):
        """針の場所 0～1（行って帰る）。"""
        half = self.show.sweep() / 2
        q = ((self.f - self.at) % (half * 2)) / half
        return q if q <= 1 else 2 - q

    def _pour(self, grade):
        self.graded = grade
        self.gone = self.show.pour(grade)
        self._go("pour")
        audio.play({"perfect": "ok", "miss": "error"}.get(grade, "tap"))
        audio.play("pour")

    def update(self):
        self.f += 1
        if self.help:
            return
        k = self.f - self.at
        s = self.show
        if self.phase == "pour":
            if k == SHOW_AT:
                self.cheers = round(onemore.CHEERS[s.cups] + s.bonus)
                self.faces = [s.face(i) for i in range(len(s.guests))]
                self.walkers += [[i, self.f + n * 6] for n, i in enumerate(self.gone)]
            if k >= POUR:
                self._go("hold" if s.result == "clear" else "end" if s.result else "choose")
                if s.result == "bust":
                    self.cheers = s.cheers()
                    audio.play("rank_down")
        elif self.phase == "aim" and k >= self.show.sweep() * AIM_MAX:
            self._pour("good")
        elif self.phase == "hold" and k >= HOLD:
            self._go("clap")
            self.cheers = s.cheers()
            audio.play("clap")
        elif self.phase == "clap" and k >= CLAP:
            self._release()
        if self.phase in ("pour", "choose", "aim"):
            self.beat += 1
            if self.beat >= round(44 - 28 * self.tension()):  # 鼓動: 目標に近いほど速い
                self.beat = 0
                if s.cups > 1:
                    audio.play("beat")
        self.walkers = [w for w in self.walkers if self.f - w[1] < WALK]

    def _buttons(self):
        ox = self.lay.ox
        return {"close": (ox + 134, 118, 54, 24), "more": (ox + 192, 118, 60, 24), "help": (ox + 230, 17, 22, 14)}

    def tap(self, px, py):
        b = self._buttons()
        if self.phase == "goal":
            for n, card in self.cards():
                if n in self.goals and hit(card, px, py):
                    return self._choose_goal(n)
            return
        if self.help:
            if hit(b["more"], px, py):
                self.help, self.game.show_seen = False, True
                audio.play("tap")
                if self.phase == "intro":
                    self._start()
            return
        if self.phase == "choose" and hit(b["help"], px, py):
            self.help = True
            audio.play("tap")
        elif self.phase == "choose" and self.f - self.at > 5:  # 連打で、つづけて注いでしまわないように
            if hit(b["more"], px, py):
                self._go("aim")
                audio.play("tap")
            elif hit(b["close"], px, py):
                self.show.close()
                self._go("end")
                audio.play("clap")
        elif self.phase == "aim" and self.f - self.at > 3:  # どこを押しても、針が止まる
            self._pour(self.show.grade(self.needle()))
        elif self.phase == "clap" and self.f - self.at > 12:
            self._release()
        elif self.phase == "end" and self.f - self.at > 20:
            self.again = self.show.practice and hit(b["more"], px, py)
            if hit(b["more"], px, py) or (self.show.practice and hit(b["close"], px, py)):
                self.over = True
                audio.hush(False)

    # --- 絵 -----------------------------------------------------------
    def _text(self, x, y, s, col, center=False):
        if center:
            x -= self.font.font.text_width(s) // 2
        pyxel.text(x, y, s, C[col], self.font.font)

    def _seat(self, i):
        row, n = divmod(i, 4)
        return self.dx + 38 + n * 38 + (row % 2) * 14, 40 + row * 19

    def _person(self, i, x, y, pose, face):
        g, own = self.show.guests[i], self.own[i]
        hat = (g["kind"] == "sauner" or "hat" in own) and pose == "sit"
        mood = {"sweat": "sweat", "red": "sad", "rest": "totonou", "walk": "sad", "clap": "relax"}.get(face)
        isov.person(x, y, g["look"], pose, hat=hat, kind=g["kind"], mood=mood, own=own)

    @staticmethod
    def _hands(x, y, k, skin):
        """拍手する両手: 開いて、合わせて。合わさったときに、小さな線がはじける。"""
        shut = k % 8 < 4
        for d in (-1, 1):
            hx = x + d * (2 if shut else 6)
            pyxel.line(x + 6 * d, y + 3, hx, y, skin)
            pyxel.rectb(hx - 2, y - 4, 5, 6, C["skin2"])
            pyxel.rect(hx - 1, y - 3, 3, 4, skin)
            if shut:
                pyxel.line(x + 5 * d, y - 6, x + 7 * d, y - 8, C["gold"])

    def _room(self):
        """サウナ室: 正面から見た 3 段のベンチ。"""
        lw, dx, f, s = self.lw, self.dx, self.f, self.show
        clap = self._clapping()
        level = 0 if self.phase == "clap" else self.tension()  # 拍手の間は、熱さがほどける
        pouring = self.phase == "pour"
        wall = min(len(WALLS) - 1, int(level * len(WALLS)))
        pyxel.rect(0, 0, lw, LOW_H, C[WALLS[wall]])
        for y in range(4, 40, 7):
            pyxel.line(0, y, lw - 1, y, C["deck0" if wall < 3 else "log0"])
        pyxel.rect(dx + 226, 24, 22, 60, C["night0"])  # とびら（外は夜風）
        pyxel.rectb(dx + 225, 23, 24, 62, C["log2"])
        pyxel.rect(dx + 243, 54, 2, 5, C["gold"])
        for row in range(3):
            y = 42 + row * 19
            pyxel.rect(0, y + 2, dx + 216, 15, C["cedar1" if row % 2 else "log1"])
            for x in range(dx % 16, dx + 214, 16):
                pyxel.line(x, y + 2, x, y + 16, C["cedar0"])
            pyxel.rect(0, y - 3, dx + 216, 5, C["cedar3"])
            pyxel.line(0, y - 3, dx + 215, y - 3, C["cedar4"])
            for i in range(row * 4, row * 4 + 4):
                x, yy = self._seat(i)
                face = self.faces[i]
                if face == "out":  # 席には、たたんだタオルだけ
                    pyxel.rect(x - 6, yy - 4, 13, 3, C["towel0"])
                    pyxel.line(x - 6, yy - 2, x + 6, yy - 2, C["tile1"])
                    continue
                if clap:
                    beat = f + i * 3
                    up = 1 if beat % 8 < 4 else 0
                    self._person(i, x, yy + 3 - up, "sit", "clap")
                    self._hands(x, yy - 3 - up, beat, C[isov.SKINS[self.show.guests[i]["look"] % len(isov.SKINS)]])
                    continue
                hop = 1 if pouring and face != "red" and (f // 5 + i) % 2 else 0  # 歓声: 体がはずむ
                sway = (f // 4) % 2 if face == "red" else 0
                self._person(i, x + sway, yy + 3 - hop, "sit", face)
                if face == "red":
                    pyxel.rect(x + sway - 3, yy - 15, 7, 6, C["accent1"])
                    isov._face(x + sway, yy - 13, 1, "sad")
                    if (f // 8) % 3:
                        pyxel.rect(x + 8, yy - 23, 3, 5, C["red"])
                        pyxel.rect(x + 8, yy - 17, 3, 2, C["red"])
        pyxel.rect(0, 97, lw, 47, C["cedar1"])
        for y in range(101, LOW_H, 6):
            pyxel.line(0, y, lw - 1, y, C["cedar0"])
        sx = dx + 170  # ストーブ
        pyxel.rect(sx, 92, 36, 22, C["metal0"])
        pyxel.rectb(sx, 92, 36, 22, C["metal1"])
        pyxel.rect(sx + 5, 104, 26, 6, C["fire0"])
        pyxel.rect(sx + 8, 106 - (f // 5) % 2, 20, 3, C["fire1"])
        for n in range(18):
            hot = pouring and self.f - self.at < LADLE + 4 and n % 3 == 0
            pyxel.circ(sx + 3 + n * 7 % 32, 91 - (n // 6) * 4 + n % 2, 3, C["fire1" if hot else "stone1" if n % 3 else "stone0"])
        k = f - self.at
        if pouring:
            if 2 < k < LADLE + 4:
                isov._sizzle(sx + 18, 82, f)
            for n in range(14):  # ロウリュの蒸気: 石の上から、まっすぐ立ちのぼって、天井で広がる
                q = (k - 4 - n * 1.6) / 40
                if 0 < q < 1:
                    side = (-1 if n % 2 else 1) * (3 + n % 5)
                    x, y = sx + 18 + side * (0.4 + 3.5 * q * q), 82 - 66 * (1 - (1 - q) ** 2)
                    r = max(1, round((9 if self.graded == "miss" else 7) * math.sin(math.pi * min(1.0, 0.12 + q * 0.9))))
                    pyxel.circ(x, y, r, C["stone2"])
                    pyxel.circ(x - 1, y - 1, max(1, r - 1), C["towel0"])
        master = self.game.staff.get(s.seat) or {}
        fan = f * (1.3 if pouring else 1)
        how = ("joy" if clap else "shock" if s.result == "bust" and self.phase == "end"
               else "miss" if pouring and self.graded == "miss" and k >= LADLE else None)
        towel = isov._shop_towel(self.game)
        if how:
            isov.master_react(dx + 112, 115, self.tool, master.get("nick"), how, k - LADLE * (how == "miss"), towel)
        elif pouring and k < LADLE:  # ストーブの前で、ひしゃくの水をかける
            isov._master(dx + STOVE_SIDE, 115, self.tool, master.get("nick"), prop=False)
            isov.ladle_pour(dx + STOVE_SIDE, 101, k, 28, 2)
        else:
            if pouring:  # アウフグース: あおいだ熱波が、客席の奥まで届く
                for start in (LADLE + 1, LADLE + 12, LADLE + 23)[:3 if self.graded == "perfect" else 2]:
                    q = (k - start) / 30
                    if 0 < q < 1:
                        r = 14 + 92 * q
                        isov.heat_ribbon([(dx + 112 + r * math.cos(a) * 1.15, 92 - r * math.sin(a) * 0.8)
                                          for a in (math.pi * (0.12 + 0.76 * n / 28) for n in range(29))], q)
            isov._master(dx + 112, 115 - int(fan // 6) % 2, self.tool, master.get("nick"), f=fan, brand=towel)
        for i, start in self.walkers:
            q = (f - start) / WALK
            if q >= 0:
                x0, _ = self._seat(i)
                self._person(i, round(x0 + (dx + 237 - x0) * q), 112 - (i % 3) * 3 - round(18 * q), "walk", "walk")
        if level > 0.55:  # 熱のゆらぎ
            pyxel.dither(0.5)
            for x in range(lw):
                pyxel.line(x, 14, x, 14 + (level - 0.5) * 14 + 2 * math.sin(x / 9 + f / 6), C["fire1"])
            pyxel.dither(1.0)

    @staticmethod
    def _chair(x, y):
        """横から見た、白いリクライニングチェア（体は _person の "lie" で、この上に寝る）。"""
        pyxel.rect(x - 9, y + 9, 24, 2, C["deck0"])   # 床の影
        for a, b in ((x - 7, x - 9), (x + 9, x + 12)):  # 脚は、下へ少し開く
            pyxel.line(a, y + 2, b, y + 9, C["metal2"])
            pyxel.line(a + 1, y + 2, b + 1, y + 9, C["metal1"])
        for n in range(5):  # 座面と背もたれ: 上が白、下が影
            col = C["towel0" if n < 3 else "metal2"]
            pyxel.line(x - 12, y + 1 + n, x + 8, y - 5 + n, col)
            pyxel.line(x + 7 + n, y - 3, x + 12 + n, y - 15, col)
        pyxel.rect(x + 12, y - 16, 5, 2, C["towel0"])  # 背もたれの上のふち

    def _outside(self):
        """クリアのご褒美: 夜の外気浴。残った人が、ゆったりととのっている。"""
        lw, dx, f, k = self.lw, self.dx, self.f, self.f - self.at
        for n, col in enumerate(("night0", "night1", "night1", "night2")):
            pyxel.rect(0, n * 20, lw, 20, C[col])
        rng = random.Random(5)
        for _ in range(46):
            x, y = rng.randrange(lw), rng.randrange(14, 62)
            if (f // 12 + x) % 7:
                pyxel.pset(x, y, C["towel0"])
        pyxel.circ(dx + 214, 30, 9, C["win0"])
        for x in range(-10, lw + 20, 22):
            isov.tree(x + (x * 7) % 9, 80, 0.8)
        pyxel.rect(0, 78, lw, 66, C["deck1"])
        for y in range(82, LOW_H, 7):
            pyxel.line(0, y, lw - 1, y, C["deck0"])
        stay = [i for i in range(len(self.show.guests)) if self.show.face(i) != "out"][:RESTERS]
        for n, i in sorted(enumerate(stay), key=lambda p: p[0] % 2):  # イスにもたれて、ほわほわ（奥の列から描く）
            row, m = n % 2, n // 2
            x, y = dx + 36 + m * 74 + row * 37, 87 + row * 18
            self._chair(x, y)
            self._person(i, x, y, "lie", "rest")
        for n in range(7):  # 夜風
            x = (f * 2 + n * 61) % (lw + 60) - 40
            y = 40 + n * 9 + round(2 * math.sin(f / 9 + n))
            pyxel.line(x, y, x + 16, y, C["water3"])
        if k < 10:  # とびらが開く: まん中から左右へ
            half = lw // 2 * k // 10
            pyxel.rect(0, 0, lw // 2 - half, LOW_H, C["cap"])
            pyxel.rect(lw // 2 + half, 0, lw, LOW_H, C["cap"])

    def _banner(self, text, col, grow):
        """大きな文字の札（2 倍）。"""
        n = self.font.font.text_width(text) + 4
        pyxel.rect(0, 0, n, 14, C["line"])
        self._text(2, 1, text, col)
        im = pyxel.Image(n, 14)
        im.blt(0, 0, pyxel.screen, 0, 0, n, 14)
        return im, n, grow

    def draw(self):
        s, end = self.show, self.phase == "end"
        clear = s.result == "clear" and end
        self.tool = self.game.master_tool(s.seat)
        banner = None
        if end:
            banner = self._banner(t.ONEMORE_RESULT[s.result], "pink" if s.result == "bust" else "gold", 1)
        (self._outside if clear else self._room)()
        self.low.blt(0, 0, pyxel.screen, 0, 0, self.lw, LOW_H)
        pyxel.cls(C["ui0"])
        quake = 0 if clear or self.phase != "pour" else (self.f % 2) * 2 * (self.tension() > 0.6)
        pyxel.blt(self.lw // 2 + quake, LOW_H // 2, self.low, 0, 0, self.lw, LOW_H, scale=2)
        if self.phase in ("pour", "choose", "aim") and self.beat < 6 and s.cups > 1:  # 鼓動に合わせて、ふちが赤く脈打つ
            wide = round((6 - self.beat) * 4 * self.tension())
            pyxel.dither(0.5)
            for x, y, w, h in ((0, 28, wide, 204), (self.w - wide, 28, wide, 204), (0, 232 - wide, self.w, wide), (0, 28, self.w, wide)):
                pyxel.rect(x, y, w, h, C["red"])
            pyxel.dither(1.0)
        if self.phase == "hold":  # 届いた瞬間: まわりが暗くなって、音も止まる
            pyxel.dither(0.5)
            pyxel.rect(0, 28, self.w, 204, C["line"])
            pyxel.dither(1.0)
        if self.phase == "goal":
            return self._draw_goals()
        self._draw_top()
        if self.phase == "clap":  # お客さんの顔にかからない、左右の空いた所に「パチパチ」
            for n, (x, y) in enumerate(((6, 48), (374, 40), (6, 126), (374, 96), (374, 68))):
                if (self.f - self.at + n * 7) % 24 < 15:
                    x, w = x + self.dx * 2, self.font.font.text_width(t.ONEMORE_CLAP_SOUND)
                    pyxel.rect(x - 3, y - 2, w + 6, 16, C["line"])
                    self._text(x, y, t.ONEMORE_CLAP_SOUND, "gold")
        if self.help:
            pyxel.rect(0, 232, self.w, 56, C["ui0"])
            pyxel.line(0, 232, self.w, 232, C["ui2"])
            uikit.button(self._buttons()["more"], t.ONEMORE_HELP_START if self.phase == "intro" else t.ONEMORE_HELP_BACK,
                         self.font.font, "primary")
            return self._draw_help()
        self._draw_bottom()
        if self.phase == "choose":
            uikit.button(self._buttons()["help"], t.ONEMORE_HELP_BUTTON, self.font.font, "normal")
        if banner and self.f - self.at > (12 if clear else 0):
            im, n, _ = banner
            y = 44 if clear else 78
            x = self.w // 2
            pyxel.rect(x - 100, y, 200, 48, C["line"])
            pyxel.rectb(x - 100, y, 200, 48, C["red" if s.result == "bust" else "gold"])
            pyxel.blt(x - n // 2, y + 17, im, 0, 0, n, 14, scale=2)
        if clear:
            rng = random.Random(1)
            for _ in range(70):  # 紙ふぶき
                x, y, v = rng.randrange(self.w), rng.randrange(-220, 0), rng.uniform(1.0, 2.4)
                yy = y + (self.f - self.at) * v
                if 28 < yy < 228:
                    pyxel.rect(x + 4 * math.sin(yy / 14), yy, 4, 4, C[rng.choice(("gold", "pink", "lime", "water2", "text"))])

    @staticmethod
    def _hearts(x, y, n):
        """お客さんのよろこびのハート（1 つ 14×12。18 ずつ並べる）。"""
        for i in range(n):
            for j, row in enumerate(HEART):
                for k, on in enumerate(row):
                    if on == "#":
                        pyxel.rect(x + i * 18 + k * 2, y + j * 2, 2, 2, C["text" if (j, k) == (1, 1) else "pink"])

    def _draw_star(self, x, y, up):
        """ファンのゲージ: 「看板熱波師」になる人数まで 10 マス。空きは枠だけで、今回ふえたぶんは緑（up: 0～1）。もうなっていれば、言葉で。"""
        s, star, before = self.show, c.FANS["star"], self.game.master_fans(self.show.seat)
        now = min(c.FANS["cap"], before + s.fans() * up)
        joy = onemore.hearts(s.goal) if s.result == "clear" else 0
        if before >= star:
            grew = s.fans() > 0 and before < c.FANS["cap"]
            line = t.ONEMORE_STAR_MORE[s.result if grew or s.result == "clear" else "same"]
            self._text(x, y, line, "gold")
            return self._hearts(x + self.font.font.text_width(line) + 10, y, math.ceil(joy * up))
        full = now >= star
        self._text(x, y, t.ONEMORE_STAR_FULL if full else t.ONEMORE_STAR, "gold" if full else "text")
        x += 92
        uikit.star_gauge(x, y, before, now)
        self._hearts(x + 138, y, math.ceil(joy * up))

    def _draw_goals(self):
        """目標の杯数をえらぶ札。少ないほど安全で、多いほどファンがふえる。"""
        s, k, font = self.show, c.UI_SCALE, self.font.font
        for y, h in ((0, 28), (232, 56)):
            pyxel.rect(0, y, self.w, h, C["ui0"])
        pyxel.line(0, 28, self.w, 28, C["ui2"])
        pyxel.line(0, 232, self.w, 232, C["ui2"])
        pyxel.dither(0.5)
        pyxel.rect(0, 29, self.w, 203, C["line"])
        pyxel.dither(1.0)
        pyxel.rect(0, 29, self.w, 23, C["ui0"])
        self._text(self.w // 2, 8, t.ONEMORE_GOALS_TITLE, "gold", True)
        for n, (x, y, w, h) in self.cards():
            on = n in self.goals
            uikit.panel((x, y, w, h), border="gold" if on else "ui2")
            mid, top = (x + w // 2) * k, y * k
            self._text(mid, top + 12, t.ONEMORE_CUPS.format(n=n), "gold" if on else "muted", True)
            for i in range(n):  # 桶の印
                pyxel.rect(mid - n * 6 + i * 12 + 1, top + 32, 10, 9, C["gold" if on else "ui2"])
            self._text(mid, top + 52, t.ONEMORE_GOALS[n], "text" if on else "muted", True)
            for i, line in enumerate(() if on else t.ONEMORE_LOCKED):
                self._text(mid, top + 78 + i * 16, line.format(n=n - 1), "muted", True)
            if on and not s.practice:
                self._text(mid, top + 74, t.ONEMORE_JOY, "text", True)
                self._hearts(mid - onemore.hearts(n) * 9 + 2, top + 92, onemore.hearts(n))
            if on:
                uikit.button((x + 5, y + h - 23, w - 10, 18), t.BTN_CHOOSE, font, "practice" if s.practice else "primary")
        self._text(self.w // 2, 34, t.ONEMORE_GOALS_NOTE[s.practice], "text", True)
        grow = self._grow()
        self._text(self.w // 2, 242 if grow else 252, t.ONEMORE_LIVES.format(lives=s.lives), "pink", True)
        self._text(self.w // 2, 260, grow, "text", True)

    def _grow(self):
        """おひらきになる人数を、ふやす方法。もう最大なら空。"""
        s = self.show
        return t.ONEMORE_ROOMY[s.next_life[0]].format(n=s.next_life[1], lives=s.lives + 1) if s.next_life else ""

    def _draw_help(self):
        """遊び方の札。目標の杯数と、出ていってよい人数は、その回のもの。"""
        s, w, h = self.show, 344, 188
        x, y = (self.w - w) // 2, 36
        pyxel.dither(0.5)
        pyxel.rect(0, 28, self.w, 204, C["line"])
        pyxel.dither(1.0)
        pyxel.rect(x, y, w, h, C["ui0"])
        pyxel.rectb(x, y, w, h, C["gold"])
        self._text(self.w // 2, y + 10, t.ONEMORE_HELP_TITLE, "gold", True)
        for i, line in enumerate(t.ONEMORE_HELP):
            yy = y + 34 + i * 22
            pyxel.circ(x + 22, yy + 6, 8, C["ui2"])
            self._text(x + 23, yy, str(i + 1), "text", True)
            self._text(x + 40, yy, line.format(n=s.goal, lives=s.lives), "text")
        pyxel.line(x + 12, y + 143, x + w - 13, y + 143, C["ui2"])
        for i, (practice, line) in enumerate(t.ONEMORE_HELP_MODES.items()):  # 本番と練習のちがい
            self._text(x + 16, y + 149 + i * 18, line, "lime" if practice == s.practice else "muted")

    def _draw_top(self):
        s, ox = self.show, self.lay.ox * c.UI_SCALE
        pyxel.rect(0, 0, self.w, 28, C["ui0"])
        pyxel.line(0, 28, self.w, 28, C["ui2"])
        self._text(ox + 10, 8, t.ONEMORE_GOAL.format(n=s.goal), "gold")
        if s.practice:
            self._text(ox + 12, 34, t.ONEMORE_PRACTICE, "lime")
        shown = s.cups - (self.phase == "pour" and self.f - self.at < SHOW_AT)
        for i in range(s.goal):  # 目標までの杯数: 桶の印がうまっていく
            x = ox + 92 + i * 17
            on = i < shown
            pyxel.rect(x, 9, 13, 11, C["gold" if on else "ui1"])
            pyxel.rectb(x, 9, 13, 11, C["gold" if on else "muted"])
            if i == s.goal - 1 and not on:  # さいごの 1 杯
                pyxel.rectb(x - 1, 8, 15, 13, C["pink" if (self.f // 10) % 2 else "gold"])
        self._text(ox + 232, 8, t.ONEMORE_CHEERS.format(n=self.cheers), "lime")
        self._text(ox + 340, 8, t.ONEMORE_OUT, "muted")
        out = self.faces.count("out")
        for i in range(s.lives):
            (pyxel.circ if i < out else pyxel.circb)(ox + 380 + i * 18, 14, 6, C["red" if i < out else "muted"])

    def _draw_gauge(self):
        """針と的。金がぴったり、緑がいい感じ、赤ははずれ。"""
        s, w = self.show, 360
        x, y = (self.w - w) // 2, 258
        self._text(self.w // 2, 238, t.ONEMORE_AIM, "gold", True)
        pyxel.rect(x - 2, y - 2, w + 4, 20, C["line"])
        pyxel.rect(x, y, w, 16, C["accent0"])
        for part, col in ((s.zone(), "plant1"), (s.zone() * onemore.PERFECT, "gold")):
            half = round(w / 2 * part)
            pyxel.rect(self.w // 2 - half, y, half * 2, 16, C[col])
        n = x + round(w * self.needle())
        pyxel.rect(n - 3, y - 6, 7, 28, C["line"])
        pyxel.rect(n - 2, y - 5, 5, 26, C["text"])

    def _draw_bottom(self):
        s, ox, b = self.show, self.lay.ox * c.UI_SCALE, self._buttons()
        pyxel.rect(0, 232, self.w, 56, C["ui0"])
        pyxel.line(0, 232, self.w, 232, C["ui2"])
        font = self.font.font
        if self.phase == "pour":
            self._text(self.w // 2, 242, t.ONEMORE_POUR.format(n=s.cups), "gold", True)
            if self.graded:
                self._text(self.w // 2, 262, t.ONEMORE_GRADE[self.graded], {"perfect": "lime", "good": "text", "miss": "pink"}[self.graded], True)
        elif self.phase == "clap":
            self._text(self.w // 2, 252, t.ONEMORE_CLAP, "gold", True)
        elif self.phase == "aim":
            self._draw_gauge()
        elif self.phase == "choose":
            red, sweat = self.faces.count("red"), self.faces.count("sweat")
            line = t.ONEMORE_RED.format(n=red) if red else t.ONEMORE_SWEAT.format(n=sweat) if sweat else t.ONEMORE_CALM
            self._text(ox + 14, 241, line, "pink" if red else "text")
            left = s.goal - s.cups
            self._text(ox + 14, 261, t.ONEMORE_LAST if left == 1 else t.ONEMORE_LEFT.format(n=left), "gold")
            uikit.button(b["close"], t.ONEMORE_CLOSE, font, "normal")
            uikit.button(b["more"], t.ONEMORE_MORE, font, "armed" if left == 1 and (self.f // 8) % 2 else "primary")
        elif self.phase == "end":
            up = min(1.0, (self.f - self.at) / 40)  # ご褒美の数字は、数え上がる
            new = s.result == "clear" and not s.practice and self.game.cup_best < s.goal < onemore.GOAL_MAX
            self._text(ox + 14, 241, t.ONEMORE_NEW_GOAL.format(n=s.goal + 1) if new else t.ONEMORE_END[s.result][0], "text")
            if not s.practice:
                self._draw_star(ox + 14, 261, up)
            else:
                change = self.game.practice_morale(s)
                text = (t.ONEMORE_MORALE_DONE if change is None else t.ONEMORE_MORALE.format(n=round(change)) if round(change)
                        else t.ONEMORE_MORALE_SAME)
                self._text(ox + 14, 261, text, "gold" if s.result == "clear" else "lime")
            tip = (self._grow() if s.result == "bust" else "") or (t.ONEMORE_PRACTICE_TIP[s.result] if s.practice else "") or t.ONEMORE_END[s.result][1]
            if tip and s.result != "clear":
                pyxel.rect(self.w // 2 - 130, 132, 260, 20, C["line"])
                self._text(self.w // 2, 136, tip, "text", True)
            if s.practice:  # 練習: もう一回か、熱波師の画面にもどるか
                uikit.button(b["close"], t.BTN_BACK, font, "normal")
            uikit.button(b["more"], *((t.ONEMORE_AGAIN, font, "practice") if s.practice else (t.ONEMORE_NEXT, font, "primary")))
