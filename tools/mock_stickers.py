"""ステッカーの一覧の画像を作る（絵の確認用）。絵は sauna_inc/view/stickers.py のもの。

使い方（リポジトリの直下で）:
  SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/mock_stickers.py
出力: docs/mock/stickers_<弾>.png
"""
import os
import sys

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath(os.path.join("docs", "mock"))
sys.path.insert(0, ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

pyxel.init(512, 432, title="stickers")
import text_ja as t  # noqa: E402
from sim import passport  # noqa: E402
from view import palette, stickers  # noqa: E402
from view.palette import C  # noqa: E402

palette.setup()
FONT = pyxel.Font(os.path.join(ROOT, "assets", "umplus_j12r.bdf"))
SMALL = pyxel.Font(os.path.join(ROOT, "assets", "umplus_j10r.bdf"))
stickers.setup(FONT, SMALL)


def label(cx, y, s, col):
    pyxel.text(cx - SMALL.text_width(s) // 2, y, s, C[col], SMALL)


for series in passport.SERIES:
    rows = (len(passport.stickers(series)) + 3) // 4
    pyxel.cls(C["wall2"])
    for i, (key, pref) in enumerate(passport.stickers(series).items()):
        x, y = (i % 4) * 128, (i // 4) * 144
        stickers.draw_center(key, x + 64, y + 60)
        label(x + 64, y + 121, t.PASS_PREFS[pref] if pref else t.PASS_STAR, "muted")
        label(x + 64, y + 131, t.PASS_STICKERS[key][0], "line")
    pal = list(pyxel.colors)
    img = Image.new("RGB", (512, rows * 144))
    img.putdata([((v := pal[pyxel.pget(x, y)]) >> 16, v >> 8 & 255, v & 255) for y in range(rows * 144) for x in range(512)])
    img.resize((1536, rows * 432), Image.NEAREST).save(os.path.join(OUT, f"stickers_{series}.png"))
print("saved")
pyxel.quit()
