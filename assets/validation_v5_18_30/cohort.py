"""Build an optional MAP03 diagnostic overlay for manual review with a chosen roster."""

import argparse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent


def write_member(archive, name, content):
    entry = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
    entry.compress_type = ZIP_DEFLATED
    archive.writestr(entry, content)


def replace_once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Unsupported release, could not uniquely identify {anchor!r}")
    return source.replace(anchor, replacement)


def write_admissions(read, archive, attackers, defenders):
    """Keep normal reinforcement waves, ordered homes, commands, rendering, combat and AI."""
    if not 1 <= attackers <= 988 or not 1 <= defenders <= 601:
        raise ValueError(
            "MAP03 supports 1–988 active attacking bodies and 1–601 defending bodies in this fixture"
        )
    name = "caelum/world/CaelumSiegeReinforcements.zs"
    anchor = "void Admit(CaelumPortSiege port)\n    {"
    maximum = f"\n        Remaining=Min(Remaining,Max(0,{attackers - 1}-Successful));"
    write_member(archive, name, replace_once(read(name), anchor, anchor + maximum))
    name = "caelum/world/CaelumHouseResidents.zs"
    anchor = "entry.DeploymentResolved=entry.Emitted || entry.ExcludedFromDeployment"
    residents = defenders - 1
    selected = f"entry.DeploymentResolved=((i+1)*{residents}/Residents.Size()==i*{residents}/Residents.Size()) || entry.Emitted || entry.ExcludedFromDeployment"
    write_member(archive, name, replace_once(read(name), anchor, selected))


def build_cohort(game, output, attackers, defenders, start_siege=True):
    """Write the overlay. The requested counts include commander/subcaptain and exclude the player."""
    game, output = Path(game), Path(output)
    if game.resolve() == output.resolve():
        raise ValueError("Choose an overlay file separate from the released game")
    contents = BytesIO()
    with ZipFile(game) as base, ZipFile(contents, "w") as overlay:
        names = {name.lower(): name for name in base.namelist()}

        def read(name):
            return base.read(names[name.lower()]).decode("utf8").replace("\r\n", "\n")

        write_admissions(read, overlay, attackers, defenders)
        if start_siege:
            script = (HERE / "manual.zs").read_bytes()
            write_member(overlay, "ZSCRIPT", b'version "4.14.2"\n' + script)
            write_member(
                overlay,
                "MAPINFO",
                'gameinfo { AddEventHandlers="Caelum953ManualSiege" }\n',
            )
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as directory:
        candidate = Path(directory) / "cohort.pk3"
        candidate.write_bytes(contents.getvalue())
        candidate.replace(output)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--attackers", type=int, required=True)
    parser.add_argument("--defenders", type=int, required=True)
    parser.add_argument(
        "--natural-calendar",
        action="store_true",
        help="Leave the clock and player position unchanged",
    )
    args = parser.parse_args()
    build_cohort(
        args.game,
        args.output,
        args.attackers,
        args.defenders,
        not args.natural_calendar,
    )


if __name__ == "__main__":
    main()
