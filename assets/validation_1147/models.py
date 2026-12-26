"""Private unarmed skins for existing cast members and playable body types."""
import json
from types import SimpleNamespace

import numpy as np

import poses as sheet
from motion import LEFT_CURL, LEFT_THUMB, LEFT_TIP, BONE, CARDS, CURL, TIPS, INDEX, LONG_INDEX, LONG_ARM, LONG_CURL, LONG_THUMB, THUMB, JOINTS, MODELS, ROOT, SOURCE, encode_iqm, read_rig
from character_mesh_frames import read_model

PRIVATE = "models/caelum/rehearsal/"
RIG = "models/caelum/rig/"
PARTS = ("shirt","trousers","boots","belt","hands")


def rigid(length,bone):
    indices = np.zeros((length,4),dtype="u1")
    weights = indices.copy()
    indices[:,0],weights[:,0] = bone,255
    return indices,weights


def fit(body,part,beak=False):
    mesh,arrays,names = read_rig(f"players/b{body}_{part}")
    assert names == JOINTS
    ids,weights = arrays[4].copy(),arrays[5].copy()
    points = mesh.positions[0]
    if part=="hands":
        # Keep the index independent when the other fingers close.
        # Each side has a palm, four separate fingers and a thumb.
        assert len(points)==600 and (points[:300,1]<0).all()
        ids[106:144,0] = INDEX
        ids[144:258,0] = CURL
        ids[258:300,0] = THUMB
        ids[406:558,0] = LEFT_CURL
        ids[558:600,0] = LEFT_THUMB
        hinge = sheet.FINGER[2]-sheet.TIP_DISTANCE
        end = np.rint(255*np.clip(hinge+.5-points[406:558,2],0,1)).astype("u1")
        ids[406:558,1] = LEFT_TIP
        weights[406:558,0],weights[406:558,1] = 255-end,end
    if part=="shirt":
        # Stock cuffs also follow the hand. Decouple their twist from the palm
        # and pin the sleeve loops near the wrist and elbow to the two links.
        for side in "RL":
            a,b,h = [BONE[x+side] for x in ("arm","fore","hand")]
            ids[ids==h] = b
            mask = ((ids==b)|(ids==a)).any(1) & (points[:,2]<119)
            z = points[mask,2]
            w = np.rint(255*np.clip((z-103)/11,0,1)).astype("u1")
            ids[mask] = [a,b,0,0]
            weights[mask] = np.column_stack((w,255-w,np.zeros((len(z),2))))
    if beak or body>=4:
        for name,n in zip(("armR","foreR","handR"),LONG_ARM):
            ids[ids==BONE[name]] = n
        ids[ids==CURL] = LONG_CURL
        ids[ids==THUMB] = LONG_THUMB
        ids[ids==INDEX] = LONG_INDEX
    if part=="hands":
        knuckle = sheet.LONG_FINGER if beak or body>=4 else sheet.FINGER
        hinge = knuckle[2]-sheet.TIP_DISTANCE
        for joint,tip in TIPS.items():
            vertices = ids[:,0]==joint
            end = np.rint(255*np.clip(hinge+.5-points[vertices,2],0,1)).astype("u1")
            ids[vertices,1] = tip
            weights[vertices,0],weights[vertices,1] = 255-end,end
    return mesh,ids,weights


def resident(files,name):
    # Match the actual wardrobe topology instead of using the armed idle frame.
    catalog = json.loads((ROOT/"assets/source/art/resident_models/wardrobes.json").read_bytes())
    row = next(r for r in catalog["actors"] if r[0]==name)
    body = row[2]
    stem = name.lower()
    original = read_model((MODELS/f"residents/{stem}.md3").read_bytes())
    support = []
    for index,part in enumerate(PARTS):
        mesh,ids,weights = fit(body,part,name=='Palomo')
        assert np.allclose(original[index].positions[0],mesh.positions[0],atol=.02)
        support.append((ids,weights))
    # Costume and shoulders remain separate from arm motion. Preserve the
    # original seated drape of the loose coat by pinning its hem to the hips.
    def costume(mesh):
        ids,w = rigid(len(mesh.uv),BONE["chest"])
        ids[mesh.positions[0][:,2]<103,0] = BONE["pelvis"]
        return ids,w
    if name=="Palomo" or name.startswith("Prisoner"):
        layers = original
        for i,s in enumerate(original[5:]):
            support.append(rigid(len(s.uv),BONE["head"]) if i==0 or (i==1 and body!=8) else costume(s))
        for layer in layers:
            layer.shader = f"models/caelum/residents/{stem}.png"
    else:
        layers = read_model((MODELS/f"cast/{stem}.md3").read_bytes())
        unarmed = original[:5]+original[6+int(row[4] is not None):]
        support.extend(costume(s) for s in unarmed[5:])
        rest = np.concatenate([s.positions[0] for s in unarmed])
        offset = 0
        for layer in layers:
            if offset < len(rest):
                end = offset+len(layer.uv)
                layer.positions[0] = rest[offset:end]
                offset = end
            else:
                support.append(rigid(len(layer.uv),BONE["head"]))
        assert offset==len(rest)
    ids,w = (np.concatenate(items) for items in zip(*support))
    offset = 0
    # Keep the cast export's original material boundaries.
    slots = []
    for i,layer in enumerate(layers):
        end = offset+len(layer.uv)
        filename = PRIVATE+stem+str(i)+".iqm"
        files[filename] = encode_iqm([layer],ids[offset:end],w[offset:end],JOINTS)
        slots.append((filename,layer.shader))
        offset = end
    assert offset==len(ids)
    return slots


def player(files,body):
    slots = []
    skins = "models/caelum/players/"
    portraits = "models/caelum/portraits/players/"
    tone = 1
    skin = 6+(body-6)//2*3+tone if body>=6 else 3+tone if body in (2,3) else tone
    for part in PARTS:
        filename = f"players/b{body}_{part}.iqm"
        path = RIG+filename
        if part in ("shirt","hands"):
            mesh,ids,w = fit(body,part)
            path = PRIVATE+filename
            files[path] = encode_iqm([mesh],ids,w,JOINTS)
        slots.append((path,(portraits if skin<3 else skins)+f"hskin{skin}.png" if part=="hands" else RIG+f"b{body}.png"))
    head = f"head{body}_0"
    slots.append((RIG+("portraits/" if body<2 else "")+"players/"+head+".iqm",
                  (portraits if body<2 else skins)+head+f"_{tone}.png"))
    cut = ("hair" if body<6 else "mane")+str(body)+"_1"
    slots.append((RIG+"players/"+cut+".iqm", skins+(cut+"_1" if body<6 else head+f"_{tone}")+".png"))
    return slots


def quad(vertices):
    return SimpleNamespace(positions=[np.array(vertices,float)],uv=np.array([[0,1],[1,1],[1,0],[0,0]],float),
                           faces=np.array([[0,1,2],[0,2,3]]))


def furniture(boxes):
    # Seat height follows the underside of the seated trousers in frame 122.
    pieces = []
    for center,size in boxes:
        for axis in range(3):
            for sign in (-1,1):
                corners = np.roll([[sign,-1,-1],[sign,1,-1],[sign,1,1],[sign,-1,1]],axis,axis=1)
                pieces.append(quad(corners*size*.5+center-SOURCE["seat"][1][BONE["pelvis"]]))
    return encode_iqm(pieces,*rigid(len(pieces)*4,BONE["pelvis"]),JOINTS)


def props(files):
    files[PRIVATE+"seat.iqm"] = furniture(sheet.STOOL)
    slots = [(PRIVATE+"seat.iqm","models/caelum/world/mate/wood.png")]
    for side,names in ((-1,sheet.CARD_FACES),(1,["back"])):
        for i,name in enumerate(names):
            face = quad([(side*.09,y*side,z) for y,z in [(-4,-6),(4,-6),(4,6),(-4,6)]])
            bones = CARDS if side==1 else [CARDS[i]]
            binding = [rigid(4,n) for n in bones]
            path = PRIVATE+name+".iqm"
            files[path] = encode_iqm([face]*len(bones),*(np.concatenate(a) for a in zip(*binding)),JOINTS)
            slots.append((path,"graphics/caelum/naipes/"+name+".png"))
    return slots


def figures(files,cast=sheet.CAST):
    looks = {name:resident(files,name) for name in cast}
    for i,family in enumerate(sheet.FAMILIES):
        for sex in range(2):
            looks[family+(" / F" if sex else " / M")] = player(files,i*2+sex)
    extras = props(files)
    count = max(map(len,looks.values()))
    commands = []
    def change(slot,entry,condition):
        model,skin = entry
        for path in entry:
            assert path in files or (ROOT/"src"/path).exists() or (ROOT/"src/filter/game-doom"/path).exists(),path
        folder,m = model.rsplit("/",1)
        textures,s = skin.rsplit("/",1)
        return f'A_ChangeModel(\'None\',{slot},"{folder}",\'{m}\',{slot},"{textures}",\'{s}\',{condition});'
    for i,slots in enumerate(looks.values()):
        commands.append(f"case {i}:")
        for j in range(count):
            commands.append(change(j,slots[j] if j<len(slots) else slots[0],"0" if j<len(slots) else "CMDL_HIDEMODEL"))
        commands.append("break;")
    seat = change(count,extras[0],"sit ? 0 : CMDL_HIDEMODEL")
    cards = [change(count+j,entry,"show ? 0 : CMDL_HIDEMODEL") for j,entry in enumerate(extras[1:],1)]
    return list(looks),count+len(extras),"\n".join(commands),seat,"\n".join(cards)
