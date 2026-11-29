"""Summarize native siege repetitions. Medians across runs preserve individual frame tails."""
import argparse
import json
from pathlib import Path
from statistics import median

VIEWS = {
    "peace_south": "Peaceful southern gate",
    "deployment": "Deployment",
    "front_south": "Southern gate",
    "ground_south": "Ground at southern gate",
    "far_south": "Distant southern gate",
    "front_east": "Eastern gate",
    "front_west": "Western gate"
}


def summarize(data):
    summary={}
    for size in ("1280x720","1920x1080"):
        runs=[data["runs"][f"{size}-r{i}"] for i in (1,2,3)]
        rows={}
        for view in VIEWS:
            measurements=[trial[view] for trial in runs]
            def middle(key):
                return round(median(r[key] for r in measurements),2)
            rows[view]={"fps":middle("fps"),
                        "fps_range":[min(r["fps"] for r in measurements),max(r["fps"] for r in measurements)],
                        "p50_ms":middle("p50_ms"),"p95_ms":middle("p95_ms"),"p99_ms":middle("p99_ms"),
                        "worst_frame_ms":max(r["max_ms"] for r in measurements),
                        "simulation_tics_per_second":middle("simulation_tics_per_second"),
                        "intervals":sum(r["frames"] for r in measurements)}
        summary[size]=rows
    return summary


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("results",type=Path)
    args=parser.parse_args();summary=summarize(json.loads(args.results.read_bytes()))
    print(json.dumps(summary,indent=2))
