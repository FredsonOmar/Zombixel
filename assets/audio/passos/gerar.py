"""Original deterministic synthetic footstep samples; Python stdlib only."""
import math, random, struct, wave
from pathlib import Path

RATE = 24000
SURFACES = {
    "terra": (0.18, 0.60, 0.15, 75),
    "grama": (0.24, 0.25, 0.65, 85),
    "asfalto": (0.13, 0.65, 0.35, 115),
    "concreto": (0.14, 0.85, 0.16, 145),
    "madeira": (0.19, 0.85, 0.12, 185),
    "agua": (0.29, 0.20, 0.75, 100),
    "metal": (0.20, 0.65, 0.10, 310),
}
def generate():
    for index, (name, (duration, impact, texture, frequency)) in enumerate(SURFACES.items()):
        for variant in range(3):
            rng = random.Random(7100 + index * 17 + variant)
            f = frequency * rng.uniform(0.88, 1.12)
            samples = []
            low = 0.0
            for i in range(int(RATE * duration)):
                t = i / RATE
                noise = rng.uniform(-1, 1)
                low += 0.12 * (noise - low)
                attack = min(1.0, t / 0.003)
                tail = min(1.0, (duration - t) / 0.015)
                thud = math.sin(2 * math.pi * f * t) * math.exp(-t * 42)
                grit = (noise - low * 0.7) * math.exp(-t * (16 if name in ("grama", "agua") else 36))
                ring = 0.0
                if name in ("madeira", "metal"):
                    ring = 0.22 * math.sin(2 * math.pi * f * 2.71 * t) * math.exp(-t * 24)
                if name == "agua":
                    grit *= 0.55 + 0.45 * math.sin(2 * math.pi * 43 * t) ** 2
                value = attack * tail * (impact * thud + texture * grit + ring)
                samples.append(value)
            scale = 0.72 / max(abs(v) for v in samples)
            with wave.open(str(Path(__file__).parent / f"{name}_{variant}.wav"), "wb") as out:
                out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                out.writeframes(struct.pack("<" + "h" * len(samples), *(round(v * scale * 32767) for v in samples)))
if __name__ == "__main__":
    generate()
