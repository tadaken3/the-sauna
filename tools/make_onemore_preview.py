"""「もう一杯！」の App プレビュー（iPhone 横 1920×886・30fps）。app.py を動かして、本物の画面と効果音だけで作る。

使い方（リポジトリの直下で。ffmpeg と numpy が要る）:
  python3 tools/make_onemore_preview.py store/previews/onemore.mp4
  python3 tools/make_onemore_preview.py --stills 30,120,400 出力フォルダ      （書き出す前に静止画で見る）
"""
import ctypes
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.abspath(os.path.join(HERE, "..", "sauna_inc"))
STILLS = sys.argv[1] == "--stills"
OUT = os.path.abspath(sys.argv[3] if STILLS else sys.argv[1])
WANT = {int(n) for n in sys.argv[2].split(",")} if STILLS else set()
sys.path[:0] = [SRC, HERE]
import pyxel  # noqa: E402

_init = pyxel.init
pyxel.init = lambda *a, **k: (_init(*a, **k, headless=True), os.chdir(SRC))
os.chdir(SRC)
pyxel.run = lambda u, d: None
tap = {"hit": False}
pyxel.btnp = lambda k, *a, **kw: tap["hit"] if k == pyxel.MOUSE_BUTTON_LEFT else False
pyxel.btn = lambda k: False
import device  # noqa: E402

device.screen_size = lambda: (626, 288)
device.load = lambda key=None: None
device.save = lambda d, key=None: None
device.load_meta = lambda: {"best_rank": 100, "cleared": ["tokyo", "city", "mountain"], "bgm": True, "se": True,
                            "tutorial": "done", "achievements": []}
device.save_meta = lambda m: None
device.clear_save = lambda slot=0: None
device.save_archive = lambda a: None
device.load_archive = lambda: []
device.is_touch = lambda: True
import audio  # noqa: E402

N, EVENTS, FRAMES, rec = [0], [], [], [False]
audio.play = lambda name: EVENTS.append((N[0], name)) if rec[0] else None
audio.update_bgm = lambda: None
import random  # noqa: E402

random.seed(5)
import app as appmod  # noqa: E402
import onemore_scene as scene  # noqa: E402
from sim import goals  # noqa: E402
from sim.game import Game  # noqa: E402
from view.palette import C  # noqa: E402

a = appmod.App()
W, H = pyxel.width, pyxel.height
FONT = pyxel.Font("assets/umplus_j12r.bdf")
PAL = np.array([[v >> 16 & 255, v >> 8 & 255, v & 255] for v in pyxel.colors], np.uint8)
BUF = np.ctypeslib.as_array(ctypes.cast(pyxel.screen.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(H, W))
caption = [None, 0, 0, 0]  # 文, まん中の x, 上の y, 残りのフレーム
finger = [0, 0, 0]


def say(text, y, n, x=None):
    caption[:] = [text, W // 2 if x is None else x, y, n]


def frame():
    """1 フレーム進めて撮る。字幕と、指のしるしを重ねる。"""
    a.update()
    a.scene.message = None
    a.draw()
    text, x, y, left = caption
    if text and left:
        n = FONT.text_width(text) + 16
        keep = BUF.copy()          # もう一度 draw すると、ミニゲームが 1 フレーム進んでしまう
        pyxel.rect(0, 0, n, 18, C["bp0"])
        pyxel.text(8, 3, text, C["text"], FONT)
        im = pyxel.Image(n, 18)
        im.blt(0, 0, pyxel.screen, 0, 0, n, 18)
        BUF[:] = keep
        pyxel.rect(x - n - 2, y - 2, n * 2 + 4, 40, C["bpline"])
        pyxel.blt(x - n // 2, y + 9, im, 0, 0, n, 18, scale=2)
        caption[3] -= 1
    if finger[2]:
        r = 16 - finger[2]
        for d in (0, 1):
            pyxel.circb(finger[0], finger[1], r + d, C["text"])
        finger[2] -= 1
    if STILLS and N[0] in WANT:
        from PIL import Image
        os.makedirs(OUT, exist_ok=True)
        Image.fromarray(PAL[BUF]).resize((W * 2, H * 2), 0).save(f"{OUT}/f{N[0]:04d}.png")
    if not STILLS:
        FRAMES.append(PAL[BUF].tobytes())
    N[0] += 1


def play(n):
    for _ in range(n):
        frame()


def press(rect):
    """部品の座標の四角を押す。"""
    pyxel.mouse_x, pyxel.mouse_y = (rect[0] + rect[2] // 2) * 2, (rect[1] + rect[3] // 2) * 2
    finger[:] = [pyxel.mouse_x, pyxel.mouse_y, 10]
    tap["hit"] = True
    frame()
    tap["hit"] = False
    frame()                        # 指をはなしたところで、押したことになる


def put(game, kind, w=None):
    x, side = game.find_space(kind, w=w)
    return game.build(kind, 0, x, side, w)


# --- 1. 熱波師のいる店 ---------------------------------------------------------
g, lid = scene.shop(Game, put)
g.goal = len(goals.GOALS)
a._play(g, new=True)
v = a.scene
v.tutorial = None
v.speed_index = 1
for _ in range(420):
    a.update()
    if v.overlay:
        g.incident = None
        v.overlay = v.overlay_data = None
g.incident_wait = 12         # はじめの場面で、ハプニングを出さない
v.confetti.clear()
v.reset_zoom()
room = next(r for r in g.rooms if r["id"] == lid)
v.center, v.zoom_free = v.iso.p(room["x"] + room["w"] / 2, room["y"] + room["d"] / 2, 8), 1.8
rec[0] = True
say("熱波師イベント、はじまる", 220, 62)
play(66)
# --- 2. 目標をえらぶ -----------------------------------------------------------
print("出ていく人", scene.find_show(g))
v._start_show()
one = v.show
BGM_OFF = N[0]
play(34)
press(next(rect for n, rect in one.cards() if n == scene.GOAL))
assert one.show.goal == scene.GOAL and one.phase == "pour", (one.show.goal, one.phase)
# --- 3. 注いで、粘る -----------------------------------------------------------
SAY = {1: "まん中で止める", 2: "ぴったりで大歓声", 4: "あと1杯、粘る？"}   # お客さんの顔にかからない、左下の床に出す
for cup in range(1, scene.GOAL):
    while one.phase == "pour":
        frame()
    if cup in SAY:
        say(SAY[cup], 193, 62 if cup != 4 else 46, 126)
    play(30 if cup == 4 else 12)
    press(one._buttons()["more"])
    scene.aim_at(one, scene.GRADES[cup], frame, lead=1)
    want = scene.GRADES[cup]
    press((W // 4 - 10, 60, 20, 20))
    print(cup + 1, "杯目", want, one.graded, "出た", one.show.count("out"), "コマ", N[0])
while one.phase != "end":
    frame()
assert one.show.result == "clear", one.show.result
# --- 4. 外気浴 ----------------------------------------------------------------
END = N[0]
play(62)
say("みんなで、ととのう", 100, 200)
play(78)
SEC = N[0] / 30
print("コマ", N[0], "秒", round(SEC, 1))
if STILLS:
    sys.exit(0)
assert 15 <= SEC <= 30, "App プレビューは 15～30 秒"

# --- 音: 本編の BGM と効果音だけ。遊んでいる間は、本編と同じで BGM が消える ------------------
SR = 48000
work = tempfile.mkdtemp()


def tone(args, name):
    snd = pyxel.sounds[0]
    snd.set(*args)
    if name in audio._PCM:
        snd.pcm(os.path.join(SRC, audio._PCM[name]))
    sec, path = snd.total_sec(), f"{work}/{name}"
    snd.save(path, sec)
    with wave.open(path + ".wav") as w:
        d = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        d, rate = d.reshape(-1, w.getnchannels()).mean(1), w.getframerate()
    snd.pcm()                      # ふつうの音にもどす
    return np.interp(np.arange(round(sec * SR)) * rate / SR, np.arange(len(d)), d, right=0)


total = round(SEC * SR)
bgm = tone((audio._MELODY, "t", "3", "f", 34), "mel") + tone((audio._BASS, "t", "4", "f", 34), "bas")
bgm = np.tile(bgm, total // len(bgm) + 1)[:total]
at = np.arange(total) / SR * 30
sound = bgm * np.interp(at, [0, BGM_OFF - 8, BGM_OFF, END + 45, END + 75, N[0]], [1, 1, 0, 0, 1, 1])
for f, name in EVENTS:
    d, i = tone(audio._SE[name][2:], name), round(f / 30 * SR)
    m = min(len(d), total - i)
    sound[i:i + m] += d[:m] * 0.8
spec, freq = np.fft.rfft(sound), np.fft.rfftfreq(total, 1 / SR)
sound = np.fft.irfft(spec / np.sqrt(1 + (freq / 9000) ** 4), total)
sound *= 0.5 / np.abs(sound).max()
sound[-SR // 2:] *= np.linspace(1, 0, SR // 2)
with wave.open(f"{work}/a.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.stack([sound, sound], 1) * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "30", "-i", "-",
                "-i", f"{work}/a.wav", "-vf", "scale=iw*4:ih*4:flags=neighbor,scale=1920:886:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1",
                "-c:v", "libx264", "-preset", "medium", "-profile:v", "high", "-level", "4.0", "-b:v", "10M", "-maxrate", "12M", "-bufsize", "12M",
                "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k",
                "-ar", str(SR), "-movflags", "+faststart", "-shortest", OUT], input=b"".join(FRAMES), check=True)
print(OUT)
