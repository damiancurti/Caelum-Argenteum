"""Authored silhouettes, articulated wings and fur markings for six Argentine species."""
from math import cos, sin, pi, sqrt

import felid_anatomy as felid
from animal_eye_socket import carve
from caiman_limbs import move_limb, sculpt_limbs
from native_wildlife_mouth import MOUTH_COLORS, bird_beak, caiman_mouth, mammal_mouth, pose_mouth


def pose_native_anatomy(kind, part, x, y, z, phase, walking):
    if part.startswith('caiman_limb'):
        return move_limb(part,x,y,z,phase,walking)
    x,y,z=pose_mouth(kind,part,x,y,z,phase,walking)
    # Lift the entire posed skull clear of the shoulder, preserving the jaw hinge.
    if kind=='Jaguar' and part in ('head','jaw'):
        return x+.85,y,z+1.8
    if kind=='Puma' and part in ('head','jaw'):
        return x+.45,y,z+1.0
    return x,y,z


def sculpt(kind, mesh, joints):
    def oval(xyz,radii,material=0,part='body',rings=6,sides=14):
        mesh.ellipsoid(xyz,radii,part,str(material),rings,sides)

    def bone(rows,material,part):
        mesh.tube(rows,part,9,24,False,str(material))

    def plate(outline, material, part):
        center=tuple(sum(p[i] for p in outline)/len(outline) for i in range(3))
        c=mesh.vertex(center,(.5,.5),part)
        ids=[mesh.vertex(p,((1+cos(i*2*pi/len(outline)))*.45,(1+sin(i*2*pi/len(outline)))*.45),part) for i,p in enumerate(outline)]
        for i,a in enumerate(ids):
            mesh.faces.append((str(material),(c,a,ids[(i+1)%len(ids)])))

    def leg(side,x,z,kx,kz,foot,y,width,material=0,lower=5,scale=1):
        key='leg'+str(len(joints))
        joints[key]=((x,side*y,z),(kx,side*y,kz),1 if (x>0)==(side>0) else -1)
        bone([(x,side*y,z,width,width),(kx,side*y,kz,width*.59,width*.7)],material,key)
        bone([(kx,side*y,kz,width*.64,width*.68),(foot,side*y,1.7*scale,width*.43,width*.47)],lower,key+'L')
        oval((foot+scale,side*y,1.5*scale),(2.5*scale,width*.62,1.35*scale),lower,key+'L',4,9)

    if kind in ('Puma','Jaguar','ManedWolf'):
        wolf=kind=='ManedWolf'
        jag=kind=='Jaguar'
        cx,cz=(-2,32) if wolf else ((-2,25) if jag else (-2,23))
        rx,ry,rz=(17,6,7) if wolf else ((22,9,9) if jag else (20,7,8))
        if wolf:
            oval((cx,0,cz),(rx,ry,rz))
            oval((4,0,cz-3),(rx*.66,ry*.93,rz*.77),1)
            oval((12,0,cz+1),(9.2,ry*.98,rz*1.08))
        else:
            felid.torso(mesh,kind)
        hx,hz=(22,39) if wolf else (22,30 if jag else 28)
        skull_start=len(mesh.vertices)
        oval((hx,0,hz),(7.8,6.55 if jag else 5.15,6.9 if jag else 6.0),0,'head')
        # Taper the forward underside into the cheek instead of filling the
        # space between the upper muzzle and the opening lower jaw.
        for i in range(skull_start,len(mesh.vertices)):
            x,y,z=mesh.vertices[i]
            if x>hx+1.7 and z<hz:
                extent=min(1,(hz-z)/2.8)
                mesh.vertices[i]=(x-(x-hx-1.7)*extent*.83,y,z)
        mammal_mouth(mesh,kind,hz)
        if wolf:
            for i in range(7):
                x=12-i*2
                plate([(x-2,-1.2,cz+5),(x+1,-1,cz+6),(x+1.2,0,cz+11-i*.5),(x-3,1.2,cz+6)],3,'body')
        else:
            for side in (-1,1):oval((hx+4.9,side*2.2,hz-1.15),(3.1,2.32,1.67),4,'head')
        oval((33.4 if wolf else 29.5,0,hz-1.1),(1.65,2.0,1.4),3,'head',4,10)
        if wolf:
            bone([(-rx,0,cz+1,3,3),(-rx-6,1,cz-1,3.4,3.1),(-rx-10.2,2,cz-7,2.4,2.5),
                  (-rx-15,3,cz-9,1.9,1.8)],0,'tail')
            bone([(-rx-14,3,cz-8.7,2.2,2),(-rx-18,3.8,cz-8,1.4,1.4),
                  (-rx-20,4,cz-7,.42,.45)],4,'tail')
        else:
            felid.tail(mesh,kind)
        for side in (-1,1):
            felid.pinna(mesh,kind,side,hz)
            if wolf:
                plate([(18,side*5.2,hz-1),(22,side*4.6,hz-3),(17,side*5.4,hz-7),(13,side*4.0,hz-7)],4,'head')
            carve(mesh,'head',side,(hx+3.1,hz+1.35),(1.2,.83),.36,0,3,2,3)
            if wolf:
                y=ry*.69
                leg(side,10,cz,10,cz*.54,11,y,2.25,0,3)
                leg(side,-13,cz,-18,cz*.52,-14,y,2.25*1.12,0,3)
            else:
                felid.legs(mesh,kind,side,joints)
            if jag:
                for i in range(4):
                    x=hx-2.3+i*1.55;zz=hz+2.8+.55*cos(i*2)
                    yy=6.8*sqrt(max(.03,1-((x-hx)/7.9)**2-((zz-hz)/6.9)**2))
                    oval((x,side*yy,zz),(.53,.51,.49),3,'head',4,7)
        return

    if kind=='Caiman':
        oval((-2,0,7),(24,8.5,5.2))
        oval((15.2,0,8.9),(6.8,6.4,4.2),0,'head')
        caiman_mouth(mesh)
        sculpt_limbs(mesh)
        bone([(-18,0,7,6,4.8),(-31,0,6,4.8,3.6),(-43,2,5,2.8,2),(-54,6,4,.5,.6)],0,'tail')
        for side in (-1,1):
            oval((20,side*4.5,11),(3.4,1.8,2.2),2,'head')
            carve(mesh,'head',side,(20.6,11.6),(1.2,.68),.29,2,3,4,3)
            oval((35.0,side*2.35,9.39),(.69,.48,.26),3,'head')
            for k in range(7):
                x=-19+k*5.5
                plate([(x-1.8,side*2.9,11),(x+.9,side*2.9,11),(x+.1,side*3.4,14.2),(x-.7,side*4.3,11.3)],2,'body')
        return

    condor=kind=='Condor'
    k=1 if condor else .25
    def boval(p,size,color=0,part='body'):
        oval(tuple(v*k for v in p),tuple(v*k for v in size),color,part)
    def bplate(points,col,part):
        plate([tuple(q*k for q in p) for p in points],col,part)
    def bbone(rows,col,part):
        bone([tuple(q*k for q in p) for p in rows],col,part)
    z=14 if condor else 15
    boval((-2,0,z),(15 if condor else 12,5.8,5.7))
    boval((1,0,z-2),(9,5.6,4.6),0 if condor else 1)
    boval((8,0,z+2),(5.3,4.5,4.1),4)
    boval((12,0,z+4),(4.3,3.2,3.5),5 if condor else 0,'head')
    bird_beak(mesh,condor)
    if condor:boval((12.3,0,z+6.45),(2.35,1.0,1.35),5,'head')
    for side in (-1,1):
        carve(mesh,'head',side,((13.1)*k,(z+4.65)*k),(1*k,.7*k),.19*k,5 if condor else 0,3,2,3)
        span=56 if condor else 22
        wing='wing'+str(side)
        if condor:
            bplate([(5,side*3,z+2),(9,side*19,z+3),(4,side*42,z+3),(-3,side*span,z),
                    (-11,side*37,z-1),(-15,side*21,z-2),(-10,side*4,z)],0,wing)
            bplate([(4,side*8,z+2.65),(7,side*21,z+3.2),(2,side*39,z+3.5),
                    (-4,side*34,z+2.4),(-6,side*16,z+1.1)],4,wing)
            for i in range(7):
                bplate([(3-i*1.45,side*(34-i*.55),z+2),(-1-i*2.0,side*(span-i*1.2),z-.4),
                        (-3-i*2.1,side*(span-i*1.3),z-1.1),(-4-i*1.5,side*(33-i),z+1)],3 if i%2 else 2,wing)
        else:
            boval((-3,side*4.8,z+.4),(9.6,1.65,4.4),2,wing)
            for i in range(3):
                bplate([(0,side*6.2,z+2-i),(-11-i,side*6,z-2-i),(-13,side*4.8,z-2.8-i)],0,wing)
        bplate([(-11,side*1,z),(-21,side*5,z-1),(-24,side*4,z),(-13,0,z+1)],2,'tail')
        leg(side,-1*k,(z-2)*k,-3*k,(6 if condor else 8)*k,1*k,2.3*k,.98*k,5,5,k*.65)
        for toe in (-1,0,1):
            bbone([(1,side*2.4,1,.7,.52),(4,side*(2.4+toe),.55,.23,.21)],5,'leg'+str(len(joints)-1)+'L')


def move_attachment(kind, part, x,y,z,phase,walking):
    if part=='tail':
        wave=(.1 if walking else .045)*sin(phase)
        if kind=='Caiman':wave*=1.8
        y+=max(0,-x-12)*wave
    if part.startswith('wing'):
        side=int(part[4:])
        if kind=='Condor':
            angle=(.055 if not walking else .35)*sin(phase)
            dy=y-side*3
            y=side*3+dy*cos(angle)
            z+=side*dy*sin(angle)
        elif walking:
            dy=y-side
            y+=side*.9*(1+sin(phase))
            z+=abs(dy)*.46*sin(phase)
    return x,y,z
