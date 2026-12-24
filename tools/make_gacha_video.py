"""サウナパスポートのガチャを回すところを、動画にする（10 秒あまり。SNS 用）。

使い方（リポジトリの直下で。画面はなくてよい）:
  python3 tools/make_gacha_video.py 出力フォルダ                  # yoko・tate・gif の 3 つ
  python3 tools/make_gacha_video.py 出力フォルダ tate             # えらんで作る
  python3 tools/make_gacha_video.py 出力フォルダ yoko --sticker sora --hat gold --own daruma,ozeki
  python3 tools/make_gacha_video.py 出力フォルダ yoko --stills 20,90,180   # 書き出す前に、静止画で見る（秒ではなくコマ番号。30fps）

  yoko … gacha_yoko.mp4（1920×1080・音つき） / tate … gacha_tate.mp4（1080×1920・音つき） / gif … gacha.gif（512×288・音なし）
  --sticker 出すステッカー（なければ daruma） / --hat hats か gold / --own はじめから持っているもの（なければ sora）

本物の画面（view/passport.py）を、指で押すのと同じ入口（tap）で動かして撮る。ちがうのは、出るステッカーを決めてあることだけ。
音はゲームの BGM と効果音。numpy・Pillow・ffmpeg が要る。台本と字幕は下の SCRIPT と CAPTIONS。
"""
import argparse
import ctypes
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

ap = argparse.ArgumentParser(description="ガチャを回すところを動画にする")
ap.add_argument("out")
ap.add_argument("kinds", nargs="*", metavar="yoko|tate|gif")
ap.add_argument("--sticker", default="daruma")
ap.add_argument("--hat", default="hats", choices=("hats", "gold"))
ap.add_argument("--own", default="sora")
ap.add_argument("--stills", default="")
args = ap.parse_args()
KINDS = args.kinds or ["yoko", "tate", "gif"]
if set(KINDS) - {"yoko", "tate", "gif"}:
    ap.error("えらべるのは yoko・tate・gif")
OUT = os.path.abspath(args.out)
os.makedirs(OUT, exist_ok=True)
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sauna_inc"))
sys.path.insert(0, ROOT)
import pyxel  # noqa: E402
from PIL import Image  # noqa: E402

W, H, FPS, SR = 512, 288, 30, 48000
pyxel.init(W, H, fps=FPS, headless=True)
os.chdir(ROOT)          # 絵やフォントは sauna_inc から読む（pyxel.init が作業フォルダを変えるので、そのあとで）
import audio  # noqa: E402
import text_ja as t  # noqa: E402
from sim import archive, passport as rule  # noqa: E402
from sim.game import Game  # noqa: E402
from view import gfx, palette, passport as book_view  # noqa: E402
from view.palette import C  # noqa: E402

palette.setup()
audio.setup()
FONT = pyxel.Font("assets/umplus_j12r.bdf")
SMALL = pyxel.Font("assets/umplus_j10r.bdf")
SERIES = next((s for s in rule.SERIES if args.sticker in rule.stickers(s)), None)
OWN = [k for k in args.own.split(",") if k and k != args.sticker]
if SERIES is None or set(OWN) - set(rule.keys()):
    ap.error("ステッカーの名前がちがう: " + "・".join(rule.keys()))


class Fixed:
    """決めたステッカーが出る乱数。"""

    def random(self):
        return 0.0 if rule.is_star(args.sticker) else 1.0

    def choice(self, pool):
        return args.sticker


# --- 台本（コマ番号）---------------------------------------------------------
PUSH = 48                                  # 「回す」を押す
OPENED = PUSH + book_view.OPEN + 1         # カプセルが開く
CLOSE = OPENED + 84                        # 結果を閉じる
TAB = CLOSE + 22                           # 「ステッカー」を押す
END = TAB + 130
# 縦長のカメラ（画面のどこを写すか。360 幅の左端）: (コマ番号, x)。あいだはなめらかに動く
CAMERA = ((0, 0), (12, 0), (32, 152), (PUSH + 4, 152), (PUSH + 16, 76), (CLOSE, 76), (TAB - 6, 76), (TAB + 14, 0))
CAPTIONS = ((0, "取ったハットで、ガチャを回す"), (PUSH + 6, "何が出るかな？"),
            (OPENED + 7, t.PASS_STICKERS[args.sticker][0] + "、ゲット！"),
            (TAB + 4, "ステッカーを集めて、日本制覇"), (END - 56, "THE SAUNA  サウナ経営シミュレーション"))


def middle(rect):
    x, y, w, h = rect
    return x + w // 2, y + h // 2


def image(im, w, h):
    """Pyxel の絵を、RGB の配列にする。"""
    pal = np.array([[v >> 16 & 255, v >> 8 & 255, v & 255] for v in pyxel.colors], dtype=np.uint8)
    return pal[np.ctypeslib.as_array(ctypes.cast(im.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(h, w))]


def big(a, k):
    return np.repeat(np.repeat(a, k, axis=0), k, axis=1)


def shoot():
    """(コマの一覧, 鳴った音の一覧)。画面は 1 回だけ撮って、どの形にも使う。"""
    state = rule.new()
    state["got"] = {k: 1 for k in OWN}
    log = {"a": {"stage": "city", "results": [[2, 1, 0], [3, 1, 1], [3, 1, 1]], "ending": ""}}
    today = rule.SERIES[SERIES].get("opens", "2026-12-31")     # 日付で開く弾は、開いた日にして撮る
    p = book_view.Passport(W, gfx.UIFont(FONT), SMALL, state, log, archive.entry(Game(7, "city")), rng=Fixed(), today=today)
    p.page, p.series = "gacha", SERIES
    for _ in range(200):      # ステッカーの絵を先に用意しておく
        p.update()
    taps = {PUSH: middle(p._draw_buttons()[args.hat]), CLOSE: (W // 4, H // 4), TAB: middle(p._buttons()["visa"])}
    frames, sounds = [], []
    for f in range(END):
        pyxel.frame_count = f
        if f in taps:
            p.tap(*taps[f])
            sounds.append((f, "tap"))
        p.update()
        if p.sound:
            sounds.append((f, p.sound))
            p.sound = None
        p.draw()
        for at, (x, y) in taps.items():          # 指のしるし: 輪がちぢんで、押したらひろがる
            if at != CLOSE and at - 14 <= f < at + 8:
                r = 9 + (at - f) if f < at else 9 + (f - at) * 2
                for n in range(5):
                    pyxel.circb(x * 2, y * 2, r + n, C["white0" if n in (0, 4) else "red"])
        frames.append(image(pyxel.screen, W, H).copy())
    assert state["got"].get(args.sticker) == 1 and p.page == "visa" and not p.result, "台本どおりに動いていない"
    return frames, sounds


def paper(w, h):
    """図面の紙（紺の方眼）。"""
    rgb = {n: [pyxel.colors[C[n]] >> s & 255 for s in (16, 8, 0)] for n in ("bp0", "bp1", "bp2", "bpline")}
    a = np.empty((h, w, 3), dtype=np.uint8)
    a[:] = rgb["bp0"]
    for step, wide, col in ((40, 2, "bp1"), (200, 3, "bp2")):
        for x in range(0, w, step):
            a[:, x:x + wide] = rgb[col]
        for y in range(0, h, step):
            a[y:y + wide, :] = rgb[col]
    return a, rgb["bpline"]


def caption(text, k):
    w = FONT.text_width(text) + 2
    im = pyxel.Image(w, 16)
    im.cls(0)
    im.text(1, 1, text, C["text"], FONT)
    return big(np.ctypeslib.as_array(ctypes.cast(im.data_ptr(), ctypes.POINTER(ctypes.c_uint8)), shape=(16, w)) != 0, k)


def camera(f):
    for (a, x0), (b, x1) in zip(CAMERA, CAMERA[1:]):
        if a <= f < b:
            u = (f - a) / (b - a)
            return round(x0 + (x1 - x0) * u * u * (3 - 2 * u))
    return CAMERA[-1][1]


def compose(kind, frames):
    """1 コマずつ、出す形に組む。"""
    if kind == "gif":
        yield from frames
        return
    vw, vh, gw, y, cap_y, most = (1920, 1080, 512, 186, 93, 7) if kind == "yoko" else (1080, 1920, 360, 590, 440, 6)
    x = (vw - gw * 3) // 2
    base, white = paper(vw, vh)
    base[y - 5:y + H * 3 + 5, max(0, x - 5):x + gw * 3 + 5] = white
    pages = []
    for at, text in CAPTIONS:                    # 字幕は先に 1 枚ずつ作っておく
        page = base.copy()
        k = min(most, (vw - 60) // (FONT.text_width(text) + 2))
        m = caption(text, k)
        cy, cx = cap_y - m.shape[0] // 2, (vw - m.shape[1]) // 2
        page[cy:cy + m.shape[0], cx:cx + m.shape[1]][m] = white
        pages.append((at, page))
    for f, frame in enumerate(frames):
        a = [page for at, page in pages if at <= f][-1].copy()
        left = camera(f) if kind == "tate" else 0
        a[y:y + H * 3, x:x + gw * 3] = big(frame[:, left:left + gw], 3)
        yield a


def sound_track(sounds, path):
    """BGM と効果音を、1 本の wav にする。"""
    def export(number):
        s = pyxel.sounds[number]
        with tempfile.TemporaryDirectory() as tmp:
            s.save(os.path.join(tmp, "s"), s.total_sec())
            with wave.open(os.path.join(tmp, "s.wav")) as w:
                d = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
                d, rate = d.reshape(-1, w.getnchannels()).mean(axis=1), w.getframerate()
        n = round(s.total_sec() * SR)
        return np.interp(np.arange(n) * rate / SR, np.arange(len(d)), d, right=0)

    n = END * SR // FPS
    bgm = export(audio._BGM_MELODY) + export(audio._BGM_BASS)
    mix = np.tile(bgm, n // len(bgm) + 1)[:n] * 0.6
    for f, name in sounds:
        d = export(audio._SE[name][0])
        at = f * SR // FPS
        m = min(len(d), n - at)
        mix[at:at + m] += d[:m] * 0.9
    mix *= 0.6 / np.abs(mix).max()
    fade = SR // 2
    mix[-fade:] *= np.linspace(1, 0, fade)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.stack([mix, mix], axis=1) * 32767).astype(np.int16).tobytes())


def main():
    frames, sounds = shoot()
    print(f"{END} コマ（{END / FPS:.1f} 秒） 音:", sounds)
    if args.stills:
        want = [int(n) for n in args.stills.split(",")]
        for kind in KINDS:
            for f, a in enumerate(compose(kind, frames)):
                if f in want:
                    Image.fromarray(a).save(os.path.join(OUT, f"{kind}_{f:04}.png"))
        return
    with tempfile.TemporaryDirectory() as tmp:
        track = os.path.join(tmp, "mix.wav")
        sound_track(sounds, track)
        for kind in KINDS:
            path = os.path.join(OUT, "gacha.gif" if kind == "gif" else f"gacha_{kind}.mp4")
            w, h = {"yoko": (1920, 1080), "tate": (1080, 1920), "gif": (W, H)}[kind]
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"]
            if kind == "gif":
                cmd += ["-vf", "fps=15,split[a][b];[a]palettegen=stats_mode=full[p];[b][p]paletteuse=dither=none", "-loop", "0"]
            else:
                cmd += ["-i", track, "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart"]
            ff = subprocess.Popen(cmd + [path], stdin=subprocess.PIPE)
            for a in compose(kind, frames):
                ff.stdin.write(a.tobytes())
            ff.stdin.close()
            if ff.wait():
                sys.exit(f"ffmpeg が失敗: {path}")
            print(path, f"{w}x{h}", f"{os.path.getsize(path) / 1e6:.1f} MB")


main()
