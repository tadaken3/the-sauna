"""THE SAUNA PASSPORT: ムシュランのハットでガチャを回して、全国のサウナのステッカーを集める。Pyxel には依存しない。

- ガチャは「弾」（SERIES）ごとに 1 台。アプリの更新で足していく（一度出したら引っこめない）。
  ほかの地方の第 1 弾も、関東の第 2 弾も、SERIES に 1 つ足せば増える（どの県が何枚でもよい）
- 第 1 弾は 1 県に 1 枚と、名店（金）1 枚。ハット 1 個か、金のハット 1 個で 1 回。お金では回せない
- ダブり SWAP 枚で、まだ持っていない 1 枚をえらんで交換できる（いつか必ずそろう）。ダブりは、どの弾のものでも使える
- そろった弾のガチャは回せない（ハットをむだにしない）

- "opens"（"年-月-日"）のある弾は、端末の日付がその日になるまで開かない。一度開いたら、日付をもどしても閉じない

持ち物（meta の passport）: {"spent": {"hats", "gold"}, "got": {ステッカー: 引いた数}, "swapped": 交換した回数,
"opened": [日付で開いて、もう知らせた弾]}
ハットの残りは、取った数（sim/hat_log.py）から使った数を引いて出す。
"""

from sim import hat_log

REGIONS = {  # 地方 → 県
    "north": ("hokkaido", "aomori", "iwate", "miyagi", "akita", "yamagata", "fukushima"),
    "kanto": ("ibaraki", "tochigi", "gunma", "saitama", "chiba", "tokyo", "kanagawa"),
    "chubu": ("niigata", "toyama", "ishikawa", "fukui", "yamanashi", "nagano", "gifu", "shizuoka", "aichi"),
    "kinki": ("mie", "shiga", "kyoto", "osaka", "hyogo", "nara", "wakayama"),
    "chugoku": ("tottori", "shimane", "okayama", "hiroshima", "yamaguchi"),
    "shikoku": ("tokushima", "kagawa", "ehime", "kochi"),
    "kyushu": ("fukuoka", "saga", "nagasaki", "kumamoto", "oita", "miyazaki", "kagoshima", "okinawa"),
}
SERIES = {  # 弾 → 地方・その地方の何番めの弾か・{ステッカー: 県。None は名店}。ステッカーの名前は、弾をまたいで重ねない
    "kanto": {"region": "kanto", "vol": 1, "stickers": {
              "yuruyumu": "ibaraki", "kitadaimon": "tochigi", "daruma": "gunma", "ozeki": "saitama",
              "morizza": "chiba", "saunaz": "tokyo", "sora": "kanagawa", "hokuou": None}},
    "kinki": {"region": "kinki", "vol": 1, "opens": "2027-01-01", "stickers": {
              "takeyu": "kyoto", "yanen": "osaka", "genki": "nara", "sannomaru": "wakayama",
              "doka": "shiga", "taisho": "hyogo", "aeru": "mie", "spatt": None}},
    # 開く日は仮（まだ決まっていない）。出す版で決めなおす
    "kyushu": {"region": "kyushu", "vol": 1, "opens": "2027-04-01", "stickers": {
               "yokabee": "fukuoka", "rakugan": "saga", "sansan": "nagasaki", "asobokka": "kumamoto",
               "beppuppu": "oita", "haniwa": "miyazaki", "nishidon": "kagoshima", "shisa": "okinawa", "yururix": None}},
}
KINDS = ("hats", "gold")
STAR_CHANCE = {"hats": 0.03, "gold": 0.30}   # 名店が出る確率。残りは県の 1 枚が同じ確率で
SWAP = 3                                     # 交換にいるダブりの数
COUNT_MAX = 9999


def stickers(series):
    """その弾のステッカー {ステッカー: 県か None}。知らない弾は空。"""
    return SERIES[series]["stickers"] if series in SERIES else {}


def keys():
    return [k for s in SERIES for k in stickers(s)]


def new():
    return {"spent": {"hats": 0, "gold": 0}, "got": {}, "swapped": 0, "opened": []}


def clean(raw):
    """meta から読んだ値を確かめる。おかしなものは、持っていない・使っていないことにする。"""
    out = new()
    if not isinstance(raw, dict):
        return out

    def count(value):
        return value if type(value) is int and 0 <= value <= COUNT_MAX else 0
    spent = raw.get("spent")
    got = raw.get("got")
    if isinstance(spent, dict):
        out["spent"] = {k: count(spent.get(k)) for k in KINDS}
    if isinstance(got, dict):
        out["got"] = {k: count(got.get(k)) for k in keys() if count(got.get(k))}
    opened = raw.get("opened")
    out["opened"] = [s for s in SERIES if "opens" in SERIES[s] and isinstance(opened, list) and s in opened]
    out["swapped"] = min(count(raw.get("swapped")), _dupes(out) // SWAP)
    return out


def open_series(state, today):
    """回せる弾。today は端末の日付（"2027-01-01" の形。文字のまま比べられる）。"""
    return [s for s in SERIES if SERIES[s].get("opens", "") <= today or s in state["opened"]]


def mark_open(state, today):
    """日付で新しく開いた弾を覚えて返す（知らせるのは 1 回だけ）。"""
    new_ones = [s for s in open_series(state, today) if "opens" in SERIES[s] and s not in state["opened"]]
    state["opened"] += new_ones
    return new_ones


def _dupes(state):
    return sum(n - 1 for n in state["got"].values())


def points(state):
    """交換に使えるダブりの数。"""
    return _dupes(state) - state["swapped"] * SWAP


def balance(state, log):
    """残っているハットと金のハット。"""
    total = hat_log.totals(log)
    return {k: max(0, total[k] - state["spent"][k]) for k in KINDS}


def pref_of(key):
    """そのステッカーの県。名店は None。"""
    return next(stickers(s)[key] for s in SERIES if key in stickers(s))


def is_star(key):
    """名店のステッカーか。"""
    return pref_of(key) is None


def missing(state, series):
    return [k for k in stickers(series) if k not in state["got"]]


def complete(state, series):
    return series in SERIES and not missing(state, series)


def prefs(state):
    """色のついた県（どの弾のものでも、1 枚あれば）。"""
    return {stickers(s)[k] for s in SERIES for k in stickers(s) if k in state["got"]} - {None}


def can_draw(state, log, series, kind):
    return series in SERIES and kind in KINDS and not complete(state, series) and balance(state, log)[kind] >= 1


def draw(state, log, series, kind, rng):
    """1 回回す。(ステッカー, はじめてか) を返して、持ち物を書きかえる。回せなければ None。"""
    if not can_draw(state, log, series, kind):
        return None
    pool = stickers(series)
    star = rng.random() < STAR_CHANCE[kind]
    key = rng.choice([k for k, pref in pool.items() if (pref is None) == star])
    first = key not in state["got"]
    state["spent"][kind] += 1
    state["got"][key] = min(COUNT_MAX, state["got"].get(key, 0) + 1)
    return key, first


def can_swap(state, key):
    return key in keys() and key not in state["got"] and points(state) >= SWAP


def swap(state, key):
    """ダブり SWAP 枚を、まだ持っていない 1 枚と交換する。できたら True。"""
    if not can_swap(state, key):
        return False
    state["swapped"] += 1
    state["got"][key] = 1
    return True
