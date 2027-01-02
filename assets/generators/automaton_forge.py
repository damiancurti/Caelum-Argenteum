"""Shared mechanical construction for the Tarot guardian and its studio model.

Shape coordinates are forward, left and up in map units. Modules are stored
in the historical Y-up source convention used by the campaign pose exporter.
"""
from math import cos, sin, tau, radians, sqrt

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PALETTE = {
    "iron": ("9daeb9", "Steel"), "brass": ("d09a54", "Brass"),
    "dark": ("293542", "Blackened"), "wood": ("562d20", "Oak"),
    "enamel": ("2d6662", "Gunmetal"), "ruby": ("b93e20", "Garnet"),
    "gold": ("ffcd76", "Gilt"), "edge": ("d1d5c8", "Edge"),
}


def plus(a, b, s=1):
    return tuple(u + s*v for u, v in zip(a, b))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


def length(a):
    return sqrt(sum(x*x for x in a))


def unit(a):
    return tuple(x / length(a) for x in a)


def basis(axis):
    d = unit(axis)
    a = unit(cross(Y if abs(d[2]) > .9 else Z, d))
    return d, a, cross(d, a)


class Module:
    def __init__(self, detail):
        self.vertices, self.faces, self.uvs = [], [], []
        self.detail = detail

    def skin(self, mat, rows):
        slot = list(PALETTE).index(mat)
        last = []
        for row in rows:
            ix = []
            for x, y, z in row:
                self.vertices.append((y, z, x))
                ix.append(len(self.vertices))
                u = .50 + (y+.41*x)/180
                v = .26 + (z-.27*x)/180
                self.uvs.append(((slot % 8 + u)/8, 1-(slot//8 + v)/8))
            if last:
                n = max(len(ix), len(last))
                for i in range(n):
                    j = (i+1) % n
                    if len(last) == 1:
                        f = (last[0], ix[j], ix[i])
                    elif len(ix) == 1:
                        f = (last[i], last[j], ix[0])
                    else:
                        f = (last[i], last[j], ix[j], ix[i])
                    self.faces.append((mat, f))
            last = ix

    def turn(self, mat, p, axis, profile, n=8, oval=1, cap=True, teeth=0):
        d, a, b = basis(axis)
        count = 4*teeth if teeth else (n*3 if self.detail else n)
        ring = []
        for j in range(count):
            t = tau*j/count
            r = 1.0 if not teeth or j % 4 in (1, 2) else .82
            ring.append(plus(tuple(r*cos(t)*v for v in a), b, r*oval*sin(t)))
        rows = []
        for h, radius in profile:
            center = plus(p, d, h)
            rows.append([plus(center, v, radius) for v in ring])
        if cap:
            rows.insert(0, [plus(p, d, profile[0][0])])
            rows.append([plus(p, d, profile[-1][0])])
        self.skin(mat, rows)

    def pin(self, mat, p, axis, radius, depth, n=8, oval=1):
        lip = min(.16*radius, .24*depth)
        profile = [(0, radius), (depth, radius)]
        if self.detail:
            profile = [(0, radius-lip), (lip, radius), (depth-lip, radius), (depth, radius-lip)]
        self.turn(mat, p, axis, profile, n, oval)

    def link(self, mat, p, q, r, n=6):
        axis = plus(q, p, -1)
        self.pin(mat, p, axis, r, length(axis), n)

    def rim(self, mat, p, axis, r, tube, n=12):
        count = 10 if self.detail else 4
        self.turn(mat, p, axis, [(tube*sin(tau*i/count), r+tube*cos(tau*i/count))
                                 for i in range(count+1)], n, cap=False)

    def screw(self, p, axis, radius):
        self.pin("gold", p, axis, radius, radius*.75, 6)
        if self.detail:
            a = basis(axis)[1]
            t = plus(p, axis, radius*.76)
            self.link("dark", plus(t, a, radius*.58), plus(t, a, -radius*.58), radius*.075, 4)

    def gear(self, p, axis, r, teeth, jewel=False):
        self.turn("brass", p, axis, [(0, r), (.18*r, r)], teeth=teeth)
        self.pin("dark", plus(p, axis, .17*r), axis, .68*r, .07*r, 12)
        self.rim("gold", plus(p, axis, .24*r), axis, .65*r, r*.047)
        if jewel:
            _, a, b = basis(axis)
            for i in range(8):
                t = tau*i/8
                e = plus(plus(p, a, r*.58*cos(t)), b, r*.58*sin(t))
                self.link("brass", plus(p, axis, .25*r), plus(e, axis, .25*r), .052*r, 5)
        self.pin("iron", plus(p, axis, .22*r), axis, r*.37, .11*r, 10)
        self.turn("ruby" if jewel else "gold", p, axis, [(.33*r,.29*r),(.41*r,.24*r),(.45*r,.12*r)], 10)
        if jewel:
            self.pin("gold", plus(p, axis, .45*r), axis, .115*r, .04*r)


def create_parts(design, detail=False):
    g = design["geometry"]
    parts = {}

    def part(name):
        parts[name] = m = Module(detail)
        return m

    # The open waist is a spindle and two brass hydraulic cylinders.
    m = part("pelvis")
    m.turn("dark", (0,0,0), Z, [(40,5),(43,7),(48,7),(50,5)], 12, 1.68)
    m.pin("brass", (0,0,47), Z, 7.3, 1.25, 12, 1.62)
    m.pin("enamel", (6,0,45), X, 3.6, 1.3, 8, 1.15)
    m.screw((7.3,0,45), X, 1.7)
    m = part("spine")
    m.pin("dark", (0,0,48), Z, 4.6, 13, 10)
    for h in (50,53,56):
        m.pin("iron", (0,0,h), Z, 5.22, 1.35, 10)
    for s in (-1,1):
        m.link("edge", (2,6*s,48), (3,9*s,60), 1.27)
        m.link("brass", (2,6*s,49), (2.6,7.5*s,55), 1.95)
        m.link("dark", (-3,6*s,49), (-4,9*s,62), 1.65)
    m = part("torso")
    m.turn("dark", (0,0,0), Z, [(57,5),(60,7),(69,9),(74,7),(76,5)], 14, 1.78)
    m.turn("enamel", (0,0,0), Z, [(60,7.3),(66,9.5),(72,9.1),(75,6.5)], 14, 1.86)
    m.pin("brass", (0,0,71), Z, 9.38, .9, 14, 1.84)
    m.pin("iron", (0,0,75), Z, 6.35, 1.1, 12, 1.53)
    m.pin("brass", (0,0,76), Z, 4.5, 5, 10)
    m.pin("dark", (0,0,77), Z, 4.95, 1.35, 10)
    # An inset escapement, with an enamel backing and a garnet hub.
    m.pin("dark", (7.4,0,66), X, 8.5, 2.55, 16)
    m.rim("brass", (9.95,0,66), X, 8.0, .63, 16)
    m.gear((9.96,0,66), X, 7.2, 14, True)
    for s in (-1,1):
        m.link("iron", (6,15*s,71), (9,6*s,73), 1.64)
        m.link("brass", (5,13*s,62), (8,6*s,58), 1.05)
        for i in range(3):
            m.link("dark", (8.6,8.6*s,65+i*1.65), (6.1,13*s,66+i*1.6), .61)
        m.link("brass", (-6,9*s,58), (-6,12*s,74), 1.5)
        m.link("dark", (-6,12*s,74), (-3,7*s,76), 1.1)
        m.pin("iron", (-9,6*s,60), Z, 3.05, 14)
        for h in (60,70,74):
            m.pin("brass", (-9,6*s,h), Z, 3.32, 1)
    m.gear((-9,0,66), (-1,0,0), 5.3, 10)
    # Optical head in a riveted bell housing, with a slotted lower radiator.
    m = part("head")
    m.turn("dark", (0,0,0), Z, [(78,4),(80,6),(88,6.8),(91,4.7)], 12, 1.08)
    m.turn("iron", (0,0,0), Z, [(87,7.5),(89,7.4),(91.6,5.6),(93,2.6),(design["height"],1)], 14, 1.1)
    m.pin("brass", (0,0,87), Z, 7.8, 1.0, 14, 1.09)
    m.pin("brass", (5.1,0,85.7), X, 4.36, 2.6, 14)
    m.pin("dark", (7.62,0,85.7), X, 3.62, .8, 14)
    m.rim("edge", (8.4,0,85.7), X, 2.8, .34)
    m.turn("ruby", (8.22,0,85.7), X, [(0,2.68),(.75,2.33),(1.31,1.5)], 14)
    m.pin("gold", (9.5,0,85.7), X, 1.26, .42, 10)
    for i in range(-2,3):
        m.link("brass", (5.6,i*1.37,79.7), (6.67,i*1.48,82), .36, 5)
    for s in (-1,1):
        m.pin("iron", (0,s*6,84.45), (0,s,0), 3.68, 2.55)
        m.screw((0,s*8.54,84.45), (0,s,0), 2.25)

    for s, side in ((1,"left"),(-1,"right")):
        y = s*g["leg_x"]
        axis = (0,s,0)
        m = part(side+"_thigh")
        m.pin("dark", (0,y,25), Z, 3.4, 20)
        m.pin("iron", (0,y,38), Z, 5.8, 6, 10)
        m.pin("brass", (0,y,37), Z, 5.5, 1)
        for a in (-1,1):
            m.link("edge", (3.2,y+a*2.7,27), (3.2,y+a*2.7,39), .92)
            m.pin("brass", (3.2,y+a*2.7,34), Z, 1.36, 4.8)
        m.link("brass", (-3,y+s*3,28), (-3,y+s*4,41), 1.45)
        m = part(side+"_shin")
        m.pin("dark", (0,y-s*5,26), axis, 5.35, 10, 10)
        m.gear((0,y+s*5,26), axis, 4.6, 9)
        m.pin("iron", (3.7,y,26), X, 4.5, 2.16, 8, .88)
        m.screw((5.76,y,26), X, 1.67)
        m.pin("dark", (0,y,6), Z, 3.4, 17)
        m.turn("enamel", (1,y,0), Z, [(10,3),(13,3.9),(21,5.15),(23,4.74)], 8, 1.04)
        m.pin("brass", (1,y,20.4), Z, 5.23, 1.26, 8)
        m.link("iron", (4.3,y,11), (6.32,y,21), 1.13)
        for a in (-1,1):
            m.link("edge", (-3,y+3*a,7), (-3,y+4*a,23), 1.03)
            m.pin("brass", (-3,y+3.4*a,12), Z, 1.6, 8)
        m = part(side+"_foot")
        m.pin("dark", (0,y-5,7), Y, 3.9, 10)
        m.pin("brass", (0,y+s*5,7), axis, 2.52, 1.12)
        m.turn("dark", (3,y,0), Z, [(0,8.85),(1.8,9.14),(3,8.7)], 8, .71)
        m.turn("iron", (0,y,0), Z, [(1.5,6.4),(4,6.24),(6,5)], 8, .93)
        for a in (-1,0,1):
            m.turn("iron", (8-abs(a),y+a*3.54,0), Z,
                   [(.4,4.21),(1.5,4.7),(3.96,4),(5.16,2.3)], 8, .363)
        # The shoulder flange turns on a through bolt. Twin rods leave a gap
        # between armor sections to expose the elbow bearing in profile.
        y = s*g["shoulder_x"]
        m = part(side+"_arm")
        m.pin("dark", (0,y,54), Z, 3.75, 16)
        m.pin("dark", (0,y-6,69), Y, 7.3, 12, 10)
        for x in (-3,3):
            m.link("edge", (x,y+s*2,54), (x,y+s*2,69), 1.3)
            m.pin("brass", (x,y+s*2,60), Z, 1.7, 6)
        m.turn("iron", (0,y,0), Z, [(64,8.3),(67,8.7),(71,8.4),(75.5,6),(77.5,3)], 12, .97)
        m.pin("brass", (0,y,64), Z, 8.75, 1.2, 12)
        m.turn("enamel", (0,y,0), Z, [(68,9.14),(73,8.5),(77,6.38),(79,3.67)], 12)
        m.pin("gold", (0,y,68), Z, 9.3, .89, 12)
        m.gear((0,y+s*7.93,70), axis, 5.24, 10)
        for i in (-1,0,1):
            m.screw((8.7-abs(i)*.9,y+3.36*i,70.92), X, .78)
        m = part(side+"_forearm")
        m.pin("dark", (0,y-s*4.5,53), axis, 4.76, 9)
        m.pin("brass", (0,y+s*4.4,53), axis, 3.71, 1.36)
        m.screw((0,y+s*5.71,53), axis, 1.8)
        wrist = (g["mace_bottom"][2], g["mace_bottom"][0], g["hand_y"]) if s<0 else (g["shield_grip_depth"],y,g["hand_y"])
        elbow = (0,y,53)
        d = unit(plus(wrist, elbow,-1))
        m.link("dark", elbow, wrist, 3.29)
        m.turn("iron", elbow, d, [(3,4.34),(5,5.32),(10,4.72),(12,3.76)], 10)
        m.pin("brass", plus(elbow,d,4), d, 5.51, 1.29, 10)
        m.pin("brass", plus(elbow,d,10), d, 4.95, 1.07, 10)
        for a in (-1,1):
            m.link("dark", plus(plus(elbow,d,5),Y,4.85*a), plus(plus(elbow,d,11),Y,4.21*a), .61)
        m = part(side+"_hand")
        angle = radians(g["grip_pitch"] if s<0 else 0)
        def palm(x, lateral, h):
            return plus(wrist, (x*cos(angle)+h*sin(angle), lateral*s, h*cos(angle)-x*sin(angle)))
        m.link("dark", palm(-3,0,-3.1), palm(-3,0,3.1), 2.45)
        for h in (-3,-1,1,3):
            joints = [palm(x,q,h) for x,q in ((-3,0),(-2,2.69),(.6,2.97),(2.49,1.25),(2.39,-.82))]
            for k,(a,b) in enumerate(zip(joints,joints[1:])):
                m.link("brass" if k==1 else "iron", a,b,1.01,6)
        m.link("iron", palm(-3,-1.5,3), palm(0,-3.2,2.3), 1.39)
        m.link("brass", palm(0,-3.2,2.3), palm(2,-2,.34), 1.24)

    # Mace and gauntlet use the same inclined shaft axis and the same wrist.
    m = part("mace")
    origin = (g["mace_bottom"][2],g["mace_bottom"][0],g["hand_y"])
    angle = radians(g["grip_pitch"])
    axis = (sin(angle),0,cos(angle))
    lo = g["mace_bottom"][1]-g["hand_y"]
    hi = g["mace_top"][1]-g["hand_y"]
    def shaft(t):
        return plus(origin, axis, t)
    m.pin("iron", shaft(lo), axis, 1.54, hi-lo, 10)
    m.pin("wood", shaft(-13), axis, 1.81, 20)
    for t in (-14,-7,6,11,14):
        m.pin("brass", shaft(t), axis, 2.18, 1)
    m.turn("brass", shaft(lo), axis, [(-2,1.4),(-.4,3.1),(1.3,3.1),(3,1.6)])
    m.turn("dark", shaft(hi), axis, [(-13,2),(-11,3.61),(-2,3.61),(0,2.2)], 12)
    m.pin("gold", shaft(hi-12), axis, 3.82, 1.3, 12)
    m.pin("brass", shaft(hi-1.85), axis, 4.07, 1.41, 12)
    m.turn("iron", shaft(hi), axis, [(-.5,2.4),(3,.21)])
    d,a,b = basis(axis)
    for i in range(6):
        t = tau*i/6
        radial = plus(tuple(cos(t)*x for x in a), b, sin(t))
        tangent = cross(d,radial)
        r = g["mace_head_radius"]
        def edge(x, y, h):
            return plus(plus(shaft(hi+h), radial, x), tangent, y)
        rows = []
        for h,w in [(-12,3.2),(-8,r-.37),(-3,r),(.1,4)]:
            rows.append([edge(x,y,h) for x,y in [(1,-.97),(w-.67,-.97),(w,0),(w-.67,.97),(1,.97)]])
        m.skin("iron", [[edge(2,0,-12.1)],*rows,[edge(2,0,.2)]])
        m.link("edge",edge(r-.37,0,-8),edge(r,0,-3),.35,5)

    # The hand wraps a vertical bar with two cast lugs on the shield back.
    m = part("shield")
    y,z,x = g["shield_center"]
    w,h = g["shield_width"]/2,g["shield_height"]/2
    oy = g["shoulder_x"]
    m.pin("wood", (g["shield_grip_depth"],oy,33), Z, 1.67, 14)
    for level in (33,46):
        m.link("brass",(g["shield_grip_depth"],oy,level),(x+1,oy,level),1.36)
    outline = [(0,-h),(.73*w,-.86*h),(w,-.56*h),(w,.7*h),(.74*w,.91*h),
               (0,h),(-.74*w,.91*h),(-w,.7*h),(-w,-.56*h),(-.73*w,-.86*h)]
    def ring(scale,depth):
        return [(x+depth,y+scale*u,z+scale*v) for u,v in outline]
    m.skin("wood", [[(x-1,y,z)],ring(.99,-1),ring(1,1.1)])
    m.skin("brass",[ring(1,1),ring(.974,2.04),ring(.878,2.22)])
    m.skin("enamel",[ring(.878,2.22),ring(.72,2.72),[(x+4,y,z)]])
    for i,(u,v) in enumerate(outline):
        m.screw((x+2.15,y+.93*u,z+.93*v),X,.67)
        if detail:
            m.link("gold",ring(.82,2.54)[i-1],ring(.82,2.54)[i],.22)
    for s in (-1,1):
        m.link("brass",(x+3.2,y,z+6*s),(x+2.52,y,z+22*s),.9)
        for a in (-1,1):
            m.link("brass",(x+3.42,y+2*a,z+6*s),(x+2.57,y+7*a,z+16*s),.47)
    m.pin("dark", (x+2.68,y,z), X, 8.26, 1.53, 16)
    m.rim("iron",(x+4.21,y,z),X,8.02,.64,16)
    m.gear((x+4.24,y,z),X,7.71,12,True)
    return parts
