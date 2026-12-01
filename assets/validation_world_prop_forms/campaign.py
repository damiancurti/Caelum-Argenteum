"""Test placed map actors, the mansion wardrobe and a pre-change save in the native game."""
import argparse
import json
from pathlib import Path
from hashlib import file_digest
import re
import zipfile
from review import HERE, engine


def cabinet(log):
    rows=re.findall(r"CABINET1014 (\w+) (\w+) form=(\d+) radius=([\d.]+) height=([\d.]+) x=([-\d.]+) y=([-\d.]+) z=([-\d.]+)",log)
    if not rows:raise ValueError("The actual mansion wardrobe was not found")
    return rows


def save_objects(path, map_name):
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read(map_name.lower()+".map.json"))["objects"]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True);p.add_argument("--game",type=Path)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--base-only",action="store_true")
    args=p.parse_args()
    folder=args.out.resolve();folder.mkdir(exist_ok=True,parents=True)
    base=args.base.resolve()
    if not (folder/"world-old.zds").exists():
        engine(base,folder,["+map","MAP01"],["vid_maxfps 60","cl_capfps 1","wait 80; save world-old; wait 18; quit"])
    if args.base_only:return
    game=args.game.resolve()
    probe=folder/"campaign-probe.pk3"
    with zipfile.ZipFile(probe,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT",(HERE/"campaign.zs").read_bytes())
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="WorldArtVisit" }')
    controls=["vid_maxfps 60","cl_capfps 1"]
    # Use a save leaf with this directory as the engine's current and save folder.
    commands="wait 30; netevent worldforms_check 0; wait 10; netevent worldforms_check 1; wait 12; save world-open; wait 15; quit"
    first=engine(game,folder,["-loadgame","world-old.zds"],controls+[commands],[probe])
    commands="wait 28; netevent worldforms_check 0; wait 10; netevent worldforms_check 2; wait 15; save world-closed; wait 12; quit"
    second=engine(game,folder,["-loadgame","world-open.zds"],controls+[commands],[probe])
    atlas=engine(game,folder,["+map","CAAT05"],controls+["wait 32; netevent worldforms_check 0; wait 8; netevent worldforms_ore; wait 12; save world-atlas; wait 12; quit"],[probe])
    (folder/"atlas.log").write_text(atlas,encoding="utf8")
    (folder/"old-load.log").write_text(first,encoding="utf8")
    (folder/"open-load.log").write_text(second,encoding="utf8")
    rows=cabinet(first)+cabinet(second)
    assert [x[1] for x in rows]==["CaelumWardrobeClosedVisual","CaelumWardrobeOpenVisual","CaelumWardrobeOpenVisual","CaelumWardrobeClosedVisual"],rows
    assert len({x[2:] for x in rows})==1 and int(rows[0][2]) in (1,2,3),rows
    counts=re.findall(r"PROPS1014 (\w+) total=(\d+) forms=(\d+),(\d+),(\d+)",first+second+atlas)
    assert {r[0] for r in counts}=={"MAP01","CAAT05"}
    assert all(min(map(int,r[2:]))>0 for r in counts),counts
    models={}
    for save,mapname in (("world-old","MAP01"),("world-open","MAP01"),("world-closed","MAP01"),("world-atlas","CAAT05")):
        objects=save_objects(folder/(save+".zds"),mapname)
        models[save]={"actors":len(objects),"revision_markers":sum(o.get("classtype")=="CaelumWorldArtRevision" for o in objects),
                      "overridden_models":sum("/world/forms/" in json.dumps(o).lower() for o in objects)}
    for save,visual,frame in [("world-open","CaelumWardrobeOpenVisual","open"),("world-closed","CaelumWardrobeClosedVisual","closed")]:
        objects=save_objects(folder/(save+".zds"),"MAP01")
        wardrobe=next(o for o in objects if o.get("classtype")=="CaelumWardrobe")
        instance=objects[wardrobe["class:CaelumStashChest"]["ChestVisual"]]
        assert instance["classtype"]==visual
        stored=wardrobe["class:CaelumStashChest"]["WorldPropFormStamp"]-1
        if stored:
            binding=objects[instance["modelData"]]["models"][0]["model"]
            assert binding["second"]==f"wardrobe_{frame}_{stored}.obj",binding
            models[save]["wardrobe_mesh"]=binding["second"]
    assert models["world-old"]["revision_markers"]==0
    assert all(models[s]["revision_markers"]==1 for s in ("world-open","world-closed","world-atlas"))
    ores=re.findall(r"ORE1014 (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)",atlas)
    assert len(ores)==17 and all(x[1]=="1" for x in ores) and "EXTRACT1014 1" in atlas,(ores,atlas[-1800:])
    objects=save_objects(folder/"world-atlas.zds","CAAT05")
    extraction=[o for o in objects if o.get("classtype")=="CaelumMaterialPickup"
                and o.get("args",[0])[0]==62 and o.get("class:Inventory",{}).get("Amount")==7
                and "Owner" not in o["class:Inventory"]]
    assert len(extraction)==1 and extraction[0]["class:CaelumMaterialPickup"]["MineralFormStamp"] in (1,2,3)
    with game.open("rb") as f: digest=file_digest(f,"sha256").hexdigest()
    output={"engine":"GZDoom 4.14.2 Vulkan","ipk3_sha256":digest,"cabinet":rows,"counts":counts,"saves":models,"loose_minerals_picked_and_split":ores,"seven_copper_units_extracted":True}
    (folder/"native-campaign.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":main()
