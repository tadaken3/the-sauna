"""名物設備の「目標」の画面（7-200）: 完成した絵と、建てるのに何が足りないか。

条件は sim の Game.landmark_goal が決める。ここは見せるだけ。絵は、見本の店を 1 軒建てて本物の描画で描き、1 枚に写して使い回す。
"""
import pyxel

import const as c
import text_ja as t
from view import iso as isov

W, H = 188, 150          # 絵の大きさ（実際の px）
_pictures = {}           # 種類 → 絵


def picture(kind, font):
    """完成した名物設備の絵。はじめての種類は、いまの画面を使って描いて写す（描画の前に呼ぶ）。"""
    if kind in _pictures:
        return _pictures[kind]
    from sim import facilities as fa
    from sim.game import Game
    game = Game(1, fa.landmark(kind))
    game.funds = 10 ** 10
    game.unlocked = list(c.UNLOCK_RATING)
    while game.extend():
        pass
    hall = fa.zone(kind) == "hall"
    sky = fa.zone(kind) == "sky"
    game.has_2f = sky                            # 天空は 3 階なので、屋上もある店で描く
    x, side = (game.width, "hall") if hall else game.find_space(kind, fa.hall_floor(kind))
    if fa.second(kind):                          # 二つめ: 条件も工事もなしで、できあがりを置く
        room = game._add_room(kind, fa.hall_floor(kind), x, side, *fa.default_size(kind))
        if sky:                                  # 奥の列に、外気浴のイスもならべる
            for k in range(3):
                game._add_room("rest", fa.SKY, x + 1 + k * 4, "up", 3, c.ROOM_D)
        game._rooms_changed()
    else:
        room = game.room(game.build(kind, 0, x, side))
    pyxel.clip()
    pyxel.cls(isov.C["ui1" if hall else "water1"])
    labels, isov.LABELS = isov.LABELS, []        # 部屋の札は絵に入れない
    iso = isov.Iso(W, ox=0, oy=0, gw=game.full_width)
    if hall:                                     # 建物はかかずに、名物の部屋だけ
        cx = (iso.p(room["x"], room["d"])[0] + iso.p(room["x"] + room["w"], 0)[0]) // 2
        bottom = iso.p(room["x"] + room["w"], room["d"])[1]
        iso.ox, iso.oy = W // 2 - cx, H - 14 - bottom
        isov._hall(iso, game, room, game.world.by_id[room["id"]], font, "ui0")
    elif sky:                                    # 天空: 右はしの角から、街へこぼれるところ
        cx, cy = iso.p(room["x"] + room["w"] - 4, room["y"] + 1)
        iso.ox, iso.oy = W // 2 - cx, H // 2 + 8 - cy
        isov.background(isov.Iso(512, gw=game.full_width), "tokyo", c.SCREEN_H, False, None)
        isov.draw_building(iso, game, fa.SKY, font)
    else:                                        # 桟橋: 庭から湖へのびるところ
        cx, cy = iso.p(room["x"], room["y"] + room["d"])
        iso.ox, iso.oy = W // 2 + 18 - cx, H // 2 + 2 - cy
        isov.draw_building(iso, game, 0, font)
    isov.LABELS = labels
    im = pyxel.Image(W, H)
    im.blt(0, 0, pyxel.screen, 0, 0, W, H)
    _pictures[kind] = im
    return im


def draw(rect, goal, font):
    """rect は部品の座標。goal は Game.landmark_goal() の結果。"""
    x, y, w, _ = rect
    S = c.UI_SCALE

    def text(tx, ty, s, col):
        pyxel.text(tx * S, ty * S, s, col, font.font)
    kind, rows = goal
    im = _pictures.get(kind)
    px, py = x * S + 12, y * S + 38
    own = rows[0][0] in ("built", "work")  # もう建てた
    text(x + 6, y + 5, (t.LANDMARK_TITLE_BUILT if own else t.LANDMARK_TITLE).format(name=t.FACILITIES[kind][0]), c.YELLOW)
    if im:
        pyxel.blt(px, py, im, 0, 0, W, H)
    pyxel.rectb(px - 1, py - 1, W + 2, H + 2, isov.C["gold"])
    rx = x + 6 + W // S + 6
    for i, line in enumerate(t.LANDMARK_NOTES[kind]):
        text(rx, y + 18 + i * 10, line, c.WHITE)
    top, step = {4: (47, 9), 5: (46, 8), 6: (46, 7)}.get(len(rows), (52, 10))  # 条件が多いときは、つめて並べる
    if own:
        text(rx, y + top + 6, t.LANDMARK_ROWS[rows[0][0]], c.LIME if rows[0][3] else c.YELLOW)
        return
    text(rx, y + top, t.LANDMARK_NEEDS, c.LBLUE)
    for i, (key, now, need, ok) in enumerate(rows):
        ry = y + top + (11 if len(rows) < 5 else 9) + i * step
        cx, cy = rx * S, ry * S + 2
        if ok:
            pyxel.line(cx, cy + 6, cx + 4, cy + 10, c.LIME)
            pyxel.line(cx, cy + 7, cx + 4, cy + 11, c.LIME)
            pyxel.line(cx + 4, cy + 10, cx + 12, cy, c.LIME)
            pyxel.line(cx + 4, cy + 11, cx + 12, cy + 1, c.LIME)
        else:
            pyxel.rectb(cx, cy, 12, 12, c.GRAY)
        money = key == "funds"
        text(rx + 9, ry, t.LANDMARK_ROWS[key].format(v=t.yen_short(need) if money else need), c.WHITE if ok else c.YELLOW)
        s = t.LANDMARK_OK if ok else t.LANDMARK_NOW[key].format(v=t.yen_short(now) if money else now, n=need)
        text(x + w - 6 - font.text_width(s), ry, s, c.LIME if ok else c.PINK)


def star(rect):
    """建てる一覧のカードの、名物の金のふち。"""
    x, y, w, h = (v * c.UI_SCALE for v in rect)
    pyxel.rectb(x, y, w, h, isov.C["gold"])
    pyxel.rectb(x + 1, y + 1, w - 2, h - 2, isov.C["gold"])
