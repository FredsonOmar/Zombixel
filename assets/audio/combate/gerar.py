"""Deterministic original stylized game effects, no external recordings."""
import math, random, struct, wave
from pathlib import Path

RATE = 24000
DURATIONS = {"disparo": 0.42, "golpe": 0.24, "impacto": 0.22, "recarga": 0.36, "infectado": 0.85, "ataque_infectado": 0.48}
def generate():
    for index, (kind, duration) in enumerate(DURATIONS.items()):
        for variant in range(3):
            rng = random.Random(9300 + index * 31 + variant)
            f = rng.uniform(58, 93)
            phase = 0.0
            low = 0.0
            values = []
            for i in range(int(RATE * duration)):
                t = i / RATE
                noise = rng.uniform(-1, 1)
                low += 0.08 * (noise - low)
                if kind == "disparo":
                    value = noise * math.exp(-t * 52) + 0.7 * math.sin(2 * math.pi * f * t) * math.exp(-t * 25) + 0.25 * low * math.exp(-t * 9)
                elif kind == "golpe":
                    value = (noise - low) * math.sin(math.pi * t / duration) ** 3 * 0.6
                elif kind == "impacto":
                    value = (0.8 * low + 0.6 * math.sin(2 * math.pi * f * t)) * math.exp(-t * 32) + 0.25 * noise * math.exp(-t * 70)
                elif kind == "recarga":
                    value = sum((noise * 0.6 + math.sin(2 * math.pi * 1100 * t) * 0.4) * math.exp(-(t - click) * 100) for click in (0.02, 0.13, 0.28) if t >= click)
                else:
                    phase += 2 * math.pi * f * (1 + 0.16 * math.sin(2 * math.pi * 3 * t) - 0.24 * t / duration) / RATE
                    envelope = math.sin(math.pi * t / duration) ** 1.4
                    value = envelope * (0.5 * math.sin(phase) + 0.25 * math.sin(phase * 2.01) + 0.16 * math.sin(phase * 3.02) + 0.65 * low)
                values.append(value * min(1, t / 0.002) * min(1, (duration - t) / 0.02))
            scale = 0.78 / max(abs(v) for v in values)
            with wave.open(str(Path(__file__).parent / f"{kind}_{variant}.wav"), "wb") as out:
                out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
                out.writeframes(struct.pack("<" + "h" * len(values), *(round(v * scale * 32767) for v in values)))
if __name__ == "__main__":
    generate()
