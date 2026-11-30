"""Inspect consecutive native running states and all five reach samples on each body in a mixed outfit."""

import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops
from native import Case, HERE, prepare, probe, run, image_stamp


def verify(game, fixture, out, forms):
    prepare(game, out, fixture)
    ins = out / "action.pk3"
    probe(
        ins,
        "ArmourCoverageCamera",
        (HERE / "native.zs").read_text(encoding="utf-8-sig"),
    )
    jobs = []
    cases = {}
    for form in forms:
        c = Case(form, 3, form % 4, 2, True)
        for beat in range(1, 10):
            step = [f"netevent armour_photo {c.serial}", "wait 5"] if beat == 1 else []
            if beat == 1:
                step = ["cl_run 0", "+speed", "+forward", "wait 4"] + step
            if beat == 5:
                step = ["-forward", "-speed", "wait 4"] + step
            serial = 3000 + c.serial * 9 + beat
            filename = f"f{form}-beat{beat}.png"
            jobs.append(
                step
                + [
                    f"netevent armour_beat {beat-1}",
                    "wait 10",
                    f"screenshot {filename}",
                    "wait 4",
                ]
            )
            cases[serial] = (c.serial, beat, filename)
    log = run(game, out, fixture, [ins], jobs, seconds=70 + len(jobs) * 1.6)
    observed = {
        int(line.split()[1]): list(map(int, line.split()[2:]))
        for line in log.splitlines()
        if line.startswith("ARMOUR_MOTION ")
    }
    assert set(cases) == set(observed), set(cases) - set(observed)
    for serial, (case, beat, name) in cases.items():
        shot, b, pose, sample = observed[serial]
        assert (shot, b) == (case, beat) and image_stamp(out / name) == serial
        assert (
            (sample == -1 and pose == (4, 5, 29, 30)[beat - 1])
            if beat <= 4
            else sample == beat
        )
    movements = {}
    for f in forms:
        deltas = []
        for beat in (2, 3, 4, 6, 7, 8, 9):
            with Image.open(out / f"f{f}-beat{beat-1}.png") as a, Image.open(
                out / f"f{f}-beat{beat}.png"
            ) as b:
                diff = ImageChops.difference(
                    a.convert("RGB").crop((370, 40, 1150, 805)),
                    b.convert("RGB").crop((370, 40, 1150, 805)),
                )
                deltas.append(int((np.asarray(diff).max(2) > 15).sum()))
        assert min(deltas) > 100, (f, deltas)
        movements[f] = deltas
    (out / "motion.json").write_text(
        json.dumps(
            dict(observations=len(cases), successive_changed_pixels=movements), indent=2
        )
        + "\n",
        encoding="utf8",
    )
    print(len(cases), "stamped stride and reach frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for n in ("game", "fixture", "out"):
        parser.add_argument(n, type=Path)
    parser.add_argument(
        "--forms", nargs="+", type=int, required=True, choices=range(14)
    )
    a = parser.parse_args()
    verify(a.game.resolve(), a.fixture.resolve(), a.out.resolve(), a.forms)
