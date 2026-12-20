"""ハットの記録: これまでの店がムシュランで取ったもの。やり直しても残る（meta に入れる）。Pyxel には依存しない。

あとで入れる「ハットで回すガチャ」（docs/plan_long_play_2026-12.md）の元手になる。
回せる回数の決まりはまだ決めていないので、ここでは **取ったものをそのまま** 残す。
数え方（部門賞を何個ぶんにするか・金のハットの決まり）は、使うときに totals で決める。

形: {店の id: {"stage", "results": [[ハット, 部門賞の数, 選出 0/1], ...], "ending", "approx"?}}
- results は発表ごと。1 店あたり最初の const.DEADLINE_YEARS 回まで（エンディングのあとも続けて稼げないように）
- approx: 1.0.4 より前の店を、思い出（archive）から数えた印。思い出には最高のハットしかないので、少なめに 1 回ぶんとして残す
- 店の記録は game.judgments から毎回作り直すので、何度書いても同じになる
"""

import const as c
from sim import judging

MAX_STORES = 1000


def _results(judgments):
    out = []
    for r in judgments[:c.DEADLINE_YEARS]:
        out.append([int(r.get("hats", 0)), len(r.get("awards", ())), 1 if r.get("selected") else 0])
    return out


def entry(game):
    """いまの店の記録。"""
    return {"stage": game.location, "results": _results(game.judgments), "ending": game.ending}


def from_archive(item):
    """思い出の 1 件から、少なめに数えた記録を作る（1.0.4 より前の店）。発表がまだなら None。"""
    hats = item.get("hats")
    awards = item.get("awards")
    if not (type(hats) is int and type(awards) is int):
        return None
    selected = 1 if item.get("selected") else 0
    if not (hats or awards or selected):
        return None
    return {"stage": item.get("stage", ""), "results": [[hats, awards, selected]],
            "ending": item.get("ending", ""), "approx": True}


def update(log, store_id, rec):
    """記録を書き直す。変わったら True。発表がまだの店は残さない。"""
    if not rec["results"] or log.get(store_id) == rec:
        return False
    log.pop(store_id, None)
    log[store_id] = rec
    while len(log) > MAX_STORES:  # 多すぎたら古いものから（ふつうは届かない）
        log.pop(next(iter(log)))
    return True


def backfill(log, archive):
    """思い出にあって、記録にない店を足す（1.0.4 より前に遊んだ店）。足したら True。"""
    changed = False
    for item in reversed(archive):  # 思い出は新しいものが先頭。古い順に足す
        if not isinstance(item, dict) or not isinstance(item.get("id"), str) or item["id"] in log:
            continue
        rec = from_archive(item)
        if rec is not None and len(log) < MAX_STORES:
            log[item["id"]] = rec
            changed = True
    return changed


def clean(raw):
    """meta から読んだ値を確かめる。おかしな店は捨てる。"""
    out = {}
    if not isinstance(raw, dict):
        return out
    for key, rec in raw.items():
        if not (isinstance(key, str) and 0 < len(key) <= 16 and isinstance(rec, dict)):
            continue
        results = rec.get("results")
        if not (isinstance(results, list) and 0 < len(results) <= c.DEADLINE_YEARS):
            continue
        ok = all(isinstance(r, list) and len(r) == 3 and all(type(v) is int for v in r)
                 and 0 <= r[0] <= 3 and 0 <= r[1] <= 10 and r[2] in (0, 1) for r in results)
        if not ok:
            continue
        stage, ending = rec.get("stage"), rec.get("ending")
        item = {"stage": stage if isinstance(stage, str) else "", "results": [list(r) for r in results],
                "ending": ending if ending in judging.ENDINGS else ""}
        if rec.get("approx") is True:
            item["approx"] = True
        out[key] = item
        if len(out) >= MAX_STORES:
            break
    return out


def totals(log):
    """これまでの合計（仮の数え方。ガチャを入れるときに決めなおす）。
    hats: 取ったハットの数、awards: 部門賞の数、gold: 金のハット（選出された回 ＋ エンディング「聖地」）。"""
    hats = awards = gold = 0
    for rec in log.values():
        for h, a, s in rec["results"]:
            hats += h
            awards += a
            gold += s
        gold += 1 if rec.get("ending") == "legend" else 0
    return {"hats": hats, "awards": awards, "gold": gold}
