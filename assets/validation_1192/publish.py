"""Publish local comparison plates only after the native checks finish."""

import argparse, json, os, shutil, re
from pathlib import Path

here = Path(__file__).resolve().parent
folder = here.parents[1] / "build/armory1192"
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("session", type=Path)
cli.add_argument("--destination", type=Path, required=True)
cli.add_argument("--proof", action="store_true")
args = cli.parse_args()
gallery = args.destination.resolve()
assets = gallery / "Armeria"
proof = here / "proof"
assets.mkdir(exist_ok=True, parents=True)
if args.proof:
    proof.mkdir(exist_ok=True)
source = args.session.resolve(strict=True)
text = (source / "engine.log").read_text("utf8", errors="replace")
items = json.loads((folder / "catalogue.json").read_bytes())
seen = {tuple(map(int, pair)) for pair in re.findall(r"^ARMORY (\d+) (\d+) ", text, re.M)}
assert seen == {(x["id"], tier) for x in items for tier in range(1, x["levels"] + 1)}
assert not any(s in text for s in ["Script error", "VM execution aborted", "Shader compilation failed"])
jobs = []
for row in items:
    n = row["id"]
    row.pop("paints")
    name = f"{n:02}"
    assert "Captured weapon" + name + ".png" in text
    jobs.extend(
        [
            (folder / "editable" / f"{n:03}.blend", assets / (name + ".blend")),
            (source / ("weapon" + name + ".png"), assets / (name + ".png")),
        ]
    )
    for view in ["wear", "detail", "reverse", "use"] + [f"solo{t + 1}" for t in range(row["levels"])]:
        file = f"{name}-{view}.jpg"
        jobs.append((folder / "renders" / file, assets / file))
        if args.proof and (view == "solo1" or view == "detail" or n == 3 and view == "use"):
            jobs.append((folder / "renders" / file, proof / file))
for src, dest in jobs:
    if not src.is_file() or src.stat().st_size < 1500:
        raise ValueError(src)
for src, dest in jobs:
    shutil.copyfile(src, dest)
template = (here / "gallery.html").read_text("utf8")
page = template.replace("__CATALOGUE__", json.dumps(items, ensure_ascii=False))
for link in ["Vestuario.html", "index.html"]:
    if not (gallery / link).exists():
        page = re.sub(f'<a href="{re.escape(link)}">[^<]+</a>', "", page)
(gallery / "Armeria.html").write_text(page, encoding="utf8")
relative = os.path.relpath(here / "terminal.py", gallery)
(gallery / "Armeria.cmd").write_text(
    f'@echo off\npython -B "%~dp0{relative}" --tour\nif errorlevel 1 pause\n', encoding="utf8"
)
print("Published", len(items), "entries and", len(jobs), "files at", gallery)
