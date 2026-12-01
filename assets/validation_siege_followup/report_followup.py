"""Report matched #1012 production candidates, separate from observer and counter runs."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
import statistics
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent / "validation_siege_queries"))
from report import comparison, packed, read_counts, read_trace, read_trials, write_table
from measure_units import SCOPES

def profile(folder):
    out={}
    for mode in ("sight","timers"):
        log=(folder/f"{mode}-full-r1"/"engine.log").read_text(encoding="utf8",errors="replace")
        samples=re.findall(r"^FOLLOW1012 ([01]) (\d+) (\d+) ([.\d]+)$",log,re.M)
        if len(samples)!=40:raise ValueError(f"Incomplete {mode} profile")
        for side,index,count,ms in samples:
            name=("Mandinga","Port defenders")[int(side)]
            slot=int(index)
            if mode=="timers" and slot<10:
                label=SCOPES[slot][1]+"."+SCOPES[slot][2] if slot<9 else "March CheckPosition and floor test"
            elif mode=="sight" and 10<=slot<=14:
                label=("Native visual CheckSight","Repeated observer-target within tic","Repeated with same body origins",
                       "Different result at same origins","Rejected by exact visual range")[slot-10]
            else:continue
            out[name,label]={"family":name,"scope":label,"calls":int(count),
                             "inclusive_ms_per_tic":round(float(ms)/298,6) if mode=="timers" else ""}
    return list(out.values())

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("work",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--delivery-runs",type=int,default=6,help="Required matched full-deployment delivery repetitions")
    a=p.parse_args();out=a.output;out.mkdir(parents=True,exist_ok=True)
    metrics=json.loads((HERE.parent/"validation_siege_queries/metrics.json").read_bytes())
    groups={};raw={};counts={};states={};overrides={}
    for folder,j in read_trials(a.work/"trials"):
        request=json.loads((folder/"run-request.json").read_bytes())
        label=next(k for k in ["v57","scope","distance","contacts","combined","v58","vision"] if k in j["release"].split("-"))
        if label in overrides and overrides[label]!=request['overrides']:raise ValueError("Different sources for "+label)
        overrides[label]=request['overrides']
        if "counts" in j["release"]:
            counts[label]=read_counts(folder,metrics);continue
        if "state" in j["release"]:
            lines=[l for l in (folder/"engine.log").read_text(encoding="utf8").splitlines() if l.startswith("STATE1010")]
            if not lines or (lines[0],lines[-1])!=("STATE1010 tic 4888","STATE1010 end"):raise ValueError("Incomplete snapshot")
            states[label]={"rows":len(lines),"sha256":hashlib.sha256("\n".join(lines).encode()).hexdigest()};continue
        trace=read_trace(folder,j)
        raw[folder.name]={"summary":j,"interval_ms":trace}
        for view,record in j["views"].items():
            key=(j["case"],view)
            groups.setdefault(label,{}).setdefault(key,{})[j["repeat"]]=(record,trace[view])
    rows=[]
    for name,samples in groups.items():
        if name=="v57":continue
        for row in comparison(groups["v57"],samples,partial=True):
            rows.append({"variant":name,**row})
    required={"scope","distance","contacts","combined","v58"}
    if not required.issubset(groups):
        raise ValueError("Missing performance variants: "+str(required-set(groups)))
    required_states=required|{"v57"}
    if not required_states.issubset(states):
        raise ValueError("Missing fixed-tic state for "+str(required_states-set(states)))
    if not {"v57","scope","distance","combined"}.issubset(counts):
        raise ValueError("Incomplete variant-specific query counters")
    for label in required:
        if not all(len(groups[label].get(("full",view),{}).keys() & groups["v57"].get(("full",view),{}).keys()) >= (a.delivery_runs if label=="v58" else 3)
                   for view in ("gate_front","gate_ground","defender_street")):
            raise ValueError("Incomplete full-deployment timings: "+label)
    for case in ("160","190","205","220","499","500"):
        if not all((case,view) in groups["v58"] for view in ("gate_front","gate_ground","defender_street")):
            raise ValueError("Missing delivery cohort "+case)
    write_table(out/"performance.csv",rows)
    write_table(out/"unit-profile.csv",profile(a.work/"profile-final"))
    write_table(out/"query-counts.csv",[
      {"owner":m[1],"query":m[2],**{k:v[i] for k,v in sorted(counts.items())}}
      for i,m in enumerate(metrics)])
    if len({tuple(r.values()) for r in states.values()})!=1:raise ValueError("Battlefield state mismatch")
    (out/"state.json").write_text(json.dumps(states,indent=2)+"\n",encoding="utf8")
    packed(out/"frames.json.gz",{"variants":overrides,"timings":raw})
    print(len(raw),"native timings;",len(rows),"matched view comparisons")

if __name__=="__main__":main()
