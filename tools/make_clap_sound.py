"""「もう一杯！」のクリアの拍手の音を作る（sauna_inc/assets/clap.bin。中身は WAV。名前のわけは audio._PCM）。

使い方: python3 tools/make_clap_sound.py   （numpy が要る。外の素材は使わない）
手をたたく短い雑音を、12 人ぶん、少しずつちがう速さと高さで重ねる。はじめはまばらで、すぐそろって盛り上がり、最後は消えていく。
"""
import os
import wave

import numpy as np

SR, SEC, PEOPLE = 22050, 2.4, 12
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sauna_inc", "assets", "clap.bin")
rng = np.random.default_rng(7)
N = int(SR * SEC)
x = np.zeros(N + SR)


def clap(pitch):
    """1 回の「パチ」: pitch（Hz）のあたりが強い、とても短い雑音。"""
    n = int(SR * 0.045)
    q = np.fft.rfftfreq(n, 1 / SR) + 1e-6
    body = np.fft.irfft(np.fft.rfft(rng.normal(0, 1, n)) / (1 + ((q / pitch - pitch / q) * 1.1) ** 2), n)
    k = np.arange(n) / SR
    return body * np.minimum(1, k / 0.0008) * np.exp(-k / 0.008)


for _ in range(PEOPLE):
    pitch, every, at = rng.uniform(900, 2300), rng.uniform(0.17, 0.24), rng.uniform(0, 0.3)
    while at < SEC:
        i, one = int(at * SR), clap(pitch * rng.uniform(0.92, 1.08))
        x[i:i + len(one)] += one * rng.uniform(0.6, 1.0)
        at += every * rng.uniform(0.9, 1.1)
x = x[:N]
t = np.arange(N) / SR
x *= np.minimum(1, 0.45 + t / 0.5) * np.minimum(1, (SEC - t) / 0.9)
x = np.tanh(x / np.abs(x).max() * 2.2)
x *= 0.8 / np.abs(x).max()
with wave.open(OUT, "wb") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
print(os.path.normpath(OUT), os.path.getsize(OUT))
