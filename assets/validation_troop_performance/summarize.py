"""Summarize paired Vulkan measurements and check that the camera and game state match."""
import argparse
import csv
import gzip
import json
import re
import zipfile
from pathlib import Path
from statistics import median

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CONTROLS = ("tic", "census", "attackers", "defenders", "machines", "health",
            "sum_x", "sum_y", "camera_active", "x", "y", "z", "yaw", "pitch",
            "nearby_defenders_in_view_and_los")
METRICS = ("fps", "p95_ms", "p99_ms", "max_ms", "tics_s")



def available_checkpoints():
    folder = HERE.parents[1]/"build/city-doors-siege/perf"
    census = []
    for file in sorted(folder.rglob("*.zds")):
        with zipfile.ZipFile(file) as z, z.open("map03.map.json") as stream:
            tail = b""
            for chunk in iter(lambda: stream.read(262144), b""):
                text = tail+chunk
                found = re.search(rb'"LivingCombatants"\s*:\s*([0-9]+)\b',text)
                if found:
                    census.append(int(found.group(1)))
                    break
                tail = text[-128:]
            else:
                raise ValueError(f"No saved census in {file}")
    return {"saved_map03_states":len(census), "smallest_available_active_census":min(census),
            "distinct_saved_censuses":sorted(set(census))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--exploratory", type=Path, help="Separate measurements of the first candidate build")
    p.add_argument("--result", type=Path, default=HERE / "results.json")
    args = p.parse_args()
    runs = {}
    legacy = {}
    raw = {}
    for file in sorted(args.folder.glob("*-r*/summary.json")):
        data = json.loads(file.read_bytes())
        key = (data["release"], data["case"], data["repeat"])
        if key in runs:
            raise ValueError(f"Duplicate case {key}")
        runs[key] = data
        if data["release"] in legacy and legacy[data["release"]] != data["game_sha256"]:
            raise ValueError(f"Release hash changed in the main series: {file}")
        legacy[data["release"]] = data["game_sha256"]
        with (file.parent/"presentation.csv").open() as f:
            times = [float(r["EntryQPCms"]) for r in csv.DictReader(l for l in f if not l.startswith("#"))
                     if r["Result"] == "0"]
        # Keep the complete trace once, including warmup. Later trials also store
        # polled phase bounds. Early trials preserve measured summaries and counts.
        origin = times[0]
        raw[file.parent.name] = {"observations":data["views"], "first_present_qpc_ms":origin,
                                 "present_entry_offsets_us":[round((t-origin)*1000) for t in times]}
    if set(legacy) != {"sprites", "models"}:
        raise ValueError("Measurements from both packages are required")
    report = {"method": {"engine": "GZDoom 4.14.2, Windows 11, Ryzen 9 5950X, RTX 3070 Ti",
                         "video": "Vulkan, 1280x720, windowed on a private Windows desktop, uncapped, VSync off",
                         "host_load": "One GZDoom at a time on the shared workstation. Each window records the median of system-wide CPU samples taken every two seconds. Background scheduling and driver variation are included in the run ranges.",
                         "capture": "Successful application vkQueuePresentKHR request intervals for the measured process. Each end trimmed by 150 ms. Nearest-rank frame-time percentiles.",
                         "state": "Matched MAP03 mature saves from #953, seed 428. Census includes the player. Full siege has 988 living attacking bodies and 12 siege machines, 600 defenders and the subcaptain.",
                         "cameras": "Southern gate facing out and down. The street camera stands beside a defender facing the largest nearby visible group. Visibility count samples line of sight and horizontal cone up to 1600 units. Scenery may occlude actual pixels.",
                         "formation": "Separate lit room, 64 real CaelumPortDefender actors in eight stepped and staggered rows. Their production wardrobe is applied before suspending their AI only in this control. Sixteen actors per face, fixed native spawn frame, no reinforcements.",
                         "tails": "Medians across matched runs. Low frame counts can put p99 at the maximum. Brackets identify the observed passing and failing populations, including any runs that crossed the cutoff.",
                         "fixtures": "assets/validation_v5_18_30/checkpoint.py and measure.py matched-160 --target 160 / matched-650 --target 650"},
              "package_sha256": legacy, "engine_sha256": next(iter(runs.values()))["engine_sha256"],
              "layer_sha256": next(iter(runs.values()))["layer_sha256"], "cases": {}}
    map_hashes = {r["map03_sha256"] for r in runs.values()}
    if len(map_hashes) != 1:
        raise ValueError("The staged MAP03 geometry differs between packages")
    report["total_native_runs"] = len(runs)
    report["total_measured_windows"] = sum(len(r["views"]) for r in runs.values())
    report["total_measured_intervals"] = sum(v["frames"] for r in runs.values() for v in r["views"].values())
    report["map03_sha256"] = map_hashes.pop()
    report["historical_checkpoint_inventory"] = available_checkpoints()
    report["packaged_troop_mesh_files"] = {s:r["troop_meshes_in_package"] for (s,_,_),r in runs.items()}
    cases = ["peace", "100", "160", "400", "650", "800", "full", "formation"]
    if any(case == "60" for _,case,_ in runs):
        cases.insert(1, "60")
    for case in cases:
        keys = [r for s, c, r in runs if c == case and s == "sprites"]
        if not keys or set(keys) != {r for s, c, r in runs if c == case and s == "models"}:
            raise ValueError(f"Unmatched replicates for {case}")
        row = {"checkpoint_sha256": runs["sprites", case, keys[0]]["checkpoint_sha256"],
               "paired_repeats": len(keys), "views": {}}
        for view in runs["sprites", case, keys[0]]["views"]:
            samples = {k: [] for k in ("sprites", "models")}
            state_differences = []
            for repeat in sorted(keys):
                for s in samples:
                    run = runs[s, case, repeat]
                    if run["checkpoint_sha256"] != row["checkpoint_sha256"]:
                        raise ValueError(f"{case} checkpoint mismatch")
                    sample = run["views"][view]
                    samples[s].append(sample)
                a, b = samples["sprites"][-1], samples["models"][-1]
                for edge in ("begin", "end"):
                    diff = {c: [a[edge][c],b[edge][c]] for c in CONTROLS if a[edge][c] != b[edge][c]}
                    if diff:
                        state_differences.append({"repeat": repeat, "edge": edge, "differences": diff})
            item = {}
            for s, sample in samples.items():
                item[s] = {m: round(median([v[m] for v in sample]),3) for m in METRICS}
                item[s]["total_intervals"] = sum(v["frames"] for v in sample)
                item[s]["run_fps_range"] = [min(v["fps"] for v in sample),max(v["fps"] for v in sample)]
                item[s]["run_p95_ms_range"] = [min(v["p95_ms"] for v in sample),max(v["p95_ms"] for v in sample)]
                item[s]["run_p99_ms_range"] = [min(v["p99_ms"] for v in sample),max(v["p99_ms"] for v in sample)]
                item[s]["observed_frames_per_run"] = [v["frames"] for v in sample]
                item[s]["nearby_defenders_in_view_and_los"] = sorted({
                    int(v[e]["nearby_defenders_in_view_and_los"]) for v in sample for e in ("begin", "end")})
            item["median_run_mean_fps_change_percent"] = round(100*(item["models"]["fps"]/item["sprites"]["fps"]-1),2)
            item["state_controls_match"] = not state_differences
            if state_differences:
                item["state_differences"] = state_differences
            row["views"][view] = item
        report["cases"][case] = row
    populations = [(100,"100"),(160,"160"),(400,"400"),(650,"650"),(800,"800"),(1590,"full")]
    if "60" in report["cases"]:
        populations.insert(0, (60,"60"))
    brackets = {}
    for version in ("sprites", "models"):
        brackets[version] = {}
        for rate in (60,30):
            for kind in ("mean_fps", "p95_budget"):
                passing = []
                failing = []
                mixed = []
                for n, case in populations:
                    measured = report["cases"][case]["views"]["gate_front"][version]
                    ok = measured["fps"] >= rate if kind=="mean_fps" else measured["p95_ms"] <= 1000/rate
                    (passing if ok else failing).append(n)
                    low,high = measured["run_fps_range" if kind=="mean_fps" else "run_p95_ms_range"]
                    if (low < rate <= high if kind=="mean_fps" else low <= 1000/rate < high):
                        mixed.append(n)
                last = max(passing, default=None)
                above = [n for n in failing if last is None or n>last]
                brackets[version][f"{rate}_{kind}"] = {
                    "highest_tested_passing":last, "next_tested_failing":min(above, default=None),
                    "all_passing":passing, "all_failing":failing, "replicates_on_both_sides":mixed}
    report["observed_gate_brackets_including_player"] = brackets
    comparison = json.loads((HERE/"delivery-comparison.json").read_bytes())
    if comparison["source_sha256"] == legacy["models"]:
        report["delivered_release"] = {
            "game_sha256":comparison["target_sha256"], "measured_sha256":comparison["source_sha256"],
            "entries_per_archive":comparison["target_entries"],
            "different_members":comparison["changed_zip_entries"],
            "matching_selected_members":len(comparison["equal_selected_files"]),
            "evidence":"delivery-comparison.json"}
    if args.exploratory:
        pilot = {}
        for f in sorted(args.exploratory.glob("*-r1/summary.json")):
            data = json.loads(f.read_bytes())
            pilot[f.parent.name] = {"game_sha256":data["game_sha256"],
                                    "views":{k:{m:v[m] for m in (*METRICS, "frames")}
                                             for k,v in data["views"].items()}}
        report["first_candidate_separate_series"] = {
            "scope": "Initial package and timing pass. The definitive medians above use matched runs of the final candidate.",
            "runs": pilot}
    args.result.write_bytes((json.dumps(report, indent=2) + "\n").encode())
    # Identical crops of the native screenshots keep all eight ranks visible.
    sheet = Image.new("RGB",(1000,478),(28,29,31))
    label = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",21)
    except OSError:
        font = ImageFont.load_default(size=21)
    for i,(stage,caption) in enumerate((("sprites","5.18.45  ?  Sprites"),("models","5.18.46  ?  3D models"))):
        sample = sorted(args.folder.glob(f"{stage}-formation-r*/formation.png"))[0]
        with Image.open(sample) as screenshot:
            sheet.paste(screenshot.convert("RGB").crop((390,130,890,570)),(500*i,38))
        label.text((500*i+12,4),caption,font=font,fill=(244,244,239))
    sheet.save(args.result.parent/"formation.jpg",quality=88)
    with (args.result.parent/"paired-runs.json.gz").open("wb") as dest:
        dest.write(gzip.compress((json.dumps(raw, sort_keys=True,separators=(",", ":")) + "\n").encode(),mtime=0))


if __name__ == "__main__":
    main()
