"""Reject invalid native indices and zero-area quantized triangles in every edited animation."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile
import numpy as np
from geometry import ROOT


def inspect(blob, witnesses):
    hdr=struct.unpack_from("<4sI64s9I",blob);offset=hdr[10];count=0;areas=0
    for _ in range(hdr[6]):
        h=struct.unpack_from("<4s64s10I",blob,offset)
        frames,nv,nt=h[3],h[5],h[6]
        tri=np.frombuffer(blob,dtype="<i4",offset=offset+h[7],count=nt*3).reshape(-1,3)
        if tri.min()<0 or tri.max()>=nv or np.any(tri==np.roll(tri,1,axis=1)):raise ValueError("Invalid native triangle indices")
        xyz=np.frombuffer(blob,dtype="<i2",offset=offset+h[10],count=frames*nv*4).reshape(frames,nv,4)
        for ordinal,frame in enumerate(xyz):
            a,b,c=frame[tri,:3].astype(np.int64).swapaxes(0,1)
            zero=np.flatnonzero(~np.any(np.cross(b-a,c-a),axis=1))
            areas+=len(zero)
            for it in zero:
                coordinates=tuple(tuple(map(int,v)) for v in frame[tri[it],:3])
                witnesses[(ordinal,tuple(sorted(coordinates)))]+=1
            count+=nt
        offset+=h[-1]
    if offset!=len(blob):raise ValueError("Corrupt native mesh length")
    return dict(frames=hdr[4],triangle_frames=count,collapsed=areas,sha256=hashlib.sha256(blob).hexdigest())


def check(geometry, baseline):
    wanted={r["model"] for r in geometry.values()}
    attack=json.loads((ROOT/"assets/source/art/enemy_attacks_961/PROVENANCE.json").read_bytes())
    falls=json.loads((ROOT/"assets/source/art/articulated_deaths_921/PROVENANCE.json").read_bytes())
    actors={a for a,r in attack.items() if str(r["source"]).removeprefix("src/") in wanted}
    for a in actors:
        wanted.add(attack[a]["model"].removeprefix("src/"))
        if a in falls:wanted.add(falls[a]["model"].removeprefix("src/"))
    result={}
    with zipfile.ZipFile(baseline) as previous:
        for p in sorted(wanted):
            old,new=Counter(),Counter()
            r=inspect((ROOT/"src"/p).read_bytes(),new)
            b=inspect(previous.read(p),old)
            r["previous_collapsed"]=b["collapsed"]
            r["previous_sha256"]=b["sha256"]
            r["new_zero_area_witnesses"]=sum((new-old).values())
            result[p]=r
    if len(result)!=47:raise ValueError(f"Expected all 47 affected meshes, found {len(result)}")
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("geometry",type=Path);ap.add_argument("out",type=Path);ap.add_argument("baseline",type=Path);args=ap.parse_args()
    result=check(json.loads(args.geometry.read_bytes()),args.baseline);args.out.write_text(json.dumps(result,indent=2)+"\n")
    bad={p:r["new_zero_area_witnesses"] for p,r in result.items() if r["new_zero_area_witnesses"]}
    if bad:raise ValueError("New zero-area triangle positions relative to the historical release: "+str(bad))
