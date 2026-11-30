"""Drive the tier key on each selected slot in a complete outfit while observing all six real model tiers."""

import argparse
import json
from pathlib import Path
from tiers import HERE
from studio import HERE as CONTROLS, prepare, probe, read_states, run


def check(game, wardrobe, out):
    wardrobe, sockets = prepare(game, out, wardrobe)
    path = out / "nav.pk3"
    probe(
        path,
        "FittingControlsObserver",
        (CONTROLS / "observe.zs").read_text("utf-8-sig"),
    )
    jobs = []
    expect = []

    def snap(command, tiers, combined=1):
        n = len(jobs)
        jobs.append(
            ["netevent " + command, "wait 14", f"netevent fit_observe {n}", "wait 7"]
        )
        expect.append((tuple(tiers), combined))

    tiers = [1] * 6
    snap("outfit_select 0 " + str(sockets.index((0, 0, 1))) + " 1", tiers, 0)
    snap("outfit_set", tiers)
    for slot, verb in enumerate(("", "shield", "helm", "torso", "hands", "boots")):
        if verb:
            snap("outfit_" + verb, tiers)
        for _ in range(3):
            tiers[slot] = tiers[slot] % 3 + 1
            snap("outfit_next_tier", tiers)
        for _ in range(1 + slot % 2):
            tiers[slot] = tiers[slot] % 3 + 1
            snap("outfit_next_tier", tiers)
    for command in (
        "outfit_ground",
        "outfit_ground",
        "outfit_form 1",
        "outfit_turn 1",
        "outfit_weapon 1",
    ):
        snap(command, tiers)
    states = read_states(run(game, out, wardrobe, [path], jobs))
    assert len(states) == len(expect)
    for i, (s, (tiers, wanted)) in enumerate(zip(states, expect)):
        actual = (
            s.weapon_tier,
            s.shield_tier,
            s.head_tier,
            s.chest_tier,
            s.hands_tier,
            s.feet_tier,
        )
        assert (s.number, s.combined, actual) == (i, wanted, tiers), (i, s, tiers)
    assert states[-5].floor and not states[-4].floor
    summary = dict(
        confirmed_steps=len(states),
        final_tiers=expect[-1][0],
        weapon=states[-1].weapon,
        methods="T advanced only the selected of six slots. The other five actual model tiers were read at each step, including after returning from floor, rotating, changing body and switching weapon.",
    )
    (out / "navigation.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf8"
    )
    print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("game", "wardrobe", "out"):
        parser.add_argument(arg, type=Path)
    a = parser.parse_args()
    check(a.game.resolve(), a.wardrobe.resolve(), a.out.resolve())
