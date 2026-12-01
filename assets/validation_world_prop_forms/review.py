"""Review the original and both new site forms in GZDoom, or verify private native captures."""
import argparse
import json
import os
from pathlib import Path
from io import BytesIO
from hashlib import file_digest
import re
import subprocess
import sys
import time
import zipfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/"assets/generators"),str(ROOT/"assets/validation_animation_hall"),
              str(ROOT/"assets/validation_urban_door_visibility")]
from generate_world_prop_forms import MANIFEST, MODEL_DIR, SRC, model_blocks
from world_prop_forms import Original
from world_mineral_pickups import REG, donor_rows
from character_mesh_frames import read_model
from room import make_room
from bake_world_figures import read_blocks
from check_street_views import run_private

SELECTED=["environment_ca_tree_plains_ombu","land_resources_fiber_bush","environment_ca_rock_basalt",
          "resources_ca_vein_copper","rest_ca_rest_chair","luxury_ca_luxury_bed","wardrobe_closed","loose_raw_ruby","loose_raw_copper"]
NAMES=["Omb\u00fa","Arbusto de fibra","Basalto","Veta de cobre","Silla","Cama de lujo","Armario","Rubí en bruto","Mena de cobre"]


def gallery(folder):
    manifest=json.loads(MANIFEST.read_bytes())
    direct=dict(model_blocks(SRC/"MODELDEF"))
    loose={"loose_"+path.stem:(num,path,factor) for num,path,factor in donor_rows()}
    keys=SELECTED+[key for key in sorted(set(manifest["sources"])|set(loose)) if key not in SELECTED]
    types=[];scales=[];labels=[];definitions=[];classes=[]
    blocks=dict(read_blocks(SRC/"MODELDEF"))
    for i,key in enumerate(keys):
        if key in loose:
            num,path,factor=loose[key]
            if path.suffix==".md3":
                cloud=np.concatenate([m.positions[0] for m in read_model((SRC/path).read_bytes())])*factor
                size=max(np.ptp(cloud,axis=0))
            else:
                size=max(Original(SRC/path).span)*factor
            frame=f"M{num:03d}"
            classes.append(f"class WorldFormScenery{i} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY }} States {{ Spawn: {frame} A -1; Stop; }} }}")
            for f,letter in enumerate("ABC"):
                mesh=path if not f else MODEL_DIR/(f"loose_{path.stem}_{f}.md3")
                scale=factor if not f else 1
                definitions.append(f'Model WorldFormScenery{i} {{ Path "{mesh.parent.as_posix()}" Model 0 "{mesh.name}" Scale {scale} {scale} {scale} CorrectPixelStretch DontCullBackFaces FrameIndex {frame} {letter} 0 0 }}')
            labels.append(NAMES[i] if i<len(NAMES) else path.stem.replace("_"," "))
            types.append(frame);scales.append(92/size)
            continue
        path=Path(manifest["sources"][key]["source"])
        candidates=[a for a,b in manifest["actors"].items() if b==key and direct.get(a)==path]
        actor=min(candidates,key=lambda name:(name.startswith("CaelumMansion"),len(name),name))
        source=Original(SRC/path)
        factor=20 if actor in ("CaelumFiberBush","CaelumMansionSceneryShrub") else 1
        # The chosen ordinary rock or tree is the native 1x variant.
        if "Rock" in actor and "Half" in actor:factor=.5
        body=blocks[actor]
        sprite,letter=re.search(r"(?i)FrameIndex\s+(\w+)\s+(\w)",body).groups()
        classes.append(f"class WorldFormScenery{i} : Actor {{ Default {{ +NOINTERACTION +NOGRAVITY }} States {{ Spawn: {sprite} {letter} -1; Stop; }} }}")
        definitions.append(f"Model WorldFormScenery{i} {{ {body} }}")
        types.append(actor)
        scales.append(min(98/source.span[1],99/max(source.span[0],source.span[2]))/factor)
        labels.append(NAMES[i] if i<len(NAMES) else actor.removeprefix("Caelum"))
    script=(HERE/"gallery.zs").read_text(encoding="utf8")
    for token,values in [("LABELS",labels),("ACTORS",types),("KEYS",keys),("SCALES",[round(float(x),6) for x in scales])]:
        script=script.replace("@"+token+"@",", ".join(json.dumps(x,ensure_ascii=False) for x in values))
    script=script.replace("@COUNT@",str(len(types))).replace("@CLASSES@","\n".join(classes))
    output=folder/"gallery.pk3"
    with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("ZSCRIPT",script)
        z.writestr("MODELDEF","\n".join(definitions))
        z.writestr("MAPINFO",'gameinfo { PlayerClasses="WorldFormVisitor" AddEventHandlers="WorldFormGallery" StatusBarClass="BaseStatusBar" }\nmap FORMAS "Formas del paisaje" { nointermission }')
        room=make_room([(0,0)]).replace(b"lightlevel=222",b"lightlevel=255")
        for original,name,rgb in [(b"CXADOQUI","PWFL1014",(91,85,74)),(b"CXTABMUE","PWCE1014",(150,148,137)),(b"CXCHAFAB","PWWL1014",(120,119,106))]:
            room=room.replace(original,name.encode())
            image=Image.new("RGB",(96,96),rgb)
            if name=="PWFL1014":
                draw=ImageDraw.Draw(image);draw.line((0,0,95,0),fill=tuple(v-3 for v in rgb))
                draw.line((0,0,0,95),fill=tuple(v-3 for v in rgb))
            buf=BytesIO();image.save(buf,format="PNG")
            z.writestr(f"textures/{name}.png",buf.getvalue())
        z.writestr("maps/FORMAS.wad",room)
    return output


def engine(game,folder,entry,commands,addons=(),private=True):
    folder.mkdir(exist_ok=True,parents=True)
    cfg=folder/"review.cfg"
    cfg.write_text("\n".join(commands)+"\n",encoding="utf8")
    log=folder/"engine.log"
    flags=[os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe"),"-nosound",
           "-noautoload","-noerrordialog","-iwad",str(game)]
    if addons:flags.extend(["-file",*map(str,addons)])
    flags.extend(["-config",str(folder/"review.ini"),"-savedir",str(folder),"-shotdir",str(folder),"-window",
                  "-width","1088","-height","612","+logfile",str(log),"+vid_rendermode","4","+i_pauseinbackground","0",
                  "+vid_activeinbackground","1","+vid_lowerinbackground","0",*entry,"+exec",str(cfg)])
    if private:
        result=run_private(flags,folder,log,time.monotonic()+170)
    else:
        result=subprocess.run(flags,cwd=folder).returncode
    contents=log.read_text(encoding="utf8",errors="replace") if log.exists() else ""
    if result or any(t in contents for t in ["Script error","Execution could not continue","VM execution aborted","WORLD1014 ERROR"]):
        raise RuntimeError(str(log)+"\n"+contents[-1800:])
    return contents


def render_sheet(folder):
    cellw,cellh=242,140
    page=Image.new("RGB",(860,36+len(NAMES)*(cellh+4)),(43,46,45))
    draw=ImageDraw.Draw(page)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",16)
    for j,label in enumerate(("Base","Forma 1","Forma 2")):
        draw.text((125+cellw*j+84,7),label,fill="white",font=font)
    # The original engine captures are available alongside the sheet. Use the
    # exact same camera, common crop and exposure for all three copies.
    gamma=[min(255,round(255*(v/255)**.80)) for v in range(256)]*3
    for i,title in enumerate(NAMES):
        with Image.open(folder/f"sample{i}--1.png") as img:blank=np.asarray(img.convert("RGB"),dtype=int)
        H,W=blank.shape[:2]
        views=[];mask=np.zeros((H,W),dtype=bool)
        for f in range(3):
            with Image.open(folder/f"sample{i}-{f}.png") as img:a=np.array(img.convert("RGB"))
            views.append(Image.fromarray(a));mask|=np.max(np.abs(a.astype(int)-blank),axis=2)>12
        mask[:int(H*.16)]=False;mask[int(H*.84):]=False
        yy,xx=np.where(mask)
        if len(xx)==0:raise ValueError(title)
        margin=max(8,round(max(np.ptp(xx),np.ptp(yy))*.055))
        rect=(xx.min()-margin,yy.min()-margin,xx.max()+margin+1,yy.max()+margin+1)
        for j,img in enumerate(views):
            band=img.crop(rect).point(gamma)
            band.thumbnail((cellw-4,cellh-2),Image.Resampling.LANCZOS)
            page.paste(band,(130+j*cellw+(cellw-band.width)//2,36+i*(cellh+4)+(cellh-band.height)//2))
        draw.text((7,36+i*(cellh+4)+cellh//2-9),title,fill="white",font=font)
    page.save(folder/"world-forms.jpg",quality=94)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game",required=True,type=Path)
    parser.add_argument("--out",type=Path,default=ROOT/"build/world-forms")
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--prepare-only",action="store_true")
    args=parser.parse_args()
    folder=args.out.resolve();folder.mkdir(exist_ok=True,parents=True)
    files=[gallery(folder)]
    if args.prepare_only:return
    commands=["vid_maxfps 60","vid_vsync 0","cl_capfps 1","screenblocks 12","r_drawplayersprites 0","crosshair 0","show_messages 0","con_notifytime 0",
              'bind pgdn "netevent formas_next 1"','bind pgup "netevent formas_next -1"','bind r "netevent formas_turn"']
    if args.check:
        seq=["wait 40"]
        for i in range((len(json.loads(MANIFEST.read_bytes())["sources"])+len(json.loads(REG.read_bytes())))):
            seq.append(f"netevent formas_go {i}; wait 2")
        for i in range(len(SELECTED)):
            seq.append(f"netevent formas_go {i}; wait 13; screenshot forms{i}.png; wait 4")
            for f in (-1,0,1,2):
                seq.append(f"netevent formas_focus {f}; wait 12; screenshot sample{i}-{f}.png; wait 2")
        seq.append("netevent formas_go 0; wait 5; save forms1014; wait 15; quit")
        # GZDoom reads config lines in bounded chunks. Chaining short scripts
        # keeps waits serialized even for the complete catalog.
        groups=[seq[i:i+7] for i in range(0,len(seq),7)]
        for i,group in enumerate(groups):
            if i+1<len(groups):group.append(f'exec "{(folder/f"part{i+1}.cfg").as_posix()}"')
            (folder/f"part{i}.cfg").write_text("; ".join(group)+"\n",encoding="utf8")
        commands.append(f'exec "{(folder/"part0.cfg").as_posix()}"')
    log=engine(args.game.resolve(),folder,["+map","FORMAS"],commands,files,args.check)
    if args.check:
        total=(len(json.loads(MANIFEST.read_bytes())["sources"])+len(json.loads(REG.read_bytes())))
        seen=set(map(int,re.findall(r"WORLD1014 SHOW (\d+)",log)))
        assert seen==set(range(total)),(len(seen),total)
        samples={}
        for i,key in enumerate(SELECTED):
            images=[]
            for f in (-1,0,1,2):
                with Image.open(folder/f"sample{i}-{f}.png") as image:
                    width,height=image.size
                    crop=image.crop((int(width*.30),int(height*.24),int(width*.7),int(height*.76)))
                    images.append(np.array(crop.convert("RGB"),dtype=int))
            def difference(a,b):
                return int(np.count_nonzero(np.max(np.abs(a-b),axis=2)>12))
            counts=[difference(images[a],images[b]) for a,b in ((0,1),(0,2),(0,3),(1,2),(1,3),(2,3))]
            if min(counts)<100:raise ValueError((key,counts))
            samples[key]=counts
        with args.game.open("rb") as f: digest=file_digest(f,"sha256").hexdigest()
        report={"engine":"GZDoom 4.14.2 Vulkan","ipk3_sha256":digest,"gallery_constructed":total,"threshold":"Pixels differing by over 12 RGB levels in the same camera and crop.",
                "comparison_order":["empty/original","empty/first","empty/second","original/first","original/second","first/second"],"pixels":samples}
        (folder/"native-gallery.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        render_sheet(folder)


if __name__=="__main__":main()
