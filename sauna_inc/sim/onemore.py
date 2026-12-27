"""熱波師イベントの「もう一杯！」（設計書 7-212）: 目標の杯数まで粘れたらクリア。Pyxel には依存しない。

1 杯ごとに歓声がたまる。お客さんは熱さへの強さがちがい、顔で分かる（平気 → 汗 → 赤い顔。赤い顔は次の一杯でかならず出る）。
LIVES 人（水風呂とととのいイスの席でふえる）出たら「おひらき」で、歓声は少ししか残らない。どこで締めてもよいが、目標まで行くと 2 倍になる。
"""
import random

GUESTS = 12
LIVES = 3                # この人数が出たら、おひらき
ROOMY = (("water", 5), ("rest", 10), ("water", 10))   # 水風呂・ととのいイスの席がこの数になるごとに、もう 1 人ふえる
POWER = (3, 4, 5, 6, 6, 7, 7, 8)     # 何杯まで居られるか。ガチ勢は +SKILL2。熱波師の腕がよいと、+1 の人がふえる
SKILL2, POWER_LV = 2, 0.2
SURPRISE, SURPRISE_LV = 0.27, 0.04   # 1 杯で 2 杯ぶん熱くなる確率と、熱波師のレベルで減るぶん
CHEERS = (0, 0, 10, 25, 45, 75, 115, 170)  # その杯までにたまる歓声
GOAL_FIRST, GOAL_MAX = 4, 7          # えらべる目標の杯数。クリアした杯数の 1 つ上まで（goals_of）
TOUGH = {4: 0.6, 5: 1.4, 6: 2.2, 7: 3.05}   # 目標が多い回ほど、熱さに強い人が集まる（お客さんが余分に居られる杯数の平均）
CLEAR, BUST = 2.0, 0.3               # 歓声の倍率: 目標まで行った / おひらき
BUZZ_PER_CHEER = 1 / 250             # 歓声 1 で増える SNS の話題（ファンは 1 人）
# 水をかけるタイミング（針を止めた所）: 急に熱くなる確率に足す数と、その一杯の歓声の上乗せ
GRADES = {"perfect": (-1.0, 0.3), "good": (0.0, 0.0), "miss": (0.2, 0.0)}
PEAK = {4: 0.7, 5: 0.78, 6: 0.86, 7: 1.1}     # 目標の一杯の熱さ（heat）。少ない目標ほど、最後の一杯もやさしい
# 熱くなるほど、ずれが響く: 目標の一杯で、急に熱くなる確率に足す数（はじめは 0）と、外したときに 3 杯ぶん熱くなる確率
HEAT = {"perfect": 0.0, "good": 0.15, "miss": 0.6}
SCORCH = 0.5
ZONE = (0.42, 0.18)      # 「good」の的の幅（はじめ → 目標の一杯）。まん中の PERFECT ぶんが「perfect」
PERFECT = 0.35
SWEEP = (80, 36)         # 針が行って帰るフレーム数（はじめ → 目標の一杯）
KINDS = ("sauner", "bather", "worker", "sauner", "family")


def goals_of(best, practice=False):
    """これまでにクリアしたいちばん多い杯数 → えらべる目標。少ないほど安全で、多いほど歓声が大きい。練習は、はじめからぜんぶ。"""
    if practice:
        return tuple(range(GOAL_FIRST, GOAL_MAX + 1))
    return tuple(range(GOAL_FIRST, max(GOAL_FIRST, min(GOAL_MAX, best + 1)) + 1))


def lives_of(seats):
    """席の数 {"water": 水風呂, "rest": ととのいイス} → おひらきになる人数。"""
    return LIVES + sum(seats.get(kind, 0) >= n for kind, n in ROOMY)


def next_life(seats):
    """おひらきになる人数を 1 人ふやすのに、いちばん近い (席の種類, あと何席)。もう最大なら None。"""
    return min(((kind, n - seats.get(kind, 0)) for kind, n in ROOMY if seats.get(kind, 0) < n), key=lambda p: p[1], default=None)


def hearts(goal):
    """その目標をクリアしたときの、お客さんのよろこび（ハートの数 1～4）。"""
    return goal - GOAL_FIRST + 1


class Show:
    def __init__(self, seed, level=1, skills=(30, 50, 20), seats=None, goal=GOAL_FIRST, fresh=1.0, practice=False, seat="aufguss"):
        self.seat = seat     # 担当する熱波師の席（const.MASTER_SEATS）
        self.fresh, self.practice = fresh, practice  # イベントの盛り上がり（続けて開くと小さい）/ 練習（ファンも話題も増えない）
        self.rng = random.Random(seed)
        self.level = level
        self.lives, self.next_life = lives_of(seats or {}), next_life(seats or {})
        self.guests = []
        for i in range(GUESTS):
            skill = self.rng.choices((0, 1, 2), skills)[0]
            self.guests.append({"look": self.rng.randrange(1 << 16) | 1 << 12, "kind": KINDS[i % len(KINDS)],
                                "skill": skill, "left": self.rng.choice(POWER) + SKILL2 * (skill == 2)
                                + (self.rng.random() < POWER_LV * (level - 1))})
        nerve = random.Random(f"{seed}-nerve")
        self.base = [(g["left"], nerve.random()) for g in self.guests]
        self.set_goal(goal)
        self.cups = 0
        self.bonus = 0.0     # ぴったりで増えた歓声
        self.result = None   # clear / close / bust

    def set_goal(self, goal):
        """目標の杯数をきめる（1 杯目を注ぐ前）。来るお客さんの、熱さへの強さも変わる。"""
        self.goal = goal
        whole, part = divmod(TOUGH[goal], 1)
        for g, (left, x) in zip(self.guests, self.base):
            g["left"] = left + int(whole) + (x < part)

    def face(self, i):
        """お客さんの顔: ok 平気 / sweat 汗 / red 赤い顔（次でかならず出る）/ out もう出た。"""
        left = self.guests[i]["left"]
        return "out" if left <= 0 else "red" if left == 1 else "sweat" if left == 2 else "ok"

    def count(self, face):
        return sum(self.face(i) == face for i in range(len(self.guests)))

    def heat(self):
        """次の一杯の熱さ（0 から、目標の一杯で PEAK まで）。熱いほど的が狭く、針が速く、ずれが響く。"""
        return min(1.0, self.cups / max(1, self.goal - 1)) * PEAK[self.goal]

    def _ease(self, pair):
        return pair[0] + (pair[1] - pair[0]) * self.heat()

    def zone(self):
        """次の一杯の、的の幅（0～1）。目標に近いほど狭い。"""
        return self._ease(ZONE)

    def sweep(self):
        """次の一杯の、針が行って帰るフレーム数。目標に近いほど速い。"""
        return round(self._ease(SWEEP))

    def grade(self, at):
        """針を止めた所（0～1。0.5 が的のまん中）→ perfect / good / miss。"""
        off = abs(at - 0.5) * 2
        return "perfect" if off <= self.zone() * PERFECT else "good" if off <= self.zone() else "miss"

    def pour(self, grade="good"):
        """もう一杯。このとき出ていった人の番号を返す。"""
        if self.result:
            return []
        heat = self.heat()
        self.cups += 1
        slip, extra = GRADES[grade]
        slip += HEAT[grade] * heat
        n = min(self.cups, len(CHEERS) - 1)
        before, self.bonus = self.bonus, self.bonus + (CHEERS[n] - CHEERS[n - 1]) * extra
        gone = []
        for i, g in enumerate(self.guests):
            if g["left"] <= 0:
                continue
            hot = g["left"] > 1 and self.rng.random() < SURPRISE - SURPRISE_LV * self.level + slip
            scorch = hot and grade == "miss" and self.rng.random() < SCORCH * heat
            g["left"] -= 1 + hot + scorch
            if g["left"] <= 0:
                gone.append(i)
        if self.count("out") >= self.lives:
            self.result, self.bonus = "bust", before
        elif self.cups >= self.goal:
            self.result = "clear"
        return gone

    def close(self):
        """ここで締める。"""
        if self.cups and not self.result:
            self.result = "close"

    def fans(self):
        """歓声で増えるファン。"""
        return 0 if self.practice else round(self.cheers() * self.fresh)

    def buzz(self):
        """歓声で増える SNS の話題。"""
        return 0.0 if self.practice else self.cheers() * self.fresh * BUZZ_PER_CHEER

    def cheers(self):
        """いまの歓声（おひらきは前の杯までの一部、クリアは 2 倍）。"""
        pot = CHEERS[min(self.cups, len(CHEERS) - 1)] + self.bonus
        if self.result == "bust":
            return round((CHEERS[self.cups - 1] + self.bonus) * BUST)
        return round(pot * CLEAR) if self.result == "clear" else round(pot)
