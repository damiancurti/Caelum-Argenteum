"""Compare native resident equipment selection, empty hands and a reloaded 5.18.41 spear save."""
import argparse
import json
from pathlib import Path
import re
import shutil

import numpy as np
from PIL import Image

from check import native,package,view_windows


def draw(game,out,layers):
    commands=["wait 30","netevent resident_stage 0","wait 20","netevent resident_card 0","wait 10",
              "screenshot initial.png","wait 5","netevent resident_gear 1","wait 10","screenshot dagger.png",
              "wait 5","netevent resident_gear 0","wait 10","screenshot empty-hands.png","wait 5",
              "netevent resident_gear 2","wait 10","screenshot spear.png","wait 5","save equipped","wait 22","quit"]
    return native(game,out,["+map","RES978"],commands,layers)


def check_selected(log,stage):
    result={}
    for phase,i,changed,item,manual in re.findall(r"RESIDENT978 gear (\d+) (\d+) (\d+) (-?\d+) (\d+)",log):
        if int(changed)!=1 or int(manual)!=1:raise ValueError(f"{stage}: rejected change for {i}: {phase}/{item}")
        result[int(phase),int(i)]=int(item)
    return result


def compare(folder,restored,windows):
    imgs={p:np.array(Image.open(folder/(p+".png")).convert("RGB"),dtype=np.int16)
          for p in ("dagger","spear","empty-hands")}
    revived=np.array(Image.open(restored/"restored-spear.png").convert("RGB"),dtype=np.int16)
    h,w=revived.shape[:2];counts=[]
    for i,(lo,hi) in enumerate(windows[:8]):
        rect=np.s_[int(h*.35):int(h*.61),lo:hi]
        def changed(a,b):return int(np.count_nonzero(np.max(np.abs(a[rect]-b[rect]),axis=2)>18))
        released=changed(imgs["dagger"],imgs["empty-hands"])
        switched=changed(imgs["spear"],imgs["empty-hands"])
        migrated=changed(imgs["spear"],revived)
        migrated_equipped=changed(imgs["empty-hands"],revived)
        if min(released,switched,migrated_equipped)<3 or migrated>=migrated_equipped:
            raise ValueError(f"Incorrect rendered equipment for {i}: dagger/empty {released}, spear/empty {switched}, saved spear/direct spear {migrated}, saved spear/empty {migrated_equipped}")
        counts.append((released,switched,migrated,migrated_equipped))
    return counts


def reload_equipment(candidate,source,restored,layers):
    restored.mkdir(exist_ok=True)
    shutil.copyfile(source/"equipped.zds",restored/"equipped.zds")
    log=native(candidate,restored,["-loadgame","equipped.zds"],["wait 20","netevent resident_gear 3","wait 8","screenshot restored-spear.png","wait 8","quit"],layers)
    if check_selected(log,"save")!={(3,i):9 for i in range(8)}:raise ValueError("Resident gear was lost on load")


def run(original,candidate,out,overlays):
    out.mkdir(parents=True,exist_ok=True);probe=package(out,spectator=True)
    old=out/"previous";new=out/"candidate";restored=out/"restored"
    old_rows=check_selected(draw(original,old,[probe]),"previous")
    if old_rows!={(phase,i):kind for phase,kind in ((0,-1),(1,3),(2,9)) for i in range(8)}:
        raise ValueError(f"Incomplete baseline: {old_rows}")
    new_rows=check_selected(draw(candidate,new,[*overlays,probe]),"candidate")
    if old_rows!=new_rows:raise ValueError("The requested equipped items differed between releases")
    reload_equipment(candidate,old,restored,[*overlays,probe])
    saved=out/"restored-current"
    reload_equipment(candidate,new,saved,[*overlays,probe])
    # The previous release's sprite marker gives the nine projected locations in this viewport.
    shutil.copyfile(old/"initial.png",old/"g0-00.png")
    windows=view_windows(old)
    result={"previous_save":compare(new,restored,windows),"current_save":compare(new,saved,windows)}
    (out/"equipment.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game",type=Path,required=True);p.add_argument("--candidate",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--overlay",type=Path,action="append",default=[])
    a=p.parse_args();print(run(a.game.resolve(strict=True),a.candidate.resolve(strict=True),a.out.resolve(),[v.resolve(strict=True) for v in a.overlay]))
