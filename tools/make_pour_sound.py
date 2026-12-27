"""石に水がかかる「ジュワ～」の音を作る（sauna_inc/assets/pour.bin。中身は WAV。名前のわけは audio._PCM）。作り方は、PV の音（tools/pv3/sound.py の sizzle と thud）と同じ。

使い方: python3 tools/make_pour_sound.py   （numpy が要る。外の素材は使わない）
Pyxel の雑音は 2,000Hz あたりまでしか出ず、こもって聞こえるので、これだけは波形で持つ。
"""
import os
import wave

import numpy as np

SR, SEC = 22050, 1.9
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sauna_inc", "assets", "pour.bin")
rng = np.random.default_rng(12)
t = np.arange(int(SR * SEC)) / SR


def band(x, lo=None, hi=None):
    spec, q = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR) + 1e-6
    gain = np.ones_like(q)
    if lo:
        gain /= np.sqrt(1 + (lo / q) ** 4)
    if hi:
        gain /= np.sqrt(1 + (q / hi) ** 4)
    return np.fft.irfft(spec * gain, len(x))


def noise():
    return rng.normal(0, 1, len(t))


hiss = band(noise(), 2600, 10000) * 0.5 + band(noise(), 900, 3000) * 0.22      # サーッ
crackle = np.zeros(len(t))                                                     # 水の粒がはじける
for _ in range(int(150 * SEC)):
    i = int(rng.beta(1, 2) * (len(t) - 200))
    crackle[i:i + 140] += rng.uniform(0.3, 1.4) * np.exp(-np.arange(140) / 18) * rng.normal(0, 1, 140)
swell = 1 + 0.5 * band(noise(), None, 18) * 17                                 # ゆらぎ
env = np.minimum(1, t / 0.05) * np.exp(-t / (SEC * 0.33))
wa = (hiss * swell + band(crackle, 1500, 9000) * 0.8) * env
ju = band(noise(), 300, 2200) * np.exp(-t / 0.05) * np.minimum(1, t / 0.003) * 0.45   # 石に当たる「ジュッ」
x = wa + ju
x *= np.minimum(1, (SEC - t) / 0.3)
x = np.tanh(x / np.abs(x).max() * 3)      # 頭だけが飛び出さないように、少しつぶす
x *= 0.9 / np.abs(x).max()
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
print(os.path.normpath(OUT), os.path.getsize(OUT))
