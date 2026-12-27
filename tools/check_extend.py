"""増築を、画面に出ている札のタップだけで、最後まで済ませられるかを確かめる（画面つき。xvfb の下で動く）。

    SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/check_extend.py

広い店では、札は建物から離れて画面のはしに出る。札そのものを押しても増築できることを見る。
だめなら終了コード 1。tests から呼ばれる。
"""
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sauna_inc")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pyxel  # noqa: E402

pyxel.run = lambda update, draw: None
import device  # noqa: E402

device.load = lambda *a, **k: None
for _name in ("save", "save_meta", "clear_save", "save_archive"):
    setattr(device, _name, lambda *a, **k: None)
device.load_archive = lambda: []
device.screen_size = lambda: (640, 288)
import app as appmod  # noqa: E402
from sim import goals, location  # noqa: E402
from sim.game import Game  # noqa: E402
from view.main_view import MainView  # noqa: E402

a = appmod.App()
bad = 0
for width in (512, 640):
    for stage in location.ORDER:
        g = Game(3, stage)
        g.goal, g.funds = len(goals.GOALS), 10 ** 9
        v = MainView(g, width, a.font, a.small)
        v.overlay = None
        times = 0
        while g.extend_cost() is not None:
            v.draw()
            x, y, w, h = v.extend_sign
            was = g.width
            for _ in range(2):  # 1 回めは確かめるだけ
                v.tap(x + w // 2, y + h // 2)
            if g.width <= was:
                break
            times += 1
        v.draw()
        ok = g.width == g.stage["width"] and v.extend_sign is None
        bad += not ok
        print(width, stage, f"{times} 回", "OK" if ok else "とちゅうで止まった")
print("ぜんぶ通った" if not bad else "だめなところがある")
sys.exit(1 if bad else 0)
