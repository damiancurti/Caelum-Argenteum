"""Replay the 40-body comparison to save the street just before the burst."""

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_siege_capacity"))
from prepare import native as n, CONFIG
import os, zipfile, time, shutil

parser = argparse.ArgumentParser(description=__doc__)
for key in ("game", "layer", "baseline", "out"):
    parser.add_argument(key, type=Path)
args = parser.parse_args()
game, layer, base, folder = [
    v.resolve() for v in (args.game, args.layer, args.baseline, args.out)
]
if n.active_engines():
    raise RuntimeError("Wait for exclusive GZDoom use")
folder.mkdir(parents=True, exist_ok=False)
shutil.copyfile(base / "comparison.zds", folder / "in.zds")
with (
    zipfile.ZipFile(base / "diagnostic.pk3") as src,
    n.FixtureArchive(folder / "diag.pk3", "w") as z,
):
    for name in src.namelist():
        data = src.read(name)
        if name == "ZSCRIPT":
            data = (
                data.decode()
                .replace(
                    "    override void WorldTick()",
                    """    double beforeTick;
    override void WorldThingDamaged(WorldEvent e)
    {
        if (level.time>=4780 && e.Thing!=null)Console.Printf("HIT40 %d %s %d %s",level.time,e.Thing.GetClassName(),e.Damage,e.DamageSource!=null?e.DamageSource.GetClassName():'None');
    }
    override void WorldTick()""",
                )
                .replace(
                    "        Age++;",
                    """        beforeTick=MSTimeF();
        if(level.time>=4800)Console.Printf("PRE40 %d %.3f",level.time,beforeTick);
        Age++;""",
                )
                .encode()
            )
        z.writestr(name, data)
(folder / "native.ini").write_text(CONFIG)
(folder / "run.cfg").write_text(
    "wait 951; save late; wait 125; "
    + "profilethinkers -t;wait 1; " * 37
    + "wait 87; quit\n"
)
log = folder / "engine.log"
os.environ.update(
    VK_LAYER_PATH=str(layer),
    VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",
    CA_PRESENT_TRACE=str(folder / "presentation.csv"),
)
cmd = [
    str(n.ENGINE),
    "-iwad",
    str(game),
    "-file",
    str(base / "bootstrap.pk3"),
    str(folder / "diag.pk3"),
    "-noautoload",
    "-nomouse",
    "-rngseed",
    "428",
    "-window",
    "-width",
    "1280",
    "-height",
    "720",
    "-config",
    str(folder / "native.ini"),
    "-savedir",
    str(folder),
    "+logfile",
    str(log),
    "-loadgame",
    "in.zds",
    "+exec",
    str(folder / "run.cfg"),
]
n.keep_display_on()
try:
    rc = n.run_private(cmd, folder, log, time.monotonic() + 130)
finally:
    n.release_display()
if rc or not (folder / "late.zds").is_file():
    raise RuntimeError(log.read_text(errors="replace")[-520:])
print("Saved", folder / "late.zds")
