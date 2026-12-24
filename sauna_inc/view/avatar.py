"""身分事項の写真にのせるアバター（70×78）。肌・髪・目・口・かぶりもの・服・背景の組み合わせで描く。

いまは見本の段階で、ゲームからはまだ使っていない（tools/mock_avatar.py で一覧の画像を作る）。
"""

import pyxel as px

from view.palette import C

W, H = 70, 78
CX = 35
INK = "line"

SKIN = (("skin0", "skin1"), ("skin1", "cedar1"), ("skin2", "cedar0"))        # 地の色と影
HAIR_COLOR = ("hair0", "hair1", "hair3", "hair2")
HAIR = ("short", "side", "bob", "long", "bun", "curly", "buzz", "none")
EYES = ("dot", "smile", "sleepy", "glasses")
MOUTH = ("smile", "open", "flat", "beard")
HEAD = ("none", "towel", "wrap", "felt", "gold")
WEAR = ("towel", "poncho", "shirt", "yukata")
BACK = ("sky2", "wall2", "rtile2", "petal", "night1")


def _dome(im, x, y, w, h, bottom, col):
    """だ円の、bottom より上だけ。"""
    im.clip(0, 0, W, bottom)
    im.elli(x, y, w, h, C[col])
    im.clip()


def _hair_back(im, style, col, hat):
    if style == "bob":
        im.elli(13, 13, 45, 44, C[col]), im.rect(13, 34, 45, 20, C[col])
    elif style == "long":
        im.elli(13, 13, 45, 44, C[col]), im.rect(13, 34, 45, 34, C[col])
    elif style == "curly":
        for x, y in ((15, 30), (14, 40), (17, 49), (55, 30), (56, 40), (53, 49)):
            im.circ(x, y, 6, C[col])
    elif style == "bun" and not hat:
        im.circ(CX, 9, 8, C[col])


def _hair_front(im, style, col, hat):
    k = C[col]
    if style == "none":
        if not hat:
            im.elli(26, 20, 9, 4, C["cap"])                       # つや
        return
    if style == "buzz":
        _dome(im, 18, 16, 35, 40, 27, col)
        im.rect(18, 27, 2, 8, k), im.rect(51, 27, 2, 8, k)
        return
    _dome(im, 16, 12, 39, 42, 28, col)
    im.rect(16, 27, 4, 11, k), im.rect(51, 27, 4, 11, k)          # もみあげ
    if style == "short":
        for x in range(20, 50, 8):
            im.tri(x, 27, x + 9, 27, x + 3, 34, k)
    elif style == "side":
        im.tri(24, 27, 53, 27, 53, 37, k), im.tri(24, 27, 18, 27, 18, 33, k)
    elif style in ("bob", "long"):
        im.rect(19, 27, 33, 6, k)
        for x in (26, 35, 44):
            im.rect(x, 30, 1, 3, C["skin1"])
    elif style == "bun":
        im.tri(19, 27, 35, 27, 19, 36, k), im.tri(35, 27, 51, 27, 51, 36, k)
    elif style == "curly":
        for x, y in ((19, 25), (26, 19), (35, 16), (44, 19), (51, 25), (28, 27), (36, 26), (44, 27)):
            im.circ(x, y, 6, k)


def _head(im, kind):
    if kind == "towel":                                           # たたんで頭にのせる
        im.rect(22, 9, 27, 9, C["towel0"]), im.rect(20, 12, 31, 8, C["towel0"])
        im.rect(20, 15, 31, 1, C["towel1"]), im.rect(20, 17, 31, 1, C["towel1"])
        im.rect(20, 19, 31, 1, C["white2"])
    elif kind == "wrap":                                          # 頭に巻く
        _dome(im, 14, 8, 43, 40, 29, "towel0")
        im.rect(14, 25, 43, 5, C["towel0"]), im.rect(14, 29, 43, 1, C["white2"])
        for y in (14, 19, 24):
            im.line(18, y + 4, 50, y - 2, C["white2"])
        im.elli(50, 10, 13, 9, C["towel0"]), im.tri(52, 18, 62, 18, 60, 30, C["towel0"])
        im.line(52, 18, 58, 26, C["white2"])
    elif kind in ("felt", "gold"):                                # サウナハット
        top, brim, band, light = (("gold", "bottle0", "accent0", "cap") if kind == "gold"
                                  else ("felt1", "felt0", "cedar0", "cap"))
        _dome(im, 17, 2, 37, 48, 25, top)
        im.rect(17, 19, 37, 4, C[band])
        im.elli(12, 21, 47, 9, C[brim]), im.elli(12, 20, 47, 7, C[top])
        im.elli(23, 7, 5, 9, C[light])
        if kind == "gold":
            for x, y in ((58, 8), (10, 12)):                      # きらり
                im.rect(x - 3, y, 7, 1, C["cap"]), im.rect(x, y - 3, 1, 7, C["cap"])


def _body(im, wear, skin, shade):
    im.elli(8, 59, 55, 40, C[{"poncho": "rtile0", "shirt": "noren1", "yukata": "towel0"}.get(wear, skin)])
    im.rect(28, 50, 15, 13, C[skin]), im.rect(28, 55, 15, 3, C[shade])  # 首と、あごの影
    if wear == "towel":                                           # 首にタオル
        im.rect(22, 60, 7, 18, C["towel0"]), im.rect(42, 60, 7, 18, C["towel0"])
        im.tri(22, 60, 28, 56, 28, 62, C["towel0"]), im.tri(48, 60, 42, 56, 42, 62, C["towel0"])
        for x in (22, 42):
            im.rect(x, 72, 7, 1, C["towel1"]), im.rect(x, 74, 7, 1, C["towel1"])
    elif wear == "poncho":
        im.elli(24, 56, 23, 10, C["rtile1"]), im.elli(27, 55, 17, 8, C[skin])
        im.rect(8, 71, 55, 2, C["rtile2"])
        im.line(33, 65, 32, 71, C["cap"]), im.line(38, 65, 39, 71, C["cap"])
    elif wear == "shirt":
        im.elli(26, 57, 19, 8, C["noren0"]), im.elli(27, 55, 17, 8, C[skin])
        for i in range(3):                                        # 胸に湯気
            im.rect(31 + i * 4, 68 + i % 2, 1, 6, C["cap"]), im.rect(32 + i * 4, 70 + i % 2, 1, 3, C["cap"])
    elif wear == "yukata":
        im.tri(27, 60, 43, 60, 35, 74, C[skin])
        for i in range(4):
            im.line(26 + i, 58, 37 + i, 77, C["noren1"]), im.line(44 - i, 58, 33 - i, 77, C["noren1"])
        for x, y in ((15, 70), (21, 75), (51, 72), (56, 76)):
            im.rect(x, y, 3, 3, C["noren1"])


def _face(im, eyes, mouth, shade, col):
    for s in (-1, 1):
        x = CX + s * 8
        im.elli(CX + s * 12 - 3, 45, 7, 4, C["pink"])             # ほお
        im.rect(x - 3, 35, 6, 1, C[INK])                          # まゆ
        if eyes in ("dot", "glasses"):
            im.rect(x - 1, 39, 3, 5, C[INK]), im.rect(x - 1, 39, 1, 2, C["cap"])
        elif eyes == "smile":
            im.line(x - 3, 42, x, 39, C[INK]), im.line(x, 39, x + 3, 42, C[INK])
            im.line(x - 3, 43, x, 40, C[INK]), im.line(x, 40, x + 3, 43, C[INK])
        else:                                                     # ととのった目
            im.line(x - 3, 40, x, 42, C[INK]), im.line(x, 42, x + 3, 40, C[INK])
            im.line(x - 3, 41, x, 43, C[INK]), im.line(x, 43, x + 3, 41, C[INK])
        if eyes == "glasses":
            im.ellib(x - 6, 36, 13, 11, C["red"])
    if eyes == "glasses":
        im.rect(CX - 1, 40, 3, 1, C["red"])
    im.rect(CX - 1, 45, 3, 2, C[shade])                           # 鼻
    if mouth == "beard":
        k = C[col]
        im.elli(25, 47, 21, 14, k), im.elli(29, 47, 13, 5, k)
        im.rect(32, 52, 7, 2, C["cap"])
    elif mouth == "open":
        im.elli(31, 49, 9, 7, C["rred0"]), im.rect(32, 49, 7, 2, C["cap"])
    elif mouth == "flat":
        im.rect(32, 51, 7, 1, C[INK])
    else:
        im.line(31, 50, 33, 52, C[INK]), im.line(33, 52, 37, 52, C[INK]), im.line(37, 52, 39, 50, C[INK])


def render(skin=0, color=0, hair="short", eyes="dot", mouth="smile", head="none", wear="towel", back="sky2"):
    """アバターの絵（70×78）を 1 枚作って返す。"""
    im = px.Image(W, H)
    im.cls(C[back])
    base, shade = SKIN[skin]
    col = HAIR_COLOR[color]
    hat = head in ("wrap", "felt", "gold")
    _hair_back(im, hair, col, hat)
    _body(im, wear, base, shade)
    for s in (-1, 1):                                             # 耳
        im.circ(CX + s * 17, 41, 4, C[base]), im.circ(CX + s * 17, 41, 1, C[shade])
    im.elli(18, 16, 35, 42, C[base])
    _face(im, eyes, mouth, shade, col)
    if hat and hair == "curly":                                   # ぼうしから出ないように、横だけ残す
        _hair_front(im, "buzz", col, hat)
    else:
        _hair_front(im, hair, col, hat)
    _head(im, head)
    return im
