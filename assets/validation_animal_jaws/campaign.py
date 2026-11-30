"""Sample the actual campaign actors' idle sprites and reload an indefinite horse saved in .46."""
import argparse
from hashlib import sha256
from itertools import groupby
import json
from pathlib import Path
import re
import shutil
import sys
import time
from zipfile import ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "assets/validation_urban_door_visibility"))
from check_street_views import run_private

ENGINE = Path("C:/Program Files (x86)/GZDoom/gzdoom.exe")
REGISTRATIONS = {
    "horse": ("caelum/data/transport_vehicles.modeldef", "CHRS", "AC", (0, 2), "models/caelum/vehicles/riding_horse.md3"),
    "bull": ("MODELDEF", "B300", "AK", (0, 10), "models/caelum/bull/bull.md3"),
    "rat": ("caelum/data/native_creatures.modeldef", "RJAW", "AC", (0, 2), "models/caelum/creatures/rat/rat_idle_jaw.md3")
}


def digest(path):
    with path.open("rb") as stream:
        h = sha256()
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(chunk)
        return h.hexdigest()


def play(game, folder, observer, entry, commands):
    folder.mkdir(parents=True, exist_ok=True)
    ini = folder / "silent.ini"
    ini.write_text("[GlobalSettings]\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_fullscreen=false\n"
                   "i_pauseinbackground=false\nvid_activeinbackground=true\n", encoding="ascii")
    cfg = folder / "commands.cfg"
    cfg.write_text("; ".join(commands + ["quit"]), encoding="ascii")
    log = folder / "engine.log"
    args = [str(ENGINE), "-noautoload", "-nosound", "-iwad", str(game), "-file", str(observer),
            "-config", str(ini), "-savedir", str(folder), "-shotdir", str(folder), "-rngseed", "428", "-window", "-width", "640",
            "-height", "480", "+logfile", str(log), "+sv_cheats", "1", "+r_models", "1", "+ca_bull_3d", "1",
            *entry, "+exec", str(cfg)]
    status = run_private(args, folder, log, time.monotonic() + 100)
    text = log.read_text(encoding="utf8", errors="replace") if log.is_file() else ""
    if status or "Vulkan device" not in text or "Execution could not continue" in text:
        raise RuntimeError(f"GZDoom exit {status}: {log}\n{text[-2300:]}")
    return text


def samples(log, mode, expected):
    pattern = rf"RIG988_SAMPLE {mode} (\d+) (\d+) (-?\d+) (\d+) (\d+) (\d+)"
    rows = [tuple(map(int, row)) for row in re.findall(pattern, log)]
    if not rows:
        raise ValueError(f"Missing sample for actor {mode}")
    assert all((bound, living, idle) == (1, 1, 1) for _, _, _, bound, living, idle in rows), (mode, rows[:5], rows[-5:])
    assert all(b[0] == a[0] + 1 for a, b in zip(rows, rows[1:])), (mode, rows)
    sequence = [frame for frame, _ in groupby(row[1] for row in rows)]
    assert sorted(set(sequence)) == list(expected), (mode, sequence)
    if len(expected) > 1:
        assert len(sequence) >= len(expected) + 1 and all(
            (a + 1) % len(expected) == b for a, b in zip(sequence, sequence[1:])), (mode, sequence)
    return {"sampled_tics": len(rows), "frame_transitions": "".join(chr(65 + i) for i in sequence),
            "minimum_state_tics": min(row[2] for row in rows), "maximum_state_tics": max(row[2] for row in rows),
            "living_visible_at_rest_every_sample": True}


def boarding(log):
    match = re.search(r"RIG988_MOUNT (\w+) (\d+) (\d+) (\S+) (\S+) (\S+) (\S+) (\S+)", log)
    assert match and match.groups()[:4] == ("MAP03", "1", "2", "0.40") and "RIG988_BOARD 1" in log, log[-600:]
    return {"map": match[1], "number_of_mounts": 1, "collision_parts": 2, "scale": .4,
            "position": [float(match[i]) for i in (5, 6, 7)], "yaw": float(match[8]), "boarding": True}


def mounted_view(game, folder, observer, save, result_path):
    folder.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(save, folder / save.name)
    camera = folder / "mouth-camera.pk3"
    with ZipFile(camera, "w") as archive:
        archive.writestr(ZipInfo("ZSCRIPT"), 'version "4.14.2"\n' + (HERE / "mounted-view.zs").read_text(encoding="utf8"))
        archive.writestr(ZipInfo("MAPINFO"), 'gameinfo { AddEventHandlers = "RestoredHorseView" }')
    commands = ["wait 22", "r_drawplayersprites 0", "screenblocks 12", "crosshair 0", "con_notifytime 0", "netevent rig988_profile", "wait 4"]
    shots = [f"jaw-{i:02d}.png" for i in range(52)]
    for shot in shots:
        commands.extend([f"screenshot {shot}", "wait 5"])
    commands += ["wait 6"]
    log = play(game, folder, observer, ["-file", str(camera), "-loadgame", save.name], commands)
    return mount_sheet(folder, shots, log, result_path)


def mount_sheet(folder, shots, log, result_path):
    from PIL import Image, ImageDraw, ImageFont

    marker = re.search(r"RIG988_PROFILE MAP03 (\S+) (\S+) (\S+)", log)
    assert marker, log[-500:]
    pictures = {}
    for shot in shots:
        with Image.open(folder / shot) as raw:
            image = raw.convert("RGB")
        red, green, blue = image.getpixel((3, 5))
        if red < 180 or blue < 180 or green > 55:
            continue
        code = sum((image.getpixel((12+8*bit, 5))[0] > 125) << bit for bit in range(8)) - 1
        frame, elapsed = divmod(code, 16)
        if frame in (0, 2) and (frame not in pictures or elapsed < pictures[frame][0]):
            pictures[frame] = (elapsed, shot, image)
    assert set(pictures) == {0, 2} and max(p[0] for p in pictures.values()) <= 3, {k:v[:2] for k,v in pictures.items()}
    sheet = Image.new("RGB", (960, 310), (26, 30, 29))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", 16)
    except OSError:
        font = ImageFont.load_default()
    for c, (frame, label) in enumerate(((0, "CHRS A / closed"), (2, "CHRS C / open"))):
        elapsed, shot, image = pictures[frame]
        w, h = image.size
        cw = round(w * .43)
        ch = round(cw * 281 / 480)
        x, y = round(w * .49 - cw/2), round(h * .45 - ch/2)
        image = image.crop((x, y, x+cw, y+ch))
        sheet.paste(image.resize((480, 281), Image.Resampling.LANCZOS), (480*c, 29))
        draw.text((480*c+8, 3), label, font=font, fill="white")
    preview = result_path.with_name("restored-mount.jpg")
    sheet.save(preview, quality=91)
    return {"view": "Fixed profile of the untouched horse after loading the .46 save",
            "camera_xyz": [float(v) for v in marker.groups()], "image": preview.name,
            "target_state_stamped_on_native_frame": {chr(65+k): {"elapsed_tics_in_state": v[0],
                "screenshot_sha256": digest(folder / v[1])} for k, v in sorted(pictures.items())}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--result", type=Path)
    parser.add_argument("--reload-view-only", action="store_true", help="Reuse this run's verified previous-version save and JSON")
    args = parser.parse_args()
    previous, game, out = (p.resolve() for p in (args.previous, args.game, args.out))
    out.mkdir(parents=True, exist_ok=True)
    probe = out / "campaign-probe.pk3"
    with ZipFile(probe, "w") as z:
        z.writestr(ZipInfo("ZSCRIPT"), 'version "4.14.2"\n' + (HERE / "campaign.zs").read_text(encoding="utf8"))
        z.writestr(ZipInfo("MAPINFO"), 'gameinfo { AddEventHandlers = "CampaignJawProbe" }')
    original = out / "previous"
    path = args.result or out / "campaign-rigs.json"
    if args.reload_view_only:
        data = json.loads(path.read_text(encoding="utf8"))
        save = original / "legacy-horse.zds"
        assert digest(save) == data["historical_mount"]["save_sha256"] and digest(game) == data["candidate_sha256"]
        data["historical_mount"]["native_view"] = mounted_view(game, out / "mounted-view", probe, save, path)
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf8")
        return

    oldlog = play(previous, original, probe, ["+map", "MAP03"], [
        "wait 80", "netevent rig988_start 1", "wait 38", "netevent rig988_board",
        "wait 5", "netevent rig988_stop", "wait 2", "save legacy-horse", "wait 30"])
    old = samples(oldlog, 1, range(1))
    assert old["minimum_state_tics"] == old["maximum_state_tics"] == -1
    prior_mount = boarding(oldlog)
    save = original / "legacy-horse.zds"
    reload_dir = out / "reload"
    reload_dir.mkdir(exist_ok=True)
    shutil.copyfile(save, reload_dir / save.name)
    loaded = play(game, reload_dir, probe, ["-loadgame", save.name], [
        "wait 15", "netevent rig988_start 1", "wait 92", "netevent rig988_board",
        "wait 5", "netevent rig988_stop", "wait 2"])
    restored_mount = boarding(loaded)
    assert restored_mount == prior_mount, (restored_mount, prior_mount)
    horse = samples(loaded, 1, range(4))
    city = play(game, out / "campaign", probe, ["+map", "MAP03"], [
        "wait 80", "notarget", "netevent rig988_start 1", "wait 93",
        "netevent rig988_start 2", "wait 178", "netevent rig988_start 3",
        "wait 112", "netevent rig988_stop", "wait 2"])
    live = {n: samples(city, i, range(f)) for i, (n, f) in enumerate((("horse", 4), ("bull", 20), ("rat", 4)), 1)}
    with ZipFile(game) as release:
        for key, (source, bank, letters, frames, model) in REGISTRATIONS.items():
            text = release.read(source).decode("utf8")
            for letter, frame in zip(letters, frames):
                assert re.search(rf"FrameIndex\s+{bank}\s+{letter}\s+0\s+{frame}\b", text)
            live[key].update(sprite_bank=bank, closed=letters[0], maximum_open=letters[1],
                             model_sha256=sha256(release.read(model)).hexdigest())
    result = {"engine": "GZDoom 4.14.2, Windows 11, Vulkan, muted, inactive desktop",
              "source": previous.parent.name, "source_sha256": digest(previous),
              "candidate": game.parent.name, "candidate_sha256": digest(game), "map": "MAP03",
              "method": "The city supplies the horse. The observer spawns one production bull, then one production rat in its place. No actor state is assigned. The observer checks the rendered bank and game state at each simulation tic.",
              "fresh_campaign": live, "historical_mount": {"saved_on_previous": old, "original_mount": prior_mount,
              "loaded_on_candidate": horse, "restored_mount": restored_mount, "save_sha256": digest(save)}}
    result["historical_mount"]["native_view"] = mounted_view(game, out / "mounted-view", probe, save, path)
    path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(path)


if __name__ == "__main__":
    main()
