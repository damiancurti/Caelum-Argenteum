"""Build the parked bay riding horse from an original equine sculpture (#948).

Coordinates describe the standing animal in map units, facing +X. The native
actor retains its historical 0.4 sprite scale. Its MODELDEF compensates for
that scale so the saddle and hooves line up with the existing vehicle.
"""
import math
import random
from pathlib import Path

from PIL import Image
from generate_nahuelito_model import Mesh, md3
from animal_eye_socket import carve

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / "src/models/caelum/vehicles"
# Bay coat, dark points, mane, muzzle, hoof, saddle leather, pad, brass, eye.
COLORS = [(130,70,42),(83,46,34),(36,29,26),(75,60,54),(65,57,50),
          (91,54,31),(151,104,62),(174,133,66),(27,21,19)]


def sculpture():
    mesh = Mesh()

    def loft(rows, color=0, segments=16, part="horse"):
        mesh.tube(rows, part, segments, 18, material=str(color))

    def oval(center, radii, color, rings=5, segments=12):
        mesh.ellipsoid(center, radii, "horse", str(color), rings, segments)

    def cord(points, radius, color):
        # Circular cross-sections follow a 3D polyline, including transverse straps.
        rings = []
        from generate_nahuelito_model import sub, cross, unit, add, mul
        for i, point in enumerate(points):
            tangent=unit(sub(points[min(i+1,len(points)-1)],points[max(0,i-1)]))
            axis=unit(cross(tangent,(0,0,1) if abs(tangent[2])<.9 else (0,1,0)))
            other=unit(cross(tangent,axis))
            ring=[]
            for j in range(7):
                a=math.tau*j/6
                ring.append(mesh.vertex(add(point,add(mul(axis,radius*math.cos(a)),mul(other,radius*math.sin(a)))),(i/len(points),j/6),"horse"))
            if rings:
                for j in range(6):
                    mesh.quad((rings[-1][j],ring[j],ring[j+1],rings[-1][j+1]),str(color))
            rings.append(ring)

    def leg_section(rows, color, sole=False):
        # Horizontal sections keep the inside and outside continuous across bent
        # knees, hocks and pasterns. Each row runs from the floor towards the body.
        rings = []
        segments = 16
        for row_index, (x, y, z, depth, width) in enumerate(rows):
            ring = []
            for j in range(segments + 1):
                angle = math.tau * j / segments
                front = math.cos(angle)
                across = math.sin(angle)
                if sole or (color == 1 and row_index == 0):
                    # Broad rounded toe, shorter and slightly flatter at the heels.
                    front = max(-.82, front)
                    across *= 1 + .08 * math.cos(angle)
                ring.append(mesh.vertex((x + depth*front, y + width*across, z),
                                        (j/segments, z/13), "horse"))
            if rings:
                previous = rings[-1]
                for j in range(segments):
                    mesh.quad((previous[j], previous[j+1], ring[j+1], ring[j]), str(color))
            rings.append(ring)
        if sole:
            center = mesh.vertex(rows[0][:3], (.5,.5), "horse")
            for j in range(segments):
                mesh.faces.append((str(color), (center, rings[0][j+1], rings[0][j])))
        elif color == 0:
            center = mesh.vertex(rows[-1][:3], (.5,.5), "horse")
            for j in range(segments):
                mesh.faces.append((str(color), (center, rings[-1][j], rings[-1][j+1])))

    def leg(side, front):
        # Local X and Y vary independently. A broad upper forearm narrows into
        # a carpus; the hind thigh and gaskin slope in opposing directions.
        if front:
            stagger = side*1.6
            upper = [(12.7,6.3,18.8,2.48,2.23), (12.2,6.25,20.7,2.81,2.44),
                     (11.35,6.15,24.0,3.49,2.91), (10.8,5.9,27.4,4.05,3.20),
                     (11.8,5.65,30.3,4.17,3.56), (13.6,5.3,33.3,4.68,4.10),
                     (13.1,5.0,37.3,5.45,4.06), (10.8,4.65,41.7,4.50,3.68),
                     (9.6,4.2,43.9,3.2,2.5)]
            lower = [(12.95,6.4,3.05,2.05,1.98), (12.2,6.4,4.28,1.78,1.72),
                     (11.65,6.45,5.65,2.12,2.02), (11.5,6.45,6.7,2.09,1.92),
                     (11.85,6.40,8.45,1.63,1.53), (12.2,6.36,12.7,1.79,1.60),
                     (12.52,6.34,15.8,1.91,1.76), (12.82,6.30,17.25,2.40,2.11)]
            toe, width, depth = 13.12, 2.65, 3.03
        else:
            stagger = -side*2.15
            upper = [(-21.25,6.45,17.15,2.38,2.07), (-20.7,6.36,18.7,2.43,2.28),
                     (-18.55,6.18,21.75,2.93,2.65), (-16.1,5.85,24.55,3.55,2.97),
                     (-14.0,5.50,27.37,4.38,3.52), (-14.33,5.28,30.2,4.83,3.81),
                     (-16.55,5.2,33.45,5.44,4.02), (-19.4,4.85,37.1,5.77,4.53),
                     (-19.9,4.7,41.8,4.95,3.98), (-19.9,4.25,44.2,3.7,2.60)]
            lower = [(-19.4,6.65,3.0,1.96,1.85), (-20.1,6.67,4.27,1.78,1.63),
                     (-20.77,6.69,5.5,2.12,1.88), (-20.83,6.69,6.62,2.06,1.83),
                     (-20.42,6.65,8.47,1.61,1.48), (-20.48,6.55,12.15,1.69,1.50),
                     (-20.78,6.50,14.1,1.78,1.63), (-21.37,6.47,15.47,2.35,1.90)]
            toe, width, depth = -19.24, 2.46, 2.75

        def positioned(rows):
            return [(x+stagger, y*side, z, d, w) for x,y,z,d,w in rows]

        coronet = lower[0]
        hoof = [(toe+.67,coronet[1],0,depth*.97,width*.98),
                (toe+.69,coronet[1],.35,depth,width),
                (toe+.54,coronet[1],1.25,depth*.94,width*.97), coronet]
        leg_section(positioned(hoof), 4, sole=True)
        # The dark pastern begins on the exact same coronet ring as the hoof.
        leg_section(positioned(lower+[upper[0]]), 1)
        leg_section(positioned(upper), 0)

    # From dock to brisket: croup, flank, barrel, withers, chest.
    loft([(-29,0,36,2,4),(-26,0,37,6.8,8.3),(-20,0,38,9.2,11.7),
          (-13,0,37,9.5,11.4),(-6,0,36,8.6,10.2),(2,0,36.8,9.1,11.8),
          (10,0,37.8,8.8,12.4),(15,0,37.7,7.3,11.4),(18,0,37.5,4.2,7.8)])
    # Arched neck tapers from the breast and leaves space behind the jaw.
    loft([(10,0,39,7.9,9.7),(15,0,46,7.1,9.1),(19,0,51.6,6.0,7.6),
          (22.6,0,56.3,4.9,6.2),(26.5,0,59.2,4.2,4.3),(28.6,0,59,3.4,3.3)],0)
    loft([(24.7,0,59.1,2.8,3.2),(27.9,0,58.2,4.3,5.1),(30.1,0,55.6,4,4.5),
          (32.8,0,54.0,3.3,3.2),(36.1,0,52.0,2.8,2.1)],0)
    loft([(34.2,0,52.85,2.7,2.2),(36.6,0,51.75,2.95,2.0),(38.33,0,51.05,2.5,1.2)],3)
    # The cheeks carry the condyles. A tapered, closed lower jaw meets
    # the upper muzzle at rest and exposes a narrow dark mouth as it drops.
    loft([(26.7,0,56.3,1.8,1.55),(28.7,0,54.3,3.1,1.8),
          (31.3,0,52.0,2.75,1.25),(34.4,0,50.2,2.4,.9),
          (36.8,0,49.45,2.4,.76),(37.9,0,49.4,1.75,.42)],3,16,"jaw")
    loft([(30.2,0,53.65,1.05,.13),(33.0,0,51.9,1.75,.22),
          (36.2,0,50.22,2.12,.21),(37.68,0,49.84,1.36,.13)],2,12,"jaw")
    for side in (-1,1):
        y=side
        oval((27.9,3.49*y,56.7),(2.8,1.0,2.85),0)
        carve(mesh,"horse",side,(30.1,58.6),(1.25,.76),.32,0,8,1,8,elongated=True)
        oval((36.7,2.55*y,51.7),(.92,.28,.53),8)
        loft([(25.8,2.5*y,60.8,1.32,1.85),(25.1,2.95*y,64.0,1.12,1.35),
              (24.65,3.15*y,66.7,.12,.18)],0,10)
        cord([(24.95,3.32*y,63),(24.82,3.3*y,65.2)],.28,2)
        leg(side, front=True)
        leg(side, front=False)
    # Dark mane follows the crest; falling locks overlap on one side.
    coat = [tuple(mesh.vertices[j] for j in tri) for mat,tri in mesh.faces if mat=="0"]

    def coat_top(x,y):
        highest = 0
        for a,b,c in coat:
            dx1,dy1=b[0]-a[0],b[1]-a[1]
            dx2,dy2=c[0]-a[0],c[1]-a[1]
            det=dx1*dy2-dx2*dy1
            if abs(det)<1e-8:
                continue
            u=((x-a[0])*dy2-(y-a[1])*dx2)/det
            v=((y-a[1])*dx1-(x-a[0])*dy1)/det
            if min(u,v,1-u-v)>=0:
                highest=max(highest,a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))
        return highest

    crest=[6,9,12,15,18,21,23,25.6,27.1]
    loft([(x,0,coat_top(x,0)+.38,1.55,1.20) for x in crest],2)
    for j in range(12):
        x=7+j*1.42
        # Narrow overlapping sheets drape over the visible side of the neck.
        rows=[]
        for k,(across,thick) in enumerate([(0,1.0),(1.8,1.24),(3.4,1.13),(4.4,.66),(4.85,.14)]):
            xx=x-.35*k
            rows.append((xx,-across,coat_top(xx,-across)+.38,thick,thick))
        loft(rows,2,10)
    loft([(26,0,62.7,1.7,1.4),(27.5,0,62.8,1.8,1.55),
          (29.3,-.4,61.5,1.4,1.05),(30.15,-.9,60.35,.26,.24)],2,12)
    loft([(-25.7,0,43,2.2,2.5),(-29.5,0,41.2,2.6,3.0),(-31.4,.5,36,3.2,3.7),
          (-31.3,1.7,28,3.1,3.0),(-32.2,2.4,21,2.55,2.7),(-33.5,2.9,15.8,.6,.7)],2)
    # Underpad and saddle sit astride the spine; girth, bridle and hanging irons.
    loft([(-12,0,45.4,5.1,1),(-10.5,0,46.6,7.7,2.65),(1.8,0,47.3,7.8,2.5),
          (5.8,0,47.6,6.8,1.4)],6)
    loft([(-10,0,48.6,4,1.4),(-8.2,0,49.6,5.1,2.0),(-5,0,49.2,4.3,1.1),
          (0,0,49.3,4.3,1.0),(3,0,50.2,4,1.7),(4.4,0,49.8,3.3,1.1)],5)
    for s in (-1,1):
        loft([(-12,5.8*s,45.1,1.6,2.1),(-10,7.35*s,44.3,1.9,4.1),
              (-4,8.6*s,44.2,1.6,4.9),(2,8.3*s,44.7,1.7,4.3),(4.8,7.4*s,46,1.4,2.8)],6)
        oval((-1.7,8.93*s,44.6),(4.15,1.15,3.7),5)
        cord([(1,6.4*s,47),(1.5,9.25*s,39),(1.4,8.7*s,32),(1.35,5.2*s,27.4),(1.35,0,26)],.73,5)
        cord([(-2,8.25*s,47),(-2.8,9.9*s,39),(-3,10.05*s,34.3)],.46,5)
        cord([(-3,10.05*s,35),(-4.8,10.1*s,32.4),(-4.5,10.1*s,31.5),
              (-1.3,10.1*s,31.5),(-1.2,10.1*s,32.4),(-3,10.05*s,35)],.4,7)
        cord([(25,1.5*s,62),(26,3.6*s,60.3),(30,4.05*s,56),
              (34.5,3.05*s,51.4)],.41,5)
        cord([(34.8,3.2*s,51.2),(30,5.45*s,47.1),(24,6.6*s,43.9),
              (18,6.7*s,44.3),(11,5.8*s,47.6),(4.3,4.3*s,49.5)],.34,5)
        oval((34.65,3.06*s,51.2),(.65,.28,.72),7,4,8)
    cord([(34.4,-2.9,52),(34,-2,54.45),(33.8,0,54.85),(34,2,54.45),(34.4,2.9,52)],.44,5)
    return mesh


def main():
    mesh=sculpture()
    band=32
    tex=Image.new("RGB",(band*len(COLORS),64))
    rng=random.Random(948)
    for y in range(tex.height):
        for x in range(tex.width):
            base=COLORS[x//band]
            grain=rng.uniform(-4,4)+3*math.sin(.46*x+.11*y)+5*math.sin(math.pi*y/64)
            shade=.63+.58*(y/63)
            tex.putpixel((x,y),tuple(max(0,min(255,round(c*shade+grain))) for c in base))
    from generate_nahuelito_model import normals
    surface_normals=normals(mesh,mesh.vertices)
    for material,triangle in mesh.faces:
        for i in triangle:
            if isinstance(mesh.uv[i],list):
                continue
            u,v=mesh.uv[i]
            x,_,z=mesh.vertices[i]
            upward=math.cos((surface_normals[i]&255)*math.pi/128)
            tone=max(.04,min(.96,.45+.31*upward+.10*min(z/48,1)+.04*math.sin(x*.24)+.035*(v%1)))
            mesh.uv[i]=[(band*int(material)+2+(band-4)*(u%1))/tex.width,tone]
    mesh.faces=[("horse",triangle) for _,triangle in mesh.faces]
    pose=[(x,y,max(0,z)) for x,y,z in mesh.vertices]
    frames = []
    for degrees in (0, 11, 23, 11):
        angle = math.radians(degrees)
        c, s = math.cos(angle), math.sin(angle)
        sample = []
        for (x,y,z),part in zip(pose,mesh.parts):
            if part == "jaw":
                dx,dz = x-27.25,z-56.2
                x,z = 27.25+c*dx+s*dz,56.2-s*dx+c*dz
            sample.append((x,y,z))
        frames.append(sample)
    model,_,_=md3(mesh,frames,{"horse":"models/caelum/vehicles/riding_horse.png"})
    model=model[:8]+b"Caelum riding horse".ljust(64,b"\0")+model[72:]
    DEST.mkdir(exist_ok=True,parents=True)
    (DEST/"riding_horse.md3").write_bytes(model)
    tex.save(DEST/"riding_horse.png")


if __name__=="__main__":
    main()
