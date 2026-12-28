"""Compare perceived light on an isolated, single-player map with the project engine."""
import argparse
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"validation_1147"))
from terminal import DEFAULT_ENGINE, DEFAULT_GAME, SETTINGS, ROOT
from stage import stage, skyfiles


def build(path):
    # Replace only the player camera boost inside this disposable session.
    source = ROOT/"src/caelum/world/CaelumLighting.zs"
    vision = source.read_text("utf8")
    marker = "        double deficit=Max(0.,CaelumLightData.CLEAR_AIM-CaelumLighting.Incident(body));"
    assert vision.count(marker)==1
    vision = vision.replace(marker, "        if(user!=null && !multiplayer)return;\n"+marker)
    files = {"caelum/world/CaelumLighting.zs":vision, "ZSCRIPT":'version "4.14.2"\n#include "room.zs"\n',
             "room.zs":(HERE/"room.zs").read_bytes(), "maps/MAROOM.wad":stage(),
             "MAPINFO":'gameinfo { AddEventHandlers="CA1161LightRoom" }\nmap MAROOM "Luz y distancia" { nointermission sky1="CAH01D",0 sky2="CCFAIR",0 doublesky }\n'}
    files.update(skyfiles())
    with zipfile.ZipFile(path,"w") as z:
        for key,blob in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(key),blob)


def commands(check):
    cfg = ["wait 85","event lux_close","netevent lux_start","wait 12","event lux_close",
           "r_drawplayersprites 0","crosshair 0","fov 80","show_messages 0"]
    keys = {"uparrow":"scene 1","downarrow":"scene -1","pgup":"light 1","pgdn":"light -1",
            "leftarrow":"adjust -1","rightarrow":"adjust 1","space":"compare","h":"hide",
            "z":"adapt 0","a":"adapt 1","t":"adapt 2","home":"home"}
    keys.update(dict(i="guide",c="next",q="kind -1",e="kind 1",w="range 5",s="range -5",f="attack",
                     u="depth 5",j="depth -5",b="blind",r="show",k="fire 0",l="fire 1",g="auto",
                     v="focus 0",m="focus 2",n="focus 1",d="day 1",o="time -30",p="time 30",y="zoom"))
    keys["0"]="eclipse"
    keys["6"]="water"
    keys["7"]="noon"
    cfg.extend(['gl_lights 1','bind x "toggle gl_lights"'])
    keys.update({str(i+1):f"stat {x}" for i,x in enumerate((0,25,50,75,100))})
    cfg.extend(f'bind {k} "netevent lux_{v}"' for k,v in keys.items())
    if check:
        for base,full in [(0,0),(0,1),(32,1),(112,0),(112,1),(144,1),(192,1),(208,1),(255,1)]:
            for stat in (0,50,75,100):
                cfg.extend([f"netevent lux_case {base} {stat} {full}","wait 12","netevent lux_log",
                            f"screenshot lux-{base}-{stat}-{full}.png","wait 2"])
        cfg.extend(["netevent lux_case 32 50 0","wait 3","netevent lux_compare","wait 2","netevent lux_log",
                    "netevent lux_compare","wait 2","netevent lux_log","wait 6"])
        def snap(tag,*events,delay=14):
            cfg.extend('netevent lux_'+e for e in events)
            cfg.extend([f"wait {delay}","netevent lux_read",f"screenshot {tag}.png","wait 3"])
        snap("normal","home")
        snap("far","range 85","stat 100")
        snap("wisp","range -90","case 0 0 0","kind 3")
        snap("beast","kind 1")
        snap("fire","range 15","fire 0",delay=14)
        snap("light","fire 1",delay=24)
        snap("fight","kind -2","range -20","case 255 0 0","attack",delay=45)
        snap("cave","attack","next","range 95")
        snap("deep","next","depth 95")
        snap("dive","depth -65")
        snap("midday","probe 0 773 1")
        snap("full","probe 7 210 2")
        snap("quarter","probe 0 1200 2")
        snap("new","probe 3 60 0")
        snap("red","eclipse")
        snap("help","guide")
        snap("blind","home","blind","range -10")
        snap("reveal","show")
        snap("sun","noon")
        snap("surface","home","water")
        for d in range(5,101,5):
            snap(f"water-{d}","depth 5")
        cfg.extend(["wait 4","quit"])
    return cfg


def verify(folder,log):
    from PIL import Image, ImageStat
    samples = re.findall(r"LUX BASE=(\d+) P=(\d+) ADAPT=(\d+) A=([\d.]+) V=([\d.]+) N=(\d+) REAL=(\d+)",log)
    assert len(samples)==38 and "LUX READY" in log,log[-900:]
    assert [int(x[1]) for x in samples[-2:]]==[0,50]
    for base,stat,dark,adj,visible,native,real in samples:
        light=float(base)
        a=max(light,min(192,light*(1+.5*int(dark)/1050)))
        v=a+(255-a)*int(stat)/100
        assert abs(a-float(adj))<.0001 and abs(v-float(visible))<.0001
        assert int(v+.5)==int(native)==int(real),(base,stat,adj,visible,native,real)
    for full in (0,1):
        means=[]
        for level in (0,50,75,100):
            pic=Image.open(folder/f"lux-112-{level}-{full}.png").convert("L")
            w,h=pic.size
            means.append(round(ImageStat.Stat(pic.crop((w//5,h//2,4*w//5,4*h//5))).mean[0],2))
        print("Mean gray at 112, adaptation",full,means,flush=True)
        assert all(a<b for a,b in zip(means,means[1:])),means
    extra=[dict(re.findall(r"(\w+)=([\d.-]+)",line)) for line in log.splitlines() if line.startswith("TEST room=")]
    assert len(extra)==40,len(extra)
    assert extra[1]['target']=="100.000" and extra[16]['target']=="5.000"
    assert extra[16]['actor']==extra[17]['actor']
    assert all(extra[i]['field']=="255.000" and extra[i]['real']=="0" for i in (2,3))
    assert extra[5]['shots']=="2" and float(extra[6]['target'])<5
    assert extra[7]['field']=="0.000" and extra[7]['real']=="255"
    assert extra[8]['water']=="3" and extra[8]['real']=="0" and extra[9]['real']=="166"
    assert extra[10]['real']=="255" and 0<int(extra[11]['real'])<=32 and extra[13]['real']=="0"
    assert float(extra[14]['moon'])>0 and extra[14]['shadow']=="1.000"
    sun=Image.open(folder/"sun.png").convert("L")
    w,h=sun.size
    center=sun.crop((w//2-2,h//2-2,w//2+2,h//2+2))
    assert center.getextrema()[1]>220
    def gray(dx):
        x=w//2+int(dx*h)
        return ImageStat.Stat(sun.crop((x,h//2-4,x+6,h//2+4))).mean[0]
    assert gray(.02)>gray(.1)+10
    means=[]
    for i,probe in enumerate(extra[19:]):
        assert int(probe['depth'])==5*i and int(probe['water'])>=2
        assert int(probe['real'])==int(.5+255*(100-5*i)/100)
        name=f"water-{5*i}" if i else "surface"
        picture=Image.open(folder/(name+".png")).convert("L")
        means.append(round(ImageStat.Stat(picture.crop((0,h*.18,w,h*.81))).mean[0],2))
    print("Submerged luminance, 0 to 100 m",means)
    assert all(b<a for a,b in zip(means,means[1:])),means
    print("PASS 38 light readings, two progressions and 40 range/sky/depth probes")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,default=DEFAULT_ENGINE)
    parser.add_argument("--game",type=Path,default=DEFAULT_GAME)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    folder=ROOT/"build/1161"/str(time.time_ns())
    folder.mkdir(parents=True)
    print(folder,flush=True)
    build(folder/"room.pk3")
    (folder/"session.ini").write_text(SETTINGS)
    cfg=commands(args.check)
    for i in range(0,len(cfg),45):
        rows=cfg[i:i+45]
        if i+45<len(cfg):
            rows.append(f"exec next{i+45}.cfg")
        (folder/f"next{i}.cfg").write_text("; ".join(rows)+"\n")
    cmd=[str(args.engine.resolve(strict=True)),"-noautoload","-iwad",str(args.game.resolve(strict=True)),
         "-file","room.pk3","-config","session.ini","-savedir",str(folder),"-window","-width","1280",
         "-height","720","+logfile","engine.log","+map","MAROOM",
         "+exec","next0.cfg"]
    if args.check:
        from assets.validation_urban_door_visibility.check_street_views import run_private
        rc=run_private(cmd,folder,folder/"engine.log",time.monotonic()+140)
    else:
        with (folder/"stdout.log").open("wb") as out:
            proc=subprocess.Popen(cmd,cwd=folder,stdout=out,stderr=subprocess.STDOUT)
            print("GZDoom",proc.pid,flush=True)
            rc=proc.wait()
    log=(folder/"engine.log").read_text("utf8",errors="replace")
    assert rc==0 and 'VM execution aborted' not in log,log[-750:]
    if args.check:
        verify(folder,log)


if __name__=="__main__":
    main()
