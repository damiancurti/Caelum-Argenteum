"""Paint a continuous scalp and taper individual hair locks in player space."""

from functools import lru_cache
from io import BytesIO
import json
from math import cos, pi, sin

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from character_mesh_frames import ROOT, Surface
from sculpted_character_art import Piece

PROFILES = json.loads((ROOT / "assets/source/art/player_families_903/HAIR_PROFILES.json").read_bytes())["profiles"]


def build_locks(model, style, shell, hem):
    profile = PROFILES[style]
    curl, crown = profile["curl"], profile["crown"]
    sweep, part = profile["sweep"], profile["part"]
    rng = np.random.default_rng(1029 + style)
    long = profile["length"] > 10
    cut = profile.get("cut")
    tied = cut in ("bun", "tail")
    # The same strand coordinate follows the fall of the hair from crown to tips.
    # Keep the angular seam at the nape and twist only the upper part of the scalp.
    def position(t, v, lift=0., tip=0.):
        direction = np.tanh((t-part)*3) if long else 1.
        angle = t - (sweep * direction * max(0, cos(t)) + .22*sin(t-part)) * (1-v)**1.12
        if not long:
            angle -= .14 * sin(pi*v) * max(0, cos(t))
        angle += curl * .046*sin(13*v + 5*t + .55*sin(8*t))*sin(pi*v)
        if tied:
            angle -= .68*sin(t)*sin(pi*v)
        top = 170.1 + crown
        z = top - (top - hem(angle))*(1-cos(.5*pi*v)) - tip
        rise = max(0, (z - 164)/(top - 164))
        ripple = .083*cos(21*t + .32*sin(7*t)) + .046*sin(13*t + 4*v)
        ripple += curl*(.48 + .31*cos(12*t + 1.8*sin(10*v+3*t)))
        ripple -= .54*max(0,cos(angle))*v**7
        offset = (ripple + lift) * min(1, v*7)
        if long:
            wave = min(1, max(0, (160-z)/8))
            offset += curl*.76*sin((z-143)*.68+3*t)*wave
            angle += curl*.088*cos((z-143)*.68+3*t)*wave
        x, y, z = shell(angle, z)
        return (x + offset*cos(angle)*(1-rise), y + offset*sin(angle)*(1-rise), z + offset*rise)

    def patch(rows, texture, closed=False):
        width = len(rows[0])
        faces = []
        for i in range(len(rows)-1):
            for j in range(width-1):
                a = i*width+j
                b = a+width
                faces.extend(((a,b,b+1), (a,b+1,a+1)))
        if closed:
            # Turn the hem in towards the scalp instead of spanning the face with a flat disk.
            last = np.array(rows[-1])
            last[:, :2] *= .82
            last[:, 2] += .86
            # The underside has its own vertical grain, even where the hair
            # falls abruptly beside an ear. It never samples a stretched edge.
            a = (len(rows)+1)*width
            rows.extend((rows[-1], last))
            for index in (-2, -1):
                edge = rows[index]
                texture.append([(.27 + .024*np.hypot(x,y), .048 + (173-z)*.012) for x,y,z in edge])
            for j in range(width-1):
                b = a+j
                faces.extend(((b-width,b,b+1),(b-width,b+1,b+1-width)))
        model.parts.append(Piece("head", np.vstack(rows), np.array(faces), np.vstack(texture)))

    rows, tex = [], []
    angles = np.linspace(-pi, pi, 65)
    for v in np.linspace(0, 1, 17):
        rows.append([position(t, v) for t in angles])
        tex.append([((t+pi)/(2*pi), .006+.603*v) for t in angles])
    patch(rows, tex, True)

    # Each strip has a rounded cross section. The ends drift apart over the
    # forehead and temples, with longer loose ends at the back.
    if tied:
        rows, tex = [], []
        for h in np.linspace(0, 1, 16):
            row, uv = [], []
            if cut == "bun":
                x, z = -8.7, 176.3-11.6*h
                radius = 5.85*sin(pi*h)**.56
            else:
                x, z = -11.1-4.35*sin(1.9*h), 160.5-24.8*h
                radius = 3.35*sin(pi*h)**.65 + 1.22*max(0,1-3*h)
            for t in np.linspace(-pi,pi,25):
                r = radius*(1+.084*sin(9*t+4*h))
                row.append((x+r*cos(t),1.12*r*sin(t),z))
                uv.append(((t+pi)/(2*pi), .01+.59*h))
            rows.append(row)
            tex.append(uv)
        patch(rows, tex)
    count = profile["locks"]
    for k in range(count + 14):
        fine = k >= count
        t = ((k+rng.uniform(-.26,.26))/count*2*pi-pi if not fine
             else rng.uniform(-1.65,1.65))
        phase = rng.uniform(0, 2*pi)
        start = rng.uniform(.12,.42) if not fine else .62
        width = pi/count * rng.uniform(.78,1.34) * (.24 if fine else 1)
        fall = rng.uniform(.26, 1.65) * (1 + .85*max(0,-cos(t)))
        if fine:
            fall += .53
        if long and 1.10 < abs(t) < 1.48:
            fall += rng.uniform(2.8, 5.8)
        if long and fine and k < count + 6:
            # Frame each side of the face with a few different lengths.
            t = (-1 if k % 2 else 1) * (1.33+.04*(k-count))
            width *= 2.7
            fall += 5.8 + (k-count)*.56
        band = k % 12
        rows, tex = [], []
        if tied or cut=="crop":
            fall *= .38
        for a in np.linspace(0, 1, 11 if curl else 10):
            progress = start + (1-start)*a
            taper = max(.018, 1 - max(0., (a-.62)/.38)**1.32)
            lift = (.3 + .48*curl) * sin(pi*a)**.68
            drift = .052*sin(phase+4*a) + .071*curl*sin(phase+10*a)
            drift += .24*sweep*(a-.5)*max(0., cos(t))
            if long and 1.0 < abs(t) < 2.1:
                drift *= .38
            # The root slips beneath the shell. The ridge and tip stay proud.
            edge = -.29*(1-a)**8 + .14*a
            tip = fall*a**2
            row, uv = [], []
            for s in (-1., -.28, .28, 1.):
                theta = t + drift + s*width*taper
                if long and fine and k < count + 6:
                    theta += .13*a**2*(1 if t > 0 else -1)
                height = edge + lift*(1-s*s) + curl*.27*sin(12*a+phase)*s
                row.append(position(theta,progress,height,tip))
                uv.append(((band+.50+.44*s)/12, .645+.347*a))
            rows.append(row)
            tex.append(uv)
        patch(rows, tex)


def surface(model, shader, transform):
    # Hair uses both axes of the texture. Directional lighting and fiber color
    # are baked together, so the shared palette-cell shader must not remap V.
    vertices, faces, uv = [], [], []
    offset = 0
    for p in model.parts:
        vertices.append(transform(p))
        faces.append(p.triangles + offset)
        uv.append(p.uv)
        offset += len(p.vertices)
    return Surface(np.concatenate(vertices, axis=1), np.vstack(faces), np.vstack(uv), shader)


@lru_cache(maxsize=None)
def fibers(style):
    # Periodic, multiscale strand bundles. Neighboring filaments share a wave,
    # but vary in length and reflect light in different places.
    rng = np.random.default_rng(1029 + style)
    curl = PROFILES[style]["curl"]
    y, u = np.mgrid[:512,:1024].astype(float)
    u = (u+.5)/1024
    strip = y>=320
    v = np.where(strip, (y-320)/192, y/320)

    def noise(x, h, across, along):
        values = rng.normal(size=(along+4, across))
        return map_coordinates(values, [h*along+1, x*across], order=3, mode="grid-wrap")

    theta = 2*pi*u
    wave = np.sin(5*v+3*theta)+.46*np.sin(8*v-7*theta)
    twist = .009*wave + (.009+.006*curl)*np.sin(4*v+theta)
    twist += curl*(.012*np.sin(12*v+5*theta)+.004*np.sin(19*v-8*theta))
    x = u + twist*np.where(strip,.48,1.) + .0036*noise(u,v,16,3)
    x += .0012*noise(x,v,44,5)
    locks = noise(x, v, 29, 2)
    group = noise(x, v, 96, 2)
    strand = noise(x, v, 370, 2) + .58*noise(x,v,835,4)
    value = .85 + .082*locks + .094*group + .14*strand
    value += .047*noise(x,v,290,13) + .025*noise(u,v,820,94)
    value -= .19*np.maximum(0, -noise(x,v,45,2)-.45)
    ridge = np.sin(pi*(u*12 % 1))
    value *= np.where(strip, .69+.35*ridge**.75, 1.)
    value *= .68 + .32*np.sin(np.pi*(.03+.94*v))**.72
    halo = .46+.075*np.sin(3*theta)+.048*locks
    glint = np.exp(-((v-halo)/(.089+curl*.026))**2)
    shine = glint*np.maximum(0, .35+.35*strand+.21*group)
    shine += .24*np.maximum(0, strand-1.05)
    shade = .92+.085*np.cos(theta+2.3)
    return (value*shade)[:,:,None], shine[:,:,None]


@lru_cache(maxsize=None)
def paint(style, rgb):
    value, shine = fibers(style)
    tint = np.asarray(rgb,dtype=float)
    color = tint * value + shine * (.19*tint + np.array([24,21,19]))
    im = Image.fromarray(np.uint8(np.clip(np.rint(color), 0, 255)))
    buf = BytesIO()
    im.save(buf, format="PNG", compress_level=6)
    return buf.getvalue()
