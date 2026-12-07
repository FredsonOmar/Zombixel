"""Original synthetic prototype ambience. Python stdlib only; no external recordings."""
import math
import random
import struct
import wave
from pathlib import Path

RATE = 24000
OUT = Path(__file__).resolve().parent
TAU = math.tau


def save(name, samples):
    peak = max(abs(v) for v in samples)
    scale = 0.55 * 32767 / max(peak, 1e-9)
    with wave.open(str(OUT / (name + ".wav")), "wb") as f:
        f.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        f.writeframes(struct.pack("<%dh" % len(samples), *(round(v * scale) for v in samples)))


def bed(name, seconds, seed, kind):
    rng = random.Random(seed)
    n = seconds * RATE
    fade = RATE // 2
    slow = mid = fast = 0.0
    values = []
    for i in range(n + fade):
        t = i / RATE
        noise = rng.uniform(-1, 1)
        slow += 0.012 * (noise - slow)
        mid += 0.085 * (noise - mid)
        fast += 0.35 * (noise - fast)
        swell = 0.72 + 0.18 * math.sin(TAU * t / 5.7) + 0.1 * math.sin(TAU * t / 2.9)
        if kind == "wind":
            v = (slow * 2.8 + mid * 0.45) * swell
        elif kind == "leaves":
            v = (fast - mid) * (0.45 + 0.55 * swell ** 3) + 0.22 * mid
        else:
            v = (fast * 0.65 + mid * 0.5 + (noise - fast) * 0.13) * (0.85 + 0.15 * math.sin(TAU * t / 1.7))
        values.append(v)
    # Join the generated tail to the head; the last sample precedes the tail.
    for i in range(fade):
        w = 0.5 - 0.5 * math.cos(math.pi * i / (fade - 1))
        values[i] = values[n + i] * (1 - w) + values[i] * w
    save(name, values[:n])


def event(name, seed, kind):
    rng = random.Random(seed)
    seconds = 1.8 if kind == "urban" else 1.5
    n = int(RATE * seconds)
    base = rng.uniform(1600, 2600) if kind == "day" else rng.uniform(3000, 4200)
    phase = 0.0
    noise_lp = 0.0
    samples = []
    for i in range(n):
        t = i / RATE
        if kind == "urban":
            noise_lp += 0.12 * (rng.uniform(-1, 1) - noise_lp)
            v = 0.0
            for onset in (0.12, 0.48, 0.83):
                age = t - onset
                if age >= 0:
                    v += math.exp(-age * 12) * min(age * 200, 1) * (
                        0.35 * math.sin(TAU * (173 + seed % 53) * age)
                        + 0.19 * math.sin(TAU * 487 * age) + 0.7 * noise_lp)
        else:
            period = 0.32 if kind == "day" else 0.16
            local = t % period
            length = period * 0.55
            env = math.sin(math.pi * local / length) ** 2 if local < length else 0
            freq = base + (650 if kind == "day" else 100) * math.sin(TAU * local / period)
            phase += TAU * freq / RATE
            v = env * (math.sin(phase) + 0.18 * math.sin(phase * 2))
        edge = min(1.0, t / 0.035, (seconds - t) / 0.08)
        samples.append(v * edge)
    save(name, samples)


if __name__ == "__main__":
    bed("vento", 13, 41, "wind")
    bed("folhas", 17, 83, "leaves")
    bed("agua", 19, 127, "water")
    for kind in ("day", "night", "urban"):
        for i in range(3):
            event(f"{kind}_{i}", 211 + i * 37 + len(kind) * 13, kind)
