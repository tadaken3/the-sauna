"""アバターの見本の画像を作る（絵の確認用）。絵は sauna_inc/view/avatar.py のもの。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/mock_avatar.py
出力: docs/mock/avatar_samples.png（組み合わせの例）、avatar_parts.png（部品）、avatar_page.png（身分事項にのせたところ）
"""
import os
import sys

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath(os.path.join("docs", "mock"))
sys.path.insert(0, ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

pyxel.init(512, 288, title="avatar")
os.chdir(ROOT)
from sim import passport as rule  # noqa: E402
from view import avatar, gfx, palette  # noqa: E402
from view.palette import C  # noqa: E402
from view.passport import Passport  # noqa: E402

palette.setup()
SMALL = pyxel.Font("assets/umplus_j10r.bdf")


def save(name):
    pal = list(pyxel.colors)
    img = Image.new("RGB", (512, 288))
    img.putdata([((v := pal[pyxel.pget(x, y)]) >> 16, v >> 8 & 255, v & 255) for y in range(288) for x in range(512)])
    img.resize((1536, 864), Image.NEAREST).save(os.path.join(OUT, name))


def put(x, y, **parts):
    pyxel.blt(x, y, avatar.render(**parts), 0, 0, avatar.W, avatar.H)
    pyxel.rectb(x, y, avatar.W, avatar.H, C["line"])


SAMPLES = (
    dict(), dict(hair="bob", color=1, eyes="smile", wear="poncho", back="petal"),
    dict(hair="side", eyes="glasses", mouth="flat", wear="shirt", back="wall2"),
    dict(hair="long", color=2, mouth="open", head="felt", wear="poncho", back="rtile2"),
    dict(hair="buzz", skin=1, mouth="beard", head="towel", back="wall2"),
    dict(hair="bun", eyes="sleepy", wear="yukata", back="rtile2"),
    dict(hair="curly", skin=2, eyes="smile", mouth="open", wear="shirt", back="sky2"),
    dict(hair="none", eyes="sleepy", head="towel", back="sky2"),
    dict(hair="short", color=3, eyes="glasses", mouth="beard", wear="yukata", back="wall2"),
    dict(hair="bob", eyes="sleepy", head="wrap", back="petal"),
    dict(hair="short", color=2, skin=1, eyes="smile", mouth="open", head="felt", back="rtile2"),
    dict(hair="long", eyes="smile", head="gold", wear="yukata", back="night1"),
)
pyxel.cls(C["wall2"])
for i, parts in enumerate(SAMPLES):
    put(11 + i % 6 * 84, 40 + i // 6 * 110, **parts)
save("avatar_samples.png")

pyxel.cls(C["wall2"])
ROWS = (("髪型", "hair", avatar.HAIR), ("かぶりもの", "head", avatar.HEAD), ("服", "wear", avatar.WEAR),
        ("目", "eyes", avatar.EYES), ("口", "mouth", avatar.MOUTH))
cells = [(name, key, v) for name, key, values in ROWS for v in values]
for i, (name, key, v) in enumerate(cells):                        # 1 段に 9 個、縮めずに頭のまわりだけ見せる
    x, y = 4 + i % 9 * 56, 14 + i // 9 * 92
    im = avatar.render(**{key: v})
    pyxel.blt(x, y, im, 7, 0, 54, 74)
    pyxel.rectb(x, y, 54, 74, C["line"])
    if i == 0 or cells[i - 1][0] != name:
        pyxel.text(x, y - 11, name, C["line"], SMALL)
save("avatar_parts.png")


class Sample(Passport):
    def _photo(self, x, y):
        put(x, y, **SAMPLES[3])


log = {"a": {"stage": "city", "results": [[3, 1, 1], [2, 0, 1]], "ending": ""}}
shop = {"name": "街の湯", "stage": "city", "title": "legend", "hats": 2}
page = Sample(512, gfx.UIFont(pyxel.Font("assets/umplus_j12r.bdf")), SMALL,
              dict(rule.new(), got={k: 1 for k in list(rule.keys())[:5]}), log, shop)
page.page = "id"
page.draw()
save("avatar_page.png")
print("saved")
