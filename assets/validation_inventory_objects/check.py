"""Audit registered inventory art and optionally visit the physical Journal entries in GZDoom."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time
import zipfile

from PIL import Image
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/"src"
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"assets/validation_urban_door_visibility"))
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_13"))
from check_street_views import ENGINE,run_private
from check_slam import stage_wad

MODEL_ART="graphics/caelum/equipment_illustrations/objects/"
MANIFEST=ROOT/"assets/source/art/inventory_objects_1013/MODELS.json"



def cases():
    result=[]
    catalogue=json.loads(MANIFEST.read_bytes())
    owned={}
    lock_art={}
    constants=(SRC/"caelum/core/CaelumConstants.zs").read_text("utf8")
    numbers=dict(re.findall(r'const (MATERIAL_\w+)\s*=\s*(\d+);',constants))
    aliases={a:int(numbers[b]) for a,b in (("CSTF","MATERIAL_STAFF_BASE"),("CSTA","MATERIAL_STATUETTE_BASE"),("CBEL","MATERIAL_BELL_BASE"),("CBOO","MATERIAL_BOOK_BASE"))}
    for file,info in catalogue["models"].items():
        path=MODEL_ART+file
        pic=(SRC/path).read_bytes()
        assert hashlib.sha256(pic).hexdigest()==info["png_sha256"]
        im=Image.open(io.BytesIO(pic)).convert("RGBA")
        assert im.size==(128,128) and im.getchannel("A").getextrema()==(0,255)
        for source,digest in info["dependencies"].items():
            assert hashlib.sha256((SRC/source).read_bytes()).hexdigest()==digest,source
        for cls,state in info["states"]:
            if cls=="CaelumLockItem":
                lock_art[state] = path
                continue
            if cls=="CaelumSilverKey" and state=="CKEYA":continue
            owned[cls]=path
            if cls in ("CaelumStashChestClosedVisual","CaelumStashChestOpenVisual","CaelumStashChestLockedVisual","CaelumHazardRockVisual"):continue
            typ=0;mode=0
            if cls=="CaelumMaterialPickup":typ=aliases.get(state[:4],-1) if not state.startswith("M") else int(state[1:4]);mode=1;assert typ>=0
            result.append(dict(cls=cls,mode=mode,typ=typ,tier=1,expected=path))
    from scipy.ndimage import binary_fill_holes
    import numpy as np
    assert len(set(lock_art.values()) | {owned["CaelumSilverKey"]}) == 4
    def pixels(path):
        return np.array(Image.open(SRC / path).convert("RGBA"))
    lock_mask = pixels(lock_art["CKEYB"])[:, :, 3] > 180
    assert int((binary_fill_holes(lock_mask) & ~lock_mask).sum()) > 300, "lost open shackle"
    brass = pixels(lock_art["CKEYA"])
    silver = pixels(owned["CaelumSilverKey"])
    assert np.array_equal(brass[:, :, 3], silver[:, :, 3]), "the silver finish changed the key silhouette"
    def neutral(image):
        colors=image[image[:, :, 3] > 180, :3].astype("int16")
        return ((colors.max(1)-colors.min(1)) < 10).mean()
    assert neutral(silver) > .5 and neutral(brass) < .15
    for t in range(8):
        state = "CKEYB" if t < 3 else "CKEYC" if t == 6 else "CKEYA"
        result.append(dict(cls="CaelumLockItem",mode=2,typ=t,tier=1,expected=lock_art[state]))
    for cls in ("Sluice","Crypt","Sanctum","North","SouthCell","WestCell","EastCell","NorthCell"):
        result.append(dict(cls="CaelumMaze"+cls+"Key",mode=0,typ=0,tier=1,expected=lock_art["CKEYA"]))
    result.append(dict(cls="CaelumTarotDeck",mode=0,typ=0,tier=1,expected="graphics/caelum/icons/ca_tarot_back.png"))
    for t,cls in enumerate(("CaelumStashChest","CaelumLockedStashChest","CaelumWardrobe","CaelumPortableBookcaseStorage","CaelumPortableCupboard","CaelumStashChest")):
        art=("CaelumStashChestClosedVisual","CaelumStashChestLockedVisual","CaelumWardrobeItem","CaelumBookcaseItem","CaelumCupboardItem","CaelumStashChestOpenVisual")[t]
        result.append(dict(cls=cls,mode=3,typ=t,tier=1,expected=owned[art]))
    for cls in ("CaelumTarotRock","CaelumTarotHeatRock","CaelumTarotDirtyRock"):
        result.append(dict(cls=cls,mode=4,typ=0,tier=1,expected=owned["CaelumHazardRockVisual"]))
    base = "graphics/caelum/equipment_illustrations/"
    gear = [
        ("CaelumWeaponPickup", 2, [(typ, 0, f"w{typ}") for typ in range(27)]),
        ("CaelumShieldPickup", 1, [(typ, 0, f"s{typ}") for typ in range(4)]),
        ("CaelumArmorPickup", 0, [(typ, slot, f"a{slot}_{typ}") for slot in range(4) for typ in range(4)]),
        ("CaelumAmuletPickup", 8, [(typ, 0, f"amulet_{gem}") for typ, gem in enumerate(("ruby", "sapphire", "emerald", "topaz"))]),
        ("CaelumSealPickup", 9, [(typ, 0, f"seal_{element}") for typ, element in enumerate(("fire", "water", "earth", "air", "quintessence"))]),
        ("CaelumClothingPickup", 12, [(typ, 0, f"wc{typ:02}") for typ in range(25)]),
    ]
    for cls, kind, variants in gear:
        for typ, slot, art in variants:
            for tier in ((1,) if kind == 12 else (1, 2, 3)):
                expected = f"{base}{art}_t{tier}.png"
                assert (SRC / expected).is_file(), expected
                packed = kind * 1024 + slot * 128 + tier * 32 + typ
                result.append(dict(cls=cls, mode=5, typ=packed, tier=tier, expected=expected))
    return result


def run(game,out,scenario):
    rows=cases()
    if scenario=="faces":
        pattern = re.compile(r"^(?:.*_pendant-|opal_brooch-|amulet_|seal_|a0_[23]_t|w2[34]_t)")
        rows = [row for row in rows if pattern.match(Path(row["expected"]).name)]
        assert len(rows) == 44
    out.mkdir(parents=True,exist_ok=True)
    fixture=out/"probe.pk3"
    with zipfile.ZipFile(fixture,"w",zipfile.ZIP_DEFLATED) as z:
        zs=(HERE/"probe.zs").read_text("utf8")
        if scenario in ("views","complete","faces"):
            zs = zs.replace("/*RELATED_VIEWS*/", (HERE / "surfaces.zs").read_text("utf8"))
            zs = zs.replace("/*RELATED_ASSERT*/", "RelatedViews(u, item, i);")
            zs = zs.replace("/*RELATED_MENU*/", """if(e.Name=='art1013_mate'){
                if(e.Args[0])CaelumMateSession.OpenSelected(u);else CaelumMateSession.Act(u,0);
                Console.Printf("ART1013 MATE active=%d",CaelumMateSession.Active(u));return;}""")
        if scenario in ("locks", "locks-reload", "locks-legacy"):
            zs=(HERE/"locks_fixture.zs").read_text("utf8").replace("/*LOCKS_TEST*/",(HERE/"locks.zs").read_text("utf8"))
        lookup=lambda field:','.join('"'+v[field]+'"' for v in rows)
        zs=zs.replace("/*CLASSES*/",lookup("cls")).replace("/*EXPECTED*/",lookup("expected")).replace("/*COUNT*/",str(len(rows)))
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+zs)
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="Inventory1013" }\nmap MOTION "Inventory review" { nointermission }')
        ink=io.BytesIO();Image.new("RGB",(32,32),(48,51,58)).save(ink,"PNG")
        z.writestr("textures/RI1013.png",ink.getvalue())
        ink=io.BytesIO();Image.new("RGB",(16,16),(255,0,255)).save(ink,"PNG")
        z.writestr("graphics/art1013mark.png",ink.getvalue())
        z.writestr("maps/MOTION.wad",stage_wad("RI1013","RI1013","RI1013"))
    (out/"cases.json").write_text(json.dumps(rows,indent=2))
    cfg=out/"commands.cfg";ini=out/"game.ini";log=out/"engine.log"
    ini.write_text("[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_vsync=false\nvid_maxfps=80\n")
    commands=["screenblocks 12","con_notifytime 0","wait 50"]
    if scenario in ("locks","locks-reload","locks-legacy"):
        if scenario!="locks-reload":
            commands+= ["netevent art1013_locks","wait 10"]
        commands+=["netevent art1013_ready",f"netevent art1013_lock_check {int(scenario=='locks-legacy')}","wait 3"]
        if scenario!="locks-legacy":
            for index in range(4):
                commands += [f"netevent art1013_show {index}","wait 6",f"screenshot world-{index}.png","wait 3"]
        commands+=["save lock-current" if scenario=="locks-reload" else "save lockpair","wait 15"]
        commands+=["quit"]
    elif scenario=="smoke":
        commands+=["netevent art1013_ready","wait 2","quit"]
    elif scenario=="views":
        commands += ["netevent art1013_ready", "exec item-0.cfg"]
        for i, row in enumerate(rows):
            steps = [f'netevent art1013_item {i} {row["mode"]} {row["typ"]}', "wait 2"]
            if row["cls"] in ("CaelumMateGold","CaelumMateGourd","CaelumMateSilver"):
                steps += ["wait 4", f"screenshot quick-{i}.png", "netevent art1013_mate 1", "wait 8",
                          f"screenshot mate-{i}.png", "netevent art1013_mate 0", "wait 5"]
            steps += ["quit"] if i + 1 == len(rows) else [f"exec item-{i+1}.cfg"]
            (out/f"item-{i}.cfg").write_text("; ".join(steps)+"\n")
    elif scenario=="review":
        commands.insert(0, "language es")
        commands+=["netevent art1013_ready","netevent art1013_keep","wait 4","exec item-0.cfg"]
        for i,row in enumerate(rows):
            st=[f'netevent art1013_item {i} {row["mode"]} {row["typ"]}',"wait 1"]
            st+=["netevent art1013_finish", "wait 2", "event ca_journal_toggle"] if i+1==len(rows) else [f"exec item-{i+1}.cfg"]
            (out/f"item-{i}.cfg").write_text("; ".join(st)+"\n")
    else:
        for c in range(1,2+(len(rows)+47)//48):
            commands += [f"netevent art1013_cal {c}","wait 4",f"screenshot ref-{c}.png","wait 2"]
        commands+=["netevent art1013_cal 0","wait 3"]
        commands+=["netevent art1013_ready","event ca_journal_toggle","wait 6","exec item-0.cfg"]
        for i,row in enumerate(rows):
            st=[f'netevent art1013_item {i} {row["mode"]} {row["typ"]}',"wait 4",f"screenshot item-{i:03}.png","wait 1"]
            if scenario=="complete" and row["cls"] in ("CaelumMateGold","CaelumMateGourd","CaelumMateSilver"):
                st+=["event ca_journal_toggle","wait 5",f"screenshot quick-{i}.png","netevent art1013_mate 1","wait 7",
                     f"screenshot mate-{i}.png","netevent art1013_mate 0","wait 5","event ca_journal_toggle","wait 5"]
            st+=["netevent art1013_finish","wait 3","quit"] if i+1==len(rows) else [f"exec item-{i+1}.cfg"]
            (out/f"item-{i}.cfg").write_text("; ".join(st)+"\n")
    cfg.write_text("; ".join(commands)+"\n")
    cmd=[str(ENGINE),"-nosound","-noautoload","-iwad",str(game.resolve()),"-file",str(fixture.resolve()),"-config",str(ini.resolve()),"-savedir",str(out.resolve()),"-shotdir",str(out.resolve()),"-window","+logfile",str(log.resolve()),"+map","MOTION","+exec",str(cfg.resolve())]
    if scenario=="locks-reload":
        assert (out/"lockpair.zds").exists()
        cmd[cmd.index("+map"):cmd.index("+map")+2]=["-loadgame","lockpair.zds"]
        log=out/"reload.log"
        cmd[cmd.index("+logfile")+1]=str(log.resolve())
    if scenario=="review":
        print("El Diario contiene los objetos de referencia. Usa sus filtros y flechas para revisarlos.",flush=True)
        subprocess.run(cmd,cwd=out.resolve(),check=True)
        return
    rc=run_private(cmd,out.resolve(),log.resolve(),time.monotonic()+200)
    data=log.read_text("utf8",errors="replace") if log.exists() else ""
    if rc or "ART1013 READY" not in data:raise SystemExit(f"Engine {rc}: "+data[-1500:])
    if scenario in ("rows","complete","faces"):
        passed=re.findall(r'ART1013 PASS i=(\d+)',data)
        errors=[line for line in data.splitlines() if "ART1013 FAIL" in line or "DETAIL FAIL" in line or "VM execution aborted" in line]
        details=re.findall(r'ART1013 DETAIL PASS i=(\d+)',data)
        if len(passed)!=len(rows) or len(details)!=len(rows) or errors:
            raise SystemExit(f"Rows {len(passed)}, details {len(details)}, expected {len(rows)}; "+str(errors[:15]))
    if scenario in ("views","complete"):
        good = re.findall(r"ART1013 (QUICK|REPAIR|DISMANTLE) PASS i=(\d+)", data)
        failures = [line for line in data.splitlines() if " FAIL " in line or "VM execution aborted" in line]
        counts = {kind: sum(name == kind for name, i in good) for kind in ("QUICK", "REPAIR", "DISMANTLE")}
        assert counts["QUICK"] >= 28 and counts["REPAIR"] == 129 and counts["DISMANTLE"] == 129, counts
        assert not failures and "ART1013 MATE active=1" in data, failures
        print(counts)
    if scenario=="faces":
        assert data.count("ART1013 REPAIR PASS")==12 and data.count("ART1013 DISMANTLE PASS")==12
    if scenario in ("locks","locks-reload","locks-legacy"):
        token=re.search(r"ART1013 LOCK WORLD PASS token=(\S+)",data)
        assert token and "ART1013 LOCK WORLD FAIL" not in data, data[-1500:]
        if scenario=="locks-reload":
            original=(out/"engine.log").read_text("utf8",errors="replace")
            assert "token="+token[1] in original
    print(scenario,len(rows),"cases",log)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path)
    parser.add_argument("--out",type=Path)
    parser.add_argument("--scenario",choices=("smoke","rows","review","views","complete","faces","locks","locks-reload","locks-legacy"),default="rows")
    a=parser.parse_args()
    if a.game and not a.out:parser.error("--game requires a separate --out directory")
    if a.game:run(a.game,a.out,a.scenario)
    else:print(len(cases()),"native cases and all source hashes agree")
