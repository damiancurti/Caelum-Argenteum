"""Splayed forelimbs and partially webbed hind feet of the broad-snouted caiman."""
from math import cos, sin

# Shoulder/hip, elbow/knee and wrist/hock. The upper segments fold in
# opposite directions; the palm or sole remains close to the substrate.
LANDMARKS = {
    "front": ((12,5.8,6.8),(6.6,10.1,4.8),(11.1,13.4,1.55)),
    "hind": ((-14,5.9,6.65),(-8.4,11.1,4.75),(-16.3,14.7,1.65)),
}
# Root y displacement, forward and outward reach from the center of the palm.
DIGITS = {
    "front": [(-1.55,3.1,-1.5),(-.83,4.25,-.5),(0,4.8,.9),(.82,4.0,2.4),(1.48,2.3,3.2)],
    "hind": [(-1.75,3.5,-1.7),(-.9,5.3,-.4),(.2,6.2,1.4),(1.3,6.7,3.7)],
}


def name(which,side,segment):
    return "caiman_limb:"+which+":"+str(side)+":"+segment


def sculpt_limbs(mesh):
    for which,(root,joint,heel) in LANDMARKS.items():
        hind = which == "hind"
        for side in (-1,1):
            upper,lower = (name(which,side,s) for s in ("upper","lower"))

            def rod(rows, material, part):
                # Across follows the limb instead of the animal's lateral axis.
                mesh.tube([(x,side*y,z,w,h) for x,y,z,w,h in rows],part,8,16,True,str(material))

            def oval(p,size,material,part):
                mesh.ellipsoid((p[0],side*p[1],p[2]),size,part,str(material),4,10)

            mid = tuple((a+b)/2 for a,b in zip(root,joint))
            rod([(*root,3.1 if hind else 2.25,2.15),(*mid,3.15 if hind else 2.1,2.0),
                 (*joint,1.9 if hind else 1.55,1.65)],0,upper)
            oval(joint,(1.9,1.65,1.52),2,upper)
            rod([(*joint,1.72,1.56),(*tuple(.62*a+.38*b for a,b in zip(joint,heel)),1.64,1.4),
                 (*heel,1.08,.81)],0,lower)
            px,py = heel[0]+1.45, heel[1]+.66
            rod([(*heel,1.05,.77),(px,py,1.04,1.8 if hind else 1.62,.72),
                 (px+1.35,py+.13,.85,1.66 if hind else 1.45,.54)],2,lower)
            web = []
            for index,(offset,reach,spread) in enumerate(DIGITS[which]):
                x0,y0 = px+.8, py+offset
                tipx,tipy = x0+reach, y0+spread
                jointx,jointy = x0+reach*.53, y0+spread*.42
                rod([(x0,y0,.88,.47,.36),(jointx,jointy,.65,.37,.29),
                     (tipx,tipy,.48,.23,.19)],2,lower)
                if index<3:
                    rod([(tipx-.12,tipy,.50,.23,.21),(tipx+.65,tipy+.12*spread,.30,.075,.075)],5,lower)
                web.append(((x0,y0),(jointx,jointy)))
            if hind:
                for ((ax,ay),(bx,by)),((cx,cy),(dx,dy)) in zip(web,web[1:]):
                    # Basal webbing leaves the long individual toes exposed.
                    outline=[(ax,ay,.79),(bx,by,.59),((bx+dx)/2-.36,(by+dy)/2,.55),(dx,dy,.59),(cx,cy,.79)]
                    ids=[mesh.vertex((x,side*y,z),(.42,.45),lower) for x,y,z in outline]
                    for i in range(1,len(ids)-1):
                        tri=(ids[0],ids[i],ids[i+1])
                        mesh.faces.append(("1",tri if side>0 else tri[::-1]))


def move_limb(part,x,y,z,phase,walking):
    if not walking:
        return x,y,z
    _,which,raw_side,segment = part.split(":")
    side=int(raw_side)
    root,joint,_ = LANDMARKS[which]
    stride=sin(phase)*side*(1 if which=="front" else -1)
    lift=max(0,cos(phase)*side*(1 if which=="front" else -1))

    def yaw(x,y,center,angle):
        px,py=center[0],side*center[1]
        dx,dy=x-px,y-py
        return px+dx*cos(angle)-dy*sin(angle),py+dx*sin(angle)+dy*cos(angle)

    if segment=="lower":
        x,y=yaw(x,y,joint,-side*stride*.15)
        # Raise the distal limb smoothly from the joint so the elbow stays joined.
        dx,dy=x-joint[0],y-side*joint[1]
        z+=lift*min(1.4,(dx*dx+dy*dy)**.5*.15)
    x,y=yaw(x,y,root,side*stride*(.29 if which=="front" else .36))
    return x,y,z
