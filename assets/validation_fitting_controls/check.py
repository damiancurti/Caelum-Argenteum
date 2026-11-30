"""Exercise forward/backward weapon selection and the real loadout while browsing every carried category."""

import argparse
import hashlib
import json
from pathlib import Path
import re
from studio import HERE, prepare, probe, read_states, run


def case(game, out, gallery=None, baseline=False):
    gallery, sockets = prepare(game, out, gallery)
    observer = out / "observer.pk3"
    probe(
        observer,
        "FittingControlsObserver",
        (HERE / "observe.zs").read_text("utf-8-sig"),
    )
    commands = []
    labels = []

    def check(label, *actions):
        n = len(labels)
        labels.append(label)
        cmd = []
        for action in actions:
            cmd.extend(
                [
                    (
                        action
                        if action.startswith(("netevent ", "bind "))
                        else "netevent " + action
                    ),
                    "wait 14",
                ]
            )
        commands.append(cmd + [f"netevent fit_observe {n}", "wait 7"])

    sword = sockets.index((0, 0, 1))
    long_weapon = sockets.index((0, 10, 1))
    if not baseline:
        check("initial")
    check("long-set", f"outfit_select 0 {long_weapon}", "outfit_set")
    check("shield-from-long", "outfit_shield")
    if baseline:
        check("long-set-again", f"outfit_select 0 {long_weapon}", "outfit_set")
        check("helmet-from-long", "outfit_helm")
    else:
        for key in ("a", "d", "e", "h", "v", "m", "b", "c", "t", "g"):
            commands[0].insert(0, "bind " + key)
        for category in ("helm", "torso", "hands", "boots"):
            check("long-preserved-" + category, "outfit_" + category)
        check("long-family", "outfit_form 1")
        check("sword-set", f"outfit_select 0 {sword}", "outfit_set")
        for direction, name in ((1, "forward"), (-1, "reverse")):
            for n in range(1, 28):
                check(name + str(n), f"outfit_weapon {direction}")
        check("one-hand-shield", "outfit_shield")
        check("one-hand-helm", "outfit_helm")
        check("solo-only", "outfit_set")
        check("restore-set", "outfit_set")
        check("bare", "outfit_empty")
    raw = run(game, out, gallery, [observer], commands)
    by_label = dict(zip(labels, read_states(raw), strict=True))
    for n, row in enumerate(by_label.values()):
        assert row.number == n
    long = by_label["long-set"]
    assert long.combined and long.weapon_on and long.weapon == 10
    if baseline:
        for label in ("shield-from-long", "helmet-from-long"):
            item = by_label[label]
            assert not item.combined and not item.weapon_on, (label, item)
        summary = dict(
            regression="E and H each removed the greatsword and exited the displayed set."
        )
    else:
        initial = by_label["initial"]
        assert (
            initial.combined
            and initial.weapon_on
            and initial.weapon == 0
            and initial.shield_on
        )
        assert all(key > 0 for key in initial[20:24])
        assert not long.compatible and not long.shield_on
        for label, row in by_label.items():
            if label.startswith("long-preserved") or label in (
                "shield-from-long",
                "long-family",
            ):
                assert (
                    row.combined
                    and row.weapon == 10
                    and row.weapon_on
                    and not row.shield_on
                ), (label, row)
        for direction, name in ((1, "forward"), (-1, "reverse")):
            seen = []
            for n in range(1, 28):
                row = by_label[name + str(n)]
                assert (
                    row.combined and row.weapon_on and row.weapon == n * direction % 27
                ), (name, n, row)
                assert bool(row.shield_on) == bool(row.compatible), (name, n, row)
                base = by_label["sword-set"]
                assert row[8:18] == base[8:18], (name, n, row)
                seen.append(row.weapon)
            assert len(set(seen)) == 27
        one = by_label["one-hand-shield"]
        hat = by_label["one-hand-helm"]
        assert one.combined and one.weapon_on and one.weapon == 0 and one.shield_on
        assert hat.combined and hat.weapon_on and hat.weapon == 0 and hat.shield_on
        assert hat.shield == one.shield
        assert not by_label["solo-only"].combined and by_label["restore-set"].combined
        assert not by_label["bare"].weapon_on and not by_label["bare"].shield_on
        summary = dict(
            weapon_types=27,
            forward_steps=27,
            reverse_steps=27,
            inspected_loadout_controls=[
                "shield",
                "head",
                "torso",
                "hands",
                "feet",
                "body",
                "solo/set",
            ],
        )
    if not baseline:
        desired = {
            "a": "weapon -1",
            "d": "weapon 1",
            "e": "shield",
            "h": "helm",
            "v": "torso",
            "m": "hands",
            "b": "boots",
            "c": "set",
            "t": "next_tier",
            "g": "ground",
        }
        for key, command in desired.items():
            assert f'"{key}" = "netevent outfit_{command}"' in raw, (key, command)
        summary["confirmed_keyboard_bindings"] = desired
    summary["gallery_sha256"] = hashlib.sha256(gallery.read_bytes()).hexdigest()
    summary["states"] = {label: r._asdict() for label, r in by_label.items()}
    (out / "results.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf8"
    )
    print(f"{len(labels)} snapshots passed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--gallery", type=Path)
    p.add_argument("--baseline", action="store_true")
    a = p.parse_args()
    case(
        a.game.resolve(), a.out.resolve(), a.gallery and a.gallery.resolve(), a.baseline
    )
