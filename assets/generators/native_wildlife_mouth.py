"""Closed upper and lower oral surfaces for the six regional wildlife meshes."""
from math import cos, sin, pi, radians

MOUTH_COLORS = [(82, 46, 43), (141, 81, 76), (219, 206, 171)]
GUM, TONGUE, ENAMEL = 6, 7, 8

# Pivot in the profile plane and relative gape in degrees at peak rest pose.
HINGES = {
    "ManedWolf": (22.2, 37.1, 35),
    "Puma": (22.1, 25.7, 39),
    "Jaguar": (22.1, 27.7, 38),
    "Caiman": (16.0, 7.5, 44),
    "Hornero": (3.42, 4.72, 38),
    "Condor": (13.6, 17.6, 34),
}


def pitch(x, z, px, pz, angle):
    dx, dz = x - px, z - pz
    return px + dx*cos(angle) - dz*sin(angle), pz + dx*sin(angle) + dz*cos(angle)


def pose_mouth(kind, part, x, y, z, phase, walking):
    px, pz, degrees = HINGES[kind]
    amount = (1 - cos(phase)) * .5 * (.63 if walking else 1)
    if part == "jaw":
        x, z = pitch(x, z, px, pz, -radians(degrees) * amount)
    if kind == "Caiman":
        # A crocodilian lifts its head as the mandible depresses. This keeps
        # the chin clear of the ground and the gape visible at the waterline.
        x, z = pitch(x, z, 11.8, 7.1, radians(27) * amount)
    return x, y, z


def shell(mesh, rows, upper, material):
    """Loft one side of a muzzle. Rows are x, lip height, half-width, depth."""
    part = "head" if upper else "jaw"
    sign = 1 if upper else -1
    sections = 8
    upper_rings = []
    inner_rings = []

    def vertex(point, u, v):
        return mesh.vertex(point, (u, v), part)

    def quad(indices, color, reverse):
        mesh.quad(tuple(reversed(indices)) if reverse else indices, str(color))

    for j, (x, lip, width, depth) in enumerate(rows):
        outer = []
        inner = []
        for i in range(sections+1):
            a = pi*i/sections
            y = -width*cos(a)
            u, v = j/len(rows), i/(sections+1)
            outer.append(vertex((x,y,lip+sign*depth*sin(a)), u, v))
            inner.append(vertex((x,y,lip+sign*depth*.15*sin(a)), u, v))
        upper_rings.append(outer)
        inner_rings.append(inner)
        if j:
            for i in range(sections):
                quad((upper_rings[j-1][i], outer[i], outer[i+1], upper_rings[j-1][i+1]), material, not upper)
                quad((inner_rings[j-1][i], inner[i], inner[i+1], inner_rings[j-1][i+1]), GUM, upper)

    # Each end is closed between the two arcs; independent vertices retain
    # separate exterior and mouth material UVs at their common lip.
    for j in (0, len(rows)-1):
        outer, inner = upper_rings[j], inner_rings[j]
        for i in range(sections):
            strip = [outer[i], outer[i+1], inner[i+1], inner[i]]
            if i == 0:
                strip.pop()
            if i == sections-1:
                strip.pop(2)
            points = [vertex(mesh.vertices[v], .42, .42) for v in strip]
            if (j == 0) == upper:
                points.reverse()
            if len(points) == 4:
                mesh.quad(points, str(material))
            else:
                mesh.faces.append((str(material), tuple(points)))


def tooth(mesh, x, y, z, radius, length, part):
    ring = []
    for i in range(6):
        a = 2*pi*i/6
        ring.append(mesh.vertex((x+radius*cos(a), y+radius*sin(a), z), (.4,.4), part))
    tip = mesh.vertex((x+.13*abs(length), y, z+length), (.5,.7), part)
    for i in range(6):
        tri = (ring[i], ring[(i+1)%6], tip)
        mesh.faces.append((str(ENAMEL), tri if length>0 else tri[::-1]))


def mammal_mouth(mesh, kind, hz):
    wolf = kind == "ManedWolf"
    if wolf:
        upper = [(22.4,hz-2.45,3.8,3.8),(26.0,hz-2.6,3.65,3.65),
                 (30.3,hz-2.55,2.85,2.6),(33.7,hz-2.45,1.55,1.55)]
        lower = [(22.15,hz-2.55,3.5,1.9),(26.5,hz-2.76,3.13,1.65),
                 (30.4,hz-2.73,2.32,1.32),(33.2,hz-2.63,1.43,.78)]
    else:
        width = 1.13 if kind == "Jaguar" else 1
        upper = [(22.2,hz-2.55,3.8*width,3.45),(25.5,hz-2.85,3.8*width,3.4),
                 (28.1,hz-2.78,3.12*width,2.35),(29.8,hz-2.64,1.8*width,1.65)]
        lower = [(22.15,hz-2.68,3.43*width,2.06),(25.7,hz-3,3.37*width,1.92),
                 (28.1,hz-2.95,2.62*width,1.45),(29.62,hz-2.8,1.68*width,.89)]
    shell(mesh, upper, True, 0)
    shell(mesh, lower, False, 1 if wolf else 4)
    front, lip, w, _ = upper[-2]
    for side in (-1, 1):
        tooth(mesh,front,side*w*.77,lip+.24,.41,-1.52,"head")
        tooth(mesh,front-.78,side*w*.70,lip-.24,.32,1.14,"jaw")
    mesh.ellipsoid(((lower[0][0]+lower[-1][0])*.5,0,lip-.18),
                   ((lower[-1][0]-lower[0][0])*.42,w*.60,.35),"jaw",str(TONGUE),4,12)


def caiman_mouth(mesh):
    upper=[(16,7.5,4.7,4.2),(21,7.8,6.25,4.45),(26,7.8,5.75,3.0),
           (30.9,7.72,4.75,2.2),(34.5,7.76,4.45,2.12),(37.5,7.8,2.18,1.4)]
    lower=[(16,7.36,4.45,2.7),(21,7.56,5.95,2.64),(26,7.57,5.47,2.22),
           (30.9,7.53,4.56,1.72),(34.5,7.55,4.17,1.44),(37.25,7.66,2.05,.81)]
    shell(mesh,upper,True,0)
    shell(mesh,lower,False,1)
    mesh.ellipsoid((26.6,0,7.3),(7.6,3.2,.43),"jaw",str(TONGUE),5,16)
    # Alternating occlusion: the lower row closes just inside the upper row.
    for side in (-1,1):
        for x,y,length in [(22.3,5.35,1.23),(24.8,5.23,1.32),(27.2,4.88,1.65),
                           (29.6,4.47,1.2),(32,4.03,1.15),(34.1,3.84,1.4),(36,2.93,.87)]:
            tooth(mesh,x,side*y,7.98,.35,-length,"head")
            tooth(mesh,x-.75,side*(y-.32),7.36,.28,length*.80,"jaw")


def bird_beak(mesh,condor):
    if condor:
        # The upper bill keeps its overhanging hook when the lower bill drops.
        upper=[(13.5,17.6,1.8,1.75),(15.8,17.65,1.87,2.05),
               (17.63,17.52,1.41,1.79),(18.65,17.0,.88,1.45),(19.16,15.8,.27,.90)]
        lower=[(13.48,17.42,1.68,1.18),(15.8,17.5,1.62,1.12),
               (17.56,17.43,1.14,.82),(18.44,17.2,.46,.39)]
    else:
        upper=[(3.42,4.72,.39,.38),(3.92,4.70,.38,.32),(4.58,4.63,.22,.18),(5.08,4.58,.055,.06)]
        lower=[(3.42,4.68,.37,.23),(3.92,4.66,.32,.25),(4.58,4.59,.18,.15),(5.03,4.54,.05,.05)]
    color=1 if condor else 5
    shell(mesh,upper,True,color)
    shell(mesh,lower,False,color)
