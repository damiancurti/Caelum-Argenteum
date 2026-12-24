"""Re-cut the 15 private Suno masters or verify the shipped cuts without them."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import wave

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/source/audio/regional_1119"
CATALOGUE = SOURCE / "catalogue.json"
RUNTIME = ROOT / "src"
CREDIT = "licenses/REGIONAL_AUDIO_1119.txt"
HEADER = "// #1119 Regional voices"
END = "// End #1119"
RATE = 48000


def excerpt(wav, start, end):
    import numpy as np
    a, b = round(start * RATE), round(end * RATE)
    if wav.getparams()[:3] != (2, 2, RATE) or not 0 <= a < b <= wav.getnframes():
        raise ValueError("Invalid source format or range")
    wav.setpos(a)
    samples = np.frombuffer(wav.readframes(b-a), "<i2").reshape(-1, 2).mean(axis=1)
    samples -= samples.mean()
    peak = abs(samples).max()
    if peak < 1:
        raise ValueError("Empty excerpt")
    gain = min(16384 / peak, 3277 / np.sqrt(np.mean(samples ** 2)))
    samples *= gain
    samples[:240] *= np.linspace(0, 1, 240)
    samples[-960:] *= np.linspace(1, 0, 960)
    data = io.BytesIO()
    with wave.open(data, "wb") as dest:
        dest.setparams((1, 2, RATE, 0, "NONE", "PCM"))
        dest.writeframes(np.rint(samples).astype("<i2").tobytes())
    return data.getvalue()


def process(masters, write):
    assets = []
    lines = [HEADER]
    profiles = json.loads((SOURCE / "selection.json").read_bytes())
    for profile in profiles:
        key = profile["key"]
        source = None
        if masters:
            path = masters / profile["file"]
            if hashlib.sha256(path.read_bytes()).hexdigest() != profile["source_sha256"]:
                raise ValueError("Unexpected master " + path.name)
            source = wave.open(str(path), "rb")
        base = "caelum/regional/" + key + "/"
        for group, spans in profile["takes_seconds"].items():
            aliases = []
            for take, (start, end) in enumerate(spans, 1):
                slug = group if len(spans) == 1 else f"{group}_{take}"
                alias = base + slug
                member = "sounds/" + alias + ".wav"
                path = RUNTIME / member
                data = excerpt(source, start, end) if source else path.read_bytes()
                if write:
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(data)
                elif data != path.read_bytes():
                    raise ValueError("Cut changed " + member)
                with wave.open(io.BytesIO(data), "rb") as clip:
                    if clip.getparams()[:3] != (1, 2, RATE) or clip.getnframes() != round((end-start)*RATE):
                        raise ValueError("Bad runtime audio " + member)
                assets.append(dict(path=member, sha256=hashlib.sha256(data).hexdigest(),
                                   bytes=len(data), aliases=[alias], credit_records=[CREDIT],
                                   profile=key, group=group, source_seconds=[start, end]))
                aliases.append(alias)
                lines.append(f'{alias} = "{member}"')
            if len(aliases) > 1:
                lines.append("$random " + base + group + " { " + " ".join(aliases) + " }")
        lines.append(f"$random {base}rest {{ {base}idle {base}watch }}")
        if source:
            source.close()
    lines.append(END)
    if len({a["sha256"] for a in assets}) != len(assets):
        raise ValueError("Duplicate cut")
    expected = {"issue":1119, "source":"assets/source/audio/regional_1119/selection.json",
                "editing":"Mono PCM 48 kHz. Original excerpts, DC removal, gain cap and fades.", "assets":assets}
    text = (RUNTIME / "SNDINFO").read_text(encoding="utf8")
    block = "\n".join(lines)
    if write:
        CATALOGUE.write_text(json.dumps(expected, indent=2)+"\n", encoding="utf8", newline="\n")
        if HEADER in text:
            text = text[:text.index(HEADER)] + block + text[text.index(END)+len(END):]
        else:
            text = text.rstrip() + "\n\n" + block + "\n"
        (RUNTIME / "SNDINFO").write_text(text, encoding="utf8", newline="\n")
    if block not in text or json.loads(CATALOGUE.read_bytes()) != expected:
        raise ValueError("Stale regional audio catalogue or SNDINFO")
    print(f"Verified {len(assets)} edits from {len(profiles)} profiles")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--masters", type=Path, help="Folder containing the original WAV files")
    cli.add_argument("--write", action="store_true", help="Regenerate the edits and catalogue")
    args = cli.parse_args()
    if args.write and not args.masters:
        cli.error("Regeneration requires the original recordings")
    process(args.masters, args.write)
