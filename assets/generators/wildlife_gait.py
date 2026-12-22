"""Additional terrestrial run poses for the shared atlas and domestic skeletons."""
from math import cos, pi, sin, tau

REST_WALK = "ABCDEFGHIJKL"
RUN = "MNOPQRSTUVWX"


def letters(kind):
    return REST_WALK if kind in ("Caiman", "Condor") else REST_WALK + RUN


def run_states(kind, sprite):
    """Keep one Roam call per three tics and preserve every legacy state index."""
    if letters(kind) == REST_WALK:
        return []
    states = ["    Run:"]
    for i in range(0, len(RUN), 3):
        states.append(f"        {sprite} {RUN[i]} 1 {{ Roam(); }}")
        states.append(f"        {sprite} {RUN[i+1:i+3]} 1;")
    return states + ["        Loop;"]


def swing(kind, joints, phase):
    """Pair the hind and fore contacts with a lead foot, or alternate bird feet."""
    biped = len(joints) == 2
    heavy = kind in ("Cow", "Ewe", "Ram", "Pig", "Capybara", "DogMastiff")
    reach = .44 if heavy else .58
    if biped:
        reach = .64 if kind == "Rhea" else .46
    for key, (hip, knee, _) in joints.items():
        hx, hy, hz = hip
        kx, _, kz = knee
        if biped:
            beat = phase + (pi if hy < 0 else 0)
        else:
            beat = phase + (.35 if hy < 0 else -.35) + (pi if hx < 0 else 0)
        # Fold the distal limb on recovery. Delay extension until the toe
        # passes the supporting leg. The bend follows each mesh's knee axis.
        flex = max(0., -cos(beat - .2))
        direction = 1 if kx < hx else -1
        if not biped and hx > 0:
            direction = -1
        bend = direction * flex * (.73 if heavy else .99)
        angle = -reach * sin(beat) - .43 * bend
        yield key, (hx, hz, kx, kz, angle, bend)


def run_frames(kind, mesh, joints, pivot, pose, move, rotate):
    if letters(kind) == REST_WALK:
        return
    height = sum(h[2] for h, _, _ in joints.values()) / len(joints)
    biped = len(joints) == 2
    for index in range(len(RUN)):
        phase = tau * index / len(RUN)
        legs = dict(swing(kind, joints, phase))
        pitch = -.05 if biped else -.072 * cos(phase)
        nod = -.12 if kind in ("Rhea", "Guanaco") else -.045
        points = []
        for (x, y, z), part in zip(mesh.vertices, mesh.parts):
            if part.startswith("leg"):
                hx, hz, kx, kz, angle, bend = legs[part.rstrip("L")]
                if part.endswith("L"):
                    # Fade in below the joint ring so the two halves stay joined.
                    weight = min(1., max(0., (kz - z) / (kz * .38)))
                    x, z = rotate(x, z, kx, kz, bend * weight)
                x, z = rotate(x, z, hx, hz, angle)
            elif part in ("head", "jaw", "muzzle"):
                # Retain the species-specific skull offset and a closed jaw.
                if pose:
                    x, y, z = pose(kind, part, x, y, z, 0., True)
                x, z = rotate(x, z, *pivot, nod - pitch * .7 + .034 * sin(2 * phase))
            if move:
                x, y, z = move(kind, part, x, y, z, phase, True)
            x, z = rotate(x, z, 0., height, pitch)
            points.append((x, y, z))
        # Translate the whole skeleton onto the support foot. Leave an
        # airborne interval between contacts without flattening individual toes.
        flight = max(0., -cos(2 * phase)) * height * (.14 if biped else .105)
        lift = .1 + flight - min(z for _, _, z in points)
        yield [(x, y, z + lift) for x, y, z in points]
