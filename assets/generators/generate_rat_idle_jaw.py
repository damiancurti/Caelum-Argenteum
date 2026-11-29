"""Bake the giant rat's idle jaw from its production sculpture and preserve directional fallbacks."""
from pathlib import Path
import struct

import numpy as np
from PIL import Image

from character_mesh_frames import encode
from generate_native_creatures import DESIGN, MODELS, SRC, posed, rodent, rotation
from sculpted_character_art import Sculpt, surfaces


def rat_idle():
    pieces = rodent()
    mouth = Sculpt()
    # The two short lower incisors lean back against the upper pair. The tongue
    # and inner lip occupy the jaw and follow its joint at the back of the skull.
    for side in (-1, 1):
        mouth.sweep("jaw","fang",[(62.4,side*1.22,23.6,.77,.7),
                                  (64.3,side*1.22,24.6,.64,.7),
                                  (65.0,side*1.22,25.4,.31,.42)],8)
    mouth.oval("jaw","lip",(58.1,0,24.7),(6.55,3.36,1.15),14,7)
    lower = pieces + mouth.parts
    neutral = np.vstack([p.vertices for p in pieces])
    scale = DESIGN["rat"][1] / np.ptp(neutral[:,2])
    floor = min(posed(p,"rat","ratga")[:,2].min() for p in pieces)
    def samples(piece):
        closed = posed(piece,"rat","ratga")
        return np.stack([(rotation(closed,(48,0,25),"y",angle) if piece.joint=="jaw" else closed)
                         for angle in (0,15,31,15)])*scale-[0,0,floor*scale]
    return encode("Giant rat idle jaw",surfaces(lower,"models/caelum/creatures/rat/ratga.png",samples))


def offset(path):
    with path.open("rb") as stream:
        stream.read(8)
        while header := stream.read(8):
            size,kind = struct.unpack(">I4s",header)
            if kind == b"grAb":
                return struct.unpack(">ii",stream.read(size))
            stream.seek(size+4,1)
    raise ValueError(f"Missing authored sprite origin in {path}")


def fallbacks():
    lines = []
    for base,bank,letters in (("actors/giant_rat/RATGA","RJAW","ABCD"),("transport/CHRSA","CHRS","BCD")):
        for direction in range(1,9):
            relative = Path(f"sprites/caelum/{base}{direction}.png")
            source = SRC/relative
            with Image.open(source) as image:
                w,h = image.size
            x,y = offset(source)
            for letter in letters:
                lines.append(f'Sprite "{bank}{letter}{direction}", {w}, {h} '
                             f'{{ Offset {x}, {y} Patch "{relative.as_posix()}", 0, 0 }}')
    return ("\n".join(lines)+"\n").encode()


if __name__=="__main__":
    (MODELS/"rat/rat_idle_jaw.md3").write_bytes(rat_idle())
    (SRC/"caelum/data/animal_jaw.textures").write_bytes(fallbacks())
