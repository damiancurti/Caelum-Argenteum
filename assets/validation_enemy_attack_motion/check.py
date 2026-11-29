"""Audit creature attack exports and run real melee/cast states with a silent native engine."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"assets/generators"))
from generate_enemy_attack_motion import read_mesh
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_13"))
from check_slam import stage_wad
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_22"))
from run_layouts import run
import numpy as np


def check_meshes():
    records=json.loads((ROOT/"assets/source/art/enemy_attacks_961/PROVENANCE.json").read_bytes())
    if len(records)!=58:raise ValueError("Missing enemy attack geometry")
    metrics={}
    defs=(ROOT/"src/caelum/data/enemy_attacks.modeldef").read_text("utf8")
    for cls,entry in records.items():
        bits=(ROOT/entry["model"]).read_bytes()
        if hashlib.sha256(bits).hexdigest()!=entry["sha256"]:raise ValueError(cls)
        surfaces=read_mesh(bits)
        q=np.concatenate([x[4] for x in surfaces],axis=1)
        frames=len(q)
        if frames!=(8 if cls=="CaelumGiantRat" else 16):raise ValueError(cls)
        block=re.search(r"Model "+cls+r"\s*\{([^}]+)",defs)[1]
        if len(re.findall(r"FrameIndex",block))!=frames:raise ValueError(cls)
        height=max(1,np.ptp(q[0,:,2]))
        diff=np.linalg.norm(q[1:]-q[:-1],axis=2)/height
        if np.any(np.max(diff,axis=1)<0.001):raise ValueError("Repeated attack sample: "+cls)
        metrics[cls]={"frames":frames,"wind_to_contact_p95_body_heights":round(float(np.percentile(np.linalg.norm(q[4]-q[2],axis=1)/height,95)),4)}
        if frames==16 and np.max(np.linalg.norm(q[12]-q[4],axis=1))<height*.02:
            raise ValueError("Indistinguishable melee/cast contact: "+cls)
    return metrics


def fixture(out,development,manual=False):
    src=ROOT/"src"
    target=out/"attack-motion.pk3"
    with zipfile.ZipFile(target,"w",zipfile.ZIP_DEFLATED,compresslevel=1) as z:
        if development:
            for name in ["actors/CaelumEnemyAttackView.zs","actors/CaelumGiantRat.zs","actors/CaelumFolkloreCharacters.zs",
                         "actors/CaelumAnchoredResident.zs","world/CaelumPortDefender.zs","core/CaelumTarotMoon.zs","equipment/CaelumCompanionMagic.zs"]:
                z.write(src/"caelum"/name,"caelum/"+name)
            for path in sorted((src/"models/caelum/enemy_attacks").glob("*.md3")):z.write(path,path.relative_to(src).as_posix())
            z.writestr("MODELDEF",(src/"caelum/data/enemy_attacks.modeldef").read_bytes())
            z.writestr("TEXTURES",(src/"caelum/data/enemy_attacks.textures").read_bytes())
        script=(HERE/"review.zs").read_bytes()
        if manual:
            script+=b"\n"+(HERE/"manual.zs").read_bytes()
        z.writestr("ZSCRIPT",script)
        handler="AttackShow" if manual else "AttackMotionReview"
        z.writestr("MAPINFO",f'gameinfo {{ PlayerClasses="AttackMotionVisitor" EventHandlers="{handler}" StatusBarClass="BaseStatusBar" }}\nmap MOTION "Motion" {{ nointermission }}')
        mapdata=stage_wad()
        # Enlarge the stage, keeping TEXTMAP and directory byte lengths valid.
        from struct import pack,unpack_from
        n,off=unpack_from("<II",mapdata,4)
        data=[];directory=[]
        for i in range(n):
            pos,size,name=unpack_from("<II8s",mapdata,off+i*16);content=mapdata[pos:pos+size]
            if name.rstrip(b"\0")==b"TEXTMAP":
                content=content.replace(b"-310",b"-1800").replace(b"=310",b"=1800").replace(b"=240",b"=1500")
                content=content.replace(b"FLAPISO",b"CMST01").replace(b"FLATECH",b"CMST02").replace(b"FLAPARED",b"CMST01")
            directory.append(pack("<II8s",12+sum(map(len,data)),len(content),name));data.append(content)
        z.writestr("maps/MOTION.wad",pack("<4sII",b"PWAD",n,12+sum(map(len,data)))+b"".join(data+directory))
    return target


END = re.compile(r"ATTACK961 END (\d+) (\d+) (\d+) (\d+) (\d+) (\d+) (-?\d+)")


def audit_round(log, mode, visual=True):
    expected = set(range(72))
    if mode:
        expected -= {58, 67, 68, 69, 70}
    rows = {int(x[1]): tuple(map(int, x[2:])) for x in END.findall(log)}
    if rows.keys() != expected:
        raise ValueError(f"Missing or unexpected actors: {rows.keys() ^ expected}")
    for index, (mask, contact, end, shots, damage) in rows.items():
        if (visual and mask.bit_count() < 3) or contact <= 0 or end <= contact:
            raise ValueError(f"Incomplete attack {index}: {rows[index]}")
        if mode and (index < 58 or index == 71) and shots != 1:
            raise ValueError(f"Incorrect projectile count {index}: {shots}")
    return rows


def compare_gameplay(original, changed, stage):
    mismatches = {i: (original[i][1:], changed[i][1:]) for i in original
                  if original[i][1:] != changed[i][1:]}
    if mismatches:
        raise ValueError(f"Gameplay changed in {stage}: {mismatches}")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--development",action="store_true",help="Layer the current sources over a prior release.")
    parser.add_argument("--static",action="store_true")
    parser.add_argument("--compare-original",type=Path,help="Compare native attack timing, effects and save restoration against this previous release.")
    args=parser.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    metrics=check_meshes()
    (out/"meshes.json").write_text(json.dumps(metrics,indent=2)+"\n",encoding="utf8")
    if args.static:
        return
    probe=fixture(out,args.development)
    game=args.game.resolve()
    results={}
    if args.compare_original:
        original=args.compare_original.resolve()
        base=out/"previous"
        base.mkdir(exist_ok=True)
        before_probe=fixture(base,False)
    for mode,name in enumerate(("melee","missile")):
        entry=["-rngseed","961","+map","MOTION"]
        start=f"con_notifytime 0; wait 20; netevent attack961_begin {mode}; "
        commands=f"wait 120; netevent attack961_display {mode}; wait 55; screenshot sequence.png; wait 15; quit"
        log=run(game,out/name,entry,start+commands,[probe],timeout=100)
        rows=audit_round(log,mode)
        results[name]={"attacks":rows}
        if args.compare_original:
            log=run(original,base/name,entry,start+"wait 18; save preattack; wait 110; quit",[before_probe],timeout=100)
            old=audit_round(log,mode,False)
            compare_gameplay(old,rows,name)
            dest=out/("restored-"+name)
            dest.mkdir(exist_ok=True)
            source=base/name/"preattack.zds"
            shutil.copyfile(source,dest/source.name)
            log=run(game,dest,["-loadgame",source.name],"wait 120; quit",[probe],timeout=100)
            restored=audit_round(log,mode)
            compare_gameplay(old,restored,"restored-"+name)
            results[name]["preserved_gameplay"]=True
            results[name]["restored_original_mid_attack"]=True
    (out/"native.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
