"""Synthesize original armor strike cues for #1071. No sample inputs."""
import hashlib
import json
import math
import struct
import wave
from pathlib import Path

OUTPUT = Path(__file__).resolve().parents[2] / "src/sounds/caelum/handling"
RATE = 44100
# Name, resonant modes in Hz, decay in seconds, filtered noise share.
MATERIALS = (("plate", (371, 852, 1514, 2357, 4132), .089, .36),
             ("hide", (109, 195, 314), .046, .49),
             ("cloth", (86, 124), .036, .72))


def strike(modes, decay, noise):
    state = 1071
    roll = 0
    frames = bytearray()
    for i in range(int(RATE * decay * 9)):
        t = i / RATE
        state = (1664525 * state + 1013904223) & 0xffffffff
        sample = state / 2147483648 - 1
        roll += .25 * (sample - roll)
        contact = (roll + .37 * (sample - roll)) * math.exp(-t / .023)
        sound = sum(math.sin(2 * math.pi * f * t) * math.exp(-t * (1 + j * .5) / decay)
                    for j, f in enumerate(modes)) / len(modes)
        transient = .37 * math.sin(2 * math.pi * 123 * t) * math.exp(-t / .016)
        wavelet = transient + noise * contact + (1 - noise) * sound
        frames.extend(struct.pack("<h", round(wavelet * min(1, t / .0007) * 20000)))
    return frames


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True, parents=True)
    rows = []
    for name, *params in MATERIALS:
        with wave.open(str(OUTPUT / (name + ".wav")), "wb") as stream:
            stream.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
            stream.writeframes(strike(*params))
        wav = OUTPUT / (name + ".wav")
        rows.append({"path": wav.relative_to(OUTPUT.parents[2]).as_posix(),
                     "sha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
                     "bytes": wav.stat().st_size, "aliases": ["caelum/impact/" + name],
                     "credit_records": ["assets/generators/handling_foley.py"]})
    index = Path(__file__).resolve().parents[1] / "distribution/handling_audio.json"
    index.write_bytes((json.dumps({"issue": 1071, "assets": rows}, indent=2) + "\n").encode())
