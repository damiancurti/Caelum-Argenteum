"""Bake inventory illustrations and pickup sprites from the equipped and ground meshes."""
from pathlib import Path
import json
import math
import re

from PIL import Image

from bake_world_figures import bindings
from render_native_sprites import SRC, ROOT, mesh, render

OUT=SRC/"graphics/caelum/equipment_illustrations"
GEAR="models/caelum/players/gear/"
MODULES=ROOT/"assets/source/art/worn_equipment_904/MODULES.json"


def icon(module,tier):
    key=module["module"]
    meshkey=key
    if key.startswith("w"):
        prefix=key.split("_")[0]
        if (SRC/(GEAR+prefix+f"_{tier}.md3")).exists():
            meshkey=prefix+f"_{tier}"
    else:
        prefix=key
    skin=meshkey+(f"_t{tier}" if tier>1 and (SRC/(GEAR+meshkey+f"_t{tier}.png")).exists() else "")
    # Ground armour has its neutral display pose. Wielded weapons and shields
    # show the fitted design and sit at their natural grip relative to the hand.
    meshpath=GEAR+("ground/" if key.startswith("a") else "")+meshkey+".md3"
    parts=[(meshpath,GEAR+skin+".png",{},0,(1.,1.,1.))]
    # Choose the broad side of each silhouette; a small elevation shows the
    # thickness of the boss, the crown of a helmet or the spine of the blade.
    # Favor the finished front of the book, the censer vents and the helmet opening.
    face_angles = {"w23": (286,), "w24": (270,), "a0_2": (24,), "a0_3": (24,)}
    angles=face_angles.get(prefix,(20,65,110,155))
    views=[render(parts,math.radians(a),.26,4,360)[0] for a in angles]
    pic=max(views,key=lambda im:im.getchannel("A").histogram()[255])
    if key.startswith("w") and pic.height>pic.width*1.35:
        pic=pic.rotate(-23,Image.Resampling.BICUBIC,expand=True)
    pic=pic.crop(pic.getbbox())
    pic.thumbnail((118,118),Image.Resampling.LANCZOS)
    canvas=Image.new("RGBA",(128,128))
    canvas.paste(pic,((128-pic.width)//2,(128-pic.height)//2))
    canvas.save(OUT/(prefix+f"_t{tier}.png"))


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    count=0
    for module in json.loads(MODULES.read_bytes()):
        key=module["module"]
        if key.startswith("w") and not key.endswith("_1"):
            continue
        for tier in (1,2,3):
            icon(module,tier)
            count+=1
    definitions={}
    # Jewelry and outer clothing have their own ground models and icon
    # registrations. Keep the painted source available as its model shader.
    accessories=set()
    for source in ("inventory_clothing","inventory_headwear","inventory_gloves","inventory_footwear","inventory_jewelry"):
        defs=(SRC/"caelum/data"/(source+".modeldef")).read_text()
        for folder,name,prefix in re.findall(r'Path "([^"]+)" Model 0 "([^"]+)" .*?FrameIndex (\w+) A 0 0',defs):
            full=folder+"/"+name
            clothing=prefix.startswith("WC")
            if not clothing and source!="inventory_jewelry":
                continue
            for tier in ((1,) if clothing else (1,2,3)):
                overrides={}
                for j,surface in enumerate(mesh(full)):
                    base=Path(surface.shader)
                    tuned=base.with_stem(base.stem+f"_t{tier}").as_posix()
                    if tier>1 and (SRC/tuned).is_file():
                        overrides[j]=tuned
                part=[(full,None,overrides,0,(1.,1.,1.))]
                # A jewelry mount carries its gem on the opposite side to its flat backing.
                yaw,elevation=(.95,.63) if clothing else (4.50,.45)
                im,_,_=render(part,yaw,elevation,4,256)
                im=im.crop(im.getbbox())
                im.thumbnail((114,114),Image.Resampling.LANCZOS)
                canvas=Image.new("RGBA",(128,128));canvas.paste(im,((128-im.width)//2,(128-im.height)//2))
                stem=prefix.lower() if clothing else Path(name).stem.lower()
                canvas.save(OUT/(stem+f"_t{tier}.png"))
                accessories.add((stem,tier))
            pic,(x,y),density=render([(full,None,{},0,(1.,1.,1.))],.7,.32,1.2,180)
            code=prefix+"A0"
            pic.save(OUT/(code.lower()+".png"))
            path=(OUT/(code.lower()+".png")).relative_to(SRC).as_posix()
            definitions[code]=f'Sprite "{code}", {pic.width}, {pic.height} {{ Offset {x}, {y} XScale {density:.6f} YScale {density*1.2:.6f} Patch "{path}", 0, 0 }}'
    for actor,states in bindings().items():
        if actor not in ("CaelumArmorPickup","CaelumShieldPickup","CaelumWeaponPickup"):
            continue
        for (prefix,frame),slots in states.items():
            parts=list(slots.values())
            pic,(x,y),density=render(parts,.65,.20,1.20,190)
            code=prefix+frame+"0"
            pic.save(OUT/(code.lower()+".png"))
            # Ground props may intentionally be built lying flat. Use their
            # native world origin for the floor and their real MODELDEF scale.
            path=(OUT/(code.lower()+".png")).relative_to(SRC).as_posix()
            definitions[code]=f'Sprite "{code}", {pic.width}, {pic.height} {{ Offset {x}, {y} XScale {density:.6f} YScale {density*1.2:.6f} Patch "{path}", 0, 0 }}'
    (SRC/"caelum/data/equipment_illustrations.textures").write_text("\n".join(v for _,v in sorted(definitions.items()))+"\n",encoding="utf8",newline="\n")
    print(f"{count} armor/weapon/shield and {len(accessories)} accessory illustrations, {len(definitions)} world states")


if __name__=="__main__":
    main()
