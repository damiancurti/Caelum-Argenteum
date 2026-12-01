"""Author's interactive atlas review. Keeps saves/config separate and starts GZDoom muted."""
import argparse
import ctypes
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/generators"))
from campaign_atlas import destinations
sys.path.insert(0,str(ROOT))
from atlas_save_compat import overlay_for
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_30"))
from cohort import build_cohort
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_27"))
from exhibit import COUNT as FAUNA_COUNT


def siege_setup(game, directory, total):
    # The player and the two officers each occupy one place in the living census.
    attackers=max(total-1-601,min(988,total-2,round((total-1)*0.625)))
    defenders=total-1-attackers
    directory.mkdir(exist_ok=True)
    addon=build_cohort(game,directory/"cohorte.pk3",attackers,defenders)
    print(f"Puerta sur · {attackers} atacantes + {defenders} defensores + tu personaje. Las máquinas se cuentan aparte.")
    return str(addon)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,help="Use an already packaged standalone game")
    start=parser.add_mutually_exclusive_group()
    start.add_argument("--animales",action="store_true",help="Open the complete 3D wildlife gallery on startup.")
    start.add_argument("--sala", action="store_true", help="Open the animation hall as soon as the atlas starts.")
    args=parser.parse_args()
    if args.game:
        game=args.game.resolve(strict=True)
    else:
        release=re.search(r"Current release: (\d+\.\d+\.\d+[a-z]?)", (ROOT/"README.md").read_text("utf8")).group(1)
        directory=ROOT/"build"/f"CaelumArgenteum-{release}-ciudades"
        game=directory/"caelum_argenteum.ipk3"
        if not game.is_file():
            directory.parent.mkdir(exist_ok=True,parents=True)
            with tempfile.TemporaryDirectory(dir=directory.parent,prefix="atlas-pack-") as staging:
                candidate=Path(staging)/"release"
                print("Preparando el juego independiente para el atlas…",flush=True)
                subprocess.run([sys.executable,str(ROOT/"build_release.py"),"--output",str(candidate)],cwd=ROOT,check=True)
                try:
                    candidate.rename(directory)
                except FileExistsError:
                    if not game.is_file():
                        raise RuntimeError(f"La carpeta de destino está incompleta: {directory}")
    engine=Path(os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe"))
    rows=destinations(ROOT)
    keys={str(row["numero"]):(row["lump"],row["titulo"]) for row in rows}
    keys.update({"3b":("CABARRAS","Barracas al Sud · barrios y quintas"),"4b":("CABAPLAN","Buenos Aires · cuatro barrios")})
    folder=ROOT/"build/issue937-prueba-del-autor";folder.mkdir(exist_ok=True,parents=True)
    shortcuts={"casa":("CABARRAS","house"),"flora":("CAAT47","plant"),"yerba":("CAAT47","yerba"),"carpincho":("CAAT24","wild"),
               "ñandú":("CAAT07","wild"),"guanaco":("CAAT53","wild"),"asedio":("MAP03","siege")}
    shortcuts.update({"nandu":shortcuts["ñandú"],"fauna":shortcuts["carpincho"]})
    shores={"rio":("CAAT19",-10838,9344,0),"lago":("CAAT55",13681,-10112,0),"mar":("CAAT62",-23230,-12032,180)}
    shores["río"]=shores["rio"]
    with zipfile.ZipFile(game) as package:
        homes={}
        for filename in package.namelist():
            match=re.fullmatch(r"maps/UH(\d{2})(\d{3})\.wad",filename,re.I)
            if match:
                sheet,unit=map(int,match.groups())
                homes.setdefault(sheet,set()).add(unit)
    visits=json.loads((ROOT/"assets/validation_regional_doors/visits.json").read_bytes())
    visits.update(json.loads((ROOT/"assets/validation_atlas_dwellings/visits.json").read_bytes()))
    visits={sheet:visit for sheet,visit in visits.items() if visit["unit"] in homes.get(int(sheet),())}
    overlay=folder/"habitat-review.pk3"
    with zipfile.ZipFile(overlay,"w") as z:
        scripts=['version "4.14.2"',(ROOT/"assets/validation_v5_18_26/review.zs").read_text("utf8")]
        scripts.append((ROOT/"assets/validation_atlas_water/shore_review.zs").read_text("utf8"))
        handlers=['CaelumHabitatReview','AtlasShoreReview']
        if homes:
            scripts.append((ROOT/"assets/validation_v5_18_29/urban_house_probe.zs").read_text("utf8"))
            handlers.append("UrbanHouseReview")
            scripts.append((ROOT/"assets/validation_urban_door_visibility/street_view.zs").read_text("utf8"))
            handlers.append("CA956StreetView")
        z.writestr("ZSCRIPT","\n".join(scripts))
        z.writestr("MAPINFO","gameinfo { AddEventHandlers="+", ".join(f'"{h}"' for h in handlers)+" }")
    config=folder/"galeria.ini"
    if not config.exists():config.write_text("[GlobalSettings]\nvid_fullscreen=false\nvid_preferbackend=1\nlanguage=es\nsnd_mastervolume=0\n",encoding="utf8")
    awake=ctypes.windll.kernel32.SetThreadExecutionState
    awake.argtypes=[ctypes.c_uint];awake.restype=ctypes.c_uint
    if not awake(0x80000001):
        raise OSError("Windows no pudo activar la solicitud temporal para impedir la suspensión.")
    try:
        print("\nCAELUM ARGENTEUM  ·  ATLAS DE CAMPAÑA\n")
        print("1–3  Prólogo       3b  Afueras de Barracas       4b  Barrios de Buenos Aires")
        print("15   Córdoba      78  Embarcadero lunar         79  Cráter        80  Palacio")
        print("\nElegí un número del 1 al 80. «lista» muestra todos los destinos.")
        print("5  Balanza del mercado     36  Tren del Cielo     68–71  Inmersión")
        print("En el atlas, Usar examina hitos y pistas. Las flechas conducen a otra zona.")
        print("Probá los cruces A–D en las dos ciudades y los emblemas junto al puesto P.")
        print("El audio está desactivado. Al salir del juego podés abrir otro mapa desde acá.")
        print("«pieles» abre los cinco modelos pintados de Buenos Aires.")
        print("Escribí casa, flora, yerba, carpincho, ñandú, guanaco o asedio para ir directo. En la casa, acercate y pulsá Usar.")
        if homes:
            print("casas 84 0 · primera casa del centro de Buenos Aires. casas 4 256 · barrio exterior.")
            print("casas lista muestra las ciudades y los números de vivienda. Usá la puerta para entrar y volver.")
        if visits:
            print("barrio te deja frente a una puerta de Barracas. barrio lista muestra los otros barrios.")
            print("barrio 4 abre Buenos Aires, barrio 15 Córdoba, barrio 27 Mendoza y barrio 5 el Mercado de los patios.")
        if "55" in visits or "56" in visits:
            print("barrio 55 te lleva a Nahuel Huapi y barrio 56 a los mallines. Acercate a la puerta y pulsá Usar.")
        print("asedio 100 · prueba con 100 combatientes contando al jugador. Podés elegir entre 3 y 1590.")
        print("Para comparar resoluciones, escribí asedio 100 720p o asedio 100 1080p.")
        print("río: Paraná   ·   lago: Nahuel Huapi   ·   mar: costa atlántica. Mirá abajo al avanzar para sumergirte.")
        print("ataques abre el escenario del bestiario. Elegí personaje y ataque con las flechas y repetí con Espacio.")
        print("rostros abre las siete familias; ropa te lleva a Mandinga y Zupay. ropa 24 muestra las brujas; ropa 40, la Solapa.")
        print("sala reúne a los jugadores y enemigos animados en una misma habitación.")
        print("gestos abre las animaciones del personaje modular.")
        print("ojos muestra al Lobizón. Probá ojos 68 para ver las siete cabezas del Tejú Jaguá.")
        print(f"animales abre el faunario completo. animales 13 a animales {FAUNA_COUNT} llevan a las razas domésticas y al ganado.")
        print("Los guardados de esta prueba están en",folder)
        first_visit = "sala" if args.sala else "animales" if args.animales else ""
        while True:
            try:key=first_visit or input("\nMapa, visita, lista, pieles, cargar o salir > ").strip().lower()
            except (KeyboardInterrupt,EOFError):break
            first_visit = ""
            if key in ("salir","q"):break
            if key == "sala":
                subprocess.run([sys.executable, "-X", "utf8", str(ROOT/"assets/validation_animation_hall/room.py"), "--game", str(game)], cwd=ROOT)
                continue
            if key=="lista":
                for row in rows:print(f'{row["numero"]:2}  {row["titulo"]}')
                print("3b  Barrios de Barracas\n4b  Barrios de Buenos Aires");continue
            if key=="pieles":
                result=subprocess.run([sys.executable,"-X","utf8",str(ROOT/"assets/validation_v5_18_21/animated_skins.py"),
                                       str(game),str(folder/"pieles"),"--interactive"],cwd=ROOT)
                if result.returncode:print("Revisá el registro del probador en",folder/"pieles")
                continue
            extra=[]
            save_folder=folder
            video=["-window"]
            launch_config=config
            parts=key.split()
            if parts and parts[0]=="animales":
                if len(parts)>2 or (len(parts)==2 and (not parts[1].isdecimal() or not 0<=int(parts[1])<=FAUNA_COUNT)):
                    print(f"Escribí animales o animales seguido del puesto, de 1 a {FAUNA_COUNT}.")
                    continue
                subprocess.run([sys.executable,"-X","utf8",str(ROOT/"assets/validation_v5_18_27/review.py"),
                                "--game",str(game),"--animal",parts[1] if len(parts)==2 else "0"],cwd=ROOT)
                continue
            if key=="ataques":
                subprocess.run([sys.executable,"-X","utf8",str(ROOT/"assets/validation_enemy_attack_motion/show.py"),"--game",str(game)],cwd=ROOT)
                continue
            if key in ("rostros", "gestos") or parts and parts[0] in ("ropa", "ojos"):
                if key == "gestos":
                    script = ROOT / "assets/validation_player_actions/review.py"
                    options = []
                else:
                    if len(parts) > 2 or len(parts) == 2 and not parts[1].isdecimal():
                        print(f"Escribí {parts[0]} y, si querés, el número del puesto.")
                        continue
                    first_station = {"rostros": "1", "ropa": "15", "ojos": "26"}
                    station = parts[1] if len(parts) == 2 else first_station[parts[0]]
                    script = ROOT / "assets/validation_v5_18_10/launch_gallery.py"
                    options = ["--station", station]
                subprocess.run([sys.executable,"-X","utf8",str(script),"--game",str(game),*options],cwd=ROOT)
                continue
            if len(parts)>1 and parts[0]=="asedio":
                if len(parts)>3 or not parts[1].isdecimal() or not 3<=int(parts[1])<=1590 or (len(parts)==3 and parts[2] not in ("720p","1080p")):
                    print("Escribí asedio y un total de 3 a 1590, incluido tu personaje.");continue
                total=int(parts[1])
                if len(parts)==3:
                    fullscreen=parts[2]=="1080p"
                    width,height=(1920,1080) if fullscreen else (1280,720)
                    launch_config=folder/f"asedio-{parts[2]}.ini"
                    if not launch_config.exists():
                        launch_config.write_bytes(config.read_bytes())
                    video=["-fullscreen" if fullscreen else "-window","-width",str(width),"-height",str(height)]
                    video.extend(["+vid_vsync","0","+vid_maxfps","0","+cl_capfps","0"])
                video.extend(["-rngseed","428"])
                save_folder=folder/f"asedio-{total}"
                extra.append(siege_setup(game,save_folder,total))
                entry=["+map","MAP03","+vid_fps","1"]
            elif parts and parts[0]=="barrio":
                if parts[1:]==["lista"]:
                    for sheet,visit in visits.items():
                        print(f'{sheet:>2}  {rows[int(sheet)-1]["titulo"]} · vivienda {visit["unit"]}')
                    continue
                sheet=parts[1] if len(parts)>1 else "3"
                if len(parts)>2 or sheet not in visits:
                    print("Escribí barrio lista para ver las visitas disponibles en esta versión.");continue
                visit=visits[sheet]
                launch_cfg=folder/"barrio.cfg"
                launch_cfg.write_text(f'wait 100; netevent urban952_seed; wait 8; netevent door956_view {visit["unit"]} {visit["distance"]} {visit.get("turn",0)}\n',encoding="ascii")
                entry=["+map",visit["map"],"+exec",str(launch_cfg)]
                print("Acercate a la puerta de madera y pulsá Usar. La puerta interior vuelve a esta calle.",flush=True)
            elif homes and parts and parts[0] in ("casa","casas"):
                if parts[1:]==["lista"]:
                    for sheet,units in sorted(homes.items()):
                        print(f"{sheet:2}  {len(units):3} viviendas · 0–{max(units)}")
                    continue
                if len(parts)>3 or any(not x.isdecimal() for x in parts[1:]):
                    print("Escribí casas <ciudad> <vivienda>, o casas lista.");continue
                sheet=int(parts[1]) if len(parts)>1 else 84
                unit=int(parts[2]) if len(parts)>2 else 0
                if unit not in homes.get(sheet,()):
                    print("Esa vivienda no figura en casas lista.");continue
                street={3:"CABARRAS",4:"CABAPLAN",84:"CABAIRES"}.get(sheet,f"CAAT{sheet:02d}")
                launch_cfg=folder/"house.cfg"
                launch_cfg.write_text(f"wait 100; netevent urban952_seed; wait 8; netevent urban952_aim {sheet} {unit} 0\n",encoding="ascii")
                entry=["+map",street,"+exec",str(launch_cfg)]
                print("Estás frente a la casa. Pulsá Usar para entrar.",flush=True)
            elif key in shores:
                name,x,y,angle=shores[key]
                launch_cfg=folder/"orilla.cfg"
                launch_cfg.write_text(f"wait 90; netevent urban952_seed; wait 4; netevent atlas_shore {x} {y} {angle}\n",encoding="ascii")
                entry=["+map",name,"+exec",str(launch_cfg)]
            elif key in shortcuts:
                name,action=shortcuts[key]
                launch_cfg=folder/"habitat.cfg"
                launch_cfg.write_text("wait 70; netevent review_"+action+"\n",encoding="ascii")
                entry=["+map",name,"+exec",str(launch_cfg)]
                if action=="siege":
                    print("La prueba empieza en la puerta sur. El despliegue completo tarda unos dos minutos.")
                    entry+=["+vid_fps","1"]
            elif key=="cargar":
                saves=sorted([*folder.glob("*.zds"),*folder.glob("asedio-*/*.zds")],key=lambda p:-p.stat().st_mtime)
                if not saves:print("Todavía no hay guardados de prueba.");continue
                for i,save in enumerate(saves,1):print(i,save.relative_to(folder))
                choice=input("Guardado > ").strip()
                if not choice.isdecimal() or not 1<=int(choice)<=len(saves):continue
                saved=saves[int(choice)-1]
                try:
                    compat=overlay_for(saved,game,folder/"atlas-compatibility")
                except ValueError as exc:
                    print("Para este guardado necesitás su versión de origen.",exc)
                    continue
                if saved.parent!=folder:
                    cohort=re.fullmatch(r"asedio-(\d+)",saved.parent.name)
                    if not cohort or not 3<=int(cohort[1])<=1590:
                        print("No se reconoce la población de esta prueba.");continue
                    save_folder=saved.parent
                    extra.append(siege_setup(game,save_folder,int(cohort[1])))
                if compat:extra.append(str(compat))
                entry=["-loadgame",saved.name]
            else:
                if key.isdecimal():key=str(int(key))
                if key not in keys:print("Escribí un número del 1 al 80, 3b o 4b.");continue
                name,title=keys[key];entry=["+map",name];print("\nAbriendo",title,flush=True)
            code=subprocess.call([str(engine),"-noautoload","-nosound","-iwad",str(game),"-file",str(overlay),*extra,"-config",str(launch_config),"-savedir",str(save_folder),
                                  *video,"+snd_mastervolume","0","+logfile",str(folder/"engine.log"),*entry],cwd=folder)
            if code:print("GZDoom salió con código",code,"·",folder/"engine.log")
    finally:awake(0x80000000)


if __name__=="__main__":main()
