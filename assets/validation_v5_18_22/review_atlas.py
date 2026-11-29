"""Author's interactive atlas review. Keeps saves/config separate and starts GZDoom muted."""
import argparse
import ctypes
import os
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


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",type=Path,help="Use an already packaged standalone game")
    args=parser.parse_args()
    if args.game:
        game=args.game.resolve(strict=True)
    else:
        directory=ROOT/"build/CaelumArgenteum-5.18.26-argentina"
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
    overlay=folder/"habitat-review.pk3"
    with zipfile.ZipFile(overlay,"w") as z:
        z.writestr("ZSCRIPT",'version "4.14.2"\n'+(ROOT/"assets/validation_v5_18_26/review.zs").read_text("utf8"))
        z.writestr("MAPINFO",'gameinfo { AddEventHandlers="CaelumHabitatReview" }')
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
        print("Los guardados de esta prueba están en",folder)
        while True:
            try:key=input("\nMapa, visita, lista, pieles, cargar o salir > ").strip().lower()
            except (KeyboardInterrupt,EOFError):break
            if key in ("salir","q"):break
            if key=="lista":
                for row in rows:print(f'{row["numero"]:2}  {row["titulo"]}')
                print("3b  Barrios de Barracas\n4b  Barrios de Buenos Aires");continue
            if key=="pieles":
                result=subprocess.run([sys.executable,"-X","utf8",str(ROOT/"assets/validation_v5_18_21/animated_skins.py"),
                                       str(game),str(folder/"pieles"),"--interactive"],cwd=ROOT)
                if result.returncode:print("Revisá el registro del probador en",folder/"pieles")
                continue
            extra=[]
            if key in shortcuts:
                name,action=shortcuts[key]
                launch_cfg=folder/"habitat.cfg"
                launch_cfg.write_text("wait 70; netevent review_"+action+"\n",encoding="ascii")
                entry=["+map",name,"+exec",str(launch_cfg)]
                if action=="siege":
                    print("La prueba empieza en la puerta sur. El despliegue completo tarda unos dos minutos.")
                    entry+=["+vid_fps","1"]
            elif key=="cargar":
                saves=sorted(folder.glob("*.zds"),key=lambda p:-p.stat().st_mtime)
                if not saves:print("Todavía no hay guardados de prueba.");continue
                for i,save in enumerate(saves,1):print(i,save.name)
                choice=input("Guardado > ").strip()
                if not choice.isdecimal() or not 1<=int(choice)<=len(saves):continue
                saved=saves[int(choice)-1]
                try:
                    compat=overlay_for(saved,game,folder/"atlas-compatibility")
                except ValueError as exc:
                    print("Para este guardado necesitás su versión de origen.",exc)
                    continue
                if compat:extra.append(str(compat))
                entry=["-loadgame",saved.name]
            else:
                if key.isdecimal():key=str(int(key))
                if key not in keys:print("Escribí un número del 1 al 80, 3b o 4b.");continue
                name,title=keys[key];entry=["+map",name];print("\nAbriendo",title,flush=True)
            code=subprocess.call([str(engine),"-noautoload","-nosound","-iwad",str(game),"-file",str(overlay),*extra,"-config",str(config),"-savedir",str(folder),
                                  "-window","+snd_mastervolume","0","+logfile",str(folder/"engine.log"),*entry],cwd=folder)
            if code:print("GZDoom salió con código",code,"·",folder/"engine.log")
    finally:awake(0x80000000)


if __name__=="__main__":main()
