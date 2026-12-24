"""四角くない建物（∧ の字）の見本を描く。企画書 docs/plan_stage_long_2026-12.md 用。ゲームには入っていない。

使い方: SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/mock_shape.py   → docs/mock/shape_wings.png
右の棟はいまの描画のまま、左の棟は横軸だけ左右を入れかえた投影（MirrorIso）で描く。角の広間は簡単な絵。
"""
import os
import sys

ROOT = os.path.abspath("sauna_inc")
OUT = os.path.abspath("docs/mock/shape_wings.png")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402

pyxel.run = lambda u, d: None
import device  # noqa: E402

device.screen_size = lambda: (640, 288)
device.load = lambda *a, **k: None
device.save = lambda *a, **k: None
device.save_meta = lambda m: None
device.clear_save = lambda *a: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
import app as appmod  # noqa: E402

app = appmod.App()
import const as c  # noqa: E402
from sim.game import Game  # noqa: E402
from view import iso as isov  # noqa: E402

C, W, H = isov.C, 640, 288
KEY = C["pink"]
HALL = 8                     # 角の広間の 1 辺（マス）
TOP = (W // 2, 78)           # 角の奥の点の画面の位置


class MirrorIso(isov.Iso):
    """x と y を入れかえた投影。廊下が左下へのびる。"""

    def p(self, x, y, z=0):
        return round(self.ox - (x - y) * self.tw), round(self.oy + (x + y) * self.th - z)


class Wing(Game):
    """幅を決めうちにして、地形（ボイラー室）をなくした店。"""
    wing_width = 24
    width = property(lambda self: self.wing_width, lambda self, v: None)

    def spots(self, right=None):
        return []


def wing(rooms, width):
    """更衣室のない、浴場だけの棟。rooms: (種類, 左端の列, 上か下か, 幅)。"""
    g = Wing(1, "city")
    g.wing_width = width
    g.rooms, g.decor = [], []
    for kind, x, side, w in rooms:
        g._add_room(kind, 0, x, side, w, c.ROOM_D, 2)
    g.world.sync(g.rooms)
    return g


def shot(iso, g):
    isov.LABELS = []
    isov.draw_building(iso, g, 0, app.font, clear=KEY)
    im = pyxel.Image(W, H)
    im.blt(0, 0, pyxel.screen, 0, 0, W, H)
    return im


right = wing([("sauna", 0, "up", 5), ("loyly", 5, "up", 5), ("water", 10, "up", 3), ("rest", 1, "down", 5),
              ("rest", 8, "down", 5)], 14)
left = wing([("wash", 0, "up", 3), ("bath", 3, "up", 6), ("jet", 9, "up", 4), ("open_bath", 1, "down", 6), ("rest", 9, "down", 4)], 14)
ri = isov.Iso(W, ox=TOP[0] + HALL * 10, oy=TOP[1] + HALL * 5, gw=14)
li = MirrorIso(W, ox=TOP[0] - HALL * 10, oy=TOP[1] + HALL * 5, gw=14)
images = [shot(ri, right), shot(li, left)]
hall = isov.Iso(W, ox=TOP[0], oy=TOP[1])
isov.background(hall, "city", H, False, None)
# 2 つの棟にはさまれた中庭と、まん中のプール
hall.floor(HALL, HALL, 40, 40, C["grass1"] if "grass1" in C else C["stone1"])
hall.floor(10.5, 10.5, 19.5, 19.5, C["stone1"])
hall.floor(11, 11, 19, 19, C["water1"])
for im in images:
    pyxel.blt(0, 0, im, 0, 0, W, H, KEY)
# 角の広間（受付・売店）
hall.floor(0, 0, HALL, HALL, C["floor1"])
for i in range(1, HALL * 2):
    pyxel.line(*hall.p(i / 2, 0), *hall.p(i / 2, HALL), C["floor0"])
hall.wall_y(0, 0, HALL, isov.WALL_H, C["wall2"])
hall.wall_x(0, 0, HALL, isov.WALL_H, C["wall1"])
hall.box(1.6, 1.6, 4.6, 2.4, 0, 9, C["wall2"], C["deck0"], C["deck1"])
hall.box(1.6, 2.4, 2.4, 4.6, 0, 9, C["wall2"], C["deck0"], C["deck1"])
out = pyxel.Image(W, H)
out.blt(0, 0, pyxel.screen, 0, 0, W, H)
out.save(OUT, 2)
