"""Verify visited map selection, Windows launch arguments and Buenos Aires services without GZDoom."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

from check_urban_geometry import collision, RADIUS
from check_urban_houses import blocks, HUB_NAME, ROOT, textmap, things
from shapely import union_all
from shapely.geometry import Point, box


def synthetic(path, checksums):
    """Only map checksums are required by the selector. Never load this file in GZDoom."""
    with zipfile.ZipFile(path, "w") as slot:
        for name, digest in sorted(checksums.items()):
            slot.writestr(name.lower()+".map.json", json.dumps({"checksum": list(bytes.fromhex(digest))}))


def save_maps(path):
    with zipfile.ZipFile(path) as slot:
        return {entry[:-9].upper(): bytes(json.loads(slot.read(entry))["checksum"]).hex()
                for entry in slot.namelist() if entry.lower().endswith(".map.json")}


def saved_services(path):
    with zipfile.ZipFile(path) as slot:
        member = next((p for p in slot.namelist() if p.lower()=="cabaires.map.json"),None)
        if not member:
            return None
        objects = json.loads(slot.read(member))["objects"]
    content = next((o.get("class:CaelumBuenosAiresContent") for o in objects
                    if o.get("classtype")=="CaelumBuenosAiresContent"),None)
    if not content:
        return None
    linked = [objects[index] for index in content["Services"] if isinstance(index,int) and index>=0]
    classes = Counter(o["classtype"] for o in linked)
    homes = {}
    for obj in linked:
        fixture = obj.get("class:CaelumDomesticFixture")
        if fixture and fixture.get("house") in range(160,164):
            if not fixture.get("Installed"):
                raise ValueError("Uninstalled legacy domestic water fixture")
            homes.setdefault(fixture["house"],[]).append(obj["classtype"])
    return {"linked_services":len(linked),"beds":classes["CaelumRestBed"],"chairs":classes["CaelumRestChair"],
            "domestic_fixtures":{k:sorted(v) for k,v in sorted(homes.items())}}


def archived_maps(support):
    result = {}
    for path in sorted((support/"assets/campaign").glob("*layouts*.zip")):
        with zipfile.ZipFile(path) as archive:
            for name, digest in json.loads(archive.read("checksums.json")).items():
                result.setdefault(name, {})[digest] = path
    return result


def expected_overlay(checksums, game, archives, checksum):
    selected = {}
    with zipfile.ZipFile(game) as package:
        for name, digest in checksums.items():
            member = "maps/"+name+".wad"
            if checksum(package.read(member)) == digest:
                continue
            path = archives[name][digest]
            with zipfile.ZipFile(path) as prior:
                old = prior.read(member)
                if checksum(old) != digest:
                    raise ValueError(f"Wrong archived map in {path}: {name}")
                selected[member] = old
    return selected


def check_overlay(path, wanted):
    if path is None:
        return not wanted
    with zipfile.ZipFile(path) as overlay:
        return (sorted(overlay.namelist()) == sorted(wanted)
                and all(overlay.read(k) == v for k, v in wanted.items()))


def argv_probe(out):
    """This executable only records arguments. Its version satisfies the actual release launcher's guard."""
    folder = out/"argument-probe"
    folder.mkdir()
    source = folder/"argv.cs"
    source.write_text('using System.IO;using System.Reflection;[assembly:AssemblyFileVersion("4.14.2.0")]'
                      'class Argv {static void Main(string[] args){File.WriteAllLines('
                      'System.Environment.GetEnvironmentVariable("CA_URBAN_ARGV_PROBE"),args);}}',
                      encoding="ascii")
    recorder = folder/"argv-probe.exe"
    compiler = Path(os.environ["WINDIR"])/"Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    subprocess.run([str(compiler), "/nologo", "/out:"+str(recorder), str(source)], check=True)
    for resource in ("gzdoom.pk3", "game_support.pk3", "game_widescreen_gfx.pk3"):
        with zipfile.ZipFile(folder/resource, "w") as archive:
            archive.writestr("probe.txt", "Argument capture only.")
    return recorder


def effective_overlay(argv, selected_save):
    if argv[argv.index("-loadgame")+1] != selected_save:
        raise ValueError("The launcher did not use the save's leaf name")
    loaded = [Path(value) for value in argv if value.lower().endswith(".pk3") and Path(value).is_file()]
    found = []
    for path in loaded:
        with zipfile.ZipFile(path) as overlay:
            if any(name.lower().startswith("maps/") for name in overlay.namelist()):
                found.append(path)
    if len(found)>1:
        raise ValueError("Ambiguous launch overlays: "+str(found))
    return found[0] if found else None


def launchers(support, game, out, source, expected):
    import caelum_sessions as sessions
    recorder = argv_probe(out)
    profile = out/"profile"
    profile.mkdir()
    save = profile/"historical.zds"
    shutil.copyfile(source,save)
    argvfile = out/"play-argv.txt"
    subprocess.run(["powershell.exe","-NoProfile","-ExecutionPolicy","Bypass","-File",
                    str(support/"run_release.ps1"),"-Package",str(game),"-Engine",str(recorder),
                    "-ProfileDirectory",str(profile),"-Python",sys.executable,"-LoadSave",save.name],
                   env={**os.environ,"CA_URBAN_ARGV_PROBE":str(argvfile)}, check=True)
    play = effective_overlay(argvfile.read_text("utf-8-sig").splitlines(),save.name)
    bundle = out/"session"
    bundle.mkdir()
    shutil.copyfile(source,bundle/"recovery.zds")
    signature = sessions.manifest(recorder,game,[game])
    checkpoint = hashlib.sha256(source.read_bytes()).hexdigest()
    request = {"manifest":signature,"roster":[{"identity":"urban-review"}],
               "nonce":952,"head":{"snapshot":checkpoint}}
    (bundle/"session.json").write_text(json.dumps({"request":request}),encoding="utf8")
    argv, _ = sessions.command(bundle,0,recorder,game,[game],5029,"127.0.0.1")
    profiled = effective_overlay(argv,"recovery.zds")
    return {"windows_play_loadsave":check_overlay(play,expected),
            "profile_session_argv":check_overlay(profiled,expected)}


def services(package, old_city):
    settings = json.loads((ROOT/"assets/buenos_aires/SERVICES.json").read_bytes())
    source = package.read("caelum/data/CaelumBuenosAiresData.zs").decode("utf-8-sig")
    def cases(method):
        body = re.search(r"\b"+method+r"\(int slot\)\s*\{switch\(slot\)\{([^}]+)\}",source)[1]
        return {int(i):int(value) for i,value in re.findall(r"case (\d+):return (\d+);",body)}
    dwelling, reserves = cases("Dwelling"), cases("House")
    groups = {}
    old_sectors, old_shapes, _ = collision(textmap(old_city))
    old_space = union_all([shape for (floor,ceil),shape in zip(old_sectors,old_shapes)
                           if floor<=0 and ceil>=80])
    for n in range(4):
        name = f"UH84{n:03}"
        house = settings["house_first"]+n
        assigned = [item for i,item in enumerate(settings["actors"]) if dwelling.get(i)==house]
        if f'if(map=="{name}")return {house};' not in source:
            raise ValueError(f"Wrong interior-house key for {name}")
        if Counter(item["actor"] for item in assigned) != Counter(
                ["CaelumRestBed","CaelumRestChair","CaelumDomesticSink","CaelumDomesticBathtub","CaelumDomesticToilet"]):
            raise ValueError(f"Incomplete services in {name}")
        if any(reserves.get(i)!=house for i,a in enumerate(settings["actors"]) if a.get("house")==house):
            raise ValueError(f"Domestic containers in {name} changed water key")
        inside = textmap(package.read(f"maps/{name}.wad"))
        sectors, shapes, _ = collision(inside)
        room = union_all([shape for (floor,ceil),shape in zip(sectors,shapes) if floor<=0 and ceil>=80])
        start = next(a for a in things(inside) if a["type"]==1 and a["arg0"]==0)
        components = room.buffer(-RADIUS)
        parts = getattr(components,"geoms",[components])
        reachable = next(part for part in parts if part.covers(Point(start["x"],start["y"])))
        for a in assigned:
            point = Point(a["position"][:2])
            if not old_space.covers(point) or not reachable.covers(point):
                raise ValueError(f"Fixture beyond walkable floor in legacy or current {name}: {a}")
        groups[name] = {"dwelling":house,"furniture":len(assigned),"water_fixtures":len(
            [item for item in assigned if item.get("house")==house])}
    return groups


def justice_room(package, wad, legacy_digest=None):
    zs = package.read("caelum/data/CaelumJusticeGeometry.zs").decode("utf-8-sig")
    lookup = 'if(map=="CABAIRES"'+(f' && level.GetChecksum()=="{legacy_digest}"' if legacy_digest else '')+')return '
    values = re.findall(re.escape(lookup)+r"(.*?);",zs)
    number = int(values[0])
    x,y,_ = map(float,values[1].strip("()").split(","))
    source = textmap(wad)
    sectors, shapes, _ = collision(source)
    row = list(blocks(source,"sector"))[number]
    if (row.get("user_ca_tarot_justice","").lower() not in {"true","1"} or sectors[number][1]-sectors[number][0]!=160
            or not shapes[number].equals(box(x-384,y-384,x+384,y+384))):
        raise ValueError("Justice runtime index or room dimensions do not match "+str(legacy_digest))
    return {"sector":number,"center":[x,y],"width":768,"headroom":160}


def justice_homes(package, houses):
    source = package.read("caelum/data/CaelumJusticeGeometry.zs").decode("utf-8-sig")
    mapping = re.search(r'if\(map\.Left\(2\)=="UH"\)return (\d+);',source)
    sector = int(mapping[1]) if mapping else -1
    marked = checked = 0
    for member in houses:
        wad = textmap(package.read(member))
        if "user_ca_tarot_justice" not in wad:
            continue
        marked += 1
        rows = list(blocks(wad,"sector"))
        if sector<0 or sector>=len(rows) or rows[sector].get("user_ca_tarot_justice","").lower() not in {"true","1"}:
            continue
        dimensions, shapes, _ = collision(wad)
        room = shapes[sector]
        left, bottom, right, top = room.bounds
        if (room.equals(box(left,bottom,right,top)) and right-left==768 and top-bottom==768
                and dimensions[sector][1]-dimensions[sector][0]==160):
            checked+=1
    return {"marked":marked,"indexed_complete_rooms":checked,"houses":len(houses)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--support", type=Path, help="Launcher directory, default next to the release.")
    parser.add_argument("--native-save", type=Path, action="append", help="Existing untouched GZDoom save.")
    args = parser.parse_args()
    game = args.game.resolve(strict=True)
    support = (args.support or game.parent).resolve(strict=True)
    sys.path.insert(0,str(support))
    from atlas_save_compat import overlay_for, textmap_md5
    args.output.mkdir(parents=True,exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=args.output.resolve(),prefix="audit-"))
    archives = archived_maps(support)
    old_map = "CABAIRES"
    coastal = next(iter(archives[old_map]))
    old_street = next(k for k,v in archives["CABAPLAN"].items() if "5_18_22" in v.name)
    with zipfile.ZipFile(archives[old_map][coastal]) as archived:
        legacy = archived.read("maps/CABAIRES.wad")
    with zipfile.ZipFile(game) as pack:
        city = pack.read("maps/CABAIRES.wad")
        current = textmap_md5(city)
        fresh_home = textmap_md5(pack.read("maps/UH84000.wad"))
        houses = [key for key in pack.namelist() if HUB_NAME.fullmatch(Path(key).stem.upper()) and key.startswith("maps/")]
        report={"services":services(pack,legacy),
                "justice_core":{"current":justice_room(pack,city),"legacy":justice_room(pack,legacy,coastal)},
                "justice_home_geometry":justice_homes(pack,houses)}
    for n, checksums in {"mixed":{old_map:coastal,"CABAPLAN":old_street,"UH84000":fresh_home},
                         "current":{old_map:current,"UH84000":fresh_home},
                         "unknown":{old_map:"00"*16}}.items():
        synthetic(out/(n+".zds"),checksums)
    explicit=args.native_save or []
    real=[p.resolve(strict=True) for p in explicit]
    if not explicit:
        real=[p for p in (ROOT/"build/issue937-travel-playtest02/buenos-aires/save00.zds",
                          ROOT/"build/issue937-verified-sites/hub/atlas-return.zds") if p.is_file()]
    results=[]
    for path in [out/"mixed.zds",out/"current.zds",*real]:
        initial=hashlib.sha256(path.read_bytes()).hexdigest()
        mappings=save_maps(path)
        wanted=expected_overlay(mappings,game,archives,textmap_md5)
        first=overlay_for(path,game,out/"cache")
        if not check_overlay(first,wanted) or first!=overlay_for(path,game,out/"cache"):
            raise ValueError(f"Wrong or unstable per-map overlay for {path}")
        if hashlib.sha256(path.read_bytes()).hexdigest()!=initial:
            raise ValueError(f"Save modified: {path}")
        result = {"file":str(path),"native":path in real,"visited":mappings,
                  "restored":sorted(wanted),"original_sha256":initial}
        if path in real and old_map in mappings:
            result["serialized_core_services"] = saved_services(path)
        results.append(result)
    try:
        overlay_for(out/"unknown.zds",game,out/"cache")
    except ValueError as exc:
        if "unknown atlas geometry" not in str(exc):
            raise
    else:
        raise ValueError("Unknown checksum accepted")
    report.update(saves=results,unknown_geometry_rejected=True)
    probe=next((p for p in real if old_map in save_maps(p)),out/"mixed.zds")
    report["launchers"]=launchers(support,game,out,probe,expected_overlay(save_maps(probe),game,archives,textmap_md5))
    report["release"]=str(game)
    report["support"]=str(support)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(out/"report.json")
    print(report["launchers"],report["justice_home_geometry"])
    if not all(report["launchers"].values()) or report["justice_home_geometry"]["indexed_complete_rooms"]!=len(houses):
        raise SystemExit(1)


if __name__=="__main__":
    main()
