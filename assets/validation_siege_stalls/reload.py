"""Reload the second 500-body save. Probe forced paths in a separate session."""

import argparse
from pathlib import Path
import shutil
import sys
import time
import zipfile

from schedule import phases

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "assets/validation_siege_capacity"))
from prepare import CONFIG, native

PROBE = """
    static void NPCStep(CaelumCombatActor npc,bool force=false)
    {
        let pop=CaelumPopulationState.Get();
        let world=CaelumThermalWorld.Get();
        let state=npc.ThermalState;
        if(pop==null || pop.Diagnostic1040>=3 || force || world==null || world.ReferenceClock==null
            || world.ReferenceWeather==null || state==null || !state.RuntimeReady || state.Coefficients!=null
            || state.NextUpdateTic<=level.maptime || state.NextUpdateTic>=level.maptime+TICRATE)
        { Original1040(npc,force);return; }
        int test=pop.Diagnostic1040++;
        int due=state.NextUpdateTic;
        int previous=state.LastRealTic;
        bool surfaces=world.HasThermalSurfaces;
        if(test==2)world.HasThermalSurfaces=true;
        Original1040(npc,test==1);
        world.HasThermalSurfaces=surfaces;
        bool ok=test==0 ? state.NextUpdateTic==due && state.LastRealTic==previous
            : state.LastRealTic==level.maptime && state.NextUpdateTic==level.maptime+TICRATE;
        Console.Printf("RELOAD40 %d %d %d %d %d",test,level.maptime,due,state.NextUpdateTic,ok);
    }

    static void Original1040(CaelumCombatActor npc,bool force=false)
"""


def verify(game, base, session, out, probe):
    if native.active_engines():
        raise RuntimeError("Wait for exclusive GZDoom use")
    out.mkdir(parents=True, exist_ok=False)
    old = session / "advanced.zds"
    shutil.copyfile(old, out / "in.zds")
    diag = out / "diag.pk3"
    if probe:
        with (
            zipfile.ZipFile(game) as src,
            zipfile.ZipFile(session / "diag.pk3") as overlay,
            native.FixtureArchive(diag, "w") as target,
        ):
            for key in overlay.namelist():
                target.writestr(key, overlay.read(key))
            path = "caelum/survival/CaelumThermalRuntime.zs"
            marker = "    static void NPCStep(CaelumCombatActor npc,bool force=false)"
            text = src.read(path).decode("utf8")
            if text.count(marker) != 1 or path in overlay.namelist():
                raise ValueError("Unexpected thermal source")
            target.writestr(path, text.replace(marker, PROBE))
    else:
        shutil.copyfile(session / "diag.pk3", diag)
    (out / "native.ini").write_text(CONFIG)
    (out / "run.cfg").write_text(
        "wait 90; quit\n" if probe else "wait 90; save continued; wait 18; quit\n"
    )
    log = out / "engine.log"
    cmd = [
        str(native.ENGINE),
        "-iwad",
        str(game),
        "-file",
        str(base / "bootstrap.pk3"),
        str(diag),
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
        str(out / "native.ini"),
        "-savedir",
        str(out),
        "+logfile",
        str(log),
        "-loadgame",
        "in.zds",
        "+exec",
        str(out / "run.cfg"),
    ]
    rc = native.run_private(cmd, out, log, time.monotonic() + 100)
    text = log.read_text(errors="replace")
    if rc or "VM execution aborted" in text:
        raise RuntimeError(text[-700:])
    if probe:
        rows = [
            line.split() for line in text.splitlines() if line.startswith("RELOAD40 ")
        ]
        if [r[1] for r in rows] != ["0", "1", "2"] or any(r[-1] != "1" for r in rows):
            raise ValueError(rows)
        print(rows)
    else:
        a, b = phases(old), phases(out / "continued.zds")
        if a["phase_counts"] != b["phase_counts"] or b["maptime"] <= a["maptime"]:
            raise ValueError((a, b))
        print("Continued", a["maptime"], b["maptime"], "unchanged phases")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("game", "base", "session", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    for probe in (False, True):
        verify(
            args.game.resolve(),
            args.base.resolve(),
            args.session.resolve(),
            args.output.resolve() / ("probe" if probe else "ordinary"),
            probe,
        )
