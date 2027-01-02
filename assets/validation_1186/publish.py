"""Publish the verified local rehearsal and the station-by-station review."""

from pathlib import Path
import argparse, csv, json, os, re, shutil
from PIL import Image, ImageChops
from wardrobe import OUTFITS, PIECES, SLOTS, UPDATED

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / "build/atelier1186"


def verify_session(session, rows):
    log = (session / "engine.log").read_text("utf8", errors="replace")
    expected = {(r["id"] - 1, n) for r in rows for n in range(len(r["clips"]))}
    actual = {
        (int(i), int(j)) for i, j, f in re.findall(r"CA1186 VIEW (\d+) (\d+) \d+ (\d+)", log) if int(f) > 0
    }
    assert not expected - actual, sorted(expected - actual)[:10]
    last = None
    captures = set()
    for line in log.splitlines():
        if line.startswith("CA1186 VIEW "):
            last = list(map(int, line.split()[2:5]))
        if line.startswith("Captured "):
            file = line.split()[1]
            item = re.match(r"(pose|strike)(\d+)(?:-(\d+))?\.png$", file)
            if not item:
                continue
            target = [int(item[2]) - 1, 0 if item[1] == "pose" else 3, int(item[3] or 0)]
            if last != target:
                raise RuntimeError(f"{file} preceded {target}, last pose {last}")
            captures.add(file)
    assert len(captures) == len(rows) * 3
    for r in rows:
        n = r["id"]

        def center(phase):
            with Image.open(session / f"strike{n:03}-{phase}.png") as image:
                w, h = image.size
                return image.convert("RGB").crop((w // 6, h // 8, w * 5 // 6, h * 7 // 8))

        assert ImageChops.difference(center(0), center(8)).getbbox(), n
    return sorted(captures)


def garments(target, rows):
    """Publish all four fitted views of each set and a cover comparison."""
    details = target / "Vestuario"
    details.mkdir(exist_ok=True)
    for i in [33, *OUTFITS]:
        for mode in ["rear", "cover"] if i == 33 else ["rear", "bodypiece", "head", "hands", "feet"]:
            name = f"{i:03}.jpg"
            image = OUT / mode / name
            with Image.open(image) as im:
                im.verify()
            shutil.copyfile(image, details / (mode + "-" + name))
    shutil.copyfile(HERE.parent / "branding/github_banner.png", details / "Portada.png")
    shutil.copyfile(HERE / "proof/previous-033.jpg", details / "Anterior.jpg")
    stamps = [dict(id=i, **spec) for i, spec in OUTFITS.items()]
    assert all(rows[r["id"] - 1]["name"] == r["name"] for r in stamps)
    assert {p["slot"] for p in PIECES} == set(SLOTS)
    page = (
        (HERE / "wardrobe.html")
        .read_text("utf8")
        .replace("__LOOKS__", json.dumps(stamps, ensure_ascii=False))
        .replace("__ITEMS__", json.dumps(PIECES, ensure_ascii=False))
    )
    cast = [dict(id=i, name=rows[i - 1]["name"]) for i in UPDATED if i not in OUTFITS]
    page = page.replace("__CAST_DRESS__", json.dumps(cast, ensure_ascii=False))
    (target / "Vestuario.html").write_text(page, "utf8")
    (target / "Vestuario.cmd").write_text('@echo off\ncall "%~dp0Elenco.cmd" --wardrobe %*\n', "ascii")


def gallery(target, rows):
    target.mkdir(parents=True, exist_ok=True)
    portraits = target / "Estudio"
    portraits.mkdir(exist_ok=True)
    (target / "Blender").mkdir(exist_ok=True)
    with open(HERE / "evidence.tsv", encoding="utf8") as f:
        evidence = list(csv.DictReader(f, delimiter="\t"))
    for r, item in zip(rows, evidence, strict=True):
        assert int(item["station"]) == r["id"]
        for key in ["moving", "held", "samples", "joints", "triangles"]:
            r[key] = int(item[key])
        if r["id"] == r["base"]:
            name = f"{r['id']:03}.jpg"
            src = OUT / "portraits" / name
            with Image.open(src) as im:
                im.verify()
            shutil.copyfile(src, portraits / name)
            if r["detail"]:
                for mode, folder in [("faces", "Caras"), ("profiles", "Perfiles")]:
                    (target / folder).mkdir(exist_ok=True)
                    image = OUT / mode / name
                    with Image.open(image) as im:
                        im.verify()
                    shutil.copyfile(image, target / folder / name)
            scene = OUT / "editable" / f"{r['id']:03}.blend"
            shutil.copyfile(scene, target / "Blender" / scene.name)
    html = (HERE / "gallery.html").read_text("utf8").replace("__CAST__", json.dumps(rows, ensure_ascii=False))
    previous = target.parent / "Elenco" / "Revisión"
    before = all((previous / f"{i:03}.png").is_file() for i in range(1, 108))
    opening = (target.parent / "Ensayo" / "index.html").is_file()
    html = html.replace("__BEFORE__", json.dumps(before)).replace("__OPENING__", json.dumps(opening))
    (target / "index.html").write_text(html, "utf8")
    shutil.copyfile(HERE / "evidence.tsv", target / "Movimientos.tsv")
    entries = [
        {key: r[key] for key in ("id", "name", "fauna")} for r in rows if r["detail"] and r["id"] == r["base"]
    ]
    assert sum(row["fauna"] for row in entries) == 32
    page = (
        (HERE / "fauna.html").read_text("utf8").replace("__FAUNA__", json.dumps(entries, ensure_ascii=False))
    )
    (target / "Fauna.html").write_text(page, "utf8")
    (target / "Fauna.cmd").write_text('@echo off\ncall "%~dp0Elenco.cmd" --fauna %*\n', "ascii")
    garments(target, rows)
    entry = os.path.relpath(HERE / "terminal.py", target)
    (target / "Elenco.cmd").write_text(
        f'@echo off\npython -B "%~dp0{entry}" %*\nif errorlevel 1 pause\n', "ascii"
    )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("session", type=Path)
    cli.add_argument("--destination", type=Path, default=OUT / "Elenco")
    cli.add_argument(
        "--repeat",
        type=Path,
        action="append",
        default=[],
        help="Replace stations from a verified retest, in order",
    )
    args = cli.parse_args()
    rows = json.loads((OUT / "cast.json").read_bytes())
    captures = verify_session(args.session, rows)
    target = args.destination.resolve()
    gallery(target, rows)
    (target / "Motor").mkdir(exist_ok=True)
    for f in captures:
        shutil.copyfile(args.session / f, target / "Motor" / f)
    for session in args.repeat:
        ids = {int(p.stem[4:]) for p in session.glob("pose*.png")}
        assert ids and ids.issubset({row["id"] for row in rows})
        subset = [row for row in rows if row["id"] in ids]
        for f in verify_session(session, subset):
            shutil.copyfile(session / f, target / "Motor" / f)
    print(len(captures), "native views and", len(rows), "entries in", target)


if __name__ == "__main__":
    main()
