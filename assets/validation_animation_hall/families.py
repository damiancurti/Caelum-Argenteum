"""Bind existing articulated player meshes to independent, non-player exhibits."""

def bindings(identity):
    body = f"b{identity}"
    tone = 6+(identity-6)//2*3 if identity>=6 else 3 if identity in (2,3) else 0
    pieces = [(body+"_"+part, body) for part in ("shirt","trousers","belt","boots")]
    pieces += [(body+"_hands", f"hskin{tone}"),(f"head{identity}_0", f"head{identity}_0_0")]
    if identity<6:
        pieces.append((f"hair{identity}_0", f"hair{identity}_0_1"))
    blocks = []
    # Model slots are local to a frame definition. The card and sidearm use the
    # same 60-sample rig as the clothing and are bound only during their clips.
    for first, end, prop in ((0,35,None),(35,40,"card"),(40,55,"sword"),(55,60,"carbine"),(0,33,"normal"),
                             (0,33,"lunar_sword"),(0,33,"lunar_magic")):
        normal = prop in ("normal","lunar_sword","lunar_magic")
        folder = "players" if normal else "actions"
        slots = [(f"{folder}/{mesh}.md3", f"players/{skin}.png") for mesh,skin in pieces]
        if prop=="card":
            slots.append(("actions/tarot.md3", "/graphics/caelum/icons/ca_tarot_back.png"))
        elif prop in ("sword","carbine"):
            mesh="w2_1" if prop=="carbine" else "w0_1"
            slots.append((f"actions/gear/{mesh}.md3",f"players/gear/{mesh}.png"))
        elif prop in ("lunar_sword","lunar_magic"):
            mesh="w19_1" if prop=="lunar_magic" else "w0_1"
            slots.append((f"players/gear/{mesh}.md3",f"players/gear/{mesh}.png"))
        lines = [f"Model HallForm{identity}","{","    CorrectPixelStretch","    DontCullBackFaces"]
        for slot,(model,skin) in enumerate(slots):
            lines+=['    Path "models/caelum"',f'    Model {slot} "{model}"']
            if skin.startswith("/"):
                lines+=['    Path "graphics/caelum/icons"',f'    Skin {slot} "ca_tarot_back.png"']
            else:
                lines.append(f'    Skin {slot} "{skin}"')
        for sample in range(first,end):
            sprite = f"P{sample//26:03d}" if normal else ("J9PA","J9PB","J9PC")[sample//26]
            if prop=="lunar_sword":
                sprite=f"Q{sample//26:03d}"
            elif prop=="lunar_magic":
                sprite=f"P{2+sample//26:03d}"
            frame = chr(ord("A")+sample%26)
            lines.extend(f"    FrameIndex {sprite} {frame} {slot} {sample}" for slot in range(len(slots)))
        blocks.append("\n".join(lines+["}"]))
    return "\n".join(blocks)
