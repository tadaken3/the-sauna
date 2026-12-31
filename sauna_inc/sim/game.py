"""店 1 つぶんの状態と、1 ティックの進行。Pyxel には依存しない。"""

import copy
import random

import const
from sim import business as biz
from sim import hat_log, onemore
from sim import incidents
from sim import quotes
from sim import titles
from sim import economy as eco
from sim import facilities as fa
from sim import goals
from sim import judging
from sim import location as loc
from sim import review
from sim import rivals
from sim import sameshi
from sim.customer import Customer
from sim.world import World, room_side

SALES_KEYS = ("bath", "meal", "sameshi", "shop")  # 入浴料 / 食事（通常メニュー）/ サ飯 / 売店


def _step_value(value, rng, direction):
    low, high, step = rng
    return max(low, min(high, value + step * direction))


class Game:
    def __init__(self, seed=None, location="tokyo", hard=False):
        self.rng = random.Random(seed)
        self.hard = hard           # ハードモード（const.HARD_*。開業のときに決まり、途中では変わらない）
        self.ages = {}             # 部屋の築月数 {部屋の id（文字）: 月}。ハードモードだけ数える
        self.location = location   # ステージ（sim/location.STAGES のキー）
        self.has_2f = bool(loc.STAGES.get(location, {}).get("wings"))  # 2 つの棟の店は、もう片方の棟を「2 階」として持つ
        stage = loc.STAGES.get(location, {})  # 開業時の幅はステージごと（start。なければ const.START_WIDTH）
        self.lot_width = min(stage.get("start", const.START_WIDTH), stage.get("width", const.START_WIDTH))
        self.west_width = self.lot_width      # 2 つの棟の店: 西館の幅（lot_width は東館）
        self.buzz = const.START_BUZZ          # SNS の話題
        self.regulars = loc.STAGES.get(location, {}).get("regulars", const.START_REGULARS)  # 常連
        self.month_served = 0    # 今月に帰った客（常連の計算用）
        self.month_happy = 0     # そのうち ★4 以上
        self.rank = const.START_RANK
        self.season_served = 0   # この季節に帰った客（ランキング用）
        self.season_happy = 0    # そのうち ★4 以上
        self.goal = 0            # sim/goals.GOALS の何番目に取り組んでいるか
        self.preopen = False     # 開店前（2 つめからの店）: 時間は止まっていて、部屋の移動はタダ。open_shop で開店
        self.won = False         # 1 位になったことがある
        self.boost = None        # 開催中のイベント {"name", "ticks", "arrival", "quality"}
        self.event_wait = 0      # 熱波師イベントが、また満額で盛り上がるまでの月数（そのあいだも開ける）
        self.tick = 0            # 今月に入ってからのティック数
        self.month = 0           # 開業からの通算月（0 = 1 年目 春の 1 か月目）
        self.funds = const.START_FUNDS
        self.sauna_temp = const.START_SAUNA_TEMP  # 新しいサウナ室の温度（経営メニューでは全室まとめて変える）
        self.rooms = []          # 部屋の一覧（dict: id / kind / floor / x / y / w / d / level）
        self.next_id = 1
        # 開業時の間取りはステージごと（なければ const.START_ROOMS）。7 つ目があれば、部屋の設定の上書き（薪ストーブなど）
        for kind, floor, x, side, w, d, *more in loc.STAGES[location].get("rooms", const.START_ROOMS):
            self._add_room(kind, floor, x, side, w, d).update(more[0] if more else {})
        self.price = const.START_PRICE
        self.sauna_temp = const.START_SAUNA_TEMP
        self.water_temp = const.START_WATER_TEMP
        self.bath_temp = const.START_BATH_TEMP
        self.loyly = const.START_LOYLY        # オートロウリュ: const.LOYLY_MINUTES の何番目か
        self.aufguss = const.START_AUFGUSS    # アウフグース: const.AUFGUSS_TIMES の何番目か
        self.reviews = []        # 直近の口コミ（★の数）
        self.review_keys = []    # 上と同じ順の、一言のキー
        self.sales = dict.fromkeys(SALES_KEYS, 0)  # 今月の売上
        self.history = []        # 過去の月の損益（新しいものが後ろ）
        self.staff = dict.fromkeys(const.STAFF_ROLES + const.MASTER_SEATS[1:])
        self.share = const.START_SHARE        # 熱波師が 2 人のときの、出番の分け方（const.MASTER_SHARES の何番目か）
        self.staff["front"] = self._new_staff(1, loc.STAGES[location]["wage"])  # 時給
        self.candidates = {}
        self.loan = const.HARD_LOAN if hard else 0  # ハードは借金つきで開業
        self.dirt = 0.0          # 汚れ 0〜100
        self.debt_months = 0     # 資金マイナスがつづいている月数
        self.hours = const.START_HOURS        # 営業時間（const.HOURS の何番目か）
        self.rules = dict(const.START_RULES)  # マナーのためのルール
        self.manners = const.START_MANNERS    # 店内の客のマナー（0〜100）
        self.brand = dict(const.START_BRAND, **loc.STAGES.get(location, {}).get("brand", {}))  # 店名とロゴ
        self.shop_name = ""  # 自分で入力したお店の名前（空なら brand の店名の前・後を使う）
        # お店ごとの印（思い出の一覧で同じお店をまとめる）。sim の乱数は使わない（同じ種なら同じ印）
        self.ads = {}  # 出している宣伝: キー → 残りの月数（const.ADS）
        self.unlocked = []  # 評判（★）で解放した施設（const.UNLOCK_RATING。下がっても解放のまま）
        self.items = []     # 買った小物（const.ITEMS）
        self.shark = 0      # まちかど金融（高利）の借金
        self.pledges = {}   # 点の宣言（7-214）: {発表の番号（0 から。文字）: 届いたときの倍率。0 は宣言しない}
        self.show_seen = False  # 「もう一杯！」の遊び方を、もう見たか
        self.cup_best = 0   # 「もう一杯！」でクリアした、いちばん多い杯数（7-212）
        self.guided = False        # 案内つきの店か（目標を進めるごとに、できることが増える。sim/goals.FEATURES）
        self.ever_loan = hard      # 一度でも借りたか（しばり「借金なしで 5 年」用）
        self.shikishi = []         # もらったサイン色紙（"influencer" / "tv" / 審査員のキー）。受付にならぶ
        self.water_temps = {}      # 水風呂の、部屋ごとの温度 {部屋の id（文字）: ℃}。ない部屋は店の水温（water_temp）
        self.ever_tv_cm = False    # テレビ CM を流したことがあるか（実績用）
        self.tv_cm_streak = 0      # テレビ CM を流しつづけている月数（とぎれると 0）
        self.tv_cm_year = False    # テレビ CM を 12 か月つづけて流したことがあるか（実績用）
        self.quotes = []           # 口コミの名言・迷言 [キー, ★]（新しいものがうしろ）
        self.year_stats = self._new_year_stats()  # 今年度（発表から次の発表まで）の数。年間レポート用
        self.guest_stats = self._new_guest_stats()       # 今月帰った客の内わけ: 客層・慣れごとの [組の数, ★の合計]
        self.guest_stats_last = self._new_guest_stats()  # 先月のぶん（経営 → 方針 → 客層を見る）
        self.incident = None       # 対応を待っている珍客・ハプニング（sim/incidents のキー）。セーブしない
        self.incident_wait = 0     # 次のできごとまで空ける月数
        self.incident_log = []     # これまでの対応 [キー, 結果]（a / b / a_lucky / b_lucky）。実績・年間レポート用
        self.theme = loc.STAGES[location].get("theme", "standard")   # 内装のテーマ（const.THEMES）。山あいは丸太小屋から
        self.facade = "standard"  # 外観（const.FACADES）
        self.statue = ""          # 中庭の銅像（const.STATUES。2 つの棟がある店だけ。"" はまだない）
        self.decor = []           # 飾り [{"kind", "floor", "x", "side"}]（1 列）
        self.spare_moves = []  # 前のセーブで部屋に買ってあった得意技。熱波師がいないあいだ預かって、次に雇った人にわたす
        self.fan_first = True  # 得意技の順が「うちわ → タオル → ブロワー」になったあとのセーブか（from_dict で使う）
        self.styles = {}    # サウナ室のこだわり: 部屋の id（文字）→ {選び方: 選んだもの}（const.STYLES。ないものは標準）
        self.month_ads = 0  # 今月の広告費（払ったときに引いてある。決算に出す）
        self.store_id = f"{random.Random(None if seed is None else f'store-{seed}').getrandbits(48):012x}"
        self.stock = dict.fromkeys(const.GOODS_ORDER, 0)  # グッズの在庫
        self.stock_new = dict.fromkeys(const.GOODS_SEASONAL, 0)  # そのうち、来年度の新作（4 月に型落ちしない）
        self.goods_auto = dict.fromkeys(const.GOODS_ORDER, "")  # 毎月はじめの自動の発注（const.GOODS_AUTO の名前。"" は発注しない）
        self.goods_sold = 0      # 今月売れたグッズ（SNS の話題用）
        self.month_goods = 0     # 今月のグッズの仕入れ代（払ったときに引いてある。決算に出す。処分で戻ったぶんは引く）
        self.goods_month = dict.fromkeys(const.GOODS_ORDER, 0)  # 今月売れた数（品ごと）
        self.goods_last = dict.fromkeys(const.GOODS_ORDER, 0)   # 先月売れた数（品ごと）
        self.goods_missed = 0    # 今月、売店に何もなくて売り逃した人数
        self.goods_wanted = dict.fromkeys(const.GOODS_ORDER, 0)       # 今月ほしがられた数（品ごと。品切れで買えなかったぶんも数える）
        self.goods_wanted_last = dict.fromkeys(const.GOODS_ORDER, 0)  # 先月ほしがられた数（毎月の発注のもと）
        self.goods_total = dict.fromkeys(const.GOODS_ORDER, 0)  # これまでに売れた数（品ごと。身につけて来る客の多さ）
        self.goods_missed_last = 0
        self.goods_fill = [0, 0]  # 今年度（発表から次の発表まで）に [品をほしがった組の数, ほしい品が棚にあった組の数]。審査の「物」のもと
        self.goods_history = []  # 月ごとの売れた数（品ごと。新しい月がうしろ。const.GOODS_HISTORY か月ぶん）
        self.sameshi = []        # 開発したサ飯（sim/sameshi.py。2 品まで）
        self.repair_auto = 0     # オート修繕: 傷みがこの % 以上の部屋を月末に直す（const.REPAIR_AUTO。0 はしない）
        self.month_repairs = 0   # 今月の修理代（故障。決算の「修繕費」に入る）
        self.rival_bonus = rivals.start_state(location)  # ライバルが設備を新しくして上がった点
        self.pressure = 1.0      # ライバルの 2 号店に取られて減った来店の倍率
        self.judgments = []      # ムシュランの発表の結果（年ごと。sim/judging.judge）
        self.visits = []         # 今年の覆面調査員の点
        self.fame = 1.0          # 受賞による来店の倍率（次の発表まで）
        self.ending = ""         # 出したエンディングのキー（まだなら空）
        self.chapter = {}        # 第 2 章: {"from": 始めたときの発表の回数, "month": 始めた月, "end": 結末の月}。始めていなければ空
        self.works = {}          # 二つめの名物の工事: {部屋の id（文字列）: 完成までのティック数}
        self.chapter_asked = False  # 第 2 章の案内を見て、返事をしたか（前のセーブを開いたときに 1 回だけ出すため）
        self.finale = ""         # 第 2 章の結末のキー（まだなら空）
        self._schedule_inspections()
        self._refresh_candidates()
        # 開業時の入浴料は、そのステージでサウナーが納得する額（東京は高く、地方都市は安い）。灼熱は、画面に出る目安に合わせる
        start = self.guide_price() if self.hard else self.fair_price("sauner")
        self.price = max(const.PRICE_RANGE[0], round(start / 100) * 100)
        self._reset_runtime()

    def _reset_runtime(self):
        """セーブしない部分（店内の客など）を作り直す。"""
        self.world = World(self.rooms, bool(self.stage.get("outdoor")), bool(self.stage.get("rooftop")), self.river(),
                           bool(self.stage.get("wings")))
        self._apply_items()
        self._apply_works()
        self._apply_ages()
        self.customers = []
        self.events = []         # このティックに起きたこと。画面の演出用（step のたびに消える）
        self.action_events = []  # 建設などの操作で起きたこと。画面側が読んで消す
        self._in_step = False
        self._repeat_acc = 0.0   # リピーターの割合をためて、こえたら次の客をリピーターにする（乱数を使わない）
        self.stats = dict.fromkeys(("arrived", "served", "totonou", "skips") + biz.TYPES, 0)
        self._business = self.business

    # --- 暦 -----------------------------------------------------------
    @property
    def year(self):
        return self.month // 12 + 1

    @property
    def season(self):
        return (self.month % 12) // const.MONTHS_PER_SEASON

    # --- 店の数字 -----------------------------------------------------
    @property
    def guests(self):
        return len(self.customers)

    @property
    def rating(self):
        n = max(0, const.REVIEW_PRIOR - len(self.reviews))  # 開業時の仮の口コミは、実際の口コミで置きかわる
        return (const.START_RATING * n + sum(self.reviews)) / (n + len(self.reviews))

    @property
    def open_rooms(self):
        """いま使える部屋（二つめの名物の工事中はのぞく）。"""
        return [r for r in self.rooms if str(r["id"]) not in self.works] if self.works else self.rooms

    @property
    def kinds(self):
        """建っている部屋の種類（部屋の数だけ。同じ種類が重なることもある）。"""
        kinds = [r["kind"] for r in self.open_rooms]  # 工事中の名物は、まだない
        return kinds + ["restaurant"] if "kura" in kinds else kinds  # 蔵の横丁は、食事処としても数える

    @property
    def levels(self):
        return [r["level"] for r in self.open_rooms]

    @property
    def business(self):
        return biz.business(self.kinds, self.has_2f)

    @property
    def rent(self):
        """月の家賃 = 基本（ロビー・廊下。建物の幅に比例）＋ 部屋のマス数 × マスあたり。広げるほど高くなる。"""
        # 更衣室は建物を横切るが、家賃はほかの部屋と同じ奥行きで数える（通路ぶんは基本の家賃に入っている）
        cells = sum(r["w"] * min(r["d"], const.ROOM_D) for r in self.rooms)
        base = self.stage["rent"] * self.rent_width / self.stage["width"]
        return round((round(base / 1000) * 1000 + self.stage["rent_cell"] * cells) * self.prices())

    @property
    def stage(self):
        return loc.STAGES[self.location]

    @property
    def width(self):
        """建物のいまの幅（マス）。増築で広がる。"""
        return self.lot_width

    def width_of(self, floor):
        """その階の幅。2 つの棟の店は、館ごとに増築するので、ちがうことがある。"""
        return self.west_width if self.wings and floor == 1 else self.lot_width

    @property
    def rent_width(self):
        """家賃や内装の費用を数えるときの幅（2 つの棟の店は、平均）。"""
        return (self.lot_width + self.west_width) / 2 if self.wings else self.lot_width

    @property
    def hall(self):
        """建物の右どなりに建て増した、名物の大きな部屋（1 階）。なければ None。"""
        return self.hall_on(0)

    def hall_on(self, floor):
        """その階の右どなりの、名物の大きな部屋。なければ None。"""
        return next((r for r in self.rooms if r["floor"] == floor and fa.zone(r["kind"]) == "hall"), None)

    @property
    def full_width(self):
        """名物の部屋もふくめた、敷地の幅（マス）。画面で見せる範囲。"""
        return max(self.width, self.width_of(1)) + max((r["w"] for r in self.rooms if fa.zone(r["kind"]) == "hall"), default=0)

    @property
    def unlock_rating(self):
        """評判（★）で解放する施設 → 要る★。ほかのステージの名物設備は入れない。"""
        return {k: v for k, v in const.UNLOCK_RATING.items() if self.landmark_open(k)}

    @property
    def floors(self):
        """いまある階の数。天空の水風呂を建てると（工事中から）、3 階ができる。"""
        return 1 + self.has_2f + any(r["floor"] == fa.SKY for r in self.rooms)

    def sky_bare(self):
        """天空の水風呂が開いているのに、奥の列にイスがないか（ないと、水風呂のあと下の階まで歩いて体が温まり直す）。"""
        return "sky" in self.kinds and not any(r["floor"] == fa.SKY and r["kind"] == "rest" for r in self.rooms)

    def landmark_open(self, kind):
        """名物なら、このステージのものか。二つめは、5 年目の結末のあと。名物でなければ True。"""
        return fa.landmark(kind) is None or (fa.landmark(kind) == self.location and (bool(self.ending) or not fa.second(kind)))

    def next_landmark(self):
        """次に建てられる名物の種類（1 つめ → 二つめの順）。もうなければ None。"""
        built = {r["kind"] for r in self.rooms}
        kinds = [k for k in fa.BUILDABLE if fa.landmark(k) and self.landmark_open(k) and k not in built]
        return min(kinds, key=fa.second, default=None)

    def landmarks(self):
        """このステージの名物ぜんぶ（1 つめ → 二つめ）。建てたものも、まだ建てられないものも。"""
        return sorted((k for k in fa.BUILDABLE if fa.landmark(k) == self.location), key=fa.second)

    def landmark_goal(self, kind=None):
        """このステージの名物設備を建てるまでに要るもの: (種類, [(条件, いま, 要る, 済んだか)])。もう建っていれば None。

        kind を渡すと、その名物のこと（建てたあとは built か work だけ。二つめは結末の前でも、ending と first を足して返す）。
        条件: rating ★（一度届けば、下がっても済み）/ floor2 2 階（2 階に建てるものだけ）/ extend 増築を最後まで（右どなりに建てるものだけ）/ funds 資金。
        """
        asked, kind = kind, kind or self.next_landmark()
        if kind is None:
            return None
        rows = []
        if asked and any(r["kind"] == kind for r in self.rooms):  # 名物のタブから、建てたものを見る
            done = kind in self.kinds
            return kind, [("built" if done else "work", 0, 1, done)]
        if fa.second(kind):
            first = any(r["kind"] == self.landmarks()[0] for r in self.rooms)
            if not self.landmark_open(kind):  # 二つめを、5 年目の結末の前に見る
                rows += [("ending", 0, 1, False), ("first", 0, 1, first)]
            elif not first:  # 結末のあとでも、1 つめを先に建てる
                rows.append(("first", 0, 1, False))
        if kind in const.UNLOCK_RATING:
            rows.append(("rating", int(self.rating * 10) / 10, const.UNLOCK_RATING[kind], self.is_unlocked(kind)))
        if fa.hall_floor(kind):
            rows.append(("floor2", int(self.has_2f), 1, self.has_2f))
        if fa.fixed_place(kind):
            rows.append(("extend", self.width, self.stage["width"], self.width >= self.stage["width"]))
        cost = self.build_cost(kind)
        rows.append(("funds", self.funds, cost, self.funds >= cost))
        return kind, rows

    def extend_step(self, floor=0):
        """つぎの増築で広がるマス（列）。もう広げられなければ 0。floor: 2 つの棟の店は、どちらの館か。"""
        return max(0, min(const.EXTEND_STEP, self.stage["width"] - self.width_of(floor)))

    def extend_cost(self, floor=0):
        """建物を外がわへ増築する費用。もう広げられなければ None。"""
        return self.stage["extend"] * self.extend_step(floor) or None

    def extend(self, floor=0):
        """建物を外がわ（右。西館は左）へ増築する。"""
        cost = self.extend_cost(floor)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        before, after = self.width_of(floor), self.width_of(floor) + self.extend_step(floor)
        if self.wings and floor == 1:
            self.west_width = after
        else:
            self.lot_width = after
        self._rooms_changed()
        self._emit(("extended", before, floor, after))  # 画面の演出用（広がったところが光る）
        return True

    def build_statue(self, kind):
        """中庭に銅像を建てる（建てかえるときも、同じ値段）。"""
        if not self.wings or kind not in const.STATUES or kind == self.statue or self.funds < const.STATUES[kind]["cost"]:
            return False
        self.funds -= const.STATUES[kind]["cost"]
        self.statue = kind
        return True

    def channels(self):
        """集客の経路ごとの強さ（開業時のふつうの店で、どれもおよそ 1）。"""
        a, b = const.RATING_ARRIVAL
        power = {"walk": 1.0, "word": a + b * self.rating, "sns": self.buzz, "regular": self.regulars}
        k = self.ad_power()
        for key in self.ads:  # 出している宣伝の上乗せ
            for channel, mult in const.ADS[key].get("boost", {}).items():
                power[channel] *= 1 + (mult - 1) * k
        return power

    # --- 宣伝 ---------------------------------------------------------
    def ad_power(self):
        """宣伝の効き目の倍率。ビギナー寄りの店ほどよく効く。"""
        return self._by_lean(const.POLICY_ADS)

    def ad_cost(self, key):
        spec = const.ADS[key]
        if spec.get("flat"):
            return spec["cost"]
        return int(round(spec["cost"] * self.stage["price"] / 10_000) * 10_000)

    def can_run_ad(self, key):
        return key not in self.ads and self.funds >= self.ad_cost(key)

    def ad_effect(self, key):
        """その宣伝で、来店がおよそ何 % ふえるか（求人広告は 0）。ステージの集客の経路で効き方がちがう。"""
        spec, weights, power = const.ADS[key], self.stage["channels"], self.channels()
        reach = sum(weights[k] * power[k] for k in weights) or 1.0
        k = self.ad_power()
        gain = sum(weights[ch] * power[ch] * (m - 1) * k for ch, m in spec.get("boost", {}).items()
                   if key not in self.ads)
        gain += weights["sns"] * spec.get("buzz", 0) * k
        return round(100 * gain / reach)

    def is_crowded(self):
        """店が満員ぎみか（宣伝で客をふやしても、入れない客と不満がふえるだけ）。

        最近の口コミでいちばん多い不満が「混んでいる」か、この季節に満員であきらめた回数が客の 1 割を超えたとき。
        """
        served = self.stats["served"]
        return self.top_complaint() == "crowded" or (served >= 10 and self.stats["skips"] > 0.1 * served)

    def _tv_cm_on_air(self):
        """テレビ CM が流れているあいだ、サウナ室にテレビがあれば、うちの店の CM が映る（ニュースと、SNS の話題が少し）。"""
        room = next((r for r in self.rooms if self.style(r["id"]).get("sound") == "tv"), None)
        if room is None:
            return
        self.buzz = min(const.BUZZ_MAX, self.buzz + const.TV_CM_SEEN_BUZZ)
        self.events.append(("tv_cm_seen", room["id"], 0, 0))

    def run_ad(self, key):
        """宣伝を出す（お金はすぐ払う）。"""
        if not self.can_run_ad(key):
            return False
        spec, cost = const.ADS[key], self.ad_cost(key)
        self.funds -= cost
        self.month_ads += cost
        self.ads[key] = spec["months"]
        if key == "tv_cm":
            self.ever_tv_cm = True
            self._tv_cm_on_air()
        if "buzz" in spec:
            self.buzz = min(const.BUZZ_MAX, self.buzz + spec["buzz"] * self.ad_power())
        if "staff" in spec:  # 求人広告: すぐ全役職に応募が来る
            weights = [a + b for a, b in zip(self.stage["staff"], spec["staff"])]
            for role in const.STAFF_ROLES:
                if not self.staff[role] or (role == "aufguss" and not self.staff["aufguss2"]):
                    self.candidates[role] = self._applicants(role, weights, const.CANDIDATES_MAX)
        return True

    def boost_value(self, key):
        """開催中のイベントの効果。arrival は倍率、quality は上乗せ。"""
        if self.boost is None:
            return 1.0 if key == "arrival" else 0.0
        return self.boost[key]

    @property
    def bankrupt(self):
        return self.debt_months >= const.DEBT_MONTHS_LIMIT

    def guest_lean_parts(self):
        """客層のかたむきを作っているもの [(名前, 見せる値, 効き目)]。効き目がプラスはガチ勢寄り、マイナスはビギナー寄り。"""
        k, out = const.LEAN, []
        temps = [r["temp"] for r in self.open_rooms if r.get("temp") is not None and fa.fixed_temp(r["kind"]) is None]
        mild = len({r["kind"] for r in self.rooms if r["kind"] in fa.MILD_KINDS})
        if mild:  # スチーム・塩サウナ（低温で、ビギナーが入りやすい）
            out.append(("mild", mild, k["mild"] * mild))
        if temps:  # サウナ室の温度の平均（ぬるめの部屋もある店は、ビギナーも入りやすい）
            base, span, w = k["heat"]
            temp = round(sum(temps) / len(temps))
            out.append(("heat", temp, w * max(-1.0, min(1.0, (temp - base) / span))))
        if set(fa.WATER_KINDS) & set(self.kinds):  # いちばん冷たい水風呂
            base, span, w = k["cold"]
            temp = self.coldest_water()
            icy_base, icy_span, icy_w = k["icy"]  # 12℃ より下は、さらにガチ勢寄り（1 けたの水風呂）
            icy = icy_w * max(0.0, min(1.0, (icy_base - temp) / icy_span))
            out.append(("cold", temp, w * max(-1.0, min(1.0, (base - temp) / span)) + icy))
        if any(r.get("stove") in ("wood", "stone") for r in self.open_rooms):
            out.append(("stove", 0, k["stove"]))
        if self.loyly_room() and self.staff["aufguss"]:
            out.append(("loyly", 0, k["loyly"] * self.aufguss / (len(const.AUFGUSS_BONUS) - 1)))
            out.append(("fans", int(self.fans), k["fans"] * min(1.0, self.fans / const.FANS["star"])))
        if self.rules["silent"]:
            out.append(("silent", 0, k["silent"]))
        baths = len({r["kind"] for r in self.rooms if r["kind"] in fa.BATH_KINDS})
        if baths:
            out.append(("baths", baths, k["baths"] * min(baths, k["baths_max"])))
        for kind in ("restaurant", "lounge"):
            if kind in self.kinds:
                out.append((kind, 0, k[kind]))
        return [part for part in out if part[2]]

    def guest_lean(self):
        """客層のかたむき（-1 ビギナー寄り 〜 +1 ガチ勢寄り）。店の中身（温度・設備・ルール）で決まる。"""
        return max(-1.0, min(1.0, sum(w for _, _, w in self.guest_lean_parts())))

    def _by_lean(self, triple):
        """(ビギナー寄り, ふつう, ガチ勢寄り) の値から、いまのかたむきの値を取る。

        かたむきが const.LEAN_NAME までは「ふつう」のまま（どちらの設備もある店は、ふつうの客層）。そこから先で効きはじめる。
        """
        lean = self.guest_lean()
        a, b = (triple[1], triple[0]) if lean < 0 else (triple[1], triple[2])
        return a + (b - a) * max(0.0, abs(lean) - const.LEAN_NAME) / (1 - const.LEAN_NAME)

    def skill_mix(self):
        """来る客の慣れ（ビギナー / ふつう / ガチ勢）の割合。"""
        return [self._by_lean(col) for col in zip(*const.POLICY_SKILLS)]

    def _demand(self):
        d = biz.demand(self.kinds, self.levels, self.price / self.stage["price"], self.has_2f)  # 相場で割り引いて比べる
        arrival, fair = self._by_lean(const.POLICY_ARRIVAL), self._by_lean(const.POLICY_FAIR)
        for ctype, factor in loc.mix(self.location).items():
            d[ctype] *= factor * arrival
            d[ctype] *= (const.HOURS_WORKER if ctype == "worker" else const.HOURS_OTHERS)[self.hours]
        # ガチ勢寄りの店は、サウナーが高い料金でも納得する（そのぶん来店も落ちにくい）
        d["sauner"] *= min(const.PRICE_FACTOR_MAX, fair ** const.PRICE_ELASTICITY)
        return d

    def demand(self):
        """客層ごとの来店の強さ。灼熱は、目安よりずっと高い料金だと、どの客層も同じ割合でさらにへる。"""
        d = self._demand()
        if self.hard:
            over = self._over_fee(d)
            if over > 0:
                cut = (1 + over / const.HARD_FEE_FREE) ** -const.HARD_FEE_ELASTICITY
                d = {k: v * cut for k, v in d.items()}
        return d

    def guide_price(self, demand=None):
        """入浴料の目安: いちばん多い客層が納得する額。"""
        d = demand or self._demand()
        return self.fair_price(max(d, key=d.get))

    def _over_fee(self, demand=None):
        """料金が、目安の HARD_FEE_FREE 倍をどれだけこえているか（目安に対する割合）。"""
        return self.price / self.guide_price(demand) - const.HARD_FEE_FREE

    def fair_price(self, ctype):
        fair = biz.fair_price(self.kinds, self.levels, ctype) * self.stage["price"]
        return fair * self._by_lean(const.POLICY_FAIR) if ctype == "sauner" else fair

    def repeat_share(self):
        """来る客のうち、リピーターの割合（0〜1）: 来店のきっかけのうち、常連のぶん。

        新規は 通りすがり・口コミ・SNS で来る（宣伝で増える）。リピーターは、常連の厚み（regulars）が育つほど増える。
        """
        weights, power = self.stage["channels"], self.channels()
        reach = sum(weights[k] * power[k] for k in weights)
        return weights.get("regular", 0) * power["regular"] / reach if reach > 0 else 0.0

    def arrival_rate(self):
        weights, power = self.stage["channels"], self.channels()
        reach = sum(weights[k] * power[k] for k in weights)  # 店を知って来たくなる人の多さ
        rate = const.ARRIVAL_PER_TICK * reach * sum(self.demand().values())
        rate *= self.stage["season"][self.season]
        rate *= self.boost_value("arrival") * self.fame * self.pressure * (1 + self.fans_bonus())
        return rate * (const.FACADE_POINTS["arrival"] if self.facade_matches() else 1.0)

    def extra_price(self, fac):
        return fa.FACILITIES[fac.kind]["price"]

    # --- ブランド（店名・ロゴ・グッズ）-----------------------------------
    _BRAND_SIZES = {"mark": len(const.LOGO_MARKS), "color": len(const.LOGO_COLORS),
                    "frame": len(const.LOGO_FRAMES), "name_a": 6, "name_b": 6}

    def change_brand(self, part, direction):
        """ロゴ・店名の部品を 1 つ送る（ぐるっと回る）。店名の部品を変えたら、入力した名前はやめる。"""
        self.brand[part] = (self.brand[part] + direction) % self._BRAND_SIZES[part]
        if part in ("name_a", "name_b"):
            self.shop_name = ""

    @staticmethod
    def clean_name(name):
        """入力された名前を整える: 改行などをのぞき、前後の空白を取り、NAME_MAX 字まで。"""
        text = "".join(ch for ch in str(name or "") if ch.isprintable() or ch == "\u3000").strip()  # 全角の空白は残す
        return text[:const.NAME_MAX]

    def rename(self, name):
        """お店の名前を自分で決める。空なら店名の部品の名前にもどる。整えた名前を返す。"""
        self.shop_name = self.clean_name(name)
        return self.shop_name

    # --- グッズ（7-128）: まとめて仕入れて在庫を持つ。売値は相場で決まっていて、変えられない -------
    @staticmethod
    def _lot(item, size):
        """その量で仕入れる (個数, 1 個の値段)。"""
        _, units, price = next(row for row in const.GOODS_LOTS if row[0] == size)
        g = const.GOODS[item]
        return int(g["lot"] * units), int(round(g["cost"] * price))

    def order_units(self, item, size="normal"):
        return self._lot(item, size)[0]

    def order_cost(self, item, size="normal"):
        units, unit_cost = self._lot(item, size)
        if self.stock[item] + units > const.STOCK_MAX:
            return None
        return unit_cost * units

    def order(self, item, size="normal"):
        """グッズをまとめて発注する（すぐ届く）。size: 少なめ・ふつう・大量（const.GOODS_LOTS）。"""
        cost = self.order_cost(item, size)
        if cost is None or cost > self.funds:
            return False
        self.funds -= cost
        self.month_goods += cost
        self.stock[item] += self.order_units(item, size)
        if item in self.stock_new and self.new_season_goods():  # 年度替わりの前に仕入れたぶんは、来年度の新作
            self.stock_new[item] += self.order_units(item, size)
        return True

    @staticmethod
    def _unit_cost(item, units):
        """その個数をまとめて仕入れるときの 1 個の値段（多いほど安い。const.GOODS_LOTS の刻み）。"""
        g, price = const.GOODS[item], const.GOODS_LOTS[0][2]
        for _, size, mult in const.GOODS_LOTS:
            if units >= int(g["lot"] * size):
                price = mult
        return int(round(g["cost"] * price))

    def auto_units(self, item, mode=None):
        """毎月の発注でとどく個数: 先月ほしがられた数 × const.GOODS_AUTO の倍率（在庫の上限まで）。

        ほしがられた数は、売れた数に、品切れで買えなかったぶんを足したもの（売り切れた月のあとに、少ないまま続かないように）。
        先月だれもほしがらなければ、在庫が空のときだけ少なめの量。在庫があるなら、とどかない。
        """
        mode = self.goods_auto[item] if mode is None else mode
        mult = dict(const.GOODS_AUTO).get(mode)
        if mult is None:
            return 0
        sold = self.goods_wanted_last[item]
        if sold > 0:
            units = max(const.GROUP, int(round(sold * mult)))
        else:
            units = self.order_units(item, const.GOODS_LOTS[0][0]) if self.stock[item] == 0 else 0
        return max(0, min(units, const.STOCK_MAX - self.stock[item]))

    def auto_cost(self, item, mode=None):
        units = self.auto_units(item, mode)
        return units * self._unit_cost(item, units)

    def _auto_order(self, item):
        """その品の毎月の発注を 1 回ぶん行う。(払ったお金, できたか) を返す（とどく数が 0 なら (0, True)）。"""
        units = self.auto_units(item)
        if units == 0:
            return 0, True
        cost = units * self._unit_cost(item, units)
        if cost > self.funds:
            return 0, False
        self.funds -= cost
        self.month_goods += cost
        self.stock[item] += units
        if item in self.stock_new and self.new_season_goods():
            self.stock_new[item] += units
        return cost, True

    def set_goods_auto(self, item, mode):
        """毎月の自動の発注を決める。mode: 先月の 8 割・同じ・1.2 倍（const.GOODS_AUTO）。"" でやめる。

        在庫があっても、月のはじめに、先月売れた数に合わせた量がとどく。入れたときに在庫がなければ、その場で 1 回ぶん仕入れる。
        """
        if item not in self.goods_auto or mode not in ("",) + tuple(row[0] for row in const.GOODS_AUTO):
            return False
        self.goods_auto[item] = mode
        if mode and self.stock[item] == 0 and "shop" in self.kinds:
            self._auto_order(item)
        return True

    def _auto_orders(self):
        """月のはじめ: 自動の発注（在庫があっても、先月売れた数に合わせて仕入れる）。お金が足りない品はとばす。"""
        if "shop" not in self.kinds:
            return
        paid, failed = 0, 0
        for item in const.GOODS_ORDER:
            cost, ok = self._auto_order(item)
            paid += cost
            failed += not ok
        if paid:
            self.events.append(("auto_ordered", 0, 0, paid))
        if failed:
            self.events.append(("auto_order_failed", 0, 0, failed))

    def new_season_goods(self):
        """いま仕入れるハット・T シャツが、来年度の新作になるか（年度替わりの前の const.GOODS_NEW_MONTHS か月）。"""
        return 12 - self.month % 12 <= const.GOODS_NEW_MONTHS

    def goods_old(self, item):
        """4 月に型落ちする在庫の数（今年度のぶん。新作と、型落ちしない品は数えない）。"""
        return max(0, self.stock[item] - self.stock_new[item]) if item in self.stock_new else 0

    def goods_score(self, shelf=None):
        """審査の「物」の点（調査員が売店に寄ったとき）: 品ぞろえが 7 割、自分の店のグッズがあれば 3 割。

        品ぞろえは、今年度に「ほしい品が棚にあった」客の割合（1 年の品切れの少なさ）。調査員が来た日の棚だけでは決めない。
        まだほとんど売れていない店は、いまの棚（shelf。なければ在庫のある品の割合）で見る。
        """
        wanted, got = self.goods_fill
        if wanted >= const.GOODS_FILL_MIN:
            shelf = got / wanted
        elif shelf is None:
            shelf = len(self.in_stock()) / len(const.GOODS_ORDER)
        return round(const.ASPECT_MAX * (0.7 * shelf + 0.3 * (self.goods_kinds() >= 1)))

    def in_stock(self):
        """いま在庫のある品（品の順）。"""
        return [k for k in const.GOODS_ORDER if self.stock[k] > 0]

    def goods_margin(self, item):
        """その品が 1 個売れたときのもうけ（ふつうの量で仕入れたとして）。"""
        return const.GOODS[item]["price"] - const.GOODS[item]["cost"]

    def goods_months_left(self, item):
        """いまの在庫が、先月の売れ行きであと何か月もつか。先月売れていなければ None。"""
        sold = self.goods_last[item]
        return self.stock[item] / sold if sold > 0 else None

    @staticmethod
    def goods_like(item, customer):
        """その客が、その品をどれくらい好むか（えらぶときの重み）。"""
        likes = const.GOODS_LIKES[item]
        weight = likes.get(customer.ctype, likes["other"])
        if customer.skill == 2:
            weight *= likes.get("gachi", 1.0)
        elif customer.skill == 0:
            weight *= likes.get("beginner", 1.0)
        return weight

    def goods_appeal(self, customer=None):
        """売店に寄った客がグッズを買う確率（0〜1）。★・SNS の話題・熱波師のファンが多いほど高い。

        customer を渡すと、その人の買いやすさ（サウナーはよく買う）をふくめる。なければ店の売れ行き（画面に出す値）。
        """
        a = const.GOODS_APPEAL
        rating = max(0.0, min(1.0, (self.rating - a["rating_from"]) / a["rating_span"]))
        buzz = max(0.0, min(1.0, self.buzz / const.BUZZ_MAX))
        fans = max(0.0, min(1.0, self.fans / a["fans_full"])) if self.staff["aufguss"] else 0.0
        extra = 0.0
        if customer is not None and customer.ctype == "sauner":
            extra = a["gachi"] if customer.skill == 2 else a["sauner"]
        return min(1.0, a["base"] + a["rating"] * rating + a["buzz"] * buzz + a["fans"] * fans + extra)

    def goods_owners(self, item):
        """その品を身につけて来る客の割合（0〜const.GOODS_OWNERS["max"]）。これまでに売れた数で決まる。見た目だけ。"""
        o = const.GOODS_OWNERS
        return min(o["max"], o["max"] * self.goods_total[item] / o["full"])

    def goods_storage(self):
        """いまの在庫の保管代（月）。ステッカーはかさばらないので安い。"""
        return sum(const.GOODS[k].get("storage", const.STORAGE_PER_ITEM) * n for k, n in self.stock.items())

    def sell_goods(self, customer):
        """売店に寄った客が、在庫のある品を好みで 1 つ買う。買ったものを返す（なければ None）。

        買うかどうかは店の人気しだい（goods_appeal）。何も置いていなければ、売り逃しに数える。
        """
        if "shop" not in self.kinds or self.rng.random() >= self.goods_appeal(customer):
            return None
        want = self.rng.choices(const.GOODS_ORDER, [self.goods_like(k, customer) for k in const.GOODS_ORDER])[0]
        self.goods_wanted[want] += const.GROUP  # ほしかった品（なくても数える）
        items = self.in_stock()
        self.goods_fill[0] += 1
        self.goods_fill[1] += want in items
        if not items:
            self.goods_missed += const.GROUP
            return None
        # ほしい品がなければ、ある品から好みでえらぶ
        item = want if want in items else self.rng.choices(items, [self.goods_like(k, customer) for k in items])[0]
        units = min(self.stock[item], const.GROUP)  # グループの人数ぶん買う（在庫が足りなければあるだけ）
        self.stock[item] -= units
        if item in self.stock_new:  # 今年度のぶんから先に売れる
            self.stock_new[item] = min(self.stock_new[item], self.stock[item])
        self.goods_month[item] += units
        self.goods_total[item] += units
        self.goods_sold += units  # 身につけた人・貼った人は歩く広告
        self.pay(const.GOODS[item]["price"] * units, customer.x, customer.y, "shop", const.GOODS[item]["price"])
        if self.stock[item] == 0:
            self.events.append(("sold_out", 0, 0, item))
        return item

    def _close_goods(self):
        """月末: 売れた数をしめる。4 月はハットと T シャツが型落ち（仕入れ値の半分で処分）。そのあと、毎月の発注。"""
        if any(self.goods_month.values()):
            best = max(const.GOODS_ORDER, key=lambda k: self.goods_month[k] * self.goods_margin(k))
            self.events.append(("goods_report", self.goods_month[best], self.goods_month[best] * self.goods_margin(best), best))
        self.goods_last, self.goods_month = self.goods_month, dict.fromkeys(const.GOODS_ORDER, 0)
        self.goods_history = (self.goods_history + [dict(self.goods_last)])[-const.GOODS_HISTORY:]
        self.goods_missed_last, self.goods_missed = self.goods_missed, 0
        self.goods_wanted_last, self.goods_wanted = self.goods_wanted, dict.fromkeys(const.GOODS_ORDER, 0)
        for item, rate in const.GOODS_SPOIL.items():
            self.stock[item] -= int(self.stock[item] * rate)
        if self.month % 12 == 0:  # 年度替わり
            back = 0
            for item in const.GOODS_SEASONAL:  # 今年度のぶんだけ処分する。年度替わりの前に仕入れた新作は残る
                back += int(self.goods_old(item) * const.GOODS[item]["cost"] * const.GOODS_CLEARANCE)
                self.stock[item], self.stock_new[item] = self.stock_new[item], 0
            if back:
                self.funds += back
                self.month_goods -= back
                self.events.append(("clearance", 0, 0, back))
        self._auto_orders()

    # --- サ飯（sim/sameshi.py）-----------------------------------------
    def cook_level(self):
        s = self.staff["cook"]
        return s["level"] if s else 0

    def sameshi_slots(self):
        """いま持てるサ飯の数（調理のレベルで決まる。食事処がなければ 0）。"""
        if "restaurant" not in self.kinds:
            return 0
        k, level = const.SAMESHI, self.cook_level()
        extra = const.KURA_SAMESHI if "kura" in self.kinds and level >= k["level"] else 0  # 蔵の横丁: もう 1 品
        return (2 if level >= k["second_level"] else (1 if level >= k["level"] else 0)) + extra

    def sameshi_extras_open(self):
        return self.cook_level() >= const.SAMESHI["extra_level"]

    def sameshi_cost(self):
        return int(round(const.SAMESHI["cost"] * self.stage["price"] / 10_000) * 10_000)

    def sameshi_block(self, slot, main, taste, extra="none"):
        """その枠にその品を開発できない理由（"restaurant" / "level" / "extra" / "same" / "funds"）。できるなら None。"""
        if "restaurant" not in self.kinds:
            return "restaurant"
        if (main not in const.SAMESHI_MAINS or taste not in const.SAMESHI_TASTES or extra not in const.SAMESHI_EXTRAS
                or not 0 <= slot <= len(self.sameshi) or slot >= self.sameshi_slots()):
            return "level"
        if extra != "none" and not self.sameshi_extras_open():
            return "extra"
        if any((d["main"], d["taste"], d["extra"]) == (main, taste, extra) for d in self.sameshi):
            return "same"
        if self.funds < self.sameshi_cost():
            return "funds"
        return None

    def develop_sameshi(self, slot, main, taste, extra="none"):
        """サ飯を開発する（slot 番目。もうあれば作り直しで、売れた数は 0 から）。"""
        if self.sameshi_block(slot, main, taste, extra):
            return False
        self.funds -= self.sameshi_cost()
        self.month_repairs += self.sameshi_cost()  # 決算では修繕費（設備）に入れる
        dish = sameshi.new(main, taste, extra)
        if slot < len(self.sameshi):
            self.sameshi[slot] = dish
        else:
            self.sameshi.append(dish)
        return True

    def rename_sameshi(self, slot, name):
        """サ飯の名前を自分で決める。空なら組み合わせの名前にもどる。"""
        text = self.clean_name(name)[:const.SAMESHI_NAME_MAX]
        self.sameshi[slot]["name"] = text
        return text

    def sameshi_power(self):
        """サ飯の出来（1.0）。調理スタッフがいない・レベルが足りないと、味が落ちる。"""
        return 1.0 if self.cook_level() >= const.SAMESHI["level"] else const.SAMESHI["weak"]

    def sameshi_draw(self, ctype):
        """その客層が食事処に寄る確率の倍率（相性のよいサ飯があると上がる。段階が上がるほど効く）。"""
        dish = sameshi.best(self.sameshi, ctype)
        if dish is None:
            return 1.0
        k = const.SAMESHI
        steps = len(k["stages"])
        return 1.0 + k["draw"] * sameshi.fit(dish, ctype) * (sameshi.stage(dish) + 1) / steps * self.sameshi_power()

    def sameshi_price(self, dish, fac=None):
        """サ飯 1 人前の値段（通常メニュー + 段階ごとの上乗せ）。"""
        base = self.extra_price(fac) if fac else fa.FACILITIES["restaurant"]["price"]
        return base + const.SAMESHI["premium"][sameshi.stage(dish)]

    def serve_sameshi(self, customer):
        """食事処に来た客が、サ飯を頼むか決める。頼んだ品を返す（頼まなければ None。通常メニューを食べる）。"""
        dish = sameshi.best(self.sameshi, customer.ctype)
        if dish is None:
            return None
        a, b = const.SAMESHI["order"]
        dish["seen"][customer.ctype] += const.GROUP
        if self.rng.random() >= (a + b * sameshi.fit(dish, customer.ctype)) * self.sameshi_power():
            return None
        before = sameshi.stage(dish)
        dish["sold"] += const.GROUP
        dish["month"] += const.GROUP
        dish["orders"][customer.ctype] += const.GROUP
        if sameshi.stage(dish) > before:
            self.events.append(("sameshi_stage", self.sameshi.index(dish), 0, sameshi.stage(dish)))
        return dish

    def sameshi_gain(self, dish, ctype):
        """サ飯を食べた客の、満足の上乗せの倍率（通常メニューの満足にかける）。"""
        return 1.0 + const.SAMESHI["gain"][sameshi.stage(dish)] * sameshi.fit(dish, ctype) * self.sameshi_power()

    def sameshi_judge(self, dish, ctype):
        """審査の「サ飯」の質にかける倍率。"""
        steps = len(const.SAMESHI["stages"])
        return 1.0 + (const.SAMESHI["judge"] * sameshi.fit(dish, ctype) * (sameshi.stage(dish) + 1) / steps
                      * self.sameshi_power())

    def _close_sameshi(self):
        """月末: サ飯の売れた数をしめる。"""
        for dish in self.sameshi:
            dish["last"], dish["month"] = dish["month"], 0

    def goods_kinds(self):
        """在庫のあるグッズの種類の数。"""
        return len(self.in_stock())

    def pay(self, amount, x, y, category, each=None):
        """売上を受け取る。amount: グループ（GROUP 人）全体の額。each: 1 人が払う額（画面の「＋¥800」に出す）。"""
        self.funds += amount
        self.sales[category] += amount
        self.events.append(("pay", x, y, amount if each is None else each))

    def admit_next(self, fac):
        """空いた席に、行列の先頭を入れる。"""
        while fac.queue:
            spot = fac.free_spot()
            if spot is None:
                return
            fac.queue.pop(0).enter(fac, spot)
            for position, waiting in enumerate(fac.queue):  # 行列を前に詰める
                waiting.move_in_queue(position)

    # --- スタッフの働きが効くところ -----------------------------------
    def skill(self, role):
        """その役職の実力（レベル × やる気による働き）。いなければ 0。"""
        s = self.staff[role]
        if not s:
            return 0.0
        a, b = const.MORALE_PERFORMANCE
        return s["level"] * (a + b * s["morale"] / 100)

    def masters_clean(self):
        """熱波師が、清掃を手伝っているか（アウフグースをする部屋がないあいだ）。"""
        return bool(self.staff["aufguss"]) and self.loyly_room() is None

    def clean_skill(self):
        """掃除の実力。ロウリュの部屋がないあいだは、熱波師も同じだけ手伝う。"""
        helpers = const.MASTER_SEATS if self.masters_clean() else ()
        return self.skill("clean") + sum(self.skill(seat) for seat in helpers)

    def masters(self):
        """いる熱波師と、出番の割合 [(席, スタッフ, 割合)]。1 人なら 1.0、2 人なら出番の分け方どおり。"""
        first, second = (self.staff[seat] for seat in const.MASTER_SEATS)
        if not first:
            return []
        if not second:
            return [(const.MASTER_SEATS[0], first, 1.0)]
        a, b = const.MASTER_SHARES[self.share]
        return [(const.MASTER_SEATS[0], first, a / (a + b)), (const.MASTER_SEATS[1], second, b / (a + b))]

    def master_skill(self):
        """アウフグースの腕: 出番の割合でならした、熱波師の実力。"""
        return sum(w * self.skill(seat) for seat, _, w in self.masters())

    def _master_trait(self, name):
        """熱波師の特徴の効き目（倍率）を、出番の割合でならす。"""
        return sum(w * (const.TRAIT[name] if s.get("trait") == name else 1.0) for _, s, w in self.masters()) or 1.0

    def master_shows(self, seat):
        """その熱波師の、1 日の出番の数。"""
        return next((const.AUFGUSS_TIMES[self.aufguss] * w for st, _, w in self.masters() if st == seat), 0)

    def change_share(self, direction):
        self.share = max(0, min(len(const.MASTER_SHARES) - 1, self.share + direction))

    def applicants(self, role):
        """その席に応募している人（2 人目の熱波師は、熱波師の応募者から）。"""
        return self.candidates.get("aufguss" if role in const.MASTER_SEATS else role) or []

    def _leave(self, role):
        """その席の人がいなくなる。ファンもその人といなくなる。1 人目の熱波師がいなくなったら、2 人目が 1 人目になる。"""
        if role == "clean" and self.repair_auto:  # 直す人がいなくなった（設定はそのまま。次の人をやとえば、また動く）
            self._emit(("auto_repair_stopped", 0, 0, 0))
        first, second = const.MASTER_SEATS
        self.staff[role] = None
        if role == first and self.staff[second]:
            self.staff[first], self.staff[second] = self.staff[second], None

    def trait(self, role):
        """その役職のスタッフの特徴（const.STAFF_TRAITS）。いない・特徴がなければ None。"""
        s = self.staff[role]
        return s.get("trait") if s else None

    def use_ticks(self, fac):
        ticks = fac.use_ticks
        if fac.group == "reception":
            skill = self.skill("front")
            a, b, low = const.RECEPTION_STAFF
            ticks *= max(low, a - b * skill) if skill else const.RECEPTION_NO_STAFF
            if self.trait("front") == "quick":
                ticks *= const.TRAIT["quick"]
        return max(1, round(ticks))

    def loyly_room(self):
        """熱波師がアウフグースをする部屋（ロウリュサウナ。なければサウナシアター）。どちらもなければ None。"""
        for kind in fa.LOYLY_KINDS:
            room = next((r for r in self.rooms if r["kind"] == kind), None)
            if room is not None:
                return room
        return None

    def auto_loyly_room(self):
        """オートロウリュが動く部屋（ロウリュができるストーブのロウリュサウナ）があるか。シアターは自前なので数えない。"""
        return any(r["kind"] == "loyly" and const.STOVE[r["stove"]]["loyly"] > 0 for r in self.rooms)

    def auto_loyly_bonus(self):
        """オートロウリュによるサウナの質の上乗せ（熱波師がいなくても付く）。"""
        return const.AUTO_LOYLY_BONUS[self.loyly]

    def aufguss_bonus(self):
        """アウフグースによるサウナの質の上乗せ（熱波師がいて、回数が「なし」でないとき）。"""
        return const.AUFGUSS_BONUS[self.aufguss] * min(1.0, self.master_skill() / 3) * self._master_trait("power")

    def loyly_bonus(self):
        """ロウリュサウナの質の上乗せ: オートロウリュ + アウフグース。"""
        return self.auto_loyly_bonus() + self.aufguss_bonus()

    def aufguss_show(self):
        """アウフグースの盛り上がり（0〜1）: 1 日の回数 × 熱波師の腕。熱波師がいなければ 0。"""
        if not self.staff["aufguss"]:
            return 0.0
        often = const.AUFGUSS_BONUS[self.aufguss] / max(const.AUFGUSS_BONUS)
        return often * (0.4 + 0.6 * min(1.0, self.master_skill() / 3))

    # --- サウナ室のこだわり ----------------------------------------------
    def style_parts(self, room_id):
        room = self.room(room_id)
        return const.STYLE_SETS.get(room["kind"], ()) if room else ()

    def style(self, room_id):
        """その部屋のこだわり {選び方: 選んだもの}（選んでいないところは標準）。"""
        mine = self.styles.get(str(room_id), {})
        return {part: mine.get(part, next(iter(const.STYLES[part]))) for part in self.style_parts(room_id)}

    def style_spec(self, room_id, part):
        """選んだもののききめ。熱波師がいない・腕が足りないあいだは、標準のものとして数える。"""
        spec = const.STYLES[part][self.style(room_id)[part]]
        if spec.get("level", 0) > self.staff_level("aufguss"):
            return next(iter(const.STYLES[part].values()))
        return spec

    def style_waiting(self, room_id, part):
        """選んだものが、熱波師の腕が足りなくて効いていないとき、要る Lv。効いていれば 0。"""
        need = const.STYLES[part][self.style(room_id)[part]].get("level", 0)
        return need if need > self.staff_level("aufguss") else 0

    def staff_level(self, role):
        s = self.staff[role]
        return s["level"] if s else 0

    def style_allowed(self, part, option):
        spec = const.STYLES[part][option]
        return (self.location in spec.get("stages", (self.location,))  # そのステージで選べる
                and spec.get("level", 0) <= self.staff_level("aufguss"))  # 熱波師の腕が足りる

    def style_choices(self, room_id, part):
        return [o for o in const.STYLES[part] if self.style_allowed(part, o)]

    def next_style(self, room_id, part):
        """選び方 part の、次の選択肢（ぐるっと回る）。"""
        options = self.style_choices(room_id, part)
        now = self.style(room_id)[part]
        return options[(options.index(now) + 1) % len(options)] if now in options else options[0]

    def style_cost(self, room_id, part, option):
        cost = const.STYLES[part][option]["cost"]
        room = self.room(room_id)
        if part in const.STYLE_AREA and room:  # 木・深さ・イスは広さに比例
            cost = cost * fa.area_ratio(room["kind"], room["w"], room["d"])
        return int(round(cost / 10_000) * 10_000)

    def set_style(self, room_id, part, option):
        room = self.room(room_id)
        if room is None or part not in self.style_parts(room_id) or option not in const.STYLES[part]:
            return False
        if not self.style_allowed(part, option):
            return False
        cost = self.style_cost(room_id, part, option)
        if self.funds < cost or self.style(room_id)[part] == option:
            return False
        self.funds -= cost
        self.month_repairs += cost  # 決算では修繕費（設備）に入れる
        self.styles.setdefault(str(room_id), {})[part] = option
        return True

    def style_reaction(self, room_id, customer):
        """そのサウナ室のこだわりで、そのお客さんが受ける (満足, 不満, 楽しさ)。"""
        tags = {f"skill{customer.skill}", customer.ctype}
        gain = pain = fun = 0.0
        for part in self.style_parts(room_id):
            spec = self.style_spec(room_id, part)
            if tags & set(spec.get("like", ())):
                gain += spec.get("gain", 0)
            if tags & set(spec.get("dislike", ())):
                pain += spec.get("pain", 0)
            fun = max(fun, spec.get("fun", 0.0))
        if self.room(room_id)["kind"] in fa.LOYLY_KINDS:  # 熱波師の得意技: 2 人なら、出番の割合でならす
            mix = self._moves_mix()
            gain += sum(w * m.get("gain", 0) for m, w in mix if tags & set(m.get("like", ())))
            pain += sum(w * m.get("pain", 0) for m, w in mix if tags & set(m.get("dislike", ())))
            fun = max(fun, sum(w * m.get("fun", 0.0) for m, w in mix))
        return gain, pain, fun

    def style_character(self):
        """こだわりの革新の点（部屋の種類ごとに、いちばん凝った部屋で数えて足す）。"""
        best = {}
        for room in self.open_rooms:
            parts = self.style_parts(room["id"])
            if parts:
                points = sum(self.style_spec(room["id"], p).get("character", 0) for p in parts)
                if room["kind"] in fa.LOYLY_KINDS:  # 得意技: 2 人なら、凝ったほうで数える
                    points += max(m.get("character", 0) for m, _ in self._moves_mix())
                group = fa.FACILITIES[room["kind"]]["group"]
                best[group] = max(best.get(group, 0), points)
        return min(const.STYLE_CHARACTER_MAX, sum(best.values())) + (2 if self.star_master() else 0)

    # --- 熱波師の得意技（1 人ずつ覚える）-------------------------------------
    def master_move(self, seat="aufguss"):
        """その熱波師が、いま使っている得意技（const.MOVES）。"""
        s = self.staff.get(seat)
        return s.get("move", "basic") if s else "basic"

    def _moves_mix(self):
        """得意技のききめ [(const.MOVES の中身, 出番の割合)]。熱波師がいなければ、標準（基本のあおぎ）として数える。"""
        return [(const.MOVES[self.master_move(seat)], w) for seat, _, w in self.masters()] or [(const.MOVES["basic"], 1.0)]

    def move_ready(self, seat, key):
        """その得意技を使える（習える）腕があるか。"""
        return bool(self.staff[seat]) and const.MOVES[key].get("level", 0) <= self.staff[seat]["level"]

    def move_price(self, seat, key):
        """その得意技に変えるのに払う額。覚えた技への切りかえはタダ。"""
        return 0 if key in self.staff[seat].get("moves", ()) else const.MOVES[key]["cost"]

    def set_master_move(self, seat, key):
        """得意技を変える（まだ覚えていなければ、習う費用を払う）。"""
        if not self.staff[seat] or key not in const.MOVES or not self.move_ready(seat, key) or key == self.master_move(seat):
            return False
        cost = self.move_price(seat, key)
        if cost > self.funds:
            return False
        self.funds -= cost
        self.month_repairs += cost  # 決算では、こだわりと同じ行に入れる
        if cost:
            self.staff[seat]["moves"] = self.staff[seat].get("moves", []) + [key]
        self.staff[seat]["move"] = key
        return True

    def master_tool(self, seat="aufguss"):
        """その熱波師の道具（const.TOOLS。見た目だけで、効き目はない）。"""
        s = self.staff.get(seat)
        return s.get("tool", "fan") if s else "fan"

    def change_tool(self, seat, direction):
        """道具を、となりのものに持ちかえる（ぐるっと回る）。"""
        now = const.TOOLS.index(self.master_tool(seat))
        self.staff[seat]["tool"] = const.TOOLS[(now + direction) % len(const.TOOLS)]

    def _give_moves(self, seat, keys):
        """得意技が部屋のものだったころに買った技を、その熱波師にわたす。いまの腕で使える、いちばんよいものにする。"""
        s = self.staff[seat]
        s["moves"] = [k for k in const.MOVES if const.MOVES[k]["cost"] and (k in keys or k in s.get("moves", ()))]
        s["move"] = [k for k in const.MOVES if k == "basic" or k in keys and self.move_ready(seat, k)][-1]
        s.setdefault("tool", next(tool for move, tool in reversed(const.OLD_MOVES.values()) if move in keys))  # 見た目も、前のまま

    # --- 熱波師のファン ----------------------------------------------------
    def fans_bonus(self):
        """ファン（指名客）による来店の上乗せ（割合）。"""
        if not self.staff["aufguss"]:
            return 0.0
        return min(const.FANS["max"], self.fans / 100 * const.FANS["per"])

    @property
    def fans(self):
        """店のファン（指名客）の人数: 熱波師 1 人ずつについているファンの合計。"""
        return float(sum(self.master_fans(seat) for seat in const.MASTER_SEATS))

    @fans.setter
    def fans(self, n):
        """合計を決める（前のセーブ・試験・撮影用）: ぜんぶ 1 人目につける。"""
        for seat in const.MASTER_SEATS:
            if self.staff.get(seat):
                self.staff[seat]["fans"] = float(n) if seat == const.MASTER_SEATS[0] else 0.0

    def master_fans(self, seat="aufguss"):
        """その熱波師についているファンの人数。"""
        s = self.staff.get(seat)
        return s.get("fans", 0.0) if s else 0.0

    def add_fans(self, n, seat):
        """その熱波師のファンをふやす（へらす）。節目をこえたら知らせる。"""
        before = self.master_fans(seat)
        after = self.staff[seat]["fans"] = max(0.0, min(const.FANS["cap"], before + n))
        for mark in const.FANS_MILESTONES:
            if before < mark <= after:
                self._emit(("fans", const.MASTER_SEATS.index(seat), 0, mark))

    def top_master(self):
        """ファンのいちばん多い熱波師の席（同じなら 1 人目）。"""
        return max(const.MASTER_SEATS, key=self.master_fans)

    def star_master(self, seat=None):
        """看板熱波師か。seat がなければ、店にいるか。"""
        return self.master_fans(seat or self.top_master()) >= const.FANS["star"]

    def _fans_gain(self):
        """熱波師のファンが 1 か月にふえる数の合計。熱波師か、アウフグースをする部屋がなければ None。"""
        if not self.staff["aufguss"] or self.loyly_room() is None:
            return None
        return sum(self._master_fans_gain(seat) for seat, _, _ in self.masters())

    def _master_fans_gain(self, seat):
        """そのうち、その熱波師につく数。出番の割合と、その人の技の楽しさで決まる（「華がある」人には多め）。ふえなければ None。"""
        if not self.staff["aufguss"] or self.loyly_room() is None:
            return None
        share = sum(w * (const.TRAIT["show"] if s.get("trait") == "show" else 1.0) for st, s, w in self.masters() if st == seat)
        return const.FANS["gain"] * share * self.aufguss_show() * (1 + const.MOVES[self.master_move(seat)].get("fun", 0.0))

    def fans_limit(self, seat="aufguss"):
        """いまのやり方を続けたとき、その熱波師のファンが落ち着く人数（ふえる数とへる数がつり合うところ）。"""
        gain = self._master_fans_gain(seat)
        return 0 if gain is None else int(min(const.FANS["cap"], gain / const.FANS["decay"]))

    def fans_tips(self):
        """ファンをもっとふやせる手: aufguss（アウフグースの回数）・train（研修）・move（技）。もう打ってある手は出さない。"""
        if not self.staff["aufguss"] or self.loyly_room() is None:
            return []
        tips = []
        if self.aufguss < len(const.AUFGUSS_BONUS) - 1:
            tips.append("aufguss")
        if self.master_skill() < 3 and any(s["level"] < const.STAFF_MAX_LEVEL for _, s, _ in self.masters()):
            tips.append("train")
        best = max(spec.get("fun", 0.0) for spec in const.MOVES.values())
        if any(spec.get("fun", 0.0) < best for spec, _ in self._moves_mix()):
            tips.append("move")
        return tips

    def _update_fans(self):
        f = const.FANS
        for i, seat in enumerate(const.MASTER_SEATS):
            if not self.staff[seat]:
                continue
            before, gain = self.master_fans(seat), self._master_fans_gain(seat)
            if gain is None:  # アウフグースをする部屋がない
                if before:
                    self.staff[seat]["fans"] = 0.0
                continue
            self.add_fans(gain - before * f["decay"], seat)
            limit, edge = self.fans_limit(seat), 0.9
            ahead = [m for m in const.FANS_MILESTONES if m > limit]
            if ahead and self.fans_tips() and before < limit * edge <= self.master_fans(seat):  # 次の節目に届かないまま頭打ち: 一度だけ知らせる
                self._emit(("fans_stuck", i, 0, limit))

    def style_quality(self, fac):
        """こだわり（木・深さ・水・イス・景色など）による部屋の質の上乗せ。"""
        if fac.kind not in const.STYLE_SETS:
            return 0.0
        return sum(self.style_spec(fac.id, p).get("quality", 0.0) for p in self.style_parts(fac.id))

    def warm_quality(self, fac):
        stove = const.STOVE[fac.stove]
        base = fac.quality + stove["quality"]
        base += self.style_quality(fac)  # 木のこだわり
        if stove["keeper"] and not (self.staff["aufguss"] or self.staff["clean"]):
            base -= const.WOOD_NO_KEEPER  # 薪の世話をする人がいない
        if fac.kind == "theater":  # オートロウリュがいつも最大で付いている。熱波師がいれば、アウフグースのぶんが乗る
            return base * (1 + const.THEATER_LOYLY + self.aufguss_bonus() * stove["loyly"])
        if fac.kind != "loyly":
            return base
        if stove["loyly"] == 0:  # ガスストーブではロウリュできない
            return base * const.LOYLY_NO_STAFF
        if not self.staff["aufguss"] and not self.loyly:  # 熱波師もオートロウリュもなくても、セルフロウリュができれば質は落ちない
            return base * (1.0 if self.rules["self_loyly"] else const.LOYLY_NO_STAFF)
        return base * (1 + self.loyly_bonus() * stove["loyly"])

    def warm_match(self, fac, skill):
        """その慣れの客にとって、この部屋の温度がどれだけ好みに合うか（0〜1）。"""
        if fa.fixed_temp(fac.kind) is not None:  # スチーム・塩: 温度は決まっていて、慣れごとの合い方も決まっている
            return fa.FACILITIES[fac.kind]["match"][skill]
        return max(const.MIN_QUALITY, 1 - abs(fac.temp - const.PREF_SAUNA[skill]) / const.TEMP_SPAN_SAUNA)

    # --- サウナ室ごとの温度とストーブ -----------------------------------
    def water_temp_of(self, room_id):
        """その水風呂の温度（シングルはいつも SINGLE_TEMP。部屋ごとに決めていなければ、店の水温）。"""
        room = self.room(room_id)
        if room is not None and room["kind"] == "single":
            return const.SINGLE_TEMP
        if room is not None and room["kind"] == "pier":
            return const.PIER_TEMP
        return self.water_temps.get(str(room_id), self.water_temp)

    def coldest_water(self):
        """いちばん冷たい水風呂の温度（シングルをふくむ。水風呂がなければ、店の水温）。"""
        temps = [self.water_temp_of(r["id"]) for r in self.open_rooms if r["kind"] in fa.WATER_KINDS]
        return min(temps, default=self.water_temp)

    def change_room_temp(self, room_id, direction):
        room = self.room(room_id)
        if room is not None and room["kind"] in fa.TEMP_WATER:  # 水風呂: 部屋ごとの水温
            new = _step_value(self.water_temp_of(room_id), const.WATER_RANGE, direction)
            if new == self.water_temp_of(room_id):
                return False
            self.water_temps[str(room_id)] = new
            return True
        if room is None or room["temp"] is None or fa.fixed_temp(room["kind"]) is not None:
            return False
        new = _step_value(room["temp"], const.SAUNA_RANGE, direction)
        if new == room["temp"]:
            return False
        room["temp"] = new
        self._rooms_changed()
        return True

    def next_stove(self, room_id):
        """入れかえ候補（いまの次の種類）。サウナ室でなければ None。"""
        room = self.room(room_id)
        if room is None or room["stove"] is None or room["stove"] not in const.STOVES or room["kind"] in ("tent", "theater", "smoke"):
            return None  # テントは薪ストーブだけ。スチーム・塩はボイラーだけ
        return const.STOVES[(const.STOVES.index(room["stove"]) + 1) % len(const.STOVES)]

    def stove_cost(self, room_id, stove):
        room = self.room(room_id)
        return int(round(const.STOVE[stove]["cost"] * fa.area_ratio(room["kind"], room["w"], room["d"]) / 1000) * 1000)

    def set_stove(self, room_id, stove):
        room = self.room(room_id)
        if (room is None or room["stove"] not in const.STOVES or stove not in const.STOVES or stove == room["stove"]
                or room["kind"] == "tent"):
            return False
        cost = self.stove_cost(room_id, stove)
        if self.funds < cost:
            return False
        self.funds -= cost
        room["stove"] = stove
        self._rooms_changed()
        return True

    def meal_factor(self):
        none, a, b, top = const.COOK_GAIN
        skill = self.skill("cook")
        extra = sum(const.ITEMS[k].get("meal", 0.0) for k in self.items)  # サ飯のドリンクなど
        chef = const.TRAIT["chef"] if self.trait("cook") == "chef" else 0.0
        return (min(top, a + b * skill) if skill else none) + extra + chef

    # --- 設定 ---------------------------------------------------------
    def change(self, name, direction):
        """設定を 1 段階うごかす。name: price / sauna_temp / water_temp / bath_temp / loyly / aufguss"""
        if name == "loyly":
            self.loyly = max(0, min(len(const.LOYLY_MINUTES) - 1, self.loyly + direction))
        elif name == "aufguss":
            self.aufguss = max(0, min(len(const.AUFGUSS_TIMES) - 1, self.aufguss + direction))
        elif name == "sauna_temp":  # 全室まとめて。部屋ごとの温度はそろう
            self.sauna_temp = _step_value(self.sauna_temp, const.SAUNA_RANGE, direction)
            for room in self.rooms:
                if room["temp"] is not None and fa.fixed_temp(room["kind"]) is None:
                    room["temp"] = self.sauna_temp
            self._rooms_changed()
        else:
            rng = {"price": const.PRICE_RANGE, "sauna_temp": const.SAUNA_RANGE,
                   "water_temp": const.WATER_RANGE, "bath_temp": const.BATH_RANGE}[name]
            setattr(self, name, _step_value(getattr(self, name), rng, direction))
            if name == "water_temp":  # 全室まとめて。部屋ごとの水温はそろう
                self.water_temps.clear()

    # --- スタッフ -----------------------------------------------------
    def _new_staff(self, level, ask, trait=None):
        staff = {"level": level, "wage": ask, "ask": ask, "morale": const.START_MORALE}
        if trait:
            staff["trait"] = trait
        return staff

    def _ask(self, level):
        """希望の時給。Lv1 はステージの時給の目安（東京が高い）。"""
        ask = (self.stage["wage"] + const.WAGE_LEVEL_STEP * (level - 1)) * self.rng.uniform(0.95, 1.08) * self.prices()
        return round(ask / const.WAGE_STEP) * const.WAGE_STEP

    def _refresh_candidates(self):
        """各役職の応募者を入れ替える（毎月）。人の集まりにくいステージでは、来ない月もある。"""
        first = self.goal <= goals.INDEX["cleaner"]  # 目標「清掃スタッフをやとおう」を終えるまで、清掃の応募は必ず来る
        for role in const.STAFF_ROLES:
            miss = self.rng.random() >= self.stage["applicant"] * const.HOURS_APPLICANT[self.hours]
            if miss and not (first and role == "clean"):
                self.candidates[role] = []
                continue
            n = 2 if self.rng.random() < const.CANDIDATE_SECOND else 1
            self.candidates[role] = self._applicants(role, self.stage["staff"], n)

    def _applicants(self, role, weights, n):
        """その役職の応募者 n 人（腕・希望の時給・特徴。特徴は重ならない）。"""
        n = min(n, const.CANDIDATES_MAX)
        if role == "aufguss":  # 熱波師は名前のある人が来る（特徴は人ごとに決まっている。2 人の特徴は重ならない）
            here = {s.get("nick") for _, s, _ in self.masters()}  # いま店にいる人は、応募してこない
            who = [self.rng.choice([i for i in range(len(const.MASTER_TRAITS)) if i not in here])]
            others = [i for i, tr in enumerate(const.MASTER_TRAITS) if tr != const.MASTER_TRAITS[who[0]] and i not in here]
            who += self.rng.sample(others, n - 1)
            picks = [(const.MASTER_TRAITS[i], i) for i in who]
        else:
            faces = self.rng.sample(range(const.STAFF_FACES), n)  # 名前と顔（特徴とは別に決まる）
            picks = list(zip(self.rng.sample(const.STAFF_TRAITS[role], n), faces))
        out = []
        for trait, i in picks:
            level = self.rng.choices((1, 2, 3), weights)[0]
            out.append({"level": level, "ask": self._ask(level), "trait": trait, **({} if i is None else {"who": i})})
        return out

    def staff_monthly(self, hourly):
        """その時給の人を 1 つの役職に入れたときの、月の人件費（いまの営業時間で。雇う前に見せる）。"""
        return const.ROLE_CREW * eco.monthly_wage(hourly, self.hours)

    def can_recruit(self, role):
        """その役職を募集できるか（調理は食事処、熱波師はロウリュサウナかサウナシアターが建ってから）。"""
        if role == const.MASTER_SEATS[1]:  # 2 人目の熱波師は、1 人目がいてから
            if not self.staff["aufguss"]:
                return False
        need = const.ROLE_NEEDS.get(role)
        return need is None or any(kind in self.kinds for kind in need)

    def hire(self, role, index=0):
        """応募者（index 番目）を雇う。"""
        cands = self.applicants(role)
        if self.staff[role] or not 0 <= index < len(cands) or not self.can_recruit(role):
            return False
        cand = cands[index]
        self.staff[role] = self._new_staff(cand["level"], cand["ask"], cand.get("trait"))
        self.candidates["aufguss" if role in const.MASTER_SEATS else role] = []
        if role in const.MASTER_SEATS:  # 熱波師には呼び名がつく
            who = cand.get("who")
            self.staff[role].update(nick=self.rng.randrange(1000) if who is None else who, name="")
            if self.spare_moves:
                self._give_moves(role, self.spare_moves)
                self.spare_moves = []
        elif cand.get("who") is not None:  # 受付・清掃・調理: 応募のときの名前と顔のまま
            self.staff[role]["nick"] = cand["who"]
        return True

    def fire(self, role):
        if not self.staff[role]:
            return False
        self._leave(role)
        return True

    def train_cost(self, role):
        s = self.staff[role]
        if not s or s["level"] >= const.STAFF_MAX_LEVEL:
            return None
        cost = const.TRAIN_COST_PER_LEVEL * s["level"]
        if role in const.MASTER_SEATS:  # 出番でたまった経験のぶん、研修が安くなる（1 万円きざみ）
            left = 1 - min(1.0, self.master_exp(role) / self.master_exp_need(role))
            cost = max(10_000, round(cost * left / 10_000) * 10_000)
        return round(cost * const.TRAIT["learner"]) if s.get("trait") == "learner" else cost

    def master_exp(self, seat="aufguss"):
        """その熱波師が、いまのレベルになってからためた経験。"""
        s = self.staff[seat]
        return s.get("exp", 0) if s else 0

    def master_exp_need(self, seat="aufguss"):
        """その熱波師が次のレベルに上がるのに要る経験。"""
        s = self.staff[seat]
        return const.AUFGUSS_EXP_NEED * (s["level"] if s else 1)

    def master_exp_gain(self, seat="aufguss"):
        """その熱波師の経験が 1 か月にたまる量（アウフグースをする部屋があって、出番があるとき。出番の割合ぶん）。"""
        if self.loyly_room() is None:
            return 0
        return next((round(const.AUFGUSS_EXP[self.aufguss] * w) for st, _, w in self.masters() if st == seat), 0)

    def master_months_left(self, seat="aufguss"):
        """いまの回数を続けたとき、次のレベルまであと何か月か。上がらない（最高・出番なし）なら None。"""
        s, gain = self.staff[seat], self.master_exp_gain(seat)
        if not s or s["level"] >= const.STAFF_MAX_LEVEL or not gain:
            return None
        return max(1, -(-(self.master_exp_need(seat) - self.master_exp(seat)) // gain))

    def master_tired(self, seat="aufguss"):
        """出番が多くて疲れる量（毎月のやる気）。1 人で回しているときだけ。"""
        if len(self.masters()) != 1 or seat != "aufguss" or self.loyly_room() is None:
            return 0
        return const.AUFGUSS_TIRED[self.aufguss]

    def master_rest(self, seat="aufguss"):
        """出番が少なくて休めている熱波師の、毎月のやる気の回復。"""
        shows, gain = const.AUFGUSS_REST
        if not any(st == seat for st, _, _ in self.masters()):
            return 0
        return gain if self.master_shows(seat) <= shows else 0

    def _level_up(self, role):
        s = self.staff[role]
        s["level"] += 1
        s["ask"] += const.WAGE_LEVEL_STEP  # 腕が上がると希望の時給も上がる
        if role in const.MASTER_SEATS:
            s["exp"] = 0
            self._emit(("master_up", const.MASTER_SEATS.index(role), 0, s["level"]))  # レベルと、覚えた技・流儀を知らせる

    @staticmethod
    def master_learned(level):
        """熱波師がそのレベルで使えるようになる流儀と、習えるようになる技 [("ladle" か "move", 選ぶもの)]。"""
        return [(part, key) for part, options in (("ladle", const.STYLES["ladle"]), ("move", const.MOVES))
                for key, spec in options.items() if spec.get("level", 0) == level]

    def _master_grows(self):
        """月末: アウフグースの出番で経験がたまり、たまりきるとレベルが上がる。"""
        for seat in const.MASTER_SEATS:
            s, gain = self.staff[seat], self.master_exp_gain(seat)
            if not s or not gain or s["level"] >= const.STAFF_MAX_LEVEL:
                continue
            self._add_exp(seat, gain)

    def _add_exp(self, seat, gain):
        """熱波師に経験を足す。たまりきったらレベルが上がる。"""
        s = self.staff[seat]
        s["exp"] = s.get("exp", 0) + gain
        if s["exp"] >= self.master_exp_need(seat):
            paid = s["wage"] >= s["ask"]
            self._level_up(seat)
            if paid:  # 希望どおり払っていたなら、時給もいっしょに上げる（気づかないうちに、やる気が落ちないように）
                s["wage"] = s["ask"]

    def train(self, role):
        cost = self.train_cost(role)
        if cost is None or cost > self.funds:
            return False
        s = self.staff[role]
        self.funds -= cost
        self._level_up(role)
        if role == "cook" and s["level"] in (const.SAMESHI["level"], const.SAMESHI["extra_level"],
                                             const.SAMESHI["second_level"]):
            self.action_events.append(("sameshi_open", 0, 0, s["level"]))  # サ飯でできることが増えた（時間が止まっていても知らせる）
        return True

    def change_wage(self, role, direction):
        s = self.staff[role]
        if s:
            s["wage"] = max(const.WAGE_STEP, s["wage"] + const.WAGE_STEP * direction)

    # --- 銀行 ---------------------------------------------------------
    def loan_limit(self):
        return eco.loan_limit(self)

    @property
    def loan_interest(self):
        """銀行の月利。灼熱は高い（7-232）。"""
        return const.HARD_LOAN_INTEREST if self.hard else const.LOAN_INTEREST

    def borrow(self):
        if self.loan + const.LOAN_UNIT > self.loan_limit():
            return False
        self.loan += const.LOAN_UNIT
        self.funds += const.LOAN_UNIT
        self.ever_loan = True
        return True

    # --- まちかど金融（高利）------------------------------------------
    def bank_refuses(self):
        """銀行がもう貸さない（上限まで借りている）。"""
        return self.loan + const.LOAN_UNIT > self.loan_limit()

    def can_borrow_shark(self):
        return self.bank_refuses() and self.shark + const.SHARK["unit"] <= const.SHARK["limit"]

    def borrow_shark(self):
        if not self.can_borrow_shark():
            return False
        self.shark += const.SHARK["unit"]
        self.funds += const.SHARK["unit"]
        self.ever_loan = True
        return True

    def repay_shark(self):
        amount = min(const.SHARK["unit"], self.shark)
        if amount <= 0 or amount > self.funds:
            return False
        self.shark -= amount
        self.funds -= amount
        return True

    def repay(self):
        amount = min(const.LOAN_UNIT, self.loan)
        if amount <= 0 or amount > self.funds:
            return False
        self.loan -= amount
        self.funds -= amount
        return True

    # --- 部屋を置く・広げる・グレードを上げる・こわす -------------------------
    def room(self, room_id):
        return next((r for r in self.rooms if r["id"] == room_id), None)

    def room_at(self, floor, cx, cy):
        """マス (cx, cy) にある部屋。なければ None。"""
        for r in self.rooms:
            if r["floor"] == floor and r["x"] <= cx < r["x"] + r["w"] and r["y"] <= cy < r["y"] + r["d"]:
                return r
        return None

    @staticmethod
    def place_y(side, d):
        """部屋の上端の行。どの部屋も廊下に面するよう、奥行きから決まる。更衣室（"full"）は奥から手前まで。"""
        if side in ("full", "hall"):
            return 0
        top, bottom = const.ZONES[side]
        return bottom - d if side == "up" else top

    @property
    def wings(self):
        """2 つの棟がある店か（∧ の字。階 = 棟）。"""
        return bool(self.stage.get("wings"))

    @property
    def gate(self):
        """更衣室の (左端, 右端) の列。ここより左がロビー、右が浴場。"""
        return self.gate_of(0)

    def gate_of(self, floor):
        """その階（棟）の更衣室の (左端, 右端) の列。"""
        r = next((r for r in self.rooms if r["kind"] == "locker" and r["floor"] == floor), None)
        return (r["x"], r["x"] + r["w"]) if r else (0, 0)

    def is_open(self, floor, x, side):
        """そのマスが屋外（浴場の手前の列。2 階はベランダ）か。ビルの中の店（rooftop）は、屋上（2 階）のぜんぶ。"""
        if self.stage.get("rooftop"):
            return floor > 0
        if self.wings:
            return side == "down" and x >= self.gate_of(floor)[1]
        return side == "down" and (floor > 0 or x >= self.gate[1])

    def spots(self, right=None):
        """1 階の地形: [(種類, 列, 左, 右)]（location の spots）。更衣室の右はし（right。なければいまの位置）から数える。"""
        right = self.gate[1] if right is None else right
        return [(art, side, right + a, max(right + a, self.width if b is None else min(self.width, right + b)))
                for art, side, a, b in self.stage.get("spots", ())]

    def river(self):
        """川の (左, 右) の列。川のないステージは None。"""
        return next(((x0, x1) for art, _, x0, x1 in self.spots() if art == "river"), None)

    def spot_ok(self, kind, floor, x, side, w, right=None):
        """地形にじゃまされずに置けるか。ボイラー室・森には何も置けない。川には水風呂だけ（川の幅におさまること）。"""
        if floor != 0:
            return True
        for art, sd, x0, x1 in self.spots(right):
            if side not in (sd, "full") or not (x < x1 and x0 < x + w):
                continue
            if not (art == "river" and kind == "water" and x0 <= x and x + w <= x1):
                return False
        return True

    def zone_ok(self, kind, floor, x, side, w, ignore=None):
        """その種類を、そこに置いてよいか（ロビー / 更衣室 / 浴場の屋内 / 屋外）。"""
        zone = fa.zone(kind)
        if zone == "gate":  # 更衣室: 1 階だけ。ロビーのものは左、浴場のものは右に残るように
            if (floor != 0 and not self.wings) or side != "full" or (self.wings and x < loc.HALL):
                return False
            for r in self.rooms:
                if r["floor"] != floor or r["id"] == ignore:
                    continue
                if (r["x"] + r["w"] > x) if fa.zone(r["kind"]) == "front" else (r["x"] < x + w):
                    return False
                if not self.spot_ok(r["kind"], 0, r["x"], room_side(r), r["w"], x + w):
                    return False  # 更衣室を動かすと地形もずれる: いまある部屋が、ずれた地形に重なる
            return True
        if zone == "hall":  # 名物の大きな部屋: 増築を最後まで済ませた建物の、すぐ右どなり。1 店に 1 つ
            return (floor == fa.hall_floor(kind) and side == "hall" and x == self.width == self.stage["width"]
                    and not any(fa.zone(r["kind"]) == "hall" and r["floor"] == floor and r["id"] != ignore for r in self.rooms))
        if zone == "sky":  # 天空の水風呂: ビルの 3 階。増築を最後まで済ませた建物の、右はしにそろえる
            return floor == fa.SKY and side == "down" and x == self.width - fa.default_size(kind)[0] and self.width == self.stage["width"]
        if floor == fa.SKY:  # 天空の奥の列: 外気浴のイスだけ
            sky = next((r for r in self.rooms if r["kind"] == "sky"), None)
            return sky is not None and kind == "rest" and side == "up" and x >= sky["x"]
        if side not in const.ZONES or not self.spot_ok(kind, floor, x, side, w):
            return False
        if self.wings:  # 2 つの棟: どちらも、広間 → 更衣室 → 浴場（奥が屋内、手前が屋外）
            left, right = self.gate_of(floor)
            if zone == "front":
                return x + w <= left and loc.hall_ok(floor, x, side)
            return x >= right and (side == "down") == (zone == "open")
        roof = self.stage.get("rooftop")
        yard = side == "down" and kind in self.stage.get("yard", ())  # 山あいの川の水風呂
        if floor > 0:  # 2 階: ぜんぶ浴場の続き。手前はベランダ（屋外）
            if zone == "front":
                return fa.upstairs(kind) and side == "up"
            if roof:  # 屋上: 奥も手前も屋外。屋外のものだけ
                return zone == "open"
            return (side == "down") == (zone == "open" or yard)
        left, right = self.gate
        if zone == "front":
            return x + w <= left
        if roof:  # ビルの 1 階: 手前の列も屋内。屋外のものは置けない
            return x >= right and zone != "open"
        return x >= right and (side == "down") == (zone == "open" or yard)

    def can_place(self, kind, floor, x, side, w, d, ignore=None):
        """その位置・大きさで置けるか（はみ出し・重なり・大きさの決まり・階）。kind が "decor" なら飾り（1 列）。"""
        (min_w, min_d), (max_w, max_d), _ = ((1, const.ROOM_D), (1, const.ROOM_D), None) if kind == "decor" \
            else fa.size_limits(kind)
        if side != (fa.room_side_of(kind) if kind != "decor" else None) and side not in const.ZONES:
            return False
        if not (min_w <= w <= max_w and min_d <= d <= max_d):
            return False
        limit = self.width_of(floor) + (w if kind != "decor" and fa.zone(kind) == "hall" else 0)  # 名物の部屋は建物の右どなり
        if x < 0 or x + w > limit or not 0 <= floor < (fa.SKY + 1 if kind == "sky" and self.has_2f else self.floors):
            return False
        if kind != "decor":
            if fa.landmark(kind) and any(r["kind"] == kind and r["id"] != ignore for r in self.rooms):
                return False  # 名物設備は 1 店に 1 つ
            if not self.zone_ok(kind, floor, x, side, w, ignore):
                return False
            if fa.outdoor_only(kind) and not (self.stage.get("outdoor") and floor == 0):
                return False  # テントサウナは自然の庭だけ
        elif not self.spot_ok(kind, floor, x, side, w) or (self.wings and not loc.hall_ok(floor, x, side)):
            return False
        y = self.place_y(side, d)
        for r in self.rooms:
            if r["id"] == ignore or r["floor"] != floor:
                continue
            if x < r["x"] + r["w"] and r["x"] < x + w and y < r["y"] + r["d"] and r["y"] < y + d:
                return False
        for dec in getattr(self, "decor", ()):  # 飾りのある列
            if dec["floor"] == floor and side in (dec["side"], "full") and x <= dec["x"] < x + w:
                return False
        return True

    def _add_room(self, kind, floor, x, side, w, d, level=1):
        warm = fa.FACILITIES[kind]["group"] == "warm"  # サウナ室はストーブと温度を部屋ごとに持つ
        room = {"id": self.next_id, "kind": kind, "floor": floor, "x": x, "y": self.place_y(side, d),
                "w": w, "d": d, "level": level, "stove": fa.start_stove(kind) if warm else None,
                "temp": (fa.fixed_temp(kind) or self.sauna_temp) if warm else None, "wear": 0.0}
        self.next_id += 1
        self.rooms.append(room)
        return room

    # --- 小物 ---------------------------------------------------------
    def item_cost(self, key):
        """その小物の値段。買えない（もう買った・その部屋がない）なら None。"""
        spec = const.ITEMS.get(key)
        if spec is None or key in self.items or not set(spec["rooms"]) & set(self.kinds):
            return None
        return spec["cost"]

    def buy_item(self, key):
        cost = self.item_cost(key)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost  # 決算では修繕費（設備）に入れる
        self.items.append(key)
        self._apply_items()
        return True

    def item_points(self, aspect):
        """買った小物による、審査の観点の点（hosp / fun / place）。場には見た目（テーマ・外観・飾り）も入る。"""
        look = self.look_points() if aspect == "place" else 0.0
        return look + sum(const.ITEMS[k].get(aspect, 0.0) for k in self.items if set(const.ITEMS[k]["rooms"]) & set(self.kinds))

    def _apply_items(self):
        """小物による部屋の質の上乗せを、施設に写す。"""
        bonus = self.world.item_bonus
        bonus.clear()
        for key in self.items:
            for kind in const.ITEMS[key]["rooms"]:
                bonus[kind] = bonus.get(kind, 0.0) + const.ITEMS[key].get("quality", 0.0)

    # --- 見た目のこだわり（テーマ・外観・飾り）----------------------------
    def theme_cost(self, theme):
        spec = const.THEMES[theme]
        return spec["cost"] + round(spec["per_col"] * self.rent_width) if theme != self.theme else None

    def set_theme(self, theme):
        cost = self.theme_cost(theme) if theme in const.THEMES else None
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost
        self.theme = theme
        return True

    def theme_matches(self):
        return self.theme_matches_option(self.theme)

    def theme_matches_option(self, theme):
        """そのテーマが店に合っているか（こだわりや施設・ステージとそろっている）。"""
        styles = [self.style(r["id"]) for r in self.rooms if self.style_parts(r["id"])]
        picked = {(p, o) for st in styles for p, o in st.items()}
        return {
            "wa": bool(picked & {("wood", "hinoki"), ("view", "garden")}),
            "nordic": bool(picked & {("wood", "kelo"), ("aroma", "birch")}),
            "retro": "bath" in self.kinds,
            "industrial": self.location == "tokyo" or ("sound", "bgm") in picked,
            "cabin": self.location == "mountain" or "tent" in self.kinds,
        }.get(theme, False)

    def facade_cost(self, facade):
        return const.FACADES[facade]["cost"] if facade != self.facade else None

    def set_facade(self, facade):
        cost = self.facade_cost(facade) if facade in const.FACADES else None
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost
        self.facade = facade
        return True

    def facade_matches(self):
        return self.location in const.FACADES[self.facade]["stages"]

    def look_points(self):
        """見た目による「場」の点: テーマ・外観・飾り。"""
        points = 0.0
        if self.theme != "standard":
            points += const.THEME_POINTS["match" if self.theme_matches() else "plain"]
        if self.facade != "standard":
            points += const.FACADE_POINTS["match" if self.facade_matches() else "plain"]
        decor = sum(const.DECOR[d["kind"]]["place"] for d in self.decor)
        return points + min(const.DECOR_MAX, decor) + const.SHIKISHI_PLACE * len(self.shikishi)

    def _give_shikishi(self, key):
        """サイン色紙をもらう（同じ人からは 1 枚）。"""
        if key not in self.shikishi:
            self.shikishi.append(key)
            self._emit(("shikishi", 0, 0, key))

    def look_character(self):
        return const.THEME_POINTS["character"] if self.theme != "standard" and self.theme_matches() else 0

    def decor_at(self, floor, cx, cy):
        for i, d in enumerate(self.decor):
            top, bottom = const.ZONES[d["side"]]
            if d["floor"] == floor and d["x"] == cx and top <= cy < bottom:
                return i
        return None

    def can_decorate(self, floor, x, side, kind=None):
        """飾りを置けるか。浴場のもの（ハットかけ）は、更衣室より奥（2 階はどこでも）だけ。"""
        if const.DECOR.get(kind, {}).get("zone") == "bath" and (floor == 0 or self.wings) and x < self.gate_of(floor)[1]:
            return False
        return floor != fa.SKY and self.can_place("decor", floor, x, side, 1, const.ROOM_D)

    def add_decor(self, kind, floor, x, side):
        spec = const.DECOR.get(kind)
        if spec is None or self.funds < spec["cost"] or not self.can_decorate(floor, x, side, kind):
            return False
        self.funds -= spec["cost"]
        self.month_repairs += spec["cost"]
        self.decor.append({"kind": kind, "floor": floor, "x": x, "side": side})
        return True

    def remove_decor(self, index):
        if not 0 <= index < len(self.decor):
            return False
        self.decor.pop(index)
        return True

    def buildable(self, kind):
        """このステージで建てられる種類か（テントサウナは屋外のあるステージだけ。評判で解放するものは解放後）。"""
        return (kind in fa.BUILDABLE and (not fa.outdoor_only(kind) or bool(self.stage.get("outdoor")))
                and (fa.landmark(kind) is None or kind == self.next_landmark()) and self.is_unlocked(kind))

    def floor_allows(self, kind, floor):
        """その種類を、その階に置けることがあるか。ビルの中の店（rooftop）は、屋外のものは屋上だけ、浴場の屋内のものは 1 階だけ。"""
        if fa.zone(kind) == "hall":  # 名物の大きな部屋は、決まった階の右どなり
            return floor == fa.hall_floor(kind)
        if fa.zone(kind) == "sky":  # まだない階なので、その下の屋上の一覧に出す
            return floor == fa.SKY - 1
        if floor == fa.SKY:
            return kind == "rest" and not self.works  # 天空のイスは、水風呂ができあがってから
        if not self.stage.get("rooftop") or fa.zone(kind) in ("front", "gate"):
            return True
        return (fa.zone(kind) == "open") == (floor > 0)

    def is_unlocked(self, kind):
        return kind not in const.UNLOCK_RATING or kind in self.unlocked or kind in self.kinds

    def _check_unlocks(self):
        """★が上がったら、評判で解放する施設を解放する（月末）。"""
        for kind, need in self.unlock_rating.items():
            if kind not in self.unlocked and self.rating >= need:
                self.unlocked.append(kind)
                self.events.append(("unlock", 0, 0, kind))

    def build_cost(self, kind, w=None, d=None):
        dw, dd = fa.default_size(kind)
        return fa.build_cost(kind, w or dw, d or dd)

    def month_bill(self):
        """今月末に払う見こみ（内訳）。水道代と消耗品は、今月ここまでの客のぶん（月末までに増える）。"""
        costs = eco.monthly_costs(self)
        costs["repay"] = sum(eco.loan_payment(self.loan, self.loan_interest)) + sum(eco.shark_payment(self.shark))
        if self.tough:
            costs["tax"] = eco.tax(self)
        return costs

    RUNNING_KEYS = ("wages", "electric", "gas", "rent", "repair")  # 部屋を建てると毎月ふえる費用

    def running_cost(self, kind, w=None, d=None):
        """その部屋を建てると、毎月の費用（係の人件費・光熱費・家賃・保守）がいくら増えるか。"""
        dw, dd = fa.default_size(kind)
        before = eco.monthly_costs(self)
        next_id = self.next_id
        self._add_room(kind, 0, 0, "up", w or dw, d or dd)  # 仮に置いて、支出だけ数える（店には出さない）
        try:
            after = eco.monthly_costs(self)
        finally:
            self.rooms.pop()
            self.next_id = next_id
        return sum(after[k] - before[k] for k in self.RUNNING_KEYS)

    def change_running(self, room_id, action):
        """部屋に手を入れると、毎月の費用がいくら変わるか。action: upgrade / expand_w / stove / temp_up / temp_down。

        できない変更なら None。部屋を仮に変えて支出だけ数え、すぐもとに戻す（店には出さない）。
        """
        room = self.room(room_id)
        if room is None:
            return None
        keep = dict(room)
        if action == "upgrade":
            if self.upgrade_cost(room_id) is None:
                return None
            change = {"level": room["level"] + 1}
        elif action == "expand_w":
            new = self._expanded(room, "w")
            if new is None:
                return None
            change = {"x": new[0], "w": new[1], "d": new[2]}
        elif action == "stove":
            stove = self.next_stove(room_id)
            if stove is None:
                return None
            change = {"stove": stove}
        elif action == "convert":
            if room["kind"] not in fa.CONVERT:
                return None
            change = {"kind": fa.CONVERT[room["kind"]]}
        elif action in ("temp_up", "temp_down") and room["kind"] in fa.TEMP_WATER:  # 水風呂の温度: 部屋の外（water_temps）に持つ
            key, had = str(room_id), self.water_temps.get(str(room_id))
            before = eco.monthly_costs(self)
            self.water_temps[key] = _step_value(self.water_temp_of(room_id), const.WATER_RANGE, 1 if action == "temp_up" else -1)
            try:
                after = eco.monthly_costs(self)
            finally:
                if had is None:
                    del self.water_temps[key]
                else:
                    self.water_temps[key] = had
            return sum(after[k] - before[k] for k in self.RUNNING_KEYS)
        elif action in ("temp_up", "temp_down") and room["temp"] is not None and fa.fixed_temp(room["kind"]) is None:
            change = {"temp": _step_value(room["temp"], const.SAUNA_RANGE, 1 if action == "temp_up" else -1)}
        else:
            return None
        before = eco.monthly_costs(self)
        room.update(change)
        try:
            after = eco.monthly_costs(self)
        finally:
            room.clear()
            room.update(keep)
        return sum(after[k] - before[k] for k in self.RUNNING_KEYS)

    def month_forecast(self):
        """月末の着地の見こみ（sim/economy.month_forecast）。"""
        return eco.month_forecast(self)

    def landing(self):
        """月末の着地のうち、自分のお金と言えるぶん。まちかど金融（高利）の借金は足りている数に入れない。

        銀行の借入は返済が毎月の支払いに入るので、そのまま資金として数える。
        """
        return self.month_forecast()["after"] - self.shark

    def short_after(self, cost, running=0):
        """いま cost を払い、毎月の費用が running 増えると、月末に足りなくなる額。足りるなら 0。"""
        return max(0, -(self.landing() - cost - running))

    def repay_monthly(self):
        """借入（銀行 ＋ まちかど金融）の毎月の返済と利息。借りていなければ 0。"""
        return sum(eco.loan_payment(self.loan, self.loan_interest)) + sum(eco.shark_payment(self.shark))

    def build(self, kind, floor, x, side, w=None, d=None):
        """部屋を建てる。建てた部屋の id、できなければ None。"""
        dw, dd = fa.default_size(kind)
        w, d = w or dw, d or dd
        cost = fa.build_cost(kind, w, d)
        if not self.buildable(kind) or self.funds < cost or not self.can_build_at(kind, floor, x, side, w, d):
            return None
        moved = []
        if not self.can_place(kind, floor, x, side, w, d):  # ロビーに足す: 更衣室と浴場を右へずらす
            moved = self._shift(self.gate_of(floor)[0], self.lobby_push(kind, floor, x, side, w, d), floor)
        self.funds -= cost
        room = self._add_room(kind, floor, x, side, w, d)
        if fa.second(kind):  # 二つめの名物: ここから半年の工事
            self.works[str(room["id"])] = const.LANDMARK2_WORK
        self._rooms_changed()
        self._emit(("built", room["id"], 0, kind))  # 画面の演出用（完成した部屋が光る）
        for r in moved:
            self._rewalk(self.world.by_id[r["id"]])
        return room["id"]

    def find_space(self, kind, floor=0, w=None, d=None, side=None):
        """建てられる場所 (x, side) を左から探す（自動プレイ・テスト用）。なければ None。"""
        dw, dd = fa.default_size(kind)
        for sd in ((side,) if side else ("up", "down")):
            for x in range(self.width_of(floor)):
                if self.can_place(kind, floor, x, sd, w or dw, d or dd):
                    return x, sd
        for sd in ((side,) if side else ("up", "down")):  # ロビーがいっぱいなら、更衣室と浴場を右へずらして足す
            for x in range(self.gate_of(floor)[0] + 1):
                if self.lobby_push(kind, floor, x, sd, w or dw, d or dd):
                    return x, sd
        return None

    def _expanded(self, room, axis):
        """広げた後の (x, w, d)。広げられなければ None。axis: "w"（横）/ "d"（奥）"""
        side = room_side(room)
        if axis == "d":  # 奥行きは決まっている（廊下から壁まで）
            return None
        else:  # まず右、だめなら左に 1 マス
            options = [(room["x"], room["w"] + 1, room["d"]), (room["x"] - 1, room["w"] + 1, room["d"])]
        for x, w, d in options:
            if self.can_place(room["kind"], room["floor"], x, side, w, d, ignore=room["id"]):
                return x, w, d
        # 更衣室と、更衣室のすぐ左のロビーの部屋: 右側をまるごと 1 列ずらして広げる
        right = room["x"] + room["w"]
        pushes = room["kind"] == "locker" or (
            (room["floor"] == 0 or self.wings) and fa.zone(room["kind"]) == "front" and right == self.gate_of(room["floor"])[0])
        if pushes and room["w"] < fa.size_limits(room["kind"])[1][0] and self._can_shift(right, 1, room["floor"]):
            return room["x"], room["w"] + 1, room["d"]
        return None

    def expand_block(self, room_id):
        """横に広げられないわけ: "max"（いちばん広い）/ "blocked"（となりがふさがっている）。広げられるなら None。"""
        room = self.room(room_id)
        if room is None or self._expanded(room, "w") is not None:
            return None
        return "max" if room["w"] >= fa.size_limits(room["kind"])[1][0] else "blocked"

    def capacity_at(self, room_id, w):
        """その部屋の幅を w にしたときの定員。"""
        room = self.room(room_id)
        return fa.capacity(room["kind"], room["level"], w, room["d"])

    # --- 1 階の右側をまるごとずらす（更衣室を広げる・ロビーに部屋を足す）---------
    def _shifted(self, x, floor=0):
        """列 x から右にある、1 階（2 つの棟の店は、その棟）の部屋と飾り。"""
        return ([r for r in self.rooms if r["floor"] == floor and r["x"] >= x and fa.zone(r["kind"]) != "hall"],
                [d for d in self.decor if d["floor"] == floor and d["x"] >= x])

    def _can_shift(self, x, n, floor=0):
        """列 x から右を n 列ずらせるか（建物の右はしに n 列の空きがある）。"""
        rooms, decor = self._shifted(x, floor)
        return max([r["x"] + r["w"] for r in rooms] + [d["x"] + 1 for d in decor] + [x]) + n <= self.width_of(floor)

    def _shift(self, x, n, floor=0):
        rooms, decor = self._shifted(x, floor)
        for thing in rooms + decor:
            thing["x"] += n
        return rooms

    def lobby_push(self, kind, floor, x, side, w, d):
        """ロビーのものを更衣室にかかる位置に置くとき、更衣室と浴場を右へずらす列数。できなければ 0。

        ロビーがせまくても、建物の右はしに空きがあれば、売店や食堂を足せる。
        """
        left = self.gate_of(floor)[0]
        n = x + w - left
        if self.wings and side in const.ZONES and not loc.hall_ok(floor, x, side):
            return 0
        if (floor != 0 and not self.wings) or side not in const.ZONES or kind == "reception" or fa.zone(kind) != "front" or not 0 < n <= w:
            return 0
        (min_w, min_d), (max_w, max_d), _ = fa.size_limits(kind)
        if x < 0 or not (min_w <= w <= max_w and min_d <= d <= max_d) or not self._can_shift(left, n, floor):
            return 0
        if x < left and not self.can_place(kind, floor, x, side, left - x, d) and (
                left - x >= min_w or any(self.room_at(floor, cx, const.ZONES[side][0]) or self.decor_at(
                    floor, cx, const.ZONES[side][0]) is not None for cx in range(x, left))):
            return 0  # ロビーにかかる部分がふさがっている
        return n

    def flow_preview(self, kind, floor, x, w, ignore=None):
        """建てる・動かす前の動線の目安（world.flow_preview）: (相手の施設, 歩くマス, 動線の良さ) か None。"""
        return self.world.flow_preview(kind, floor, x, w, None if self.wings else loc.stairs_x(self.width), ignore)

    def can_build_at(self, kind, floor, x, side, w, d):
        """そこに建てられるか（そのまま置けるか、更衣室と浴場を右へずらせば置ける）。"""
        if floor == fa.SKY and kind != "sky" and not self.floor_allows(kind, floor):
            return False
        return self.can_place(kind, floor, x, side, w, d) or self.lobby_push(kind, floor, x, side, w, d) > 0

    def expand_cost(self, room_id, axis):
        room = self.room(room_id)
        new = self._expanded(room, axis) if room else None
        if new is None:
            return None
        return fa.expand_cost(room["kind"], room["w"], room["d"], new[1], new[2])

    def expand(self, room_id, axis):
        cost = self.expand_cost(room_id, axis)
        if cost is None or self.funds < cost:
            return False
        room = self.room(room_id)
        side = room_side(room)
        new = self._expanded(room, axis)
        moved = []
        if not self.can_place(room["kind"], room["floor"], new[0], side, new[1], new[2], ignore=room_id):
            moved = self._shift(room["x"] + room["w"], 1, room["floor"])  # 右どなり（更衣室・浴場）を押す
        room["x"], room["w"], room["d"] = new
        room["y"] = self.place_y(side, room["d"])
        self.funds -= cost
        self._rooms_changed()
        for r in moved:
            self._rewalk(self.world.by_id[r["id"]])
        self.admit_next(self.world.by_id[room_id])  # 増えた席に、待っている客を入れる
        self._emit(("built", room_id, 0, room["kind"]))
        return True

    def can_shrink(self, room_id):
        """その部屋を横に 1 マスせまくできるか（受付はそのまま。いちばんせまい幅まで）。"""
        room = self.room(room_id)
        return bool(room) and room["kind"] != "reception" and room["w"] > fa.size_limits(room["kind"])[0][0]

    def shrink(self, room_id):
        """部屋を横に 1 マスせまくする（右はしをけずる。お金は戻らない）。広げすぎて、となりに建てられないときに。"""
        if not self.can_shrink(room_id):
            return False
        room = self.room(room_id)
        room["w"] -= 1
        moved = []
        if room["kind"] == "locker":  # 更衣室のすぐ右は浴場: すき間ができないように、右側を 1 列つめる
            moved = self._shift(room["x"] + room["w"] + 1, -1, room["floor"])
        self._rooms_changed()
        for r in moved:
            self._rewalk(self.world.by_id[r["id"]])
        return True

    def move_cost(self, room_id):
        """部屋を動かす工事費。受付は 1 階のまま。"""
        room = self.room(room_id)
        if room is None:
            return None
        if self.preopen and room["kind"] not in const.PREOPEN_PAID:  # 開店前の間取り直しはタダ
            return 0
        cost = fa.build_cost(room["kind"], room["w"], room["d"]) * const.MOVE_COST_RATE
        return max(const.MOVE_COST_MIN, int(round(cost / 10_000) * 10_000))

    def open_shop(self):
        """開店する（開店前を終える）。ここから時間が進み、移動に工事費がかかる。"""
        self.preopen = False

    def can_move(self, room_id, x, side):
        """その部屋を、同じ階の (x, side) に動かせるか（大きさはそのまま）。"""
        room = self.room(room_id)
        if room is None:
            return False
        return self.can_place(room["kind"], room["floor"], x, side, room["w"], room["d"], ignore=room_id)

    def move_room(self, room_id, x, side):
        """部屋を動かす（大きさ・グレード・傷みはそのまま）。使っていた客は、そのまま次へ進む。"""
        cost = self.move_cost(room_id)
        room = self.room(room_id)
        if cost is None or self.funds < cost or not self.can_move(room_id, x, side):
            return False
        if room["x"] == x and room["y"] == self.place_y(side, room["d"]):
            return False  # 動いていない
        fac = self.world.by_id[room_id]
        room["x"], room["y"] = x, self.place_y(side, room["d"])
        self.funds -= cost
        self._rooms_changed()
        self._rewalk(fac)
        return True

    def _rewalk(self, fac):
        """動いた部屋の中の客・並んでいた客は、動かした先へ歩き直す（同じ工程をやり直す。受付を飛ばさない）。"""
        users = [cu for cu in self.customers if cu.facility is fac and cu.state != "leave"]
        fac.occupants = [None] * len(fac.occupants)
        fac.queue.clear()
        for cu in users:
            cu.facility = cu.spot = None
            cu.next_step(self)

    def convert_cost(self, room_id):
        """改修（ドライサウナ → ロウリュサウナ）の費用。改修できない部屋なら None。"""
        room = self.room(room_id)
        return fa.convert_cost(room["kind"], room["w"], room["d"], room["level"]) if room else None

    def convert(self, room_id):
        """部屋を改修する。広さ・グレード・ストーブ・温度・こだわりはそのまま、種類だけ変わる。"""
        cost = self.convert_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        room = self.room(room_id)
        self.funds -= cost
        room["kind"] = fa.CONVERT[room["kind"]]
        self._rooms_changed()
        self._emit(("built", room_id, 0, room["kind"]))
        return True

    def upgrade_cost(self, room_id):
        room = self.room(room_id)
        return fa.upgrade_cost(room["kind"], room["level"]) if room else None

    def upgrade(self, room_id):
        cost = self.upgrade_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.room(room_id)["level"] += 1
        self._rooms_changed()
        self._emit(("built", room_id, 0, self.room(room_id)["kind"]))
        self.admit_next(self.world.by_id[room_id])
        return True

    # --- 修繕 ----------------------------------------------------------
    def repair_cost(self, room_id):
        """傷みを 0 に戻す費用（いまの大きさで建てたときの費用の REPAIR_RATE）。傷んでいなければ None。"""
        room = self.room(room_id)
        if room is None or room["wear"] < 1:
            return None
        build = fa.build_cost(room["kind"], room["w"], room["d"]) or fa.FACILITIES[room["kind"]]["up_cost"]
        return int(round(build * const.REPAIR_RATE / 10_000) * 10_000)

    def repair(self, room_id):
        cost = self.repair_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost
        self.room(room_id)["wear"] = 0.0
        self._rooms_changed()
        return True

    # --- ハードモード: 物価と老朽化（7-201）-------------------------------
    def prices(self):
        """物価の倍率。毎年 4 月に上がる。「ふつう」は、第 2 章に入ってから上がる（それまでは 1）。"""
        if not self.tough:
            return 1
        start = 0 if self.hard else self.chapter["month"] // 12
        if self.chapter:
            now = self.chapter.get("end", self.month)  # 第 2 章が終わったら、そこで止まる
        else:
            now = min(self.month, const.HARD_PRICES_UNTIL)
        return (1 + const.HARD_INFLATION) ** (now // 12 - start)

    def _raise_prices(self):
        """4 月: 物価が上がり、スタッフの時給も同じだけ上がる（希望もいっしょに上がるので、やる気は変わらない）。"""
        if not self.tough or self.finale or self.month % 12:
            return
        if not self.chapter and self.month > const.HARD_PRICES_UNTIL:
            return
        for s in self.staff.values():
            if s:
                for key in ("wage", "ask"):
                    s[key] = round(s[key] * (1 + const.HARD_INFLATION) / const.WAGE_STEP) * const.WAGE_STEP
        self.events.append(("prices", 0, 0, round(const.HARD_INFLATION * 100)))

    def room_age(self, room_id):
        """その部屋を建てて（全面改装して）からの月数。「ふつう」では、第 2 章まで数えない（0）。"""
        return self.ages.get(str(room_id), 0)

    def _aged_years(self, room_id):
        """古びはじめてからの年数（小数）。受付と更衣室は古びない。"""
        room = self.room(room_id)
        if room is None or room["kind"] in ("reception", "locker"):
            return 0.0
        return max(0, self.room_age(room_id) - const.HARD_AGE_FREE) / 12

    def age_loss(self, room_id):
        """古びて下がる質。修繕ではもどらず、全面改装でもどる。"""
        return min(const.HARD_AGE_QUALITY_MAX, const.HARD_AGE_QUALITY * self._aged_years(room_id))

    def age_maintenance(self, room_id):
        """古い部屋ほど、保守費がかさむ（倍率）。"""
        return 1 + const.HARD_AGE_MAINTENANCE * self._aged_years(room_id) if self.ages else 1

    def _apply_ages(self):
        """いまある部屋のぶんだけ築年数を残し、質の下がりを施設に写す。"""
        self.ages = {k: v for k, v in self.ages.items() if any(str(r["id"]) == k for r in self.rooms)}
        for fac in self.world.facilities:
            fac.aged = self.age_loss(fac.id)

    def _apply_works(self):
        """工事中の名物を、使えない部屋として施設に写す。"""
        self.works = {k: v for k, v in self.works.items() if any(str(r["id"]) == k for r in self.rooms)}
        for key, left in self.works.items():
            fac = self.world.by_id[int(key)]
            fac.building, fac.broken, fac.renewing = True, left, True

    def _work_on(self):
        """二つめの名物の工事を 1 ティック進める。終わったら開く（傷みと築年数は、開いた日から数える）。"""
        for key in list(self.works):
            self.works[key] -= 1
            if self.works[key] > 0:
                continue
            del self.works[key]
            fac = self.world.by_id[int(key)]
            fac.building, fac.broken, fac.renewing = False, 0, False
            self.room(fac.id)["wear"] = 0.0
            self.ages.pop(key, None)
            self._rooms_changed()
            self.events.append(("landmark_open", fac.id, 0, fac.kind))

    def renew_cost(self, room_id):
        """全面改装の費用。まだ古びていない・工事中・「ふつう」なら None。"""
        if not self.tough or self._aged_years(room_id) <= 0 or self.world.by_id[room_id].broken:
            return None
        room = self.room(room_id)
        build = fa.build_cost(room["kind"], room["w"], room["d"]) or fa.FACILITIES[room["kind"]]["up_cost"]
        return int(round(build * const.HARD_RENEW_RATE * self.prices() / 10_000) * 10_000)

    def renew(self, room_id):
        """全面改装: 築年数と傷みを 0 にもどす。工事のあいだ、その部屋は使えない。中の客は、使い終えてから出る。"""
        cost = self.renew_cost(room_id)
        if cost is None or self.funds < cost:
            return False
        self.funds -= cost
        self.month_repairs += cost  # 決算では修繕費（設備）に入れる
        self.ages.pop(str(room_id), None)
        self.room(room_id)["wear"] = 0.0
        fac = self.world.by_id[room_id]
        fac.broken, fac.renewing = const.HARD_RENEW_TICKS, True
        self._rooms_changed()
        return True

    def can_auto_repair(self):
        """オート修繕ができるか: 清掃スタッフの仕事なので、いないあいだは止まる。"""
        return self.staff["clean"] is not None

    def cycle_repair_auto(self):
        """オート修繕を、次の設定に変える（const.REPAIR_AUTO の順にひと回り）。"""
        steps = const.REPAIR_AUTO
        self.repair_auto = steps[(steps.index(self.repair_auto) + 1) % len(steps)]

    def _auto_repairs(self):
        """月末: 清掃スタッフが、傷みが設定以上の部屋を、傷みの大きい順に直す（費用は手で直すときと同じ）。

        今月末の支払いのぶんは残す。足りなければ、その部屋は見送る。
        """
        if not self.repair_auto or not self.can_auto_repair():
            return
        spare = self.funds - sum(self.month_bill().values())
        count = paid = skipped = 0
        for room in sorted(self.rooms, key=lambda r: -r["wear"]):
            cost = self.repair_cost(room["id"])
            if room["wear"] < self.repair_auto or cost is None:
                continue
            if cost <= spare and self.repair(room["id"]):
                count, paid, spare = count + 1, paid + cost, spare - cost
            else:
                skipped += 1
        if count:
            self.events.append(("auto_repaired", count, 0, paid))
        if skipped:
            self.events.append(("auto_repair_failed", 0, 0, skipped))

    def _wear_rooms(self):
        """月末: 部屋は年月と使われた回数で傷む。傷みが進むと、ときどき故障する。"""
        threshold, scale = const.WEAR_BREAK
        for room in self.open_rooms:
            fac = self.world.by_id[room["id"]]
            room["wear"] = round(min(100.0, room["wear"] + const.WEAR_PER_MONTH + const.WEAR_PER_USE * fac.uses), 1)
            fac.uses = 0
            if self.tough:
                self.ages[str(room["id"])] = self.room_age(room["id"]) + 1
        self._auto_repairs()  # 故障するかを決める前に直す
        for room in self.open_rooms:
            fac = self.world.by_id[room["id"]]
            if not fac.broken and self.rng.random() < max(0.0, room["wear"] - threshold) / scale:
                build = fa.build_cost(room["kind"], room["w"], room["d"]) or fa.FACILITIES[room["kind"]]["up_cost"]
                cost = int(round(build * const.WEAR_REPAIR_COST / 10_000) * 10_000)
                self.funds -= cost
                self.month_repairs += cost
                fac.broken, fac.renewing = const.REPAIR_TICKS, False
                self.events.append(("worn", room["id"], 0, cost))
        self._rooms_changed()

    def demolish(self, room_id):
        room = self.room(room_id)
        if room is None or room["kind"] in ("reception", "locker"):  # 受付と更衣室はこわせない
            return False
        self.rooms.remove(room)
        if room["kind"] == "sky":  # 天空の階ごとなくなる（イスも）
            self.rooms[:] = [r for r in self.rooms if r["floor"] != fa.SKY]
        self._rooms_changed()
        return True

    # --- 研修: 水風呂を自分で建ててもらう ---------------------------------
    def start_water(self):
        """開業時の間取りにある水風呂の場所 (階, 列, 上か下か, 幅, 奥行き)。1 つでなければ None。"""
        spots = [tuple(r[1:6]) for r in self.stage.get("rooms", const.START_ROOMS) if r[0] == "water"]
        return spots[0] if len(spots) == 1 else None

    def lend_water(self):
        """研修のはじめ: 開業時の水風呂をいったん取りのぞき、工事費を資金にもどす。取りのぞいたら True。"""
        spot = self.start_water()
        if spot is None:
            return False
        floor, x, side, w, d = spot
        room = next((r for r in self.rooms if r["kind"] == "water" and r["floor"] == floor and r["x"] == x
                     and room_side(r) == side and (r["w"], r["d"]) == (w, d)), None)
        if room is None or not self.demolish(room["id"]):
            return False
        self.funds += fa.build_cost("water", w, d)
        return True

    def return_water(self):
        """研修を水風呂の前でやめた: もとの場所に建てなおす（工事費をはらう）。建てたら True。"""
        spot = self.start_water()
        if spot is None or {"water", "single"} & set(self.kinds):
            return False
        floor, x, side, w, d = spot
        return self.build("water", floor, x, side, w, d) is not None

    def buy_second_floor(self):
        if self.has_2f or self.funds < const.SECOND_FLOOR_COST:
            return False
        self.funds -= const.SECOND_FLOOR_COST
        self.has_2f = True
        self._rooms_changed()  # 2 階ができると業態が変わることがある
        self._emit(("floor2", 0, 0, 0))  # 画面の演出用（2 階のふちが光って、紙ふぶき）
        return True

    # --- イベント -----------------------------------------------------
    def can_hold_event(self):
        """熱波師と、アウフグースのできる部屋（ロウリュサウナかサウナシアター）が要る。"""
        return (self.boost is None and self.staff["aufguss"] is not None and self.loyly_room() is not None
                and self.funds >= self.event_cost())

    def event_fresh(self):
        """いま熱波師イベントを開いたときの盛り上がり（1.0 = 満額）。"""
        return const.EVENT_FRESH[min(self.event_wait, len(const.EVENT_FRESH) - 1)]

    def event_cost(self):
        """いま熱波師イベントを開く費用。盛り上がりが小さい回は安い。"""
        return round(const.AUFGUSS_EVENT["cost"] * self.event_fresh())

    def event_arrival(self):
        """いま熱波師イベントを開いたときの、来店の倍率。"""
        return 1 + (const.AUFGUSS_EVENT["arrival"] - 1) * self.event_fresh()

    def hold_event(self):
        """熱波師イベントを開く（1 か月、来店とサウナの質が上がる）。続けて開くと、効き目も費用も小さい。"""
        if not self.can_hold_event():
            return False
        ev = const.AUFGUSS_EVENT
        self.funds -= self.event_cost()
        arrival, fresh = self.event_arrival(), self.event_fresh()
        self.event_wait = ev["cooldown"]
        self._start_boost("aufguss", arrival, ev["quality"] * fresh, fresh)
        return True

    def start_show(self, practice=None, seat="aufguss"):
        """熱波師イベントの「もう一杯！」。イベントを開いたあとに、画面が呼ぶ。practice: 練習の種（毎回ちがう数）。seat: 担当する熱波師の席。"""
        seats = {kind: sum(f.capacity for f in self.world.facilities if f.group == kind) for kind in ("water", "rest")}
        fresh = self.boost["quality"] / const.AUFGUSS_EVENT["quality"] if self.boost and self.boost["name"] == "aufguss" else 1.0
        seed = f"{self.store_id}-{self.month}" if practice is None else f"practice-{practice}"
        return onemore.Show(seed, self.skill(seat), self.skill_mix(), seats, onemore.goals_of(self.cup_best)[-1], fresh, practice is not None, seat)

    def practiced(self, seat):
        """その席の熱波師は、今月もう練習をしたか（やる気が動くのは、月の 1 回目だけ）。"""
        return self.staff[seat].get("practiced") == self.month

    def practice_morale(self, show):
        """練習を終えたときに動く、担当した熱波師のやる気。クリアで上がり、おひらきで下がる。その人の今月の 1 回目でなければ None。"""
        s = self.staff[show.seat]
        if not s or self.practiced(show.seat):
            return None
        if show.result == "clear":
            return min(const.PRACTICE_MORALE, 100 - s["morale"])
        if show.result == "bust":
            return -min(const.PRACTICE_MORALE, max(0, s["morale"] - const.PRACTICE_FLOOR))
        return 0

    def finish_show(self, show):
        """「もう一杯！」の歓声を、ファンと SNS の話題に変える。クリアしたら、1 杯多い目標もえらべるようになる。練習は、熱波師のやる気だけ。"""
        if show.practice:
            change = self.practice_morale(show)
            if change is not None:
                self.staff[show.seat]["practiced"] = self.month
                self.staff[show.seat]["morale"] += change
            return
        self.add_fans(max(0, show.fans()), show.seat)  # 演じた人のファンになる
        self.buzz = min(const.BUZZ_MAX, self.buzz + show.buzz())
        if show.result == "clear":
            self.cup_best = max(self.cup_best, show.cups)

    def _emit(self, event):
        """できごとを画面側に伝える。step の外（操作）で起きたものは、次の step で消えない側に入れる。"""
        (self.events if self._in_step else self.action_events).append(event)

    def _start_boost(self, name, arrival, quality=0.0, fresh=1.0):
        self.boost = {"name": name, "ticks": const.EVENT_TICKS, "arrival": arrival, "quality": quality}
        self.buzz = min(const.BUZZ_MAX, self.buzz + const.BUZZ_EVENT.get(name, 0.0) * fresh)
        self._emit(("event", 0, 0, name))

    @staticmethod
    def _new_year_stats():
        return {"guests": 0, "sales": 0, "profit": 0, "totonou": 0, "months": 0, "incidents": 0, "max_price": 0,
                "rooms": {}}

    GUEST_KEYS = tuple(const.CUSTOMER) + tuple(f"skill{i}" for i in range(len(const.POLICY_SKILLS[0]))) + ("new", "repeat")

    @classmethod
    def _new_guest_stats(cls):
        return {k: [0, 0, 0] for k in cls.GUEST_KEYS}  # [組の数, ★の合計, また来たいと思った組の数]

    def guest_report(self):
        """どんなお客さんが多かったか。先月のぶん（まだなければ、今月のここまで）。

        {"month": "last" か "now", "total": 人数, "types": [(客層, 人数, 割合, ★の平均)], "skills": [(慣れの番号, …)],
         "visits": [("new" か "repeat", 人数, 割合, ★の平均, また来たいと思った割合)]}。多い順ではなく、決まった順。
        """
        month = "last" if any(e[0] for e in self.guest_stats_last.values()) else "now"
        stats = self.guest_stats_last if month == "last" else self.guest_stats
        total = sum(stats[k][0] for k in const.CUSTOMER)

        def row(name, key):
            n, stars, _ = stats[key]
            return name, n * const.GROUP, (n / total if total else 0.0), (stars / n if n else 0.0)
        return {"month": month, "total": total * const.GROUP,
                "types": [row(k, k) for k in const.CUSTOMER],
                "skills": [row(i, f"skill{i}") for i in range(len(const.POLICY_SKILLS[0]))],
                "visits": [row(k, k) + (stats[k][2] / stats[k][0] if stats[k][0] else 0.0,) for k in ("new", "repeat")]}

    def year_report(self):
        """今年度のまとめ（年間レポート）。発表のときに judgments に残す。"""
        ys = self.year_stats
        rooms = {k: v for k, v in ys["rooms"].items() if k not in ("reception", "locker", "wash")}  # 通り道はのぞく
        s = self.staff[self.top_master()]  # いちばん人気の熱波師
        return {
            "guests": ys["guests"], "sales": ys["sales"], "profit": ys["profit"], "totonou": ys["totonou"] * const.GROUP,
            "top_room": max(rooms, key=rooms.get) if rooms else None,
            "incidents": ys["incidents"], "fans": int(self.master_fans(self.top_master())),
            "master": [s.get("nick", 0), s.get("name", "")] if s else None,
            "title": titles.title(self), "rating": round(self.rating, 1), "rooms": len(self.rooms),
            "max_price": max(ys["max_price"], self.price),
        }

    def _maybe_incident(self):
        """月の初めに、たまに珍客かハプニング。対応を選ぶまで self.incident に置く。"""
        if self.incident_wait:
            self.incident_wait -= 1
            return
        if self.incident or self.month < incidents.FIRST_MONTH or self.rng.random() >= incidents.CHANCE:
            return
        seen = {k for k, _ in self.incident_log[-4:]}  # 同じものが続かないように
        pool = [k for k in incidents.eligible(self) if k not in seen] or incidents.eligible(self)
        self.incident = self.rng.choice(pool)
        self.events.append(("incident", 0, 0, self.incident))

    def resolve_incident(self, choice):
        """対応（0 か 1）を選ぶ。結果のキー（a / b / a_lucky / b_lucky）を返す。"""
        key, self.incident = self.incident, None
        if key is None or choice not in (0, 1):
            return None
        option = incidents.INCIDENTS[key]["options"][choice]
        result = "ab"[choice]
        effects = option
        if "luck" in option and self.rng.random() < option["luck"][0]:
            effects, result = option["luck"][1], result + "_lucky"
        incidents.apply(self, effects)
        self.incident_wait = incidents.WAIT
        self.year_stats["incidents"] += 1
        self.incident_log = (self.incident_log + [[key, result]])[-60:]
        if choice == 0 and key in const.SHIKISHI_GUESTS:  # 招いた・取材を受けた: 色紙を置いていってくれる
            self._give_shikishi(const.SHIKISHI_GUESTS[key])
        return result

    def _random_event(self):
        """月の初めに、たまに起きること。"""
        self._maybe_incident()
        self._stove_breakdowns()
        self._rival_moves()
        nc = const.NOISE_COMPLAINT
        if self.hours == 2 and self.location in nc["stages"] and self.rng.random() < nc["chance"]:
            self.funds -= nc["cost"]  # 24 時間営業の音で、近所から苦情
            self.events.append(("noise", 0, 0, nc["cost"]))
        r = self.rng.random()
        if self.boost is None and self.season == 3 and r < self.stage["snow"]:
            self._start_boost("snow", const.SNOW["arrival"])
        elif self.boost is None and self.season == 3 and r < const.COLD_WAVE["chance"]:
            self._start_boost("cold_wave", const.COLD_WAVE["arrival"])
        elif self.boost is None and self.rating >= const.TV_SHOW["rating"] and r < const.TV_SHOW["chance"]:
            self._start_boost("tv", const.TV_SHOW["arrival"])
        elif self.rng.random() < const.BREAKDOWN["chance"]:
            b = const.BREAKDOWN
            cost = int(max(b["low"], min(b["high"], self.funds * b["share"])))
            self.funds -= cost
            self.month_repairs += cost
            self.events.append(("breakdown", 0, 0, cost))

    # --- ランキングと目標 ---------------------------------------------
    def score(self):
        """ランキングの点（0〜100）。★評価・さばいた客の数・満足した客の割合から出す。"""
        w_rating, w_volume, w_happy = const.RANK_WEIGHTS
        happy = self.season_happy / self.season_served if self.season_served else 0
        return (w_rating * (self.rating - 1) / 4
                + w_volume * min(1.0, self.season_served / const.RANK_VOLUME)
                + w_happy * happy)

    def _close_season(self):
        score = self.score()
        step = (const.RIVAL_TOP - const.RIVAL_BOTTOM) / (const.START_RANK - 2)
        ahead = sum(const.RIVAL_TOP - i * step > score for i in range(const.START_RANK - 1))
        old, self.rank = self.rank, 1 + ahead
        self.season_served = self.season_happy = 0
        self.events.append(("rank", old, self.rank, self.business))
        if self.rank == 1 and not self.won:
            self.won = True
            self.events.append(("win", 0, 0, self.business))

    def check_goal(self):
        goal = goals.current(self)
        if goal and goal[1](self):
            self.goal += 1
            self.funds += goal[2]
            self._emit(("goal", 0, 0, goal[0]))

    def _rooms_changed(self):
        self.world.river = self.river()  # 更衣室が動くと、地形（川）もずれる
        for fac in self.world.sync(self.rooms):
            for cu in self.customers:
                if cu.facility is fac:
                    cu.evict(self)
        for fac in self.world.by_id.values():  # せまくして席がなくなった客: 不満なしで次へ
            for cu in fac.displaced:
                if cu.facility is fac:
                    cu.evict(self)
            fac.displaced = []
        self._apply_works()
        self._apply_ages()
        if self.business != self._business:
            self._business = self.business
            self._emit(("business", 0, 0, self._business))

    # --- ムシュラン -----------------------------------------------------
    @property
    def years_left(self):
        """エンディングまでに残っている発表の回数（今年の分を含む）。"""
        return max(0, const.DEADLINE_YEARS - len(self.judgments))

    # --- 第 2 章「のれんを守る 5 年」-------------------------------------
    @property
    def tough(self):
        """物価・古び・税金が効いているか（ハードモードか、第 2 章に入った店）。"""
        return self.hard or bool(self.chapter)

    def can_start_chapter(self):
        return const.CHAPTER2 and bool(self.ending) and not self.chapter and not self.bankrupt

    @property
    def pledge(self):
        """次の発表への、点の宣言（届いたときの倍率。0 = していない）。"""
        return self.pledges.get(str(len(self.judgments)), 0)

    def can_pledge(self):
        """点の宣言をえらべるか: ハードか第 2 章で、今年ハットを取り（失うものがある）、次の発表のハットが数に入り、発表から 3 月まで。まだえらんでいない。

        第 2 章は年の途中からも始められるので、最初の発表のぶんだけは、いつでもえらべる。
        """
        if not const.CHAPTER2:
            return False
        n = len(self.judgments)
        fresh = bool(self.chapter) and self.chapter["from"] == n
        soon = const.JUDGING_MONTH <= self.month % 12 < const.PLEDGE_UNTIL and self.judgments[-1:] and self.judgments[-1]["year"] == self.year
        return bool(self.tough and n > 0 and not self.bankrupt and (soon or fresh) and self.judgments[-1]["hats"] > 0 and str(n) not in self.pledges and hat_log.rate(self, n) > 0)

    def pledge_target(self, times):
        """次の発表への宣言で、めざす点。"""
        return hat_log.target(self, len(self.judgments), times)

    def make_pledge(self, times):
        """次の発表の点を宣言する（times は届いたときの倍率。0 は「宣言しない」）。取り消せない。"""
        if times not in (0, *const.PLEDGES) or not self.can_pledge() or (times and self.pledge_target(times) > 100):
            return False
        self.pledges[str(len(self.judgments))] = times
        return True

    def start_chapter(self):
        """第 2 章を始める。「ふつう」の店は、ここから物価が上がり、部屋が古びはじめる。"""
        if not self.can_start_chapter():
            return False
        self.chapter = {"from": len(self.judgments), "month": self.month}
        self.chapter_asked = True
        if not self.hard:  # 築年数は数えていなかったので、建てた順に散らす（いちばん古い部屋は、もうすぐ古びる）
            order = sorted(r["id"] for r in self.rooms)
            step = const.HARD_AGE_FREE / max(1, len(order) - 1)
            self.ages = {str(k): round(const.HARD_AGE_FREE - i * step) for i, k in enumerate(order)}
            self._rooms_changed()
        return True

    def chapter_step(self):
        """第 2 章のきびしさの段（0 → 1 → 2。1 年ごとに上がる）。"""
        return min(len(const.CHAPTER_TAX) - 1, (self.month - self.chapter["month"]) // 12)

    def tax_rate(self):
        """税金の割合。「ふつう」の店は、第 2 章の 3 年目までにだんだん上がる。"""
        if self.hard:
            return const.HARD_TAX
        return const.CHAPTER_TAX[self.chapter_step()] if self.chapter else 0

    def rival_rate(self):
        """ライバルが動く確率の倍率。"""
        if self.hard:
            return const.HARD_RIVAL
        return const.CHAPTER_RIVAL[self.chapter_step()] if self.chapter else 1

    def _notice_chapter_step(self):
        """月初め: 第 2 章のきびしさが上がった月に知らせる。"""
        if self.hard or not self.chapter:
            return
        passed = self.month - self.chapter["month"]
        if passed % 12 == 0 and 0 < passed // 12 < len(const.CHAPTER_TAX):
            self.events.append(("chapter_step", 0, 0, passed // 12))

    @property
    def chapter_results(self):
        """第 2 章に入ってからの発表（最後の結末まで）。"""
        if not self.chapter:
            return []
        start = self.chapter["from"]
        return self.judgments[start:start + const.CHAPTER_YEARS]

    @property
    def chapter_left(self):
        """第 2 章の、残っている発表の回数（始めていなければ 0）。"""
        return const.CHAPTER_YEARS - len(self.chapter_results) if self.chapter else 0

    def chapter_red_years(self):
        """第 2 章に入ってから、1 年の利益が赤字だった年の数。"""
        return sum((r.get("report") or {}).get("profit", 0) < 0 for r in self.chapter_results)

    def chapter_streak(self):
        """いま、続けて選出されている年数（第 2 章のぶん）。殿堂入りに届いたら、とぎれても減らない。"""
        results = self.chapter_results
        if judging.streak(results) >= const.CHAPTER_STREAK:
            return const.CHAPTER_STREAK
        n = 0
        while n < len(results) and results[-1 - n].get("selected"):
            n += 1
        return n

    @property
    def best_hats(self):
        return max((r["hats"] for r in self.judgments), default=0)

    def _schedule_inspections(self):
        """次の発表までに調査員が来る月を決め、今月来るなら時刻も決める。

        いまの月から、発表の 2 か月前まで（行列で長居しても、発表までに帰って協議できるように）。
        """
        now = self.month % 12
        span = (const.JUDGING_MONTH - now - 1) % 12 + 1  # 発表までの月数（今月を含む）
        cycle = [(now + i) % 12 for i in range(max(1, span - const.INSPECTOR_MARGIN))]
        months = self.rng.sample(cycle, min(len(cycle), const.INSPECTOR_VISITS))
        months.sort(key=cycle.index)
        order = list(judging.JUDGE_KEYS)
        self.rng.shuffle(order)
        self.inspections = months
        self.inspection_order = order  # その月に来る審査員（inspections と同じ順）
        self._plan_inspector()

    def _plan_inspector(self):
        due = self.month % 12 in self.inspections
        self.inspector_tick = self.rng.randrange(const.TICKS_PER_MONTH // 2) if due else -1

    def _close_year(self):
        """11 月「ととのいの日」: ムシュランの発表。5 回目のあとにエンディング。"""
        for cu in self.customers:  # まだ店にいる審査員は、ここまでの体験で採点に入れる（回る場所の多い店で、発表に間に合わないことがある）
            if cu.inspector and not getattr(cu, "judged", False):
                self.visits.append(judging.visit(cu, self))
                cu.judged = True  # 帰るときに、来年のぶんとして数え直さない
        result = judging.judge(self, self.visits)
        result["rivals"] = rivals.results(self.location, result["year"], self.rival_bonus)
        result["report"] = self.year_report()
        self.year_stats = self._new_year_stats()
        self.goods_fill = [0, 0]
        for cu in self.customers:
            cu.counter = self.year_stats["rooms"]
        self.judgments.append(result)
        for p in result["panel"]:  # ハットをすすめてくれた審査員は、色紙も書いてくれる
            if p["hats"] >= 1:
                self._give_shikishi(p["judge"])
        self.fame = judging.fame(result)
        self.buzz = min(const.BUZZ_MAX, self.buzz + const.BUZZ_PER_HAT * result["hats"]
                        + const.BUZZ_PER_AWARD * len(result["awards"]))
        self.visits = []
        self.events.append(("judging", 0, 0, len(self.judgments) - 1))
        if not self.ending and len(self.judgments) >= const.DEADLINE_YEARS:
            self.ending = judging.ending(self.judgments, self.funds)
            self.events.append(("ending", 0, 0, self.ending))
            if self.can_start_chapter():
                if self.hard:  # ハードは、そのまま第 2 章へ
                    self.start_chapter()
                self.events.append(("chapter", 0, 0, bool(self.hard)))
        elif self.chapter and not self.finale and not self.chapter_left:
            self.finale = judging.finale(self.chapter_results, self.funds - self.loan - self.shark)
            self.chapter["end"] = self.month  # 物価の上昇は、ここまで
            self.events.append(("finale", 0, 0, self.finale))
        if self.can_pledge():
            self.events.append(("pledge", 0, 0, 0))
        self._schedule_inspections()

    # --- 進行 ---------------------------------------------------------
    def step(self):
        """1 ティック進める。月が替わったら True を返す。"""
        self.events.clear()
        if self.preopen:  # 開店前は時間が進まない
            return False
        self._in_step = True
        try:
            return self._step()
        finally:
            self._in_step = False

    def _step(self):
        if self.tick == self.inspector_tick:  # 審査員は満員でも入ってくる
            month = self.month % 12
            order = getattr(self, "inspection_order", list(judging.JUDGE_KEYS))
            judge = order[self.inspections.index(month) % len(order)] if month in self.inspections else order[0]
            self._arrive(inspector=judge)
        elif len(self.customers) < const.MAX_GUESTS and self.rng.random() < self.arrival_rate():
            self._arrive()
        for customer in self.customers:
            customer.update(self)
        if any(cu.done for cu in self.customers):
            for cu in self.customers:
                if cu.done:
                    self._review(cu)
            self.customers = [cu for cu in self.customers if not cu.done]
        a, b = const.DIRT_DECAY
        cleaning = (a + b * self.clean_skill()) * const.HOURS_CLEANING[self.hours]
        if self.trait("clean") == "thorough":
            cleaning *= const.TRAIT["thorough"]
        if self.rules["patrol"]:  # 巡回にまわるぶん、掃除が遅くなる
            cleaning *= const.PATROL_CLEANING
        self.dirt = max(0.0, self.dirt - cleaning)
        self._update_manners()
        for fac in self.world.facilities:
            if fac.broken:
                fac.broken -= 1
        if self.works:
            self._work_on()
        if self.boost is not None:
            self.boost["ticks"] -= 1
            if self.boost["ticks"] <= 0:
                self.boost = None
        if self.tick % const.GOAL_CHECK_TICKS == 0:
            self.check_goal()

        self.tick += 1
        if self.tick < const.TICKS_PER_MONTH:
            return False
        self.tick = 0
        self.month += 1
        self._close_month()
        if self.month % const.MONTHS_PER_SEASON == 0:
            self._close_season()
        if self.month % 12 == const.JUDGING_MONTH:
            self._close_year()
        else:
            self._plan_inspector()
        self.event_wait = max(0, self.event_wait - 1)
        self._random_event()
        return True

    # --- 眺めるモード（日付もお金も動かさず、客だけが動く）------------------
    def watch_copy(self):
        """眺めるための店の写し。中で何が起きても、もとの店は変わらない（見終わったら捨てる）。"""
        ghost = copy.deepcopy(self)
        ghost.events.clear()
        ghost.action_events.clear()
        ghost._watch_stock = dict(ghost.stock), dict(ghost.stock_new)
        return ghost

    def watch_step(self):
        """写しの店を 1 ティック動かす。客が来て、過ごして、帰るだけ（月末・評価・珍客・審査員の来店はない）。"""
        self.events.clear()
        if self.preopen:
            return
        self._in_step = True
        try:
            if len(self.customers) < const.MAX_GUESTS and self.rng.random() < self.arrival_rate():
                self._arrive()
            for customer in self.customers:
                customer.update(self)
        finally:
            self._in_step = False
        self.customers = [cu for cu in self.customers if not cu.done]
        self.stock, self.stock_new = (dict(d) for d in self._watch_stock)  # 長く眺めても、品切れにしない

    def _arrive(self, inspector=None):
        demand = self.demand()
        if inspector:
            ctype = judging.judge_spec(inspector)["ctype"]
        else:
            ctype = self.rng.choices(biz.TYPES, [demand[t] for t in biz.TYPES])[0]
        customer = Customer(self.rng, ctype, self.world.kinds(), inspector, loc.stairs_x(self.width),
                            self.skill_mix(), self.world.inner_kinds(),
                            self.sameshi_draw(ctype),
                            (loc.stairs_x(self.width), loc.stairs_x(self.west_width)) if self.wings else None)
        customer.counter = self.year_stats["rooms"]
        if not inspector:  # 新規かリピーターか（割合どおりになるように、ためて決める）
            self._repeat_acc += self.repeat_share()
            if self._repeat_acc >= 1:
                self._repeat_acc -= 1
                customer.repeat = True
        self.customers.append(customer)
        self.stats["arrived"] += 1
        if not inspector:  # 客層の数には審査員を入れない
            self.stats[ctype] += 1
        customer.next_step(self)

    def _review(self, customer):
        self.stats["served"] += 1
        if self.rules["silent"] and (customer.skill == 0 or customer.ctype == "family"):
            customer.unhappy += const.SILENT_UNHAPPY  # 黙浴ルールは、ビギナーと家族連れには窮屈
        if customer.inspector and not getattr(customer, "judged", False):  # 発表のときに店にいて、もう採点に入れた審査員は数えない
            self.visits.append(judging.visit(customer, self))
            self.events.append(("inspector", customer.x, customer.y, 0))
        customer.unhappy += self.dirt * const.DIRT_UNHAPPY
        a, b = const.DIRT_MANNERS  # マナーの悪い店ほど汚れる
        washed = const.WASH_DIRT if getattr(customer, "washed", False) else 1.0  # 体を洗ったお客さんは汚さない
        self.dirt = min(100.0, self.dirt + const.DIRT_PER_CUSTOMER * washed * (1 + max(0.0, a - self.manners) / b))
        fair = self.fair_price(customer.ctype)
        stars = customer.stars(self.price, fair)
        if customer.paid:  # 受付に入れずに帰った客は、さばいた数に入れない（口コミは残る）
            self.season_served += 1
            self.season_happy += stars >= 4
            visit = "repeat" if getattr(customer, "repeat", False) else "new"
            need = const.RETURN_STARS[visit]  # また来たいと思ったか（新規のほうが、ハードルが高い。ビギナーの新規は低い）
            if visit == "new" and customer.skill == 0:
                need = const.RETURN_STARS_BEGINNER
            back = stars >= need
            self.month_served += 1
            self.month_happy += back
            for key in (customer.ctype, f"skill{customer.skill}", visit):  # どんなお客さんが多かったか
                if key in self.guest_stats:
                    self.guest_stats[key][0] += 1
                    self.guest_stats[key][1] += stars
                    self.guest_stats[key][2] += back
        key = review.comment(customer, stars, self, fair)
        self.reviews = (self.reviews + [stars])[-const.REVIEW_WINDOW:]
        self.review_keys = (self.review_keys + [key])[-const.REVIEW_WINDOW:]
        quote = quotes.pick(self, stars, self.rng)
        if quote:  # たまに、変な一言が残る
            self.quotes = (self.quotes + [[quote, stars]])[-quotes.KEEP:]
            self.events.append(("quote", 0, 0, quote))

    def _close_month(self):
        """月末の決算: 支出、返済、スタッフのやる気、応募者の入れ替え。"""
        self._wear_rooms()
        costs = eco.monthly_costs(self)
        principal, interest = eco.loan_payment(self.loan, self.loan_interest)
        self.loan -= principal
        costs["repay"] = principal + interest
        s_principal, s_interest = eco.shark_payment(self.shark)  # まちかど金融は利息が重い
        self.shark -= s_principal
        costs["repay"] += s_principal + s_interest
        if self.tough:
            costs["tax"] = eco.tax(self)
        sales_total = sum(self.sales.values())
        self.funds -= sum(costs.values())
        costs["repair"] += self.month_repairs  # 今月の修理・修繕（払ったときに引いてある）も決算に出す
        self.month_repairs = 0
        costs["ads"] = self.month_ads  # 今月の広告費（払ったときに引いてある）
        self.month_ads = 0
        self._close_sameshi()
        self._close_goods()
        costs["goods"] = self.month_goods  # 今月のグッズの仕入れ（払ったときに引いてある。処分で戻ったぶんは引く）
        self.month_goods = 0
        self.tv_cm_streak = self.tv_cm_streak + 1 if "tv_cm" in self.ads else 0  # この月に流れていたか
        self.tv_cm_year = self.tv_cm_year or self.tv_cm_streak >= const.TV_CM_YEAR
        self.ads = {k: m - 1 for k, m in self.ads.items() if m > 1}  # 宣伝は 1 か月ずつ切れていく
        if "tv_cm" in self.ads:  # まだ流れている月は、サウナ室のテレビにも映る
            self._tv_cm_on_air()
        self.history = (self.history + [{
            "sales": dict(self.sales), "costs": costs, "sales_total": sales_total,
            "profit": sales_total - sum(costs.values()),
            "guests": self.month_served * const.GROUP,  # 先月の来店（実際の人数）
        }])[-const.SALES_HISTORY:]
        ys = self.year_stats
        ys["guests"] += self.month_served * const.GROUP
        ys["sales"] += sales_total
        ys["profit"] += sales_total - sum(costs.values())
        ys["months"] += 1
        ys["max_price"] = max(ys["max_price"], self.price)  # その年度でいちばん高かった入浴料（しばり用）
        self.sales = dict.fromkeys(SALES_KEYS, 0)
        self.debt_months = self.debt_months + 1 if self.funds < 0 else 0
        if 0 < self.debt_months < const.DEBT_MONTHS_LIMIT:  # 倒産の前に知らせる（あと何か月か）
            self.events.append(("debt", 0, 0, const.DEBT_MONTHS_LIMIT - self.debt_months))
        elif self.funds >= 0 and self.funds < sum(costs.values()):  # 来月の支払いに足りないかもしれない
            self.events.append(("cash_low", 0, 0, sum(costs.values())))
        self._update_reach()
        self._check_unlocks()

        low, high = const.MORALE_CHANGE
        for role, s in list(self.staff.items()):
            if not s:
                continue
            delta = (s["wage"] / s["ask"] - 1) * 100 - const.HOURS_MORALE[self.hours]  # 深夜営業は疲れる
            # 1 人でアウフグースを回すと、回数が多いときに疲れる（それだけで、やめるほどは下がらない）
            delta -= min(self.master_tired(role), max(0, s["morale"] - const.AUFGUSS_TIRED_FLOOR))
            if role in const.MASTER_SEATS:  # 出番が少ない熱波師は休めて、やる気が回復する
                delta += self.master_rest(role)
            change = max(low, min(high, delta))
            if change < 0 and s.get("trait") == "steady":  # まじめな人は、不満があってもやる気が落ちにくい
                change *= const.TRAIT["steady"]
            s["morale"] = max(0, min(100, s["morale"] + change))
            shown = "aufguss" if role in const.MASTER_SEATS else role  # 知らせは、役職の名前で
            if s["morale"] <= 0:
                self._leave(role)
                self.events.append(("quit", 0, 0, shown))
            elif s["morale"] < 30:
                self.events.append(("low_morale", 0, 0, shown))
        self._update_fans()
        self._master_grows()
        self._raise_prices()
        self._notice_chapter_step()
        self._refresh_candidates()

    # --- ライバル ------------------------------------------------------
    def _rival_moves(self):
        """ときどき、ライバルのどこかが動く。"""
        if self.rng.random() >= rivals.ACTION_CHANCE * self.rival_rate():
            return
        roster = rivals.roster(self.location)
        index = self.rng.randrange(len(roster))
        action = self.rng.choice(rivals.ACTIONS)
        spec = roster[index]
        if action == "renew":  # 設備を新しくする: 得意な観点が上がる
            self.rival_bonus[index][spec["grow"]] += rivals.RENEW_GAIN
        elif action == "event":  # イベントを開く: この月はこちらの客足が減る
            if self.boost is not None:
                return
            self.boost = {"name": "rival", "ticks": const.EVENT_TICKS,
                          "arrival": rivals.RIVAL_EVENT["arrival"], "quality": 0.0}
        elif action == "branch":  # 近くに 2 号店: ずっと少し客を取られる
            if self.pressure <= rivals.PRESSURE_MIN:
                return
            self.pressure = max(rivals.PRESSURE_MIN, self.pressure * rivals.BRANCH_PRESSURE)
        else:  # やる気の低いスタッフを引き抜く
            low = [r for r, s in self.staff.items() if s and s["morale"] < rivals.POACH_MORALE]
            if not low:
                return
            role = self.rng.choice(low)
            self._leave(role)
            self.events.append(("rival", index, "aufguss" if role in const.MASTER_SEATS else role, "poach"))
            return
        self.events.append(("rival", index, 0, action))

    # --- マナー --------------------------------------------------------
    def rule_manners(self):
        return sum(v for k, v in const.RULE_MANNERS.items() if self.rules[k])

    def _update_manners(self):
        """店内の客のマナーの平均に、ゆっくり近づく。"""
        if not self.customers:
            return
        avg = sum(const.SKILL_MANNERS[cu.skill] for cu in self.customers) / len(self.customers)
        target = min(100.0, avg + self.rule_manners())
        self.manners += (target - self.manners) * const.MANNERS_FOLLOW


    def change_hours(self, direction):
        self.hours = max(0, min(len(const.HOURS) - 1, self.hours + direction))

    def toggle_rule(self, name):
        self.rules[name] = not self.rules[name]

    def _stove_breakdowns(self):
        """セルフロウリュができる店では、マナーが悪いほどサウナのストーブが壊れる。"""
        if not self.rules["self_loyly"]:
            return
        a, b, top = const.STOVE_BREAK
        chance = a + b * max(0.0, top - self.manners) / top
        for fac in self.world.facilities:
            if fac.group != "warm" or fac.broken:
                continue
            if self.rng.random() >= chance * const.STOVE[fac.stove]["breaks"]:
                continue
            cost = round(const.STOVE_REPAIR["cost"] * fa.area_ratio(fac.kind, fac.w, fac.d))
            self.funds -= cost
            self.month_repairs += cost
            fac.broken, fac.renewing = const.STOVE_REPAIR["ticks"], False
            self.events.append(("stove", fac.id, 0, cost))

    def _update_reach(self):
        """月末: SNS の話題は冷め、映える部屋とたまのバズで温まる。常連は満足した客の割合に近づく。"""
        photo = sum(const.BUZZ_PHOTO.get(k, 0.0) for k in self.kinds)
        photo += const.STATUES[self.statue]["buzz"] if self.statue else 0.0
        walking_ads = const.GOODS_BUZZ * self.goods_sold  # 売れたグッズは歩く広告
        self.goods_sold = 0
        self.buzz = self.buzz * const.BUZZ_DECAY + photo + walking_ads
        if self.rng.random() < const.VIRAL["chance"]:
            self.buzz += const.VIRAL["gain"]
            if self.stage["channels"]["sns"] >= 0.3:  # SNS 頼みのステージでだけ知らせる
                self.events.append(("viral", 0, 0, 0))
        self.buzz = max(0.0, min(const.BUZZ_MAX, self.buzz))
        if self.month_served:
            target = const.REGULARS_MAX * self.month_happy / self.month_served
            rate = const.REGULARS_RATE * self.stage.get("regular_rate", 1.0)
            self.regulars += (target - self.regulars) * min(1.0, rate)
        self.month_served = self.month_happy = 0
        self.guest_stats_last, self.guest_stats = self.guest_stats, self._new_guest_stats()

    # --- 口コミのまとめ（経営メニュー用）------------------------------
    def latest_comment(self):
        """(★, 一言のキー)。まだなければ None。"""
        return (self.reviews[-1], self.review_keys[-1]) if self.reviews else None

    def top_complaint(self):
        """直近の口コミでいちばん多い不満のキー。なければ None。"""
        counts = {}
        for key in self.review_keys:
            if key in review.NEGATIVE:
                counts[key] = counts.get(key, 0) + 1
        return max(counts, key=counts.get) if counts else None

    # --- セーブ -------------------------------------------------------
    # 店内の客は保存しない。再開すると店は空で、客はまた入ってくる。
    _SAVED = ("tick", "month", "funds", "rooms", "next_id", "price", "sauna_temp", "water_temp",
              "bath_temp", "loyly", "reviews", "review_keys", "sales", "history", "staff",
              "candidates", "loan", "dirt", "debt_months", "location", "has_2f", "rank",
              "season_served", "season_happy", "goal", "won", "event_wait")
    # 版 6（M9）で足したもの。版 5 のセーブはこれらを初期値で読む
    _SAVED_V6 = ("judgments", "visits", "fame", "ending", "inspections", "inspector_tick")
    # 版 7（ステージ）で足したもの。なければ初期値
    _SAVED_V7 = ("preopen", "buzz", "regulars", "month_served", "month_happy", "hours", "rules", "manners",
                 "brand", "goods_sold", "rival_bonus", "pressure", "month_repairs", "inspection_order",
                 "lot_width", "west_width", "statue", "shop_name", "store_id", "ads", "month_ads", "unlocked", "items", "shark", "styles", "fans",
                 "theme", "facade", "decor", "incident_wait", "incident_log", "year_stats", "quotes", "ever_loan", "guided", "shikishi",
                 "month_goods", "goods_month", "goods_last", "goods_missed", "goods_missed_last", "goods_total", "sameshi",
                 "goods_history", "stock", "stock_new", "goods_auto", "goods_wanted", "goods_wanted_last", "guest_stats", "guest_stats_last",
                 "goods_fill", "ever_tv_cm", "tv_cm_streak", "tv_cm_year", "water_temps", "aufguss", "share",
                 "cup_best", "show_seen", "fan_first", "pledges", "hard", "ages", "chapter", "chapter_asked", "finale", "works",
                 "spare_moves", "repair_auto")
    _BOOSTS = ("aufguss", "cold_wave", "tv", "snow", "rival") + incidents.BOOST_NAMES

    @staticmethod
    def _rename_goods(data):
        """前のセーブの品の名前（ドリンク）を、いまの名前（ステッカー）に直す。在庫や売れた数はそのまま引きつぐ。"""
        def fix(d):
            if not isinstance(d, dict) or not any(old in d for old in const.GOODS_RENAMED):
                return d
            return {const.GOODS_RENAMED.get(k, k): v for k, v in d.items()}
        out = dict(data)
        for name in ("stock", "goods_auto", "goods_month", "goods_last", "goods_total", "goods_wanted",
                     "goods_wanted_last", "shelf"):
            if name in out:
                out[name] = fix(out[name])
        if isinstance(out.get("goods_history"), list):
            out["goods_history"] = [fix(m) for m in out["goods_history"]]
        return out

    @staticmethod
    def _read_goods(game, data):
        """グッズの在庫・毎月の発注を確かめる（おかしければ初期値）。

        在庫を持たなかったころ（棚に置くだけ）のセーブは、棚の品をふつうの量だけ持たせて、先月と同じ数の毎月の発注を入れる。
        限定品があったころのセーブは、売れ残りを作った値段で戻す。
        """
        items = const.GOODS_ORDER
        if not (isinstance(game.stock, dict) and set(game.stock) == set(items)
                and all(type(v) is int and 0 <= v <= const.STOCK_MAX for v in game.stock.values())):
            game.stock = dict.fromkeys(items, 0)
        if not (isinstance(game.stock_new, dict) and set(game.stock_new) == set(const.GOODS_SEASONAL)
                and all(type(n) is int and 0 <= n <= game.stock[k] for k, n in game.stock_new.items())):
            game.stock_new = dict.fromkeys(const.GOODS_SEASONAL, 0)
        modes = ("",) + tuple(row[0] for row in const.GOODS_AUTO)
        if not (isinstance(game.goods_auto, dict) and set(game.goods_auto) == set(items)
                and all(type(v) is str and v in modes for v in game.goods_auto.values())):
            game.goods_auto = dict.fromkeys(items, "")
        shelf = data.get("shelf")  # 棚に置くだけだったころのセーブ
        if "stock" not in data and isinstance(shelf, dict):
            for item in items:
                if shelf.get(item) is True:
                    game.stock[item] = const.GOODS[item]["lot"]
                    game.goods_auto[item] = "same"
        lim = data.get("limited")  # 限定品があったころのセーブ: 残りは 1 個 1,500 円（作った値段）で戻す
        if isinstance(lim, dict) and type(lim.get("left")) is int and 0 < lim["left"] <= 4_000:
            game.funds += lim["left"] * 1_500

    @staticmethod
    def _read_candidates(saved):
        """応募者の一覧を読む。前の形（役職ごとに 1 人か None）と、こわれた値も受ける。"""
        out = {}
        for role in const.STAFF_ROLES:
            cands = saved.get(role) if isinstance(saved, dict) else None
            cands = [cands] if isinstance(cands, dict) else (cands if isinstance(cands, list) else [])
            good = []
            for cand in cands[:const.CANDIDATES_MAX]:
                if not isinstance(cand, dict) or type(cand.get("level")) is not int or type(cand.get("ask")) is not int:
                    continue
                if not (1 <= cand["level"] <= const.STAFF_MAX_LEVEL and cand["ask"] > 0):
                    continue
                trait = cand.get("trait")
                who = cand.get("who")
                faces = len(const.MASTER_TRAITS) if role == "aufguss" else const.STAFF_FACES
                named = type(who) is int and not isinstance(who, bool) and 0 <= who < faces
                good.append({"level": cand["level"], "ask": cand["ask"],
                             **({"trait": trait} if trait in const.STAFF_TRAITS[role] else {}),
                             **({"who": who} if named else {})})
            out[role] = good
        return out

    @classmethod
    def _valid_boost(cls, boost):
        if boost is None:
            return True
        try:
            return (boost["name"] in cls._BOOSTS and type(boost["ticks"]) is int
                    and 0 < boost["ticks"] <= const.EVENT_TICKS
                    and 0 < float(boost["arrival"]) <= 3 and 0 <= float(boost["quality"]) <= 1
                    and set(boost) == {"name", "ticks", "arrival", "quality"})
        except (TypeError, KeyError, ValueError):
            return False

    @staticmethod
    def _valid_judging(game):
        try:
            for r in game.judgments:
                if set(r) - {"rivals", "panel", "rank", "selected", "report"} != {"year", "scores", "total", "hats", "awards", "visits"}:
                    return False
                if not set(r["scores"]) <= set(judging.ASPECTS) or not 0 <= r["hats"] <= 3:
                    return False  # 観点が 5 つだったころの結果も読む
                if not set(r["awards"]) <= set(judging.AWARDS):
                    return False
            for v in game.visits:
                if not set(v) - {"judge", "seen"} <= set(judging.VISIT_ASPECTS):
                    return False
                if not set(v.get("seen", [])) <= set(judging.VISIT_ASPECTS):
                    return False
            return (all(type(m) is int and 0 <= m < 12 for m in game.inspections)
                    and type(game.inspector_tick) is int and 0.5 <= game.fame <= 3
                    and game.ending in ("",) + judging.ENDINGS)
        except (TypeError, KeyError, AttributeError):
            return False

    _ROOM_KEYS = {"id", "kind", "floor", "x", "y", "w", "d", "level", "stove", "temp", "wear"}
    _OLD_LOT = (4, 3, 3)  # 区画 1 つを置きかえる部屋: 左端の列のずれ、幅、奥行き（いちばん狭い東京にも収まる）

    @staticmethod
    def _add_room_options(rooms, sauna_temp):
        """ストーブと温度のない部屋に足す（サウナ室は電気ストーブと店の温度、ほかはなし）。"""
        for r in rooms:
            if not isinstance(r, dict) or r.get("kind") not in fa.FACILITIES:
                continue
            warm = fa.FACILITIES[r["kind"]]["group"] == "warm"
            r.setdefault("stove", "electric" if warm else None)
            r.setdefault("temp", sauna_temp if warm else None)
            r.setdefault("wear", 0.0)

    def _valid_decor(self):
        try:
            seen = set()
            for d in self.decor:
                if set(d) != {"kind", "floor", "x", "side"} or d["kind"] not in const.DECOR or d["side"] not in const.ZONES:
                    return False
                key = (d["floor"], d["x"], d["side"])
                if key in seen or type(d["x"]) is not int or not 0 <= d["x"] < self.width_of(d["floor"]):
                    return False
                seen.add(key)
                y = self.place_y(d["side"], const.ROOM_D)
                if any(r["floor"] == d["floor"] and r["x"] <= d["x"] < r["x"] + r["w"] and r["y"] == y
                       for r in self.rooms):
                    return False
        except (TypeError, KeyError):
            return False
        return True

    def _valid_rooms(self):
        try:
            ids = [r["id"] for r in self.rooms]
            if len(set(ids)) != len(ids) or any(i >= self.next_id for i in ids):
                return False
            if any(sum(r["kind"] == k and r["floor"] == 0 for r in self.rooms) != 1 for k in ("reception", "locker")):
                return False
            if sum(r["kind"] == "locker" for r in self.rooms) != 1 + self.wings:  # 更衣室は棟ごとに 1 つ
                return False
            for r in self.rooms:
                if set(r) != self._ROOM_KEYS or r["kind"] not in fa.FACILITIES:
                    return False
                if not all(type(r[k]) is int for k in self._ROOM_KEYS - {"kind", "stove", "temp", "wear"}):
                    return False
                if type(r["wear"]) not in (int, float) or not 0 <= r["wear"] <= 100:
                    return False
                if fa.FACILITIES[r["kind"]]["group"] == "warm":
                    low, high, _ = const.SAUNA_RANGE
                    fixed = fa.fixed_temp(r["kind"])
                    if fixed is not None:  # スチーム・塩: 温度もボイラーも決まっている
                        if r["stove"] != "boiler" or r["temp"] != fixed:
                            return False
                    elif r["stove"] not in const.STOVES or type(r["temp"]) is not int or not low <= r["temp"] <= high:
                        return False
                elif r["stove"] is not None or r["temp"] is not None:
                    return False
                if not 1 <= r["level"] <= fa.MAX_LEVEL:
                    return False
                side = room_side(r)
                if r["y"] != self.place_y(side, r["d"]):
                    return False
                if not self.can_place(r["kind"], r["floor"], r["x"], side, r["w"], r["d"], ignore=r["id"]):
                    return False
        except (TypeError, KeyError):
            return False
        return True

    def to_dict(self):
        data = {name: getattr(self, name) for name in self._SAVED + self._SAVED_V6 + self._SAVED_V7}
        data["boost"] = dict(self.boost) if self.boost else None  # 開催中のイベントと残り時間
        data["version"] = const.SAVE_VERSION
        data["goal_set"] = goals.SET  # 目標の並びの版（並びを変えたときに、番号を直せるように）
        return data

    @classmethod
    def from_dict(cls, data, seed=None):
        """壊れたデータや古い版のデータなら None を返す（版 9 でステージの形が変わったので、前の版は読まない）。"""
        if not isinstance(data, dict) or data.get("version") != const.SAVE_VERSION:
            return None
        game = cls(seed)
        data = cls._rename_goods(data)
        if type(data.get("repair_auto")) is not int or data["repair_auto"] not in const.REPAIR_AUTO:
            data.pop("repair_auto", None)  # ない・おかしい: オート修繕はしない
        if isinstance(data.get("rooms"), list):  # 版 7 のはじめのセーブには、ストーブと温度がない
            data = dict(data)
            data["rooms"] = [dict(r) if isinstance(r, dict) else r for r in data["rooms"]]
            cls._add_room_options(data["rooms"], data.get("sauna_temp", const.START_SAUNA_TEMP))
        try:
            for name in cls._SAVED + cls._SAVED_V6 + cls._SAVED_V7:
                default = getattr(game, name)
                if name in cls._SAVED_V7 and name not in data:
                    if name == "aufguss":  # 設定が 1 つだったころのセーブ: ロウリュの回数を、そのままアウフグースの回数に写す
                        game.aufguss = game.loyly
                    continue
                value = data[name]
                if name == "fans":  # 1 人ずつにつくので、スタッフを読んでから（下）
                    continue
                if type(value) is not type(default):
                    if not (isinstance(default, float) and type(value) is int):
                        return None
                setattr(game, name, value)
            game.reviews = [int(s) for s in game.reviews]
        except (KeyError, TypeError, ValueError):
            return None
        boost = data.get("boost")  # この項目がない古いセーブは「イベントなし」として読む
        if not cls._valid_boost(boost):
            return None
        game.boost = dict(boost) if boost else None
        if not isinstance(game.goal, int) or isinstance(game.goal, bool):
            return None
        game.goal = goals.migrate(game.goal, data.get("goal_set"))  # この項目がない古いセーブは、前の並び
        if game.location not in loc.STAGES or not 0 <= game.goal <= len(goals.GOALS):
            return None
        if "lot_width" not in data:  # 増築ができる前のセーブは、建物がステージの幅いっぱい
            game.lot_width = game.stage["width"]
        game.pledges = {k: v for k, v in game.pledges.items()  # 宣言: おかしな値は、宣言しなかったことにする
                        if k.isdecimal() and type(v) is int and v in (0, *const.PLEDGES)}
        if not 0 <= game.cup_best <= onemore.GOAL_MAX:
            game.cup_best = 0
        if game.statue != "" and not (game.wings and game.statue in const.STATUES):
            return None
        if "west_width" not in data:  # 館ごとに増築できる前のセーブ（ほかのステージでは使わない）
            game.west_width = game.lot_width
        if not 0 < game.west_width <= game.stage["width"]:
            return None
        if not 0 < game.lot_width <= game.stage["width"]:
            return None
        if game.clean_name(game.shop_name) != game.shop_name:
            return None
        if not (isinstance(game.store_id, str) and 0 < len(game.store_id) <= 16):
            return None
        if not all(k in const.ADS and type(m) is int and 0 < m <= 3 for k, m in game.ads.items()):
            return None
        if "unlocked" not in data:  # 評判の解放ができる前のセーブは、ぜんぶ解放しておく（建てられなくならないように）
            game.unlocked = list(const.UNLOCK_RATING)
        if not all(k in const.UNLOCK_RATING for k in game.unlocked):
            return None
        if not all(k in const.ITEMS for k in game.items) or len(set(game.items)) != len(game.items):
            return None
        if type(game.shark) is not int or not 0 <= game.shark <= const.SHARK["limit"]:
            return None
        old_moves = set()  # 得意技が部屋のものだったころ（7-227 より前）のセーブ: 部屋から取り出して、あとで熱波師にわたす
        game.styles = {k: dict(v) if isinstance(v, dict) else v for k, v in game.styles.items()}
        for picked in game.styles.values():
            move = picked.pop("move", None) if isinstance(picked, dict) else None
            if move == "show":  # 技「演舞ショー」は「ブロワー」に変わった（払ったぶんは、そのまま引きつぐ）
                move = "blower"
            if "fan_first" not in data and move in ("fan", "towel"):  # うちわとタオル回しの順を入れかえた（7-217）。払ったぶんの効き目は、そのまま
                move = {"fan": "towel", "towel": "fan"}[move]
            if isinstance(move, str) and move in const.OLD_MOVES and move != "fan":
                old_moves.add(const.OLD_MOVES[move][0])
        try:
            ok = all(type(k) is str and all(p in const.STYLES and o in const.STYLES[p] for p, o in v.items())
                     for k, v in game.styles.items())
        except AttributeError:
            ok = False
        total = data["fans"]  # 合計。1 人ずつの人数は staff の中
        if not ok or type(total) not in (int, float) or not 0 <= total <= const.FANS["cap"] * len(const.MASTER_SEATS):
            return None
        try:
            log_ok = (type(game.incident_wait) is int and 0 <= game.incident_wait <= 12 and len(game.incident_log) <= 60
                      and all(k in incidents.INCIDENTS and r in ("a", "b", "a_lucky", "b_lucky")
                              for k, r in game.incident_log))
        except (TypeError, ValueError):
            log_ok = False
        if not log_ok:
            return None
        game.incident_log = [list(e) for e in game.incident_log]
        try:
            ok = len(game.quotes) <= quotes.KEEP and all(k in quotes.KEYS and type(s) is int and 1 <= s <= 5
                                                         for k, s in game.quotes)
        except (TypeError, ValueError):
            ok = False
        game.quotes = [list(q) for q in game.quotes] if ok else []
        valid = set(const.SHIKISHI_GUESTS.values()) | {j["key"] for j in judging.JUDGES}  # 色紙（古いセーブにはない: なし）
        if not isinstance(game.shikishi, list) or len(set(map(str, game.shikishi))) != len(game.shikishi) \
                or not all(k in valid for k in game.shikishi):
            return None
        game.shikishi = list(game.shikishi)
        game.ever_loan = bool(game.ever_loan) or game.loan > 0 or game.shark > 0 if "ever_loan" in data else True
        ch = game.chapter  # 第 2 章: 形がおかしければ、始めていないことにする
        if not (isinstance(ch, dict) and set(ch) - {"end"} == {"from", "month"} and all(type(v) is int for v in ch.values())
                and game.ending and const.DEADLINE_YEARS <= ch["from"] <= len(game.judgments) and 0 <= ch["month"] <= game.month):
            game.chapter = {}
        game.chapter = dict(game.chapter)
        if game.finale not in judging.FINALES or not game.chapter or game.chapter_left:
            game.finale = ""
        if not game.finale:
            game.chapter.pop("end", None)
        elif not game.chapter["month"] <= game.chapter.get("end", -1) <= game.month:
            game.chapter["end"] = game.month
        ids = {str(r["id"]) for r in game.rooms}  # 築月数: 形がおかしければ、新しい部屋として読む
        if not (game.tough and all(k in ids and type(v) is int and 0 <= v <= 12_000 for k, v in game.ages.items())):
            game.ages = {}
        kinds = {str(r["id"]): r["kind"] for r in game.rooms}  # 名物の工事: 形がおかしければ、できあがったことにする
        if not all(fa.second(kinds.get(k)) and type(v) is int and 0 < v <= const.LANDMARK2_WORK for k, v in game.works.items()):
            game.works = {}
        game.works = dict(game.works)
        low, high, _ = const.WATER_RANGE  # 部屋ごとの水温: いまある水風呂のぶんだけ。形がおかしければ、店の水温にそろえる
        water_ids = {str(r["id"]) for r in game.rooms if r["kind"] in fa.TEMP_WATER}
        temps = game.water_temps
        if not (isinstance(temps, dict) and all(k in water_ids and type(v) is int and low <= v <= high for k, v in temps.items())):
            game.water_temps = {}
        for name in ("goods_month", "goods_last", "goods_total", "goods_wanted", "goods_wanted_last"):  # 品ごとの売れた数: 形がおかしければ 0 から
            v = getattr(game, name)
            if not (set(v) == set(const.GOODS_ORDER) and all(type(n) is int and n >= 0 for n in v.values())):
                setattr(game, name, dict.fromkeys(const.GOODS_ORDER, 0))
        cls._read_goods(game, data)
        try:  # 月ごとの売れた数: 形がおかしければ空から
            ok = (len(game.goods_history) <= const.GOODS_HISTORY
                  and all(set(m) == set(const.GOODS_ORDER) and all(type(n) is int and n >= 0 for n in m.values())
                          for m in game.goods_history))
        except (TypeError, AttributeError):
            ok = False
        if not ok:
            game.goods_history = []
        game.goods_missed, game.goods_missed_last = max(0, game.goods_missed), max(0, game.goods_missed_last)
        fill = game.goods_fill  # 今年度の品切れの少なさ: 形がおかしければ 0 から
        if not (isinstance(fill, list) and len(fill) == 2 and all(type(n) is int for n in fill) and 0 <= fill[1] <= fill[0]):
            game.goods_fill = [0, 0]
        for name in ("guest_stats", "guest_stats_last"):  # 客の内わけ: 形がおかしければ 0 から
            v = getattr(game, name)
            if not (isinstance(v, dict) and set(v) == set(cls.GUEST_KEYS)
                    and all(isinstance(e, list) and len(e) == 3 and all(type(n) is int and n >= 0 for n in e) for e in v.values())):
                setattr(game, name, cls._new_guest_stats())
        fresh = cls._new_year_stats()
        ys = game.year_stats
        if not (isinstance(ys, dict) and set(ys) == set(fresh) and isinstance(ys["rooms"], dict)
                and all(type(ys[k]) is int for k in fresh if k != "rooms")
                and all(k in fa.FACILITIES and type(v) is int for k, v in ys["rooms"].items())):
            game.year_stats = fresh
        if game.theme not in const.THEMES or game.facade not in const.FACADES or not game._valid_decor():
            return None
        if not game._valid_rooms():
            return None
        game.candidates = cls._read_candidates(game.candidates)
        for role, s in game.staff.items():  # 知らない特徴は「特徴なし」として読む
            if isinstance(s, dict) and s.get("trait") not in const.STAFF_TRAITS.get("aufguss" if role in const.MASTER_SEATS else role, ()):
                s.pop("trait", None)
        if isinstance(game.sales, dict):  # サ飯ができる前のセーブには、サ飯の売上の行がない
            game.sales.setdefault("sameshi", 0)
        game.sameshi = [d for d in game.sameshi if sameshi.valid(d)][:2 + const.KURA_SAMESHI]  # 形がおかしい品は捨てる
        if isinstance(game.staff, dict):  # 熱波師が 1 人だけだったころのセーブには、2 人目の席がない
            game.staff.setdefault("aufguss2", None)
            seats = [s for s in map(game.staff.get, const.MASTER_SEATS) if isinstance(s, dict)]
            if total and not any("fans" in s for s in seats):  # ファンが 2 人で共通だったころのセーブ: ぜんぶ 1 人目につける
                game.fans = min(total, const.FANS["cap"])
            for s in (s for s in seats if "fans" in s):
                n = s["fans"]
                s["fans"] = float(n) if type(n) in (int, float) and 0 <= n <= const.FANS["cap"] else 0.0
        if set(game.staff) != set(const.STAFF_ROLES + const.MASTER_SEATS[1:]) or set(game.sales) != set(SALES_KEYS):
            return None
        if not 0 <= game.share < len(const.MASTER_SHARES):
            return None
        if game.staff["aufguss2"] and not game.staff["aufguss"]:  # 2 人目だけがいる形はない: 1 人目にくり上げる
            game._leave("aufguss")
        if not 0 <= game.aufguss < len(const.AUFGUSS_TIMES):
            return None
        for seat in const.MASTER_SEATS:
            master = game.staff.get(seat)
            if isinstance(master, dict) and not (type(master.get("exp", 0)) is int and master.get("exp", 0) >= 0):
                master.pop("exp", None)  # 経験の値がおかしければ、0 から
            if isinstance(master, dict) and type(master.get("practiced", 0)) is not int:
                master.pop("practiced")
            if isinstance(master, dict) and type(master.get("level")) is not int:
                return None
            if isinstance(master, dict):  # 得意技: 形がおかしければ、基本から
                had = master.get("moves", [])
                if "moves" in master:
                    master["moves"] = [k for k in const.MOVES if const.MOVES[k]["cost"] and isinstance(had, list) and k in had]
                move = master.get("move", "basic")
                if not (isinstance(move, str) and move in const.MOVES and game.move_ready(seat, move) and not game.move_price(seat, move)):
                    master["move"] = "basic"
                if master.get("tool", "fan") not in const.TOOLS:
                    master["tool"] = "fan"
        spare = {k for k in game.spare_moves if isinstance(k, str) and k in const.MOVES} | old_moves
        if spare and isinstance(game.staff["aufguss"], dict):
            for seat in const.MASTER_SEATS:  # 2 人で同じ技を使っていたので、2 人ともにわたす
                if game.staff[seat]:
                    game._give_moves(seat, spare)
            spare = set()
        game.spare_moves = [k for k in const.MOVES if k in spare]
        if not 0 <= game.loyly < len(const.LOYLY_MINUTES) or len(game.reviews) != len(game.review_keys):
            return None
        if not cls._valid_judging(game):
            return None
        try:
            brand_ok = (set(game.brand) == set(const.START_BRAND)
                        and all(type(v) is int and 0 <= v < cls._BRAND_SIZES[k] for k, v in game.brand.items()))
        except (TypeError, AttributeError):
            brand_ok = False
        if not brand_ok:
            return None
        if "rival_bonus" not in data or len(game.rival_bonus) != len(rivals.roster(game.location)):
            game.rival_bonus = rivals.start_state(game.location)  # 古いセーブ・ステージの置きかえ
        for bonus in game.rival_bonus:  # 観点が 4 つだったころのセーブ
            for key in judging.VISIT_ASPECTS:
                bonus.setdefault(key, 0)
        if sorted(game.inspection_order) != sorted(judging.JUDGE_KEYS):
            return None
        try:
            rivals_ok = (all(set(b) == set(judging.VISIT_ASPECTS) and all(type(v) is int for v in b.values())
                             for b in game.rival_bonus)
                         and rivals.PRESSURE_MIN <= game.pressure <= 1.0)
        except (TypeError, AttributeError):
            rivals_ok = False
        if not rivals_ok:
            return None
        if not (0 <= game.hours < len(const.HOURS)
                and set(game.rules) == set(const.RULES) and all(type(v) is bool for v in game.rules.values())
                and 0 <= game.manners <= 100):
            return None
        game._reset_runtime()
        return game
