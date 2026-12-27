#!/usr/bin/env python3
"""sfx.py - reusable 48 kHz stereo sound-effects toolkit & auto-builder for cinematic-docu-style.
CLI: python3 sfx.py PLAN.json OUT/sfx.wav  (auto-generates stereo SFX + J-cut pull-forwards from plan.json!)
Or import: from sfx import Bed, boom, riser, sub_drop, bowed_metal, heartbeat, whip_whoosh, ..."""
import sys, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
rng = np.random.default_rng(42)

def bp(x, lo, hi, order=2): return sosfilt(butter(order, [lo, hi], "bandpass", fs=SR, output="sos"), x, axis=0)
def lp(x, fc, order=2): return sosfilt(butter(order, fc, "lowpass", fs=SR, output="sos"), x, axis=0)
def stereo(mono, pan=0.0):
    return np.stack([mono * np.sqrt(max(0.0, 1.0 - pan)), mono * np.sqrt(max(0.0, 1.0 + pan))], axis=1).astype(np.float32)

def fade(n, fi=0.2, fo=0.3):
    e = np.ones(n, np.float32); a, b = min(n // 2, int(fi * SR)), min(n // 2, int(fo * SR))
    if a > 0: e[:a] = np.linspace(0, 1, a)
    if b > 0: e[-b:] = np.linspace(1, 0, b)
    return e

def boom(dur=2.4, f0=68.0, f1=26.0, amp=0.55):
    n = int(dur * SR); t = np.arange(n) / SR
    sub = np.sin(2 * np.pi * np.cumsum(f1 + (f0 - f1) * np.exp(-t * 3.8)) / SR) * np.exp(-t * 1.9) * np.minimum(1.0, t / 0.008)
    hit = lp(rng.standard_normal(n), 320) * np.exp(-t * 14.0) * 0.5
    return stereo((sub + hit) * amp)

def sub_drop(dur=1.8, f0=92.0, f1=24.0, amp=0.50):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    f = f0 * (f1 / f0) ** (u ** 0.7)
    return stereo(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.6) * np.minimum(1.0, t / 0.01) * amp)

def riser(dur=1.4, f0=90.0, f1=520.0, amp=0.22):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    s = bp(rng.standard_normal(n), 240, 2600) * 0.6 + np.sin(2 * np.pi * np.cumsum(f0 * (f1 / f0) ** u) / SR) * 0.3
    return stereo(s * (u ** 2.4) * np.minimum(1.0, (dur - t) / 0.03) * amp)

def whip_whoosh(dur=0.32, amp=0.35, pan=0.0):
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    return stereo(bp(rng.standard_normal(n), 320, 2800) * (np.sin(np.pi * u) ** 1.4) * amp, pan)

def bowed_metal(dur=4.5, f0=587.33, amp=0.11):
    """Eerie haunting bowed-metal resonance with slow shimmer."""
    n = int(dur * SR); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * f0 * t) * 0.5
         + np.sin(2 * np.pi * f0 * 1.498 * t + 0.4) * 0.32
         + np.sin(2 * np.pi * f0 * 2.756 * t) * 0.18) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.65 * t))
    return stereo(s * fade(n, 0.9, 1.2) * amp, 0.12)

def sub_pressure(dur=6.0, hz=38.0, amp=0.055):
    """Fincher/Reznor subliminal low-end room pressure felt more than heard."""
    n = int(dur * SR); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * hz * t) * 0.7 + np.sin(2 * np.pi * (hz * 1.015) * t) * 0.3) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.17 * t))
    return stereo(s * fade(n, 0.8, 0.8) * amp)

def tape_click(amp=0.22, pan=0.0):
    """Dry archival tape-recorder / switch click."""
    n = int(0.06 * SR); t = np.arange(n) / SR
    return stereo((bp(rng.standard_normal(n), 1400, 6200) * np.exp(-t * 140) + np.sin(2 * np.pi * 420 * t) * np.exp(-t * 85) * 0.4) * amp, pan)

def heartbeat(dur=4.0, bpm=64.0, amp=0.28):
    n = int(dur * SR); out = np.zeros(n, np.float32); step = 60.0 / bpm
    for k in range(int(dur / step)):
        for off, g in ((0.0, 1.0), (0.24, 0.65)):
            i = int((k * step + off) * SR); ln = min(int(0.18 * SR), n - i)
            if ln > 0:
                tt = np.arange(ln) / SR
                out[i:i + ln] += np.sin(2 * np.pi * (55 * np.exp(-tt * 14) + 28) * tt) * np.exp(-tt * 22) * g
    return stereo(out * amp)

def room_hum(dur, base_hz=56.0, amp=0.07):
    n = int(dur * SR); t = np.arange(n) / SR
    h = np.sin(2 * np.pi * base_hz * t) * 0.5 + np.sin(2 * np.pi * base_hz * 2 * t) * 0.22
    air = bp(rng.standard_normal((n, 2)), 110, 620) * 0.45
    return (stereo(h * 0.55) + air) * fade(n, 0.5, 0.6)[:, None] * amp

def door_creak(dur=2.6, amp=0.22):
    n = int(dur * SR); t = np.arange(n) / SR
    ph = 2 * np.pi * np.cumsum(135.0 + 45.0 * np.sin(t * 2.2) - 25.0 * (t / dur)) / SR
    s = bp(np.tanh(np.sin(ph) * 2.2) * (0.6 + 0.4 * np.sin(t * 18.0)), 180, 1400) * np.sin(np.pi * t / dur) ** 0.7
    return stereo(s * amp)

def click(amp=0.24, freq=1800.0, pan=0.0):
    n = int(0.09 * SR); t = np.arange(n) / SR
    return stereo((np.sin(2 * np.pi * freq * t) * 0.4 + bp(rng.standard_normal(n), 800, 4500)) * np.exp(-t * 95.0) * amp, pan)

def footstep(amp=0.14, pan=0.0):
    n = int(0.18 * SR); t = np.arange(n) / SR
    return stereo((lp(rng.standard_normal(n), 420) * np.exp(-t * 32.0) + bp(rng.standard_normal(n), 600, 1800) * np.exp(-t * 55.0) * 0.3) * amp, pan)

def water_bed(dur, amp=0.09):
    n = int(dur * SR); t = np.arange(n) / SR; e = fade(n, 0.8, 0.8)
    wL = bp(rng.standard_normal(n), 140, 1800) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.19 * t)) * e
    wR = bp(rng.standard_normal(n), 140, 1800) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.23 * t + 1.4)) * e
    return np.stack([wL, wR], axis=1).astype(np.float32) * amp

def rain_bed(dur, amp=0.095):
    n = int(dur * SR); e = fade(n, 0.8, 0.4)[:, None]
    return (np.stack([bp(rng.standard_normal(n), 450, 6200), bp(rng.standard_normal(n), 450, 6200)], axis=1).astype(np.float32) * 0.65 + lp(rng.standard_normal((n, 2)), 260) * 0.35) * e * amp

def shimmer(dur=4.5, freqs=(440.0, 659.25, 880.0), amp=0.09):
    n = int(dur * SR); t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 0.55) * np.minimum(1.0, t / 0.15) for f in freqs)
    return stereo(s / len(freqs) * amp)

class Bed:
    def __init__(self, dur): self.buf = np.zeros((int(dur * SR), 2), np.float32)
    def add(self, t, sig, gain=1.0):
        i = int(t * SR)
        if i >= len(self.buf) or i + len(sig) <= 0: return
        if i < 0: sig, i = sig[-i:], 0
        e = min(len(self.buf), i + len(sig)); self.buf[i:e] += sig[:e - i] * gain
    def silence(self, s0, s1):
        t = np.arange(len(self.buf)) / SR
        self.buf *= np.interp(t, [s0 - 0.04, s0 + 0.08, s1 - 0.04, s1 + 0.04], [1.0, 0.0, 0.0, 1.0])[:, None]
    def write(self, path, peak=0.85):
        mx = float(np.abs(self.buf).max())
        out = (self.buf / mx * peak) if mx > 0 else self.buf
        sf.write(path, out.astype(np.float32), SR)

def build_from_plan(plan_path, out_path):
    P = json.load(open(plan_path))
    b = Bed(float(P["duration"]))
    for c in P["scenes"]:
        a, e = float(c["start"]), float(c["end"]); d = max(0.5, e - a)
        if c["emotion"] == "shock" or (c.get("music") or {}).get("silence"):
            continue
        tags = " ".join(c.get("sfx", [])).lower()
        tr = c.get("transition_in", "").lower()
        # J-cut / sound pull-forward starts ambience 0.6s early
        amb_a = max(0.0, a - 0.6) if "pull" in tr else a
        amb_d = e - amb_a
        if "rain" in tags: b.add(amb_a, rain_bed(amb_d, 0.09))
        elif "water" in tags or "lake" in tags: b.add(amb_a, water_bed(amb_d, 0.085))
        else: b.add(amb_a, room_hum(amb_d, 52.0 if c["emotion"] in ("dread", "haunting") else 60.0, 0.065))
        if c["emotion"] in ("suspense", "dread", "haunting", "investigation", "confrontation"):
            b.add(amb_a, sub_pressure(amb_d, 38.0 if c["emotion"] in ("dread", "haunting") else 44.0, 0.05))
        if "tape" in tags or "archive" in tags: b.add(a + 0.05, tape_click(0.24))

        if "boom" in tr or "boom" in tags or "slam" in tags: b.add(a, boom(2.2, 70, 26, 0.45))
        if "whip" in tr or "whoosh" in tags: b.add(max(0.0, a - 0.12), whip_whoosh(0.32, 0.34))
        if "riser" in tags: b.add(max(0.0, e - 1.4), riser(1.4, 90, 520, 0.22))
        if "drop" in tags or "power down" in tags: b.add(a + 0.2, sub_drop(1.8, 92, 24, 0.42))
        if "door" in tags: b.add(a + 0.3, door_creak(min(2.6, d * 0.7), 0.20))
        if "metal" in tags or "haunt" in tags or c["emotion"] == "haunting": b.add(a + 0.2, bowed_metal(min(d, 5.0), 587.33, 0.10))
        if "heart" in tags: b.add(a, heartbeat(d, 66.0, 0.25))
        if "footstep" in tags or "walk" in tags or "run" in tags:
            step = 0.34 if "run" in tags else 0.68
            for k in range(int(d / step)): b.add(a + 0.2 + k * step, footstep(0.16, -0.18 if k % 2 else 0.18))
        if "click" in tags or "key" in tags or "shutter" in tags or "tick" in tags:
            for k in range(min(8, int(d / 0.6))): b.add(a + 0.3 + k * 0.55, click(0.20, 1800.0 - k * 80))
        if "chime" in tags or "bell" in tags or "shimmer" in tags: b.add(a + 0.4, shimmer(min(d, 4.0)))
    for c in P["scenes"]:
        if c["emotion"] == "shock" or (c.get("music") or {}).get("silence"):
            b.silence(float(c["start"]), float(c["end"]))
    b.write(out_path)
    print(f"wrote {out_path} ({P['duration']}s)")

if __name__ == "__main__":
    if len(sys.argv) >= 3:
        build_from_plan(sys.argv[1], sys.argv[2])
