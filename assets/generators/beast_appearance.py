"""Shape adult beast faces and modular fur using the native head coordinate system."""
import json
from math import sin, cos
import numpy as np
from character_mesh_frames import ROOT
from sculpted_character_art import Sculpt

DESIGN = json.loads((ROOT / "assets/source/art/player_families_903/BEAST_PROFILES.json").read_bytes())


def sculpt(model, face):
    if not face:
        return model
    profile = DESIGN["faces"][face]
    # Move every part of the snout together, including eyes, teeth, markings and nose.
    for part in model.parts:
        x, y, z = part.vertices.T
        skull = np.clip((z-143)/7, 0, 1)
        muzzle = np.clip((x-7)/7, 0, 1)
        ear = np.clip((z-163)/4, 0, 1)
        y *= 1 + skull*(profile["width"]-1) + muzzle*(profile["cheek"]-1)
        x += np.maximum(x-7, 0)*(profile["length"]-1)
        z += profile["bridge"]*muzzle + (profile["ear"]-1)*ear*(z-163)
    return model


def coat(family, female, style):
    # A separate fur overlay can be worn with any head of the same species.
    m = Sculpt()
    fur = DESIGN["species"][family]
    width = fur["width"]*(.95 if female else 1)
    length = fur["tuft"]
    groups = DESIGN["coats"][style]

    def lock(base, end, breadth, color):
        a, b = np.array(base), np.array(end)
        d = (b-a)*length
        mid = a + .54*d
        mid[0] += .45 if a[0]>0 else -.48
        m.sweep("head", color, [(*a,breadth,breadth*.58), (*mid,breadth*.74,breadth*.57),
                                (*(a+d),.07,.06)], 7)

    for side in (-1,1):
        if "brow" in groups:
            for i in range(5):
                u=i/4
                t=.41+.82*u
                x=fur["brow"]*1.33*cos(t)
                y=side*width*sin(t)
                z=161.55+.8*sin(u*3.14)
                lock((x,y,z), (x+.76, y+side*(1.66+u), z+.65-1.75*u), 1.06, "furcream")
        if "cheeks" in groups:
            for i in range(7):
                u=i/6
                x=4.8-i*1.32
                y=side*width*(.81+.12*sin(u*3.14))
                z=156.5+.9*cos(u*4)
                lock((x,y,z), (x-2.5, y+side*(3.3+1.35*sin(4*u)), z-4.2-4*u),
                     1.63, "furcream" if i<3 else "furshade" if i==5 else "fur")
        if "throat" in groups:
            for i in range(5):
                x=7.1-.38*i
                y=side*(.5+1.24*i)
                lock((x,y,149.5), (x+1.35,y+side*.7,139.6+i*1.24), 1.38, "furcream")
        if "nape" in groups:
            for i in range(8):
                a=.1+.17*i
                x=-1.4-9.1*cos(a)
                y=side*width*.89*sin(a)
                lock((x,y,160.5), (x-4.3*cos(a), y+side*3.3*sin(a),143+i*.94),
                     2.06, "fur" if i%3 else "furshade")
    if "crest" in groups:
        for i in range(9):
            x=6.9-i*1.68
            z=167.4-.065*(x+1.8)**2
            lock((x,0,z), (x-3.6,.42*sin(i),z+3.2+1.84*sin(i*.45)), 1.96,
                 "furshade" if i%3 else "fur")
    return m
