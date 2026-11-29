"""Build and run the single-room player and enemy animation exhibit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "assets/validation_v5_18_27"))
from exhibit import make_wad
from families import bindings

FAMILIES = ("Humano", "Caelith", "Duende", "Lobo", "Oso", "Puma", "Jaguar")
EXTRAS = (
    ("CaelumGiantRat", "Rata gigante"),
    ("CaelumArgento", "Argento"), ("CaelumCaella", "Caella"),
    ("CaelumRonnie", "Ronnie"), ("CaelumRulo", "Rulo"),
    ("CaelumPrisonerUnitario", "Prisionero unitario"), ("CaelumPrisonerFederal", "Prisionero federal"),
    ("CaelumPrisonerBestia", "Prisionero bestia"), ("CaelumPrisonerTarot", "Prisionero del Tarot"),
    ("CaelumPortDefender", "Guardia del puerto"), ("CaelumTravelBandit", "Bandido"),
    ("CaelumTravelCarbineBandit", "Bandido con carabina"), ("CaelumCompanionSubcaptain", "Subcapitán"),
    ("CaelumPortCommander", "Comandante del puerto"), ("CaelumBull", "Toro"),
    ("CaelumM00Bull", "Toro del prólogo"), ("CaelumSummonedZupay", "Zupay invocado"),
    ("CaelumHuntGuardian", "Guardián de la cacería"), ("CaelumTarotAutomaton", "Autómata del Tarot"),
)

RESIDENTS = tuple(kind for kind, _ in EXTRAS[1:9]) + ("CaelumPalomo",)

TROOPS = tuple(kind for kind, _ in EXTRAS[9:13])


def roster():
    figures = [("CaelumPlayer", f"{family} · {sex}") for family in FAMILIES for sex in ("masculino", "femenino")]
    entries = json.loads((ROOT / "assets/bestiary/CATALOGUE.json").read_bytes())["entries"]
    named = {"CA-FOLK-018": "CaelumMandinga", "CA-FOLK-019": "CaelumZupayColossus"}
    figures.extend((row.get("actor_class") or named[row["id"]], row["reference_name"]) for row in entries)
    figures.extend(EXTRAS)
    figures.extend(("CaelumTarotClone", f"Clon lunar · {family} · {sex}")
                   for family in ("Humano", "Duende", "Caelith", *FAMILIES[3:]) for sex in ("masculino", "femenino"))
    if len(figures) != 105:
        raise ValueError("The attack catalogue changed. Check the placement of its special performers.")
    figures.append(("CaelumDomingoPilotBody", "Domingo · descanso y gestos"))
    figures.append(("CaelumPalomo", "Palomo"))
    return figures

def positions(figures):
    places = {}
    for slot in range(14):
        places[slot] = ((slot//2-3)*100 + (23 if slot%2 else -23), 0)
    featured = {"CaelumMandinga": (-258, 415), "CaelumZupayColossus": (0, 440), "CaelumGiantRat": (234, 395)}
    other = 0
    for slot, (actor, _) in enumerate(figures[14:], 14):
        if actor=="CaelumDomingoPilotBody":
            places[slot]=(445, -5)
        elif actor in RESIDENTS:
            places[slot]=((RESIDENTS.index(actor)-4)*132,630)
        elif actor in featured:
            places[slot] = featured[actor]
        else:
            places[slot] = ((other%9-4)*270, 820+(other//9)*350)
            other += 1
    return [places[i] for i in range(len(figures))]

def make_room(spots):
    back = max(y for _, y in spots)+270
    walls = [(-1450,-780),(-1450,back),(1450,back),(1450,-780)]
    udmf = ['namespace="ZDoom";']
    for x, y in walls:
        udmf.append(f'vertex {{ x={x}; y={y}; }}')
    udmf.append('sector { heightfloor=0; heightceiling=420; texturefloor="CXADOQUI"; textureceiling="CXTABMUE"; lightlevel=222; }')
    for i in range(len(walls)):
        udmf.append(f'sidedef {{ sector=0; texturemiddle="CXCHAFAB"; }}')
        udmf.append(f'linedef {{ v1={i}; v2={(i+1)%4}; sidefront={i}; blocking=true; }}')
    udmf.append('thing { x=0; y=-520; angle=90; type=1; skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; }')
    return make_wad("\n".join(udmf))

def build(folder, game):
    figures=roster()
    spots=positions(figures)
    script=(HERE/"hall.zs").read_text(encoding="utf8")
    for key, values in (("NAMES", [title for _,title in figures]), ("TYPES",[kind for kind,_ in figures])):
        script=script.replace("@"+key+"@", ", ".join(json.dumps(v,ensure_ascii=False) for v in values))
    script=script.replace("@TOTAL@",str(len(figures)))
    troop_stations=[i for i,(kind,_) in enumerate(figures) if kind in TROOPS]
    script=script.replace("@FIRST_TROOP@",str(troop_stations[0])).replace("@LAST_TROOP@",str(troop_stations[-1]))
    for index, marker in enumerate(("@XS@", "@YS@")):
        script=script.replace(marker,", ".join(str(point[index]) for point in spots))
    info='gameinfo { PlayerClasses="HallVisitor" EventHandlers="HallGuide" StatusBarClass="BaseStatusBar" }\nmap SALA976 "Sala de animaciones" { nointermission noautosequences }\n'
    script+="\n"+"\n".join(f"class HallForm{i} : HallPlayer {{}}" for i in range(14))
    models="\n".join(bindings(i) for i in range(14))
    with zipfile.ZipFile(game) as package:
        rest=package.read("caelum/data/rest_motion.modeldef").decode("utf8")
    blocks=re.findall(r"(?im)^Model CaelumDomingoPilotBody\s*\{[^}]+\}",rest)
    if not blocks:
        raise ValueError("The independent game has no Domingo rest frames")
    models+="\n"+"\n".join(b.replace("Model CaelumDomingoPilotBody","Model HallDomingo",1) for b in blocks)
    out=folder/"sala.pk3"
    with zipfile.ZipFile(out,"w") as archive:
        for name,content in (("maps/SALA976.wad",make_room(spots)),("MAPINFO",info),("MODELDEF",models),("ZSCRIPT",script)):
            archive.writestr(zipfile.ZipInfo(name,(1980,1,1,0,0,0)),content,compress_type=zipfile.ZIP_DEFLATED)
    return out

def controls(folder, check, visibility):
    settings=["snd_mastervolume 0","i_pauseinbackground false","vid_activeinbackground true","vid_lowerinbackground false",
              "vid_rendermode 4","vid_maxfps 60","vid_vsync 0","screenblocks 12","crosshair 0","show_messages false",
              "con_notifytime 0","freelook true","r_drawplayersprites false"]
    moves={"w":"+forward","a":"+moveleft","s":"+back","d":"+moveright","1":"netevent hall_home","2":"netevent hall_focus 1",
           "3":"netevent hall_focus 32","4":"netevent hall_focus 33","5":"netevent hall_focus 73","6":"netevent hall_focus 92","7":"netevent hall_focus 106",
           "g":"netevent hall_troops","f":"netevent hall_guard_face","8":"netevent hall_residents","9":"netevent hall_focus 107",
           "pgup":"netevent hall_next -1","pgdn":"netevent hall_next 1","rightarrow":"netevent hall_action 1",
           "leftarrow":"netevent hall_action -1","space":"netevent hall_pause","r":"netevent hall_auto"}
    settings.extend(f'bind {key} "{value}"' for key,value in moves.items())
    if check:
        sequence=["wait 100","netevent hall_test","wait 19","screenshot conjunto.png","wait 25",
                         "netevent hall_focus 33","wait 10","screenshot zupay.png","wait 8","netevent hall_focus 1",
                         "wait 260","screenshot tarot.png","wait 800","netevent hall_action 1","wait 8",
                         "netevent hall_pause","wait 15","netevent hall_next 1","wait 12","netevent hall_auto","wait 10",
                         "netevent hall_focus 106","wait 8","netevent hall_sample 1 40","wait 12",
                         "screenshot domingo.png","wait 7","netevent hall_hide 1","wait 9","screenshot fondo-domingo.png",
                         "wait 7","netevent hall_hide 0","wait 8"]
        for _ in range(4):
            sequence.extend(("netevent hall_guard_face","wait 3"))
        sequence.extend(("netevent hall_home","wait 3"))
        for _ in TROOPS:
            sequence.extend(("netevent hall_troops","wait 3"))
        for _ in RESIDENTS:
            sequence.extend(("netevent hall_residents","wait 3"))
        sequence+=["netevent hall_sample 4 42","wait 12","screenshot palomo.png","wait 5","quit"]
        settings.append("; ".join(sequence))
    if visibility:
        # Pause every actor and isolate the selected one in an image pair.
        # A difference in the central crop then has to come from that exhibit.
        settings.append("wait 90; netevent hall_sample 0 32; wait 8; exec visibility1.cfg")
        for slot in range(1,len(roster())+1):
            commands=[f"netevent hall_focus {slot}", "wait 10",f"screenshot seen{slot:03}.png","wait 3",
                      "netevent hall_hide 1","wait 9",f"screenshot empty{slot:03}.png","wait 3",
                      "netevent hall_hide 0","wait 4"]
            commands.append(f"exec visibility{slot+1}.cfg" if slot<len(roster()) else "quit")
            (folder/f"visibility{slot}.cfg").write_text("; ".join(commands)+"\n", encoding="ascii")
    path=folder/"sala.cfg"
    path.write_text("\n".join(settings)+"\n",encoding="ascii")
    return path

def verify(folder, figures):
    text=(folder/"motor.log").read_text(encoding="utf8",errors="replace")
    errors=re.findall(r"(?im)^.*(?:script error|VM execution aborted|unknown identifier|execution could not continue|model not found|invalid frame index|unknown texture|unknown command).*$",text)
    if errors:
        raise ValueError("\n".join(errors))
    rows=[tuple(map(int,row)) for row in re.findall(r"HALL audit (\d+) (\d+) (\d+) (\d+) (\d+) (\d+)",text)]
    if len(rows)!=len(figures):
        raise ValueError(f"Only {len(rows)} of {len(figures)} animation tracks completed")
    for slot,present,steps,changes,poses,clips in rows:
        player=slot<=14
        racial=2 if slot<=2 else 1 if slot<=4 else 3 if slot<=6 else 0
        if (not present or steps!=(511 if player else 16383 if figures[slot-1][0]=="CaelumPalomo" else 63) or changes<4 or
                player and (poses!=31 or clips!=(0xff0 | (1<<racial)))):
            raise ValueError(f"Incomplete exhibit: {slot} {figures[slot-1]} {steps} {changes} {poses} {clips}")
    for name in ("conjunto","zupay","tarot","palomo"):
        if not (folder/(name+".png")).is_file():
            raise ValueError("Missing native screenshot "+name)
    stations=[int(n) for n in re.findall(r"^HALL station (\d+)",text,re.M)]
    expected=[i for kind in RESIDENTS for i,(actor,_) in enumerate(figures,1) if actor==kind]
    faces=[int(n) for n in re.findall(r"^HALL guard face (\d+)",text,re.M)]
    if faces!=[1,2,3,0]:
        raise ValueError(f"Guard face shortcut visited {faces}")
    troop_stations=[i for i,(actor,_) in enumerate(figures,1) if actor in TROOPS]
    if stations[-len(expected)-len(troop_stations):-len(expected)]!=troop_stations:
        raise ValueError("Troop shortcut missed one or more roles")
    if stations[-len(expected):]!=expected:
        raise ValueError(f"Resident shortcut visited {stations[-len(expected):]}, expected {expected}")
    return {"performers":len(rows),"players":14,"enemy_roster":len(rows)-16,"rest_pilot":1,"palomo":1,"resident_shortcut":expected,"troop_shortcut":troop_stations,"guard_faces":faces,
            "minimum_frame_changes":min(row[3] for row in rows),"samples_per_modular_gesture":5}

def main():
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument("--game",type=Path,required=True)
    checks=args.add_mutually_exclusive_group()
    checks.add_argument("--check",action="store_true")
    checks.add_argument("--check-visibility",action="store_true")
    args.add_argument("--output",type=Path,default=ROOT/"build/sala-animada/sesiones")
    opt=args.parse_args()
    opt.output.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix="prueba-" if opt.check else "visita-",dir=opt.output)).resolve()
    game=opt.game.resolve(strict=True)
    engine=Path(os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe"))
    fixture=build(folder, opt.game)
    cfg=controls(folder,opt.check,opt.check_visibility)
    ini=folder/"sala.ini"
    ini.write_text("[GlobalSettings]\nlanguage=es\nvid_fullscreen=false\nvid_preferbackend=1\nsnd_mastervolume=0\n",encoding="utf8")
    cmd=[str(engine),"-nosound","-noautoload","-iwad",str(game),"-file",str(fixture),"-config",str(ini),
         "-savedir",str(folder),"-shotdir",str(folder),"-window","-width","1280","-height","720","+logfile",str(folder/"motor.log"),
         "+map","SALA976","+exec",str(cfg)]
    print("Sala de animaciones · WASD y ratón para recorrerla · Volumen 0 %",flush=True)
    with (folder/"motor-consola.log").open("wb") as log:
        result=subprocess.run(cmd,cwd=folder,stdout=log,stderr=log,timeout=320 if opt.check_visibility else 160 if opt.check else None)
    if result.returncode:
        raise SystemExit(f"GZDoom ({result.returncode}): {folder/'motor-consola.log'}")
    if opt.check_visibility:
        from PIL import Image, ImageChops
        counts={}
        for slot,(_,title) in enumerate(roster(),1):
            images=[]
            for prefix in ("seen","empty"):
                with Image.open(folder/f"{prefix}{slot:03}.png") as im:
                    width,height=im.size
                    images.append(im.convert("RGB").crop((width//4,height//5,width*3//4,height*4//5)))
            delta=ImageChops.difference(*images).convert("L").histogram()
            counts[f"{slot} {title}"]=sum(delta[12:])
        (folder/"visibilidad.json").write_text(json.dumps(counts,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
        missing=[key for key,size in counts.items() if size<64]
        if missing:
            raise ValueError("Missing visible exhibits: "+", ".join(missing))
    if opt.check:
        report=verify(folder,roster())
        report["fixture_sha256"]=hashlib.sha256(fixture.read_bytes()).hexdigest()
        (folder/"resultados.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print(report)

if __name__=="__main__":
    main()
