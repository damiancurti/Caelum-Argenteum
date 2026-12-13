"""Register skin and fur to the neutral player sculpt, before fitting or animation."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from character_mesh_frames import ROOT
from sculpted_character_art import MATERIALS
from sculpted_humanoid import FACE_PROFILES, skull_profile

ART = ROOT / "assets/source/art"
SOURCE = ART / "player_families_903"
STUDY = json.loads((SOURCE / "SPECIES_STUDY.json").read_bytes())
CAT = json.loads(Path(__file__).with_name("appearance_catalog.json").read_bytes())
HUMANS = ROOT / "src/models/caelum/portraits/players"
# Separate padded islands keep wet highlights and the short hair on the muzzle
# independent of the neck and cheek fur. Longitudinal grain follows each tuft.
CHARTS = {
    "bridge": (0, 0), "nose": (1, 0), "chin": (0, 1), "pad": (1, 1),
    "iris": (0, 2), "ear": (1, 2), "fur": (0, 3), "furshade": (1, 3),
    "furcream": (0, 4), "mark": (1, 4)
}


def ramp(lo, hi, value):
    t = np.clip((value-lo)/(hi-lo), 0, 1)
    return t*t*(3-2*t)


def span(values):
    return (values-values.min())/max(float(np.ptp(values)), .001)


def mix(first, second, amount):
    return first + (second-first)*np.asarray(amount)[..., None]


def material(part):
    column, row = np.floor(part.uv[0]*[8, 4]).astype(int)
    return MATERIALS[row*8+column]


def chart(name, u, v):
    x, y = CHARTS[name]
    return np.column_stack((.625+(x+.04+.92*np.clip(u, 0, 1))*.1875,
                            (y+.04+.92*np.clip(v, 0, 1))*.2))


def local(part):
    return ((part.uv*[8, 4] % 1 - .035)/.93).T


def humanoid(part, form, variant, pupils, shell):
    sex, goblin = form%2, form>=4
    x, y, z = part.vertices.T
    name = material(part)
    if part.eye:
        # Retain the dark rim and pupil in their original material cells.
        if name == "dark":
            return np.tile([.94, .92], (len(x), 1))
        side = np.sign(y.mean())
        _, py, pz = pupils[side]
        center = (.806, .117) if name=="pupil" else (.928, .117)
        return center+np.column_stack((y-py+.11*side, pz-z+.07))/[48., 16.]
    if name=="ear" or (name=="skin" and abs(y).max()>13 and len(y)<12):
        return np.column_stack((.754+.23*span(abs(y)), .31+.44*(1-span(z))))
    props = FACE_PROFILES["proportions"][variant]
    width = (8.55 if sex else 9.15)*props["width"]
    jaw = (.65*.95 if sex else .77)*props["jaw"]
    rings = np.asarray(skull_profile(width, jaw))
    radius = np.interp(z, rings[:, 0], rings[:, 4])
    lateral = y/(1.14 if goblin else 1)
    # The large rings already own two copies of the center-front seam.
    # Their side and back follow the original loft. Smaller pieces (nose,
    # lips and lids) use a continuous interval straddling the middle of the face.
    projected = np.arcsin(np.clip(lateral/radius, -1, 1))
    if part is shell[0] or part is shell[1]:
        turn, _ = local(part)
        angle = turn*2*np.pi
        signed = np.where(turn>.5, angle-2*np.pi, angle)
        weight = (1-ramp(.95, 1.43, abs(signed)))*ramp(144, 148, z)
        angle = angle+(projected-signed)*weight
    else:
        angle = projected
    return np.column_stack((.158+.57*angle/(2*np.pi), np.clip((171-z)/35, .001, .999)))


def animal(part, pupils, shell, mane):
    x, y, z = part.vertices.T
    name = material(part)
    u, v = local(part)
    if mane:
        return chart(name, u, v)
    if part is shell[0] or part is shell[1]:
        return np.column_stack((.006+.612*u, np.clip((169-z)/33, .005, .995)))
    if name in ("iris", "pupil"):
        # Tangent across the lens. Do not sample the source animal's eyes.
        side = np.sign(y.mean())
        px, py, pz = pupils[side]
        across = (y-py)*np.cos(.81)-(x-px)*side*np.sin(.81)
        return chart("iris", .5+across/6.7, .5+(pz-z)/3.0)
    if name in ("mark", "dark", "lip"):
        return chart("mark", u, v)
    if name=="nose":
        return chart(name, span(y), 1-span(z))
    if name=="ear" or (name=="furshade" and z.max()>165):
        return chart("ear", 1-span(abs(y)), 1-span(z))
    if name=="fur" and abs(y.mean())<2:
        # The tapered muzzle is a sweep. Preserve the lateral fall of the
        # coat around the flanks as the bridge narrows towards the nose.
        return chart("bridge", .65*span(y)+.35*abs(2*u-1),
                     .68*span(x)+.32*(1-span(z)))
    if name=="furcream" and abs(y.mean())<2:
        return chart("chin", span(y), span(x))
    if name=="furcream":
        return chart("pad", span(abs(y)), 1-span(z))
    if name=="furshade" and len(z)==48:
        # The sculpted lids sit outside the dark limbal rim. They wear
        # the same short hair as the surrounding brow.
        angle = np.arctan2(y, x+.3)/(2*np.pi) % 1
        return np.column_stack((.006+.612*angle, (169-z)/33))
    return chart(name, span(abs(y)), 1-span(z))


def registration(model, form, key):
    """Make one UV map for all cuts and poses. Only the texture coordinates vary."""
    mane = key.startswith("mane")
    variant = int(key.split("_")[1])
    pupils = {np.sign(p.vertices[:, 1].mean()): p.vertices.mean(0)
              for p in model.parts if material(p)=="pupil"}
    if not mane and set(pupils)!=set((-1,1)):
        raise ValueError(f"Missing modeled eye on {key}")
    shell = model.parts[:2]
    values = {id(p): (animal(p, pupils, shell, mane) if form>=6
                      else humanoid(p, form, variant, pupils, shell)) for p in model.parts}
    for uv in values.values():
        if not (np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1):
            raise ValueError(f"Invalid portrait UV on {key}")
    return lambda piece: values[id(piece)]


def sample(pixels, u, v):
    coords = np.broadcast_arrays(v*(pixels.shape[0]-1), u*(pixels.shape[1]-1))
    return np.stack([map_coordinates(channel, coords, order=1, mode="nearest")
                     for channel in pixels.transpose(2,0,1)], axis=-1)


def rect(image, bounds, u, v):
    left, top, right, bottom = bounds
    return sample(image, left+(right-left)*u, top+(bottom-top)*v)


def grid(width, height):
    return np.meshgrid((np.arange(width)+.5)/width, (np.arange(height)+.5)/height)


def rgb(colors):
    return Image.fromarray(np.uint8(np.rint(np.clip(colors, 0, 255))))


def skin(form, variant, tone):
    sex = form%2
    # Use the exact age registration and clean eye sockets of the human wrap.
    # On Caelith the three canonical colors determine hue, including the nape.
    with Image.open(HUMANS / f"head{sex}_{variant}_{tone if form>=4 else 0}.png") as source:
        source = np.asarray(source.convert("RGB"), dtype=np.float32)
    u, v = grid(1280, 480)
    turns = (u-.158)/.57
    # The pointed ears are separate pieces. Keep the round human auricle
    # off the temple underneath them.
    raw = (turns+.5)%1
    side = np.abs(raw-.5)
    area = (1-ramp(.033,.061,np.abs(side-.25)))*ramp(.30,.35,v)*(1-ramp(.535,.59,v))
    raw += np.sign(raw-.5)*area*(.081-.5*(side-.25))
    colors = sample(source, .02+.64*raw, v)
    if form<4:
        tint = np.asarray(CAT["caelith_tones"][tone], float)
        light = colors @ np.array([.37,.48,.15])
        ref = np.median(light[(v>.77) & (v<.88) & (u<.71)])
        depth = np.clip(light/ref, .12, 1.85)
        # Keep texture contrast on the saturated cheek planes and avoid
        # clipping the green or red channel on a bright forehead.
        colors = depth[...,None]*(.80*tint+.20*tint.mean())
        colors += (np.maximum(depth-1., 0)**1.25)[...,None]*(255.-tint)*.29
    else:
        # Give the strongly projecting goblin cheeks some weathering from
        # the project's Pombero study without transplanting its features.
        with Image.open(ART/"pombero_455/face-v1.png") as image:
            detail = np.asarray(image.convert("RGB"), dtype=np.float32)[545:715,165:321].mean(2)
        grain = (detail-np.median(detail))/max(float(detail.std()),1.)
        grain = map_coordinates(grain, [v*780,turns*1300], order=1, mode="reflect")
        colors *= (1+.051*np.clip(grain,-2.1,2.1))[...,None]
    # Skin and cartilage in a separate island for the triangular ears.
    colors[:, int(.74*u.shape[1]):] = 0
    ear = (u>.744) & (v>.285) & (v<.78)
    a, b = (u[ear]-.754)/.23, (v[ear]-.31)/.44
    normal = np.median(colors[(v>.75) & (v<.93) & (u<.70)],axis=0)
    folds = .89+.16*a-.37*np.exp(-((b-.68+.34*a)/.18)**2)+.22*np.exp(-((b-.39+.24*a)/.07)**2)
    fine = sample(source, .30+a*.05, .81+b*.07).mean(1)
    cartilage = sample(source, .50+.042*(a-.5), .347+.19*b).mean(1)
    folds += .22*(fine/np.median(fine)-1)+.46*(cartilage/np.median(cartilage)-1)
    colors[ear] = (normal*[1.09,.89,.87])*folds[:,None]
    for center, half in ((.806,.026), (.928,.058)):
        patch = (abs(u-center)<half) & (abs(v-.117)<.081)
        colors[patch] = sample(source, u[patch]-center+.83, v[patch]-.117+.30)
    colors[(u>.88)&(v>.81)] = [50.,33.,29.]
    return rgb(colors)


@lru_cache(maxsize=1)
def sources():
    sheet = SOURCE / STUDY["source"]
    if sha256(sheet.read_bytes()).hexdigest()!=STUDY["sha256"]:
        raise ValueError("Unregistered animal study")
    with Image.open(sheet) as image:
        animals = np.array(image.convert("RGB"), dtype=np.float32)
    with Image.open(ART/STUDY["fur_source"]) as image:
        fur = np.array(image.convert("RGB"), dtype=np.float32)
    return animals, fur


def fur_field(number, u, v):
    # Mirror each edge before repeating. The hair direction runs from roots to tips.
    tile = sources()[1]
    left, top = number%4, number//4
    x = (left+.035+.93*abs((u%2)-1))/4
    y = (top+.035+.93*abs((v%2)-1))/3
    fiber = sample(tile, x, y)
    average = fiber.mean((0,1))
    return np.clip(fiber/np.maximum(average, 1), .17, 2.45)


def fur(form, variant, tone):
    index = (form-6)//2
    spec = STUDY["animals"][index]
    cx, cy, half, rx, ry = spec["eyes"]
    animals, _ = sources()
    n = animals.shape[0]//2
    left, top = n*(index%2), n*(index//2)
    face = animals[top:top+n,left:left+n]
    multiplier = np.array(CAT["fur_multipliers"][tone])
    dye = np.asarray(CAT["world_fur_hand_tones"][index])*multiplier
    cream = .46*dye+np.array([116,107,91])
    frost = STUDY["frost"][variant]

    # Main skull. Match the model's angular eye landmarks, then replace the
    # reference eye entirely, retaining a shadow in the sculpted orbit.
    u, v = grid(720, 512)
    theta = ((u*.625-.006)/.612)*2*np.pi
    angle = np.arctan2(np.sin(theta), np.cos(theta))
    z = 169-33*v
    lateral = np.interp(abs(angle), [0,.81,1.25,1.70,2.55,np.pi],
                        [0,half,.277,.35,.399,.411])
    sx = cx+np.sign(angle)*lateral
    sy = np.interp(z, [136,146,152,159.15,168,169],
                   [.954,.797,cy+.164,cy,spec["top"],spec["top"]])
    orbit = np.hypot((lateral-half)/rx,(sy-cy)/ry)
    # Only the corneal polygons carry the iris. The adjacent fur and lids
    # use shadowed brow hair, including on the leanest head shape.
    eye_free = cy-ry*1.52 + .012*np.sin(41*sx)
    front = sample(face, sx, sy)
    shadow = sample(face, sx, eye_free)*(.25+.55*ramp(.32,1.65,orbit))[...,None]
    front = mix(shadow,front,ramp(1.00,1.60,orbit))
    front *= multiplier
    # The longer hair follows the jaw around the neck and joins the nape
    # without copying the face, ears or the backdrop to the back of the head.
    q = angle/np.pi
    phase = .13*variant+.37*(form%2)
    grain = fur_field(spec["base"], q*1.61+.13*np.sin(3*angle)+phase,
                      v*1.77+.13*np.cos(angle*2))
    tuft = np.exp(-((z-147)/5.8)**2)*ramp(.56,.96,np.cos(angle))
    coat = mix(dye, cream, tuft*.66)
    coat *= (1+.62*(grain-1))*(.78+.09*np.cos(angle)+.07*np.sin(z*.51))[...,None]
    # Blend the jaguar study into the spotted coat while keeping its gold tone.
    if index==3:
        front = mix(front, dye, .34)
    weight = (1-ramp(1.03,1.75,abs(angle)))*ramp(147.7,154,z)*(1-ramp(166.4,168.5,z))
    skull = mix(coat, front, weight)
    skull *= 1+.09*(grain-1)
    skull = mix(skull, .56*skull+.44*grain*[225,219,203], frost*ramp(144,158,z))
    colors = np.empty((512,1152,3))
    colors[:,:720] = skull

    for name, (col, row) in CHARTS.items():
        start, end = round(row*512/5), round((row+1)*512/5)
        x, y = grid(216, end-start)
        x, y = np.clip((x-.04)/.92,0,1), np.clip((y-.04)/.92,0,1)
        filament = fur_field(spec["base"] if name!="furcream" else spec["accent"],
                             x*.6+phase, y*.8+.09*np.sin(x*4))
        tip = spec["nose"][1]
        if name=="nose":
            # Isolate the wet leather from the fur on the reference snout.
            nose = rect(face, spec["nose"], .04+.92*x, .06+.89*y)
            mask = ramp(.38,.52, np.hypot(x-.5,y-.5))
            texels = mix(nose, filament*[49.,36.,32.],mask*.95)
        elif name=="ear":
            texels = rect(face,spec["ear"],x,y)*multiplier
            texels = mix(texels,filament*dye,.22)
        elif name=="bridge":
            texels = sample(face,cx+(x-.5)*.146, cy-.015+(tip-cy+.026)*y)*multiplier
            texels = mix(texels, dye*filament, .28)
        elif name=="pad":
            texels = sample(face, cx+.097+.093*x, tip-.009+.151*y)*multiplier
            texels = mix(texels, cream*filament, .16+frost*.57)
        elif name=="chin":
            texels = sample(face,cx+(x-.5)*.18, spec["nose"][3]+.054+.048*y)*multiplier
            texels = mix(texels,cream*filament,.39)
        elif name=="iris":
            dx, dy = (x-.5)*6.7, (y-.5)*3
            radius = np.hypot(dx,dy)
            a = np.arctan2(dy,dx)
            fibers = 1+.12*np.sin(53*a+radius*5)+.07*np.cos(32*a+radius*8)
            iris = np.array([[178,136,64],[130,81,41],[163,149,86],[181,134,64]])[index]
            iris = .88*iris+.12*np.array(FACE_PROFILES["eyes"]["iris_rgb"][variant])
            iris = iris*(fibers*(.85+.32*dy))[...,None]
            texels = mix([32.,24.,19.], iris, ramp(.42,.51,radius)*(1-ramp(1.03,1.42,radius)))
            texels = mix(texels,[235.,233.,214.],np.exp(-((dx+.23)**2+(dy+.23)**2)/.021))
        else:
            base = {"fur":dye, "furshade":.68*dye, "furcream":cream,
                    "mark":np.array([37.,26.,22.])}[name]
            texels = base*filament*(.83+.24*y)[...,None]
        colors[start:end,720+col*216:720+(col+1)*216] = texels
    return rgb(colors)


def texture(stem):
    form, variant, tone = map(int, stem[4:].split("_"))
    return (skin if form<6 else fur)(form,variant,tone)
