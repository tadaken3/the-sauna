"""増築を、画面に出ている札のタップだけで、最後まで済ませられるかを確かめる（画面つき。xvfb の下で動く）。

    SDL_AUDIODRIVER=dummy xvfb-run -a python3 tools/check_extend.py

広い店では、札は建物から離れて画面のはしに出る。札そのものを押しても増築できること、2 つの棟の店では館ごとに広がることを見る。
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
    for stage in location.ORDER + location.TRIALS:
        g = Game(3, stage)
        g.goal, g.funds = len(goals.GOALS), 10 ** 9
        v = MainView(g, width, a.font, a.small)
        v.overlay = None
        floors = (1, 0) if g.wings else (0,)
        times = 0
        for f in floors:
            while g.extend_cost(f) is not None:
                v.draw()
                x, y, w, h = dict(v.extend_signs)[f]
                was = [g.width_of(k) for k in (0, 1)]
                for _ in range(2):  # 1 回めは確かめるだけ
                    v.tap(x + w // 2, y + h // 2)
                now = [g.width_of(k) for k in (0, 1)]
                if now[f] <= was[f] or (g.wings and now[1 - f] != was[1 - f]):
                    print("だめ:", width, stage, "館" if g.wings else "", f, was, "→", now)
                    bad += 1
                    break
                times += 1
        v.draw()
        ok = all(g.width_of(f) == g.stage["width"] for f in floors) and not v.extend_signs
        bad += not ok
        print(width, stage, f"{times} 回", "OK" if ok else "とちゅうで止まった")
print("ぜんぶ通った" if not bad else "だめなところがある")
sys.exit(1 if bad else 0)
