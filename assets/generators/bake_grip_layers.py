"""Split the authored grip into complementary palm and finger masks at the registered pivot."""
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import find_objects, label
import re
from render_native_sprites import SRC, FINISH

# Coordinates are normalized to the connected hand silhouette. Some older
# sheets contain isolated pixels far from that silhouette, away from the grip.
FINGERS={
    0: [(0,0),(.44,0),(.50,.13),(.36,.19),(.28,.22),(.27,.56),(.21,.65),(0,.68)],
    3: [(.53,0),(1,0),(1,.48),(.79,.48),(.77,.36),(.80,.20),(.62,.19)],
    5: [(0,0),(.44,0),(.50,.26),(.32,.32),(.28,.56),(.18,.74),(0,.73)],
    6: [(.39,.24),(.50,.02),(.66,0),(.67,.23),(.81,.21),(.89,.01),(1,0),(1,.47),(.87,.58),(.62,.59),(.57,.49)],
}


def generate():
    registry=[]
    definitions=[]
    out=SRC/"graphics/caelum/grip_layers";out.mkdir(exist_ok=True,parents=True)
    catalogue=(SRC/"TEXTURES").read_text()
    for hand,points in FINGERS.items():
        block=re.search(r'Sprite "DH%02dA0".*?Offset (\d+),\s*(\d+)'%hand,catalogue,re.S)
        pivot=tuple(map(int,block.groups()))
        for variant in range(-1,37):
            base=(f"sprites/caelum/first_person/v1/hands/FH{hand:02}A0.png" if variant<0 else
                  f"graphics/caelum/appearance/hands/{variant}/FH{hand:02}.png")
            source=FINISH/base
            with Image.open(source) as original:
                im=original.convert("RGBA")
            alpha=np.array(im.getchannel("A"))
            ids,n=label(alpha>62)
            if not n:raise ValueError(f"Empty grip {base}")
            top,left=find_objects(ids)[np.argmax(np.bincount(ids.flat)[1:])]
            x,y=left.start,top.start
            w,h=left.stop-x,top.stop-y
            mask=Image.new("1",im.size)
            ImageDraw.Draw(mask).polygon([(round(x+u*(w-1)),round(y+v*(h-1))) for u,v in points],fill=1)
            selection=np.asarray(mask,dtype=bool)
            images=[]
            for side,keep in enumerate((~selection,selection)):
                piece=im.copy()
                piece.putalpha(Image.fromarray(np.where(keep,alpha,np.uint8(0))))
                images.append(piece)
                path=out/f"h{hand}_{variant+1}_{side}.png";piece.save(path)
                sprite="I"+f"{(list(FINGERS).index(hand)*38+variant+1)*2+side:03}"
                definitions.append(f'Sprite "{sprite}A0", {im.width}, {im.height} {{ NoTrim Offset {pivot[0]}, {pivot[1]} Patch "{path.relative_to(SRC).as_posix()}", 0, 0 }}')
                registry.append(f"    H{hand}V{variant+1}S{side}: {sprite} A -1; Stop;")
            restored=Image.alpha_composite(*images)
            if not np.array_equal(np.asarray(restored)[alpha>0],np.asarray(im)[alpha>0]):
                raise ValueError(f"Grip alpha or pigment lost: {base}")
    data=SRC/"caelum/data"
    (data/"grip_layers.textures").write_text("\n".join(definitions)+"\n",encoding="utf8",newline="\n")
    (data/"CaelumGripLayers.zs").write_text("class CaelumGripLayers : Actor\n{\n    States (Weapon, Overlay) {\n"+"\n".join(registry)+"\n    }\n}\n",encoding="utf8",newline="\n")
    print(f"{len(registry)//2} grip variants. All split masks reconstruct their original layer exactly.")


if __name__=="__main__":
    generate()
