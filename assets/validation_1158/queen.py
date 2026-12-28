"""Original Selene gallery mesh. Units and axes follow the female Caelith rig."""
from pathlib import Path
import io
import sys
from math import cos, sin, pi, tau

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
for folder in ("validation_1155", "validation_1147"):
    sys.path.insert(0, str(HERE.parent / folder))
from sculpt import Shell, SRC, material, pack
from motion import read_rig

FOLDER = "models/selene/"
BASE = "models/caelum/players/"
HEAD = "head3_4"
HAIR = "hair3_5"
FACE = BASE + HEAD + "_2.png"
# The same physical height calibration applies to both silhouettes.
RATIO = 3
FRAMES = 24
DYES = {
    "velvet": (29, 33, 72), "lining": (94, 21, 48), "moon": (207, 211, 222),
    "silverwork": (178, 185, 200), "gilt": (197, 151, 82), "night": (15, 16, 36),
    "bloodstone": (174, 28, 29), "garnet": (61, 13, 25), "shard": (46, 28, 41),
    "frost": (124, 187, 215), "bone": (234, 226, 192), "coalglass": (23, 19, 28),
    "aurora": (65, 89, 136), "blade": (126, 153, 174), "lava": (252, 119, 42),
    "stone": (55, 61, 88),
}


def png(rgb):
    data = io.BytesIO()
    Image.fromarray(np.clip(rgb, 0, 255).astype("u1")).save(data, "PNG")
    return data.getvalue()


def materials():
    rng = np.random.default_rng(1158)
    size = 256
    y, x = np.mgrid[:size, :size]
    plate = np.zeros((4*size, 4*size, 3))
    for i, (key, color) in enumerate(DYES.items()):
        grain = rng.normal(0, .036, (size, size))
        if key in ("velvet", "lining", "night", "aurora"):
            grain += .056*np.sin(2*x)*np.cos(2*y)+.07*np.cos((x+y)*.23)
            grain += .21*np.cos(.089*x+np.cos(.071*y))**6*np.sin(.093*y)**4
        elif key in ("shard", "coalglass", "garnet", "bloodstone"):
            grain += .35*np.cos(x*.085+np.cos(y*.05))**7
        elif key == "moon":
            grain += .035*np.sin(.22*y)*np.cos(.19*x)
        else:
            grain += .16*np.sin(.035*y+.02*x)+.19*np.sin(x*.085)+.04*np.sin(.7*y)
        r, c = divmod(i, 4)
        plate[r*size:(r+1)*size,c*size:(c+1)*size] = (1+grain[:,:,None])*color
    # Keep the portrait's registered pores, lips, eyelids, modeled pupils and highlights.
    face = np.array(Image.open(SRC/"filter/game-doom"/FACE).convert("RGB"), float)
    grey = face @ [.3,.52,.18]
    lunar = (grey[:,:,None]*1.06+53)*[.94,.95,1.]
    blue = face[:,:,2] > face[:,:,0]*1.25
    yy, xx = np.indices(grey.shape)
    iris = (xx > face.shape[1]*.87) & ~blue & (yy < 136)
    # The fractures are registered on the split Caelith cheek UVs, below the eyelids.
    lines = Image.new("L",(face.shape[1],face.shape[0]))
    draw = ImageDraw.Draw(lines)
    veins = [[(785,105),(802,127),(800,153),(815,166),(807,191),(829,199),(832,219),
              (851,237),(842,254),(860,265),(856,287),(841,313)],
             [(829,199),(851,196),(865,203),(875,197)],[(842,254),(818,250),(801,265),(779,269)],
             [(832,219),(827,226),(803,229),(791,246)],[(860,265),(884,280),(899,278)],
             [(800,153),(778,157),(766,180)],[(851,237),(883,225),(888,217)]]
    for i, path in enumerate(veins):
        draw.line(path,fill=255,width=6 if not i else 3)
    stain = np.asarray(lines.filter(ImageFilter.GaussianBlur(8)))/255.
    ember = np.asarray(lines.filter(ImageFilter.GaussianBlur(.75)))/255.
    lunar *= (1-.92*np.minimum(1,stain*2+ember))[:,:,None]
    lunar += ember[:,:,None]*[129,23,13]
    lunar += np.maximum(0,1-grey/165)[:,:,None]*[6,-3,-6]
    lunar[~blue] = face[~blue]*[.95,1.06,1.23]
    lunar[iris] = face[iris]*[2.5,.78,.38]
    # Local slate under the calibration rings and a field of distant stars.
    y, x = np.mgrid[:512,:512]
    variation = .17*np.sin(x*.043+y*.011)+.16*np.sin(y*.032-x*.008)
    grain = rng.normal(0, .043, x.shape)
    marble = np.cos(.043*(x+y)+3*variation+np.sin(.083*y)*.22)**36
    joint = np.minimum(x%128,y%128)<2
    tile = (1+grain+variation*.6+marble*.22-.4*joint)[:,:,None]*[39.,43.,59.]
    sky = (1+variation+grain)[:,:,None]*[12.,15.,33.]
    sky += (rng.random(x.shape)>.9982)[:,:,None]*rng.uniform(25,205,size=(*x.shape,1))
    return {FOLDER+"weave.png":png(plate), FOLDER+"portrait.png":png(lunar),
            "flats/SLCOURT.png":png(tile),"textures/SLSTARS.png":png(sky)}


class Surface(Shell):
    def add(self, points, faces, uv, mat):
        if mat in DYES:
            index = list(DYES).index(mat)
            uv = (np.array([index%4,index//4])+.025+.95*np.array(uv))/4
            mat = FOLDER+"weave.png"
        super().add(points, faces, uv, mat)

    def ribbon(self, mat, rows):
        p = np.array(rows)
        h, w, _ = p.shape
        triangles = []
        for i in range(h-1):
            for j in range(w-1):
                k = i*w+j
                triangles.extend(((k,k+1,k+w),(k+1,k+w+1,k+w)))
        self.add(p.reshape(-1,3), triangles, [[j/(w-1),i/(h-1)] for i in range(h) for j in range(w)], mat)

    def chain(self, mat, points, r, n=6):
        self.tube(mat, [(*p,r) for p in points], n)


def piece(key, tex, carry):
    m, a, _ = read_rig("players/"+key)
    return (key.encode(), material(tex), m.uv.astype("<f4").tobytes(),
            m.faces.astype("<i4"), carry(a[0].astype(float)))


def reference():
    layers = []
    still = lambda p: p[None,:,:]
    for key in ("shirt","trousers","boots","belt","hands"):
        tex = BASE+"hskin5.png" if key=="hands" else "models/caelum/rig/b3.png"
        layers.append(piece("b3_"+key, tex, still))
    layers.append(piece(HEAD, FACE, still))
    layers.append(piece(HAIR, BASE+HAIR+"_0.png", still))
    return pack("adult", layers)


def finery(body):
    # An open train with distinct inner silk and outer wool. The hem drags behind the feet.
    for mat, inset in [("lining", 0.), ("night", 1.)]:
        grid = []
        for t in np.linspace(0,1,26):
            row = []
            for a in np.linspace(-1.57,1.57,65):
                ripple = (1.6+2*t)*cos(13*a)
                x = -4-26*t-(14+28*t+ripple)*cos(a)-inset
                y = (24+38*t+ripple+inset)*sin(a)
                z = 138-135*t+6*(t**2)*abs(sin(a))**4
                row.append([x,y,z])
            grid.append(row)
        body.ribbon(mat, grid)
        if mat=="night":
            for j in [0,2,62,64]:
                body.chain("gilt" if j in (2,62) else "silverwork", [r[j] for r in grid],.74)
            body.chain("gilt", grid[-1],1.1)
    # Gored skirt, fitted waist, high collar.
    rows = [(1,36,45,-7),(4,37,45,-7),(9,35,44,-7),(20,32,40,-6),(36,27,35,-4),
            (52,22,30,-2),(70,18,26,-1),(83,15,23,0),(93,13,20,0),(101,11,16,0),
            (109,12,16,0),(119,15,19,1),(126,16,21,1),(133,13,21,0),(138,10,19,0),
            (141,8,11,0),(144,7,8,0)]
    def tailor(row, a, inset=0):
        z,rx,ry,dx = row
        seam = max(0,1-z/100)
        g = (2.4*cos(16*a)+.6*cos(32*a))*seam+inset
        return [dx+(rx+g)*cos(a),(ry+g)*sin(a),z]
    body.ribbon("velvet", [[tailor(row,a) for a in np.linspace(-pi,pi,145)] for row in rows])
    for start,end,mat in [(0,8,"aurora"),(9,15,"night")]:
        body.ribbon(mat, [[tailor(r,a,.5) for a in np.linspace(-.54,.54,25)] for r in rows[start:end+1]])
        for sign in (-1,1):
            body.chain("silverwork",[tailor(r,sign*.54,.9) for r in rows[start:end+1]],.68)
    for i in [1,2,8,9,14,15]:
        body.chain("gilt" if i in (2,8,14) else "silverwork",
                   [tailor(rows[i],a,1) for a in np.linspace(0,tau,97)],.8 if i!=9 else 1.45)
    for sign in (-1,1):
        for j in range(1,5):
            body.chain("aurora",[tailor(row,sign*(.6+j*.39),.6) for row in rows[:9]],.48)
        for j in range(6):
            z = 12+j*12
            x = np.interp(z, [r[0] for r in rows], [r[1]+r[3] for r in rows])+3.4-z*.029
            y = sign*(4+.15*(60-z))
            body.chain("gilt",[(x,y,z-4),(x+1,y+2,z),(x,y,z+4),(x+1,y-2,z),(x,y,z-4)],.38)
        # Pearl-edged lunar mantle clasp.
        body.chain("gilt",[(4,sign*22,136),(13,sign*15,130),(17,sign*8,123),(18,0,118)],.8)
        path = [(9,sign*21,137,1.1),(14,sign*18,135,2.5),(17,sign*12,130,3.4),
                (19,sign*6,128,3.7),(20,0,127,3.9)]
        body.tube("silverwork",path,14)
        for x,y,z,r in path[:-1]:
            body.oval("bone",(x+r,y,z+.65),(.88,1.02,1.02),8)
    for z,x,r in [(124,21,3.6),(116,17,1.5),(99,14,2.4)]:
        body.oval("gilt",(x,0,z),(r*.57,r,r*1.3))
        body.oval("frost",(x+.9,0,z),(r*.6,r*.74,r*1.05))
    body.tube("night",[(0,0,137,10,9),(0,0,143,8,7),(0,0,146,7.6,6.8)],32)
    body.loop("gilt",[0,0,145.6],[7.1,0,0],[0,7.8,0],.5,36)


def regalia(s):
    # Split, openwork diadem, crescent tips and pearl drops.
    for height,r in [(163,.68),(165,.82)]:
        s.chain("silverwork",[(11.1*cos(a),11.65*sin(a),height+2+1.8*abs(sin(a)))
                              for a in np.linspace(-pi,pi,60)],r)
    for a in np.linspace(-1.62,1.62,9):
        x,y = 11*cos(a),11.3*sin(a)
        peak = 184-10*abs(sin(2*a))
        s.tube("gilt",[(x,y,165,1.2),(x*1.03,y*1.09,169,1.95),
                       (x*1.02,y*1.21,peak-4,1.),(.89*x,1.32*y,peak,.05)],8)
        s.oval("frost",(1.17*x,1.22*y,169),(.74,1,1.5),8)
    for sign in [-1,1]:
        s.tube("bone",[(12,0,164,1.2),(12.2,2.8*sign,165,1.45),(12,5*sign,168,.9),
                       (12,5.6*sign,171,.46),(12,5*sign,172.3,.06)])
        s.oval("gilt",(.5,10*sign,158.9),(1.14,1.23,1.15))
        s.chain("gilt",[(.5,10*sign,159),(1.1,11*sign,156),(1,12*sign,151),(2.5,12.2*sign,146)],.36)
        s.oval("frost",(2.5,12.2*sign,146),(1.25,1.35,2.6))
    s.oval("bloodstone",(11.25,0,165.1),(.77,1.28,1.78))
    # Unilateral horn breaking through the diadem. Fissures follow the temple and jaw.
    s.tube("shard",[(1,-10,163,3.3),(-2,-14,169,3.4),(-7,-17,174,2.7),(-10,-19,181,1.75),
                    (-9,-18,187,.82),(-7,-16,191,.08)],13)
    s.chain("lava",[(3.7,-11.2,165),(.2,-16.4,170),(-5.5,-19,175),(-8.8,-20,181)],.37)
    for j in range(3):
        s.tube("coalglass",[(3-j,-10,164+j,1.6),(-1-j*2,-15,167+j*2,1.),(-4-j*3,-17,170+j*3,.03)])


def weapon(s):
    # The grip lies across local Y. The hollow of the blade opens toward the wearer.
    s.tube("night",[(39,-26,93,2),(39,26,93,2)],14)
    for y in np.linspace(-24,24,17):
        s.tube("gilt",[(39,y-.36,93,2.12),(39,y+.36,93,2.12)],12)
    for sign in (-1,1):
        s.oval("silverwork",(39,sign*23,93),(5,3,6))
        s.oval("bloodstone",(43,sign*23,93),(2,2.5,3))
        s.tube("gilt",[(39,sign*22,93,2.5),(46,sign*24,85,3.3),(56,sign*28,76,3.8)])
    s.blade_start = sum(len(p) for p, *_ in s.items)
    # Bevels on both faces meet on an exposed cutting edge. At the apex the
    # two points sweep past the hips while both hands stay behind the spine.
    def blade(t,u):
        a = t*1.74
        w = (1-t*t)**.69
        radius = 99+u*21*w
        return [-42+radius*cos(a),radius*sin(a),75+59*t*t-u*11*w]
    for mat,low,high,thick,edge in [("gilt",-.51,-.39,0,1.6),("night",-.39,-.29,1.6,2.2),
                                    ("blade",-.29,.16,2.2,2.1),("moon",.16,.44,2.1,.45),
                                    ("silverwork",.44,.5,.45,0)]:
        for sign in [-1,1]:
            rows = []
            for t in np.linspace(-1,1,89):
                v = []
                for u,depth in [(low,thick),(high,edge)]:
                    x,y,z = blade(t,u)
                    v.append([x,y,z+sign*depth*(1-t*t)])
                rows.append(v)
            s.ribbon(mat, rows)
    for sign in [-1,1]:
        s.chain("frost",[(x,y,z+sign*2.24*(1-t*t)) for t in np.linspace(-.99,.99,79)
                         for x,y,z in [blade(t,-.07)]],.42)
    s.oval("gilt",(60,0,75),(4,6,4))
    s.oval("bloodstone",(63,0,75),(3.1,4.5,3.5))


def hands(s):
    for sign in (-1,1):
        y = 13*sign
        # Gloved palms meet the handle from behind. Four curled fingers and opposing thumb.
        s.oval("coalglass",(36,y,94),(4.2,5.5,4.3))
        for i in range(4):
            v = y+sign*(i-1.5)*2.07
            s.tube("shard",[(36,v,97,1.22),(39.5,v,96.2,1.27),(42,v,94,1.12),
                            (41.5,v,91.1,1.05),(39.3,v,90,.89)],8)
        s.tube("silverwork",[(37,y-sign*4,94,1.65),(38,y-sign*5,91,1.5),(40,y-sign*3,90,1.23)])
        s.tube("gilt",[(38,y,97.2,1.1),(40,y,96.7,1.17)],8)


def sleeves(s):
    for sign in (-1,1):
        def tube(mat, rows):
            s.tube(mat,[(x,y*sign,z,r) for x,y,z,r in rows],16)
        tube("velvet",[(0,16,130,9),(0,21,131,10.2),(2,24,123,9),(6,27,114,7.2),
                       (11,28,106,6.4),(14,27,102,7),(18,25,100,6.8)])
        tube("night",[(12,28,104,6.8),(17,26,101,7.4),(24,21,98,6.5),(33,16,95,4.6),(36,13,94,4)])
        tube("silverwork",[(21,23,99,7),(24,21,98,7.1),(30,18,96.2,5.8),(32,16,95,5.4)])
        for x,y,z,r in [(22,22,98.6,7.6),(30,18,96.2,6.1)]:
            tube("gilt",[(x-.8,y+.4,z+.3,r),(x+.8,y-.4,z-.3,r)])
        for x,y,z,r in [(0,20,136,8),(-1,23,133,8.4),(-1,24,130,8)]:
            s.oval("night",(x,sign*y,z),(10,r,4))
            s.loop("silverwork",[x,sign*y,z],[10,0,0],[0,r,0],.58,24)
        if sign<0:
            for j in range(4):
                tube("shard",[(0,23+j,134-j*1.9,3.9),(-1,28+j,139-j*1.3,2.7),
                              (-3,30+j*2,151-j*2.1,.07)])
                tube("bloodstone",[(3.8,24+j,135-j*1.9,.64),(1.8,28+j,139-j*1.3,.38),
                                   (-2,30+j*2,149-j*2.1,.06)])


def turn(p, a):
    return p @ np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])


def sweep(p, raise_by, tilt):
    a = tilt
    return (p-[39,0,93]) @ np.array([[1,0,0],[0,cos(a),sin(a)],[0,-sin(a),cos(a)]])+[39,0,93+raise_by]


def pose(p, k, group):
    t = k/(FRAMES-1)
    pulse = sin(pi*t)**2
    wind = sin(2*pi*t)*sin(pi*t)
    lift = 13*pulse+7*wind
    tilt = -.44*wind
    lean = -.51*wind
    knee = 7*pulse
    if group=="grip":
        return turn(sweep(p,lift,tilt),lean)-[0,0,knee]
    if group=="arms":
        w = np.clip((p[:,0]-7)/24,0,1)[:,None]
        return turn(p+(sweep(p,lift,tilt)-p)*w,lean)-[0,0,knee]
    if group=="face":
        return turn(p,lean+.24*wind)-[0,0,knee]
    q = p.copy()
    z = p[:,2]
    weight = np.clip((z-46)/74,0,1)[:,None]
    q += (turn(p,lean)-p)*weight
    q[:,2] -= knee*np.clip((z-12)/64,0,1)
    skirt = (1-weight)*pulse
    lag = turn(p,-.5)-p
    q += (lag+p*[.22,.22,0])*skirt
    q[:,2] += skirt[:,0]*np.maximum(0,-p[:,0]-12)*.49
    return q


def queen():
    bank = []
    def track(group):
        return lambda p: np.stack([pose(p,i,group) for i in range(FRAMES)])
    bank.append(piece(HEAD,FOLDER+"portrait.png",track("face")))
    bank.append(piece(HAIR,BASE+HAIR+"_5.png",track("face")))
    for part, group in [(finery,"dress"),(regalia,"face"),(sleeves,"arms"),(hands,"grip"),(weapon,"grip")]:
        mesh = Surface()
        part(mesh)
        mesh.attach(bank,track(group))
    # Palm and core of the central handle share an exact rigid transform.
    from scipy.spatial import cKDTree
    blade = bank[-1][-1][:,mesh.blade_start:,:]
    body = np.concatenate([layer[-1] for layer in bank[:-1]], axis=1)
    assert len(blade[0]) > 0
    clearance = []
    for k in range(FRAMES):
        # Check the sampled blade surface against all body, glove and train vertices.
        clearance.append(cKDTree(body[k]).query(blade[k])[0].min())
        for y in (-13.,13.):
            grip = np.array([[39.,y,93.]])
            assert np.allclose(pose(grip,k,"grip"),pose(grip,k,"arms"))
    assert min(clearance) > 2*2.2  # Full bevel thickness.
    print(f"Minimum sampled gap {min(clearance):.3f} rig units",flush=True)
    for _,_,_,_,points in bank:
        assert np.allclose(points[0],points[-1])
    return pack("Selene",bank)


def court():
    s = Surface()
    for sign in [-1,1]:
        for i in range(3):
            x,y = 62+i*110,sign*(234-i*22)
            s.tube("stone",[(x,y,z,r) for z,r in [(0,31),(14,32),(25,24),(35,22),(315,20),(332,28),(348,33)]],20)
            for z,r in [(10,33),(27,25),(40,23),(274,22),(300,22),(326,29)]:
                s.tube("gilt",[(x,y,z,r),(x,y,z+3,r)],20)
        x,y = 223,sign*118
        s.ribbon("night",[[[x+3*cos(a*.48),y+a,340],[x+3*cos(a*.48),y+a,105+abs(a)*.94]]
                          for a in np.linspace(-39,39,36)])
        s.chain("gilt",[(x-4,y-38,334),(x-4,y-38,143),(x-4,y,106),(x-4,y+38,143),(x-4,y+38,334)],1)
        s.tube("silverwork",[(x-6,y+22*sin(a),221-29*cos(a),.1+6*cos(a*.68)**2)
                             for a in np.linspace(-2.19,2.19,49)])
    for sign in [-1,1]:
        for i in range(3):
            x,y=62+i*110,sign*(234-i*22)
            for a in np.linspace(0,tau,16,endpoint=False):
                s.tube("night",[(x+22*cos(a),y+22*sin(a),41,1.6),
                                (x+20*cos(a),y+20*sin(a),272,1.5)],6)
    for r in [62,66,135,139,181]:
        s.loop("gilt",[0,0,.35],[r,0,0],[0,r,0],.36,120)
    for a in np.linspace(0,tau,25)[:-1]:
        s.chain("silverwork",[(r*cos(a+v),r*sin(a+v),.42)
                               for r,v in [(137,-.13),(171,0),(137,.13)]],.32)
    bank = []
    s.attach(bank,lambda p:p[None,:,:])
    return pack("gallery",bank)


def figures():
    files=materials()
    files[FOLDER+"queen.md3"]=queen()
    files[FOLDER+"adult.md3"]=reference()
    files[FOLDER+"gallery.md3"]=court()
    return files
