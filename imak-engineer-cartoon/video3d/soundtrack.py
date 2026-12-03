#!/usr/bin/env python3
"""Sound for the 3D film (compose.py timeline: shots 0-5-10-15.5-21.5-26.5, end card to 30 s), timed to its scene windows. Synthesised music and effects, plus two CC0 ambiences
(Internet Archive, "The Designer's Choice UCS Collection - AMBIENCES", downloaded with yt-dlp into audio_src/).
Usage: python3 soundtrack.py  -> render/soundtrack.wav (-14 LUFS, 34 s)"""
import os
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__))
SR, T = 48000, 30.0
N = int(SR * T)
rng = np.random.default_rng(11)
mix = np.zeros((N, 2))
lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
hp = lambda x, f: sosfilt(butter(2, f, "high", fs=SR, output="sos"), x)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x)
note = lambda n: 440 * 2 ** ((n - 69) / 12)
tt = lambda d: np.arange(int(d * SR)) / SR


def place(x, at, g=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N:
        return
    if x.ndim == 1:
        x = np.stack([x * np.cos((pan + 1) * np.pi / 4), x * np.sin((pan + 1) * np.pi / 4)], 1)
    n = min(len(x), N - i)
    mix[i:i + n] += x[:n] * g


def env(n, a, r):
    e = np.ones(n)
    ai, ri = max(1, int(a * SR)), max(1, int(r * SR))
    e[:ai] = np.linspace(0, 1, ai)
    e[-ri:] *= np.linspace(1, 0, ri)
    return e


def load(name, start, dur):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", os.path.join(HERE, "audio_src", name),
                          "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)
    return x / (np.abs(x).max() + 1e-9)


# --- ambiences (CC0) ---
night = load("night_air.mp3", 20, 5.2)
place(night * env(len(night), 0.05, 0.6)[:, None], 0.0, 0.22)
room = load("fan_room.mp3", 5, 6.0)
place(room * env(len(room), 0.6, 1.2)[:, None], 21.4, 0.12)

# --- 1. phone buzz 1.2-4.2 s: 3 bursts of 150 Hz rattle ---
for k in range(3):
    t0 = 1.0 + k * 0.8
    t = tt(0.55)
    x = np.sign(np.sin(2 * np.pi * 150 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    x = bp(x, 120, 2500) * env(len(t), 0.01, 0.05)
    place(x, t0, 0.16, pan=0.35)
t = tt(0.9)  # comedic sting at the caption
place(sum(np.sin(2 * np.pi * note(n) * t) for n in (72, 75, 78)) * np.exp(-t * 4) * 0.5, 2.35, 0.14)

# --- whooshes at scene cuts ---
def whoosh(d, g):
    t = tt(d)
    x = rng.standard_normal(len(t))
    sweep = np.sin(np.pi * t / d) ** 2
    return bp(x, 300, 5000) * sweep * g


for at in (5.0, 10.0, 15.5, 21.5, 26.5):
    place(whoosh(0.7, 0.35), at - 0.25, pan=0.0)

# --- action pulse 5.4-15.6 s (D minor, 128 bpm) ---
bpm = 128
beat = 60 / bpm
for i in range(int((15.5 - 5.0) / beat)):
    at = 5.0 + i * beat
    t = tt(0.35)
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-t * 30)) * t) * np.exp(-t * 9)
    place(kick, at, 0.55)
    root = (38, 38, 41, 36)[(i // 8) % 4]
    t = tt(beat * 0.9)
    bass = np.sign(np.sin(2 * np.pi * note(root) * t)) * np.exp(-t * 5)
    place(lp(bass, 600), at + beat / 2, 0.12)
    if i % 2 == 1:
        t = tt(0.12)
        place(bp(rng.standard_normal(len(t)), 5000, 12000) * np.exp(-t * 40), at, 0.08, pan=0.3)
# engine rumble under the surf scene
t = tt(5.0)
rum = lp(rng.standard_normal(len(t)), 180) * env(len(t), 0.4, 0.8)
place(rum, 5.0, 0.35)
for k in range(int(5.0 * 4.6)):            # running footsteps (2.3 strides/s)
    t = tt(0.12)
    place(lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 45), 5.0 + k / 4.6, 0.35, pan=0.15 * (1 - 2 * (k % 2)))
for k in range(int(1.9 * 3.4)):            # walking steps in the install shot
    t = tt(0.12)
    place(lp(rng.standard_normal(len(t)), 900) * np.exp(-t * 45), 15.5 + k / 3.4, 0.22, pan=0.15 * (1 - 2 * (k % 2)))

# --- detective: magnifier ting, tag pops, verdict sting ---
t = tt(1.2)
place(sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 5) / m for m, f in enumerate((2093, 2637, 3136), 1)), 11.1, 0.12)
for at, f in ((11.8, 880), (12.3, 988), (12.8, 1047)):
    t = tt(0.25)
    place(np.sin(2 * np.pi * f * t) * np.exp(-t * 18) + bp(rng.standard_normal(len(t)), 2000, 6000) * np.exp(-t * 60) * 0.3, at, 0.14)
t = tt(1.6)
place(sum(np.sin(2 * np.pi * note(n) * t) for n in (74, 79, 83, 86)) * np.exp(-t * 3) * 0.35, 13.7, 0.4)  # idea ding

# --- product: shimmer + check pops ---
t = tt(1.4)
place(sum(np.sin(2 * np.pi * note(n) * t) * np.exp(-t * 2.5) for n in (81, 85, 88, 93)) * 0.25, 19.0, 0.3)  # beacon goes green
for at in (24.2,):
    t = tt(0.2)
    place(np.sin(2 * np.pi * (600 + 900 * t) * t) * np.exp(-t * 20), at, 0.12)

# --- install impact 21.0 s + motor hum rising ---
t = tt(2.5)
boom = np.sin(2 * np.pi * (45 + 40 * np.exp(-t * 8)) * t) * np.exp(-t * 2.8)
boom += lp(rng.standard_normal(len(t)), 500) * np.exp(-t * 12) * 0.6
place(boom, 18.4, 0.9)
t = tt(0.4)
place(bp(rng.standard_normal(len(t)), 1500, 6000) * np.exp(-t * 25), 18.32, 0.4)  # metallic clunk
t = tt(3.6)
f = 50 + 50 * np.clip(t / 1.5, 0, 1)
hum = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(3 * f) / SR)
place(lp(hum, 900) * env(len(t), 0.3, 0.8), 18.5, 0.12)

# --- warm resolve 20.2-34 s: pad + simple arpeggio, D major ---
def pad(notes, d, g):
    t = tt(d)
    x = sum(np.sin(2 * np.pi * note(n) * (1 + dt) * t + rng.uniform(0, 6)) for n in notes for dt in (-0.002, 0.002))
    return lp(x, 2200) * env(len(t), 1.2, 2.0) * g


place(pad([50, 57, 62, 66, 69], 5.0, 0.03), 18.4)
place(pad([47, 54, 59, 62, 66], 4.5, 0.03), 22.4)
place(pad([50, 57, 62, 66, 69, 74], 4.5, 0.035), 25.8)
arp = [62, 66, 69, 74, 69, 66]
for i in range(int((26.5 - 21.6) / 0.25)):
    t = tt(0.5)
    place(np.sin(2 * np.pi * note(arp[i % 6]) * t) * np.exp(-t * 6), 21.6 + i * 0.25, 0.05, pan=0.3 * ((i % 3) - 1))
# end bell
t = tt(3.4)
bell = sum(np.sin(2 * np.pi * note(m) * t) * np.exp(-t * 1.5) * w for m, w in ((74, 1), (81, .6), (86, .45)))
place(bell * 0.1, 26.7)

# --- master ---
y = mix.copy()
y[-int(1.5 * SR):] *= np.linspace(1, 0, int(1.5 * SR))[:, None]
y /= np.abs(y).max() + 1e-9
os.makedirs(os.path.join(HERE, "render"), exist_ok=True)
raw = os.path.join(HERE, "render", "raw.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", raw], input=y.astype(np.float32).tobytes(), check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "pcm_s16le",
                os.path.join(HERE, "render", "soundtrack.wav")], check=True)
os.remove(raw)
print("render/soundtrack.wav", T, "s")
