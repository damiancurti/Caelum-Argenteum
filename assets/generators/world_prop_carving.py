"""Attached botanical, mineral and joinery details on the owned world meshes."""
import math
import numpy as np
from generate_environment_models import Mesh

TAU=math.tau
BARK="models/caelum/world/environment/bark_plains.png"
BRASS="models/caelum/props/stash/ca_stash_lock.png"


def box(mesh,mat,center,size):
    x,y,z=center
    w,h,d=np.asarray(size)*.5
    v=[(x+a*w,y+b*h,z+c*d) for a,b,c in
       [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
    for row in ((0,3,2,1),(4,5,6,7),(0,4,7,3),(1,2,6,5),(3,7,6,2),(0,1,5,4)):
        mesh.add_quad(mat,[v[j] for j in row])


def cluster(mesh,mat,center,rx,ry,rz,seed):
    # Multiple overlapping leaf masses with visible gaps between nearby clusters.
    mesh.add_ellipsoid(mat,center,(rx,ry,rz),seed,3,7,.19)
    for i in range(3):
        a=TAU*i/3+seed*.22
        c=np.asarray(center)+[math.cos(a)*rx*.70,ry*(.14+(i%2)*.22),math.sin(a)*rz*.73]
        mesh.add_ellipsoid(mat,c,(rx*.64,ry*.75,rz*.66),seed+i+3,3,6,.17)


def shrub_mesh(source,form,seed):
    mesh=Mesh("fiber")
    mat=next(iter(source.faces))
    w,h,d=source.span
    foot=np.array([0.,source.low[1],0.])
    count=[7,6,9][form]
    for i in range(count):
        a=i*TAU/count+.25*np.sin(i*2.4)+seed*.11
        yaw=np.array([math.cos(a),0.,math.sin(a)])
        side=np.array([-math.sin(a),0.,math.cos(a)])
        radius=min(w,d)*.053
        start=foot+yaw*min(w,d)*.065
        fraction=[.55,.42,.63][form]
        hi=h*(fraction+(.22 if form!=2 else .14)*np.sin(i*2.22)+.20)
        mid=start+yaw*min(w,d)*.16+[0,hi*.37,0]
        tip=mid+yaw*min(w,d)*([.27,.40,.20][form])+[0,hi*.62,0]
        if form==1:tip+=np.array([w*.13,0,0])
        mesh.add_frustum(BARK,start,mid,radius,radius*.58,6)
        mesh.add_frustum(BARK,mid,tip,radius*.61,radius*.11,5)
        for j,bend in enumerate((-.86,.81)):
            base=mid+(tip-mid)*(.12+j*.21)
            end=base+yaw*min(w,d)*.12+side*(bend*min(w,d)*.22)+[0,hi*(.10+.12*j),0]
            mesh.add_frustum(BARK,base,end,radius*.41,radius*.1,5)
            cluster(mesh,mat,end,w*(.10+.016*j),h*(.075+.015*j),d*.13,seed+i*7+j)
        cluster(mesh,mat,tip,w*.135,h*.10,d*.14,seed+i)
    return mesh


def canopy(source,p,mesh,form,seed):
    mats=list(source.faces)
    foliage=next((m for m in mats if "foliage" in m),None)
    bark=next((m for m in mats if "bark" in m),None)
    w,h,d=source.span
    if not foliage or not bark:
        # Card?n branches are succulent columns; keep their original epidermis.
        if "cardon" in source.path.stem:
            mat=mats[0]
            for s in (-1,1):
                start=np.array([0,source.low[1]+h*(.30+.15*(s>0)),0])
                crook=start+[s*w*(.26 if form==1 else .33),h*.05,0]
                tip=crook+[s*w*.045,h*(.14+.13*(s>0)),d*.05]
                mesh.add_frustum(mat,start,crook,w*.054,w*.051,8)
                mesh.add_frustum(mat,crook,tip,w*.052,w*.041,8)
                mesh.add_ellipsoid(mat,tip,(w*.041,w*.053,w*.041),seed+s,3,8,.025)
        return
    # Contract each original lobe about its own centre. Genuine openings then
    # show the fork and the sky between adjacent masses of foliage.
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    faces=[face for material,group in source.faces.items() if "foliage" in material for face in group]
    index=np.array(sorted({v for face in faces for v,_ in face}))
    coords,reverse=np.unique(source.points[index],axis=0,return_inverse=True)
    lookup=dict(zip(index,reverse))
    edges=np.array([(lookup[face[j-1][0]],lookup[face[j][0]]) for face in faces for j in range(len(face))])
    _,labels=connected_components(coo_matrix((np.ones(len(edges)),edges.T),shape=(len(coords),len(coords))),directed=False)
    for label in np.unique(labels):
        subset=index[labels[reverse]==label];center=p[subset].mean(0)
        p[subset]=center+(p[subset]-center)*([.78,.73,.81] if form==1 else [.73,.82,.78])
    conifer=any(s in source.path.stem for s in ("pehuen","cypress","araucaria","guindo"))
    for i in range(4 if form==1 else 6):
        a=seed*.17+i*2.399+.33*form
        yaw=np.array([math.cos(a),0.,math.sin(a)])
        side=np.array([-math.sin(a),0.,math.cos(a)])
        tier=(i+.3)/(4 if form==1 else 6)
        z=h*(.26+tier*.36)
        trunk=np.array([w*(.27*(z/h)**1.65 if form==1 else .095*math.sin(z/h*5)),source.low[1]+z,0])
        half=min(w,d)*(.12 if conifer else .15)
        fork=trunk+yaw*half+[0,h*.07,0]
        end=fork+yaw*half*(1.1 if form==1 else .85)+[0,h*(.06 if conifer else .12),0]
        thick=min(w,d)*.022
        mesh.add_frustum(bark,trunk,fork,thick*1.25,thick*.69,6)
        for sign in (-1,1):
            tip=end+side*(sign*half*.39)+[0,h*.028*(sign>0),0]
            mesh.add_frustum(bark,fork,tip,thick*.73,thick*.15,5)
            cluster(mesh,foliage,tip,w*(.075 if conifer else .093),h*(.043 if conifer else .062),d*.099,seed+i*9+sign)


def attached_ore(source,p,mesh,kind,seed):
    host=next(m for m in source.faces if "rock_" in m)
    material=next((m for m in source.faces if "ca_vein" in m),None)
    if not material:return
    tris=np.array([[face[0][0],face[i][0],face[i+1][0]] for face in source.faces[host] for i in range(1,len(face)-1)])
    triangles=p[tris]
    normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    centers=triangles.mean(1)
    signs=np.sign(np.sum(normals*(centers-source.mid),axis=1))
    normals*=np.where(signs==0,1,signs)[:,None]
    normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-9)
    w,h,d=source.span
    eligible=np.where((normals[:,1]>-.12)&(centers[:,1]>source.low[1]+h*.22))[0]
    if not len(eligible):return
    picked=[]
    for i in range(8):
        angle=seed*.051+i*2.4
        target=source.mid+[.37*w*math.cos(angle),h*(.01+.23*(i%3)),.37*d*math.sin(angle)]
        idx=min(eligible,key=lambda j:np.linalg.norm(centers[j]-target) + (1e4 if j in picked else 0))
        picked.append(idx)
        tri=triangles[idx]
        # Barycentrics keep all corners of the inlay on this actual host facet.
        def mark(weights,lift):
            return np.array(weights)@tri+normals[idx]*lift
        if kind in ("opal","topaz","sapphire","ruby","emerald"):
            ring=[mark(v,.1) for v in ((.71,.16,.13),(.33,.53,.14),(.15,.42,.43),(.42,.12,.46))]
            apex=mark((.40,.32,.28),h*.075)
            for j in range(4):mesh.add_triangle(material,(ring[j-1],ring[j],apex))
        else:
            samples=[(.81,.12,.07),(.59,.25,.16),(.44,.18,.38),(.27,.43,.30),(.12,.46,.42)]
            for j,(a,b) in enumerate(zip(samples,samples[1:])):
                v=np.array((0,-.065,.065))
                mesh.add_quad(material,(mark(np.array(a)-v,.23),mark(np.array(b)-v,.23),
                                        mark(np.array(b)+v,.31),mark(np.array(a)+v,.31)))


def joinery(source,mesh,form,wood):
    w,h,d=source.span
    stem=source.path.stem;family=source.path.parent.name
    iron=next((m for m in source.faces if "metal" in m),BRASS)
    def beam(a,b,r,m=wood):mesh.add_frustum(m,a,b,r,r,6)
    def bead(point,r,m=wood):
        mesh.add_ellipsoid(m,point,(r,r*1.15,r),16,4,9,.015)
    if "shelf" in stem or "bookcase" in stem:
        cap=h*.985
        if form==1:
            box(mesh,wood,(0,cap,0),(w*1.12,h*.045,d*1.08))
            for side in (-1,1):
                bead((side*w*.455,h*1.025,0),w*.053)
        else:
            for side in (-1,1):
                beam((side*w*.48,cap,0),(0,cap+h*.095,0),h*.027)
                box(mesh,wood,(side*w*.49,h*.51,0),(w*.047,h*.97,d*.92))
        return
    if "table" in stem or "dining" in stem or "desk" in stem:
        if form==1:
            # Bullnose edge and a graduated plinth retain a flat usable tabletop.
            box(mesh,wood,(0,h*.94,0),(w*1.04,h*.052,d*1.045))
            for side in (-1,1):
                for front in (-1,1):
                    bead((side*w*.4,h*.075,front*d*.38),min(w,d)*.063)
        else:
            for side in (-1,1):
                z=side*d*.47
                for span in (-1,1):
                    beam((span*w*.45,h*.90,z),(span*w*.31,h*.68,z),min(w,d)*.027)
                box(mesh,wood,(0,h*.87,z),(w*1.035,h*.078,d*.032))
                bead((0,h*.84,z+side*d*.018),min(w,d)*.051,BRASS)
        return
    if family in ("wardrobe","kitchen_fixtures","stash"):
        if family=="stash":
            # A banded lower chest carcass stays still when the lid opens.
            cw=64.; cz=19.6;ch=24.
            for sign in (-1,1):
                side=sign*cw*.50
                if form==1:
                    for z in (-4.5,4.5):
                        beam((side,17,z),(side+sign*2.2,17,z),.85,iron)
                    beam((side+sign*2.2,17,-4.5),(side+sign*2.2,17,4.5),1.0,iron)
                else:
                    for z in (-13.,13.):
                        box(mesh,iron,(side,14,z),(2.0,24,2.8))
                        bead((side+sign*.9,18,z),1.15,BRASS)
        else:
            # The closed door plane stays fixed, even when the open mesh extends forward.
            closed=source.path.parent/"closed.obj"
            from world_prop_forms import Original
            rest=Original(closed)
            cw=rest.span[0];ch=rest.span[1];cz=rest.high[2]
        if family!="stash":
            if form==1:
                box(mesh,wood,(0,ch*.987,0),(cw*1.095,ch*.042,cz*1.90))
                for side in (-1,1):bead((side*cw*.43,ch*1.028,0),cw*.04)
            else:
                for side in (-1,1):beam((side*cw*.48,ch*.992,0),(0,ch*1.077,0),cw*.034)
        opened="open" in stem
        for half in (-1,1):
            if opened and family!="stash":
                normal=np.array([half,0.,0]);u=np.array([0.,0.,1.])
                center=np.array([half*cw*.485,ch*.52,cz+cw*.225])
            else:
                normal=np.array([0.,0.,1.]);u=np.array([1.,0.,0.])
                center=np.array([half*cw*.24,ch*.52,cz])
            center+=normal*.18
            up=np.array([0.,1.,0.])
            ww,hh=cw*.195,ch*(.33 if family!="stash" else .28)
            for sign in (-1,1):
                beam(center+u*sign*ww-up*hh,center+u*sign*ww+up*hh,cw*.014)
                beam(center+up*sign*hh-u*ww,center+up*sign*hh+u*ww,cw*.014)
            if form==1:
                corners=[center-u*ww*.77,center+up*hh*.72,center+u*ww*.77,center-up*hh*.72]
                for j in range(4):beam(corners[j-1],corners[j],cw*.012)
            else:
                for j in (-1,0,1):
                    beam(center-u*ww*.80+up*j*hh*.45,center+u*ww*.80+up*j*hh*.45,cw*.015)
            pull=center-u*half*ww*.62+up*hh*.16+normal*cw*.033
            for sign in (-1,1):
                pin=pull+up*(sign*cw*.035)
                beam(pin-normal*cw*.047,pin,cw*.013,iron)
            beam(pull-up*cw*.035,pull+up*cw*.035,cw*.019,BRASS)
        return
    if "bed" in stem:
        # The pillow is at negative Z. Headboards and finials sit beyond the
        # pillow; all four posts remain straight with no change to mattress height.
        back=source.low[2]+d*.016
        tall=family=="luxury"
        lo=h*(.22 if tall else .68)
        hi=h*(.40 if tall else 1.19)
        for x in (-w*.42,w*.42):
            box(mesh,wood,(x,(lo+hi)*.5,back),(w*.04,hi-lo,d*.035))
            bead((x,hi+w*.032,back),w*.041,BRASS if form==2 else wood)
        for row in range(2 if form==1 else 1):
            y=hi-(row+.22)*(hi-lo)*.30
            box(mesh,wood,(0,y,back),(w*.87,w*.045,d*.035))
        for i in range(-3,4):
            x=i*w*.105
            cap=hi-(hi-lo)*(.16+.22*abs(i)/3)
            if form==1:
                box(mesh,wood,(x,(lo+cap)*.5,back),(w*.055,cap-lo,d*.031))
            else:
                beam((x,lo,back),(x,cap,back),w*.023);bead((x,cap,back),w*.026)
        return
    if "chair" in stem or "sofa" in stem:
        back=source.low[2]+d*.055
        low=h*(.54 if "chair" in stem else .53);high=h*.90
        for sign in (-1,1):
            x=sign*w*.425
            bead((x,h*.995,back),min(w,d)*.057,BRASS if form==2 else wood)
        if form==1:
            for i in range(-2,3):
                x=i*w*.124
                beam((x,low,back),(x,high,back),min(w,d)*.018)
                bead((x,low+(high-low)*.40,back),min(w,d)*.028)
        else:
            beam((-w*.40,low,back),(w*.40,high,back),min(w,d)*.031)
            beam((w*.40,low,back),(-w*.40,high,back),min(w,d)*.031)
            bead((0,(low+high)*.5,back),min(w,d)*.069,BRASS)
