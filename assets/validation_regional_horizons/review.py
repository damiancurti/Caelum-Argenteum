"""Create an isolated manual horizon comparison profile for GZDoom 4.14.2."""
from pathlib import Path
from zipfile import ZipFile, ZipInfo


def prepare(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    with ZipFile(out / "horizons.pk3", "w") as archive:
        archive.writestr(ZipInfo("ZSCRIPT"), Path(__file__).with_name("probe.zs").read_bytes())
        archive.writestr(ZipInfo("MAPINFO"), 'GameInfo { AddEventHandlers="HorizonQA" }\n')
    (out / "review.ini").write_text(
        "[GlobalSettings]\nsnd_mastervolume=0.05\ni_soundinbackground=true\n"
        "vid_fullscreen=false\nvid_preferbackend=1\ni_pauseinbackground=false\n"
        "vid_activeinbackground=true\nvid_lowerinbackground=false\nvid_maxfps=60\n"
        "language=es\nr_models=true\n", encoding="ascii")
    lines = ["vid_maxfps 60", "crosshair 0", "con_notifytime 0"]
    lines.extend(f'bind {n} "netevent qa_weather {n}"' for n in range(9))
    for key, sheet in zip(("f1", "f2", "f3", "f4", "f5"), (5, 27, 50, 51, 52)):
        lines.append(f'bind {key} "map CAAT{sheet:02}"')
    (out / "review.cfg").write_text("\n".join(lines)+"\n", encoding="ascii")
