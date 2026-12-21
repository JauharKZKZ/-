"""Synthesizes soft UI sound effects (whoosh, pop, bell, chime, sparkle, shimmer)
at the cue times exported by the overlay and writes a stereo 48 kHz WAV track.
usage: python3 make_sfx.py sounds.json duration_s out.wav
"""
import json, sys, wave
import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def env(n, a=0.004, d=0.25):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def tone(freqs, dur, d, amps=None):
    n = int(dur * SR); t = np.arange(n) / SR
    amps = amps or [1] * len(freqs)
    s = sum(a * np.sin(2 * np.pi * f * t) for f, a in zip(freqs, amps))
    return s * env(n, 0.003, d)


def whoosh(dur=0.42):
    n = int(dur * SR); x = rng.standard_normal(n)
    # sweeping one-pole low-pass for an "air" swoosh
    cut = np.linspace(0.02, 0.18, n) ** 1.0
    y = np.zeros(n); acc = 0.0
    for i in range(n):
        acc += cut[i] * (x[i] - acc); y[i] = acc
    w = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return y * w * 1.6


def pop():
    n = int(0.12 * SR); t = np.arange(n) / SR
    f = 520 + 900 * (1 - np.exp(-t / 0.02))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.035) * 0.9


def bell():
    return tone([1318.5, 2637, 3951], 0.9, 0.28, [1, .35, .12]) * 0.55


def chime():
    out = np.zeros(int(1.3 * SR))
    for k, f in enumerate([1046.5, 1318.5, 1568]):
        s = tone([f, f * 2], 1.0, 0.35, [1, .25]) * 0.4
        o = int(k * 0.07 * SR); out[o:o + len(s)] += s
    return out


def sparkle():
    out = np.zeros(int(1.0 * SR))
    for k in range(7):
        f = rng.uniform(2600, 4200)
        s = tone([f], 0.3, 0.06) * 0.22
        o = int(k * 0.055 * SR); out[o:o + len(s)] += s
    return out


def shimmer():
    out = np.zeros(int(2.2 * SR))
    for k, f in enumerate([784, 988, 1175, 1568, 1976, 2349]):
        s = tone([f, f * 2.01], 1.4, 0.5, [1, .2]) * 0.32
        o = int(k * 0.09 * SR); out[o:o + len(s)] += s
    sp = np.pad(sparkle(), (int(0.3 * SR), 0))[:len(out)]
    out[:len(sp)] += sp * 0.8
    return out


GEN = {'whoosh': whoosh, 'pop': pop, 'bell': bell, 'chime': chime, 'sparkle': sparkle, 'shimmer': shimmer}
GAIN = {'whoosh': 0.16, 'pop': 0.20, 'bell': 0.14, 'chime': 0.16, 'sparkle': 0.18, 'shimmer': 0.18}
PAN = {'whoosh': 0.0, 'pop': 0.0, 'bell': 0.15, 'chime': 0.0, 'sparkle': -0.15, 'shimmer': 0.0}

cues = json.load(open(sys.argv[1])); dur = float(sys.argv[2])
L = np.zeros(int(dur * SR) + SR); R = np.zeros_like(L)
for c in cues:
    s = GEN[c['k']]() * GAIN[c['k']]; o = int(c['t'] * SR)
    s = s[:max(0, len(L) - o)]
    p = PAN[c['k']]
    L[o:o + len(s)] += s * (1 - p); R[o:o + len(s)] += s * (1 + p)
st = np.stack([L, R], 1)[:int(dur * SR)]
st = np.clip(st, -1, 1)
with wave.open(sys.argv[3], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
