"""Sculpt layered plate, leather, robe, gauntlet and footwear on the live player rig."""
from dataclasses import dataclass
import math
import numpy as np

TAU=math.tau


@dataclass
class Patch:
    points: np.ndarray
    faces: np.ndarray
    uv: np.ndarray
    material: str
    driver: str


class Garment:
    def __init__(self,body,material):
        self.body=body
        self.kind=material
        self.parts=[]

    def patch(self,rings,material,driver,angles,thickness=.45):
        # The turn at the border gives each plate a lip and a shaded underside.
        outer=np.asarray(rings)
        levels,width=outer.shape[:2]
        ray=np.column_stack([np.cos(angles),np.sin(angles),np.zeros(width)])
        ends=[outer[0]-ray*thickness,outer[-1]-ray*thickness]
        layers=[*outer,*ends]
        faces=[]
        def connect(a,b,reverse=False):
            for j in range(width-1):
                p,q=a*width+j,b*width+j
                cells=((p,p+1,q+1),(p,q+1,q))
                faces.extend(tuple(reversed(t)) if reverse else t for t in cells)
        for h in range(levels-1):connect(h,h+1)
        connect(levels,0)
        connect(levels-1,levels+1)
        connect(levels,levels+1,True)
        if abs(angles[-1]-angles[0]) < TAU-.01:
            # Integral edge walls keep separate lames closed in side profiles.
            for j in (0,width-1):
                for h in range(levels-1):
                    a=h*width+j;b=(h+1)*width+j
                    lo=levels*width+j;hi=(levels+1)*width+j
                    faces.append((a,b,lo) if j==0 else (b,a,lo))
                faces.append((lo,(levels-1)*width+j,hi))
        vv=np.r_[np.linspace(1,0,levels),.96,.04]
        uv=np.asarray([(u,v) for v in vv for u in np.linspace(0,1,width)])
        self.parts.append(Patch(np.concatenate(layers),np.array(faces,dtype=int),uv,material,driver))

    def shell(self,driver,heights,clearance,material,span=(-math.pi,math.pi),n=15,thickness=.45,shape=None):
        angles=np.linspace(*span,n+1)
        rings=[]
        for i,z in enumerate(heights):
            c=clearance if np.isscalar(clearance) else clearance[i]
            ring=self.body.section(driver,z,angles,c)
            if shape is not None:ring=shape(ring,angles,i)
            rings.append(ring)
        self.patch(rings,material,driver,angles,thickness)

    def ribbon(self,heights,centers,width,clearance,material):
        across=np.linspace(-width,width,5)
        rings=[self.body.section("torso",z,angle+across,clearance)
               for z,angle in zip(heights,centers)]
        self.patch(rings,material,"torso",across+np.mean(centers),.3)

    def trim(self,driver,height,clearance,mat="gold",span=(-math.pi,math.pi),width=1.15,n=15):
        self.shell(driver,[height,height+width],[clearance,clearance+.12],mat,span,n,.25)

    def robe(self):
        self.shell("torso",[93,99,107,115,123,130,135,139.5,141.5],
                   [2.3,1.9,1.6,1.8,2.0,2.5,2.3,1.7,.95],"navy",n=23)
        self.trim("torso",139,1.9,width=1.6,n=23)
        self.shell("torso",[94,96.5,100.2],[2.45,2.80,2.35],"gold",n=21)
        # Four overlapping gores open at the lower slits and follow the two thighs
        # independently. The waist is seam-welded to the torso's deformation.
        for quadrant in range(4):
            a=-math.pi+quadrant*math.pi/2
            b=a+math.pi/2
            s=-1 if math.sin((a+b)/2)<0 else 1
            driver="skirt"+str(s)
            angles=np.linspace(a,b,9)
            levels=[40.5,44,60,77,85,93.3,97]
            rings=[]
            for i,z in enumerate(levels):
                # Derive the waist from the torso; legs set the position and
                # flare of the lower panels, with broad sewn-in vertical folds.
                waist=self.body.section("torso",94,angles,2.36)
                ray=np.stack([np.cos(angles),np.sin(angles)],axis=1)
                f=max(0,min(1,(94-z)/49))
                drape=(np.array([17.8,28.7])*self.body.scale)*ray
                drape+=ray*(1.35*np.cos(angles*8+.35)*self.body.scale)[:,None]
                xy=waist[:,:2]*(1-f)+drape*f
                hem=(.9+.9*np.cos(angles*8))*(1-i/(len(levels)-1))
                rings.append(np.column_stack((xy,(z+hem)*self.body.scale)))
            self.patch(rings,"navy",driver,angles,.55)
            # Inlaid edging on the bottom of each independent cloth panel.
            rail=[r.copy() for r in rings[:2]]
            for j,r in enumerate(rail):
                r[:,:2]+=np.column_stack([np.cos(angles),np.sin(angles)])*.3
                r[:,2]+=1.08 if j==0 else -1.0
            self.patch(rail,"gold",driver,angles,.2)
        for side in (-1,1):
            arm="arm"+str(side)
            self.shell(arm,[88.3,92,101,109,119,129,133.4],[2.8,2.4,1.5,1.5,1.7,1.4,.88],"navy")
            self.trim(arm,89.1,2.88,width=1.5)
            # Two strips sweep into a V across the actual chest surface.
            self.ribbon([115.8,121.3,127,132.4,138.4],
                        side*np.array([.10,.27,.43,.58,.78]),.069,2.95,"gold")

    def body_armour(self):
        k=self.kind
        lining="leather" if k in (1,2) else "dark_iron"
        plate="steel"
        depth=(0,1.15,1.85,3.85)[k]
        self.shell("torso",[92,96,101,109,116,123,129.5,134,138,140],
                   [depth+1.3,depth+1,depth+.5,depth,depth,depth+.45,depth+.68,depth+.6,depth+.2,depth],
                   lining,n=20)
        self.shell("torso",[95.1,97.5,100.1],depth+1.2,"dark_iron",n=20)
        self.shell("torso",[95.8,99.5],depth+1.55,"gold",(-.22,.22),n=4)
        if k==1:
            # A load-bearing leather baldric crosses the fitted jerkin in front.
            self.ribbon([99.2,107,114,122,129,135.5],
                        [.84,.55,.24,-.09,-.48,-.92],.145,depth+1.45,"dark_iron")
            self.ribbon([114,116.2],[.24,.15],.175,depth+1.85,"steel")
        if k>=2:
            # Shaped breast and back plates, bounded by underarm reliefs.
            def edge(r,t,i):
                if i==0:r[:,2]+=(1-np.cos(t)**2)*4*self.body.scale
                if i==4:r[:,2]-=(1-np.cos(t)**2)*3*self.body.scale
                r[:,0]+=np.maximum(np.cos(t),0)**7*1.35*self.body.scale
                return r
            for center in (0,math.pi):
                self.shell("torso",[101,105,117,129,135.5],
                           [depth+2.55,depth+2.0,depth+1.25,depth+1.8,depth+1.8],plate,
                           (center-1.40,center+1.4),n=13,thickness=.85,shape=edge)
            if k==3:
                for h in [97.0,101.4,105.6]:
                    self.shell("torso",[h,h+1.4,h+4.8],[depth+3.25,depth+3.05,depth+1.60],
                               plate,(-2.65,2.65),n=19,thickness=1.0)
        for side in (-1,1):
            arm,leg="arm"+str(side),"leg"+str(side)
            lateral=side*math.pi/2
            # The foundation is continuous from wrist to shoulder, with short
            # leather edging exposed beneath the more protective harnesses.
            self.shell(arm,[90,93,101,108,117,126,132.4],
                       [.97,1.03,1.08,1.20,depth*.65+.7,depth*.70+.6,depth*.7+.6],lining,n=14)
            self.trim(arm,91.4,1.30,mat="steel",width=1.4)
            # Divided tassets grow out of the lower cuirass. Front and outer
            # faces shield the thigh; the rear opens for the sitting pose.
            span=(lateral*.34-1.67,lateral*.34+1.67)
            lo=62 if k==1 else 56
            def hem(r,t,i):
                if i<2:r[:,2]+=(1-np.cos(t-lateral*.38))*4.6*self.body.scale
                return r
            self.shell(leg,[lo,lo+2,71,81,90,94],
                       [depth+1.9,depth+2.1,depth+1.4,depth+1.05,depth+.70,depth+.50],
                       lining if k==1 else plate,span,n=13,thickness=.7,shape=hem)
            self.shell(leg,[lo+1.1,lo+2.4],depth+2.26,"steel" if k==1 else "gold",span,n=13,thickness=.3,shape=hem)
            if k>=2:
                self.shell(arm,[99,102,108,111,114.5],[depth+.90,depth+1.8,depth+2.8,depth+2,depth+.35],
                           plate,(lateral-1.7,lateral+1.7),n=10,thickness=.85)
                self.shell(leg,[46.8,49.3,53.2,55.2],[depth+.1,depth+2.2,depth+2.75,depth+.6],
                           plate,(-1.55,1.55),n=11,thickness=.9)
                # Nested shoulder lames retain an underarm opening.
                for j,(z,upper) in enumerate(((122.4,129),(126.6,132.5),(130.4,134.6))):
                    self.shell(arm,[z,z+2,upper],[depth+2.2,depth+2.65,depth+.55],plate,
                               (lateral-2.03,lateral+2.03),n=12,thickness=.85)
                self.trim(arm,124.1,depth+2.85,span=(lateral-1.8,lateral+1.8),n=11)
            if k==3:
                self.shell(leg,[58,61,68,72],[depth+2.8,depth+2.4,depth+1.8,depth+1.5],
                           plate,span,n=13,thickness=.9)

    def gloves(self):
        k=self.kind
        ground="leather" if k<3 else "dark_iron"
        trim="gold" if k in (0,3) else "steel"
        padding=[.22,.4,.58,1.06][k]*self.body.scale
        for side in (-1,1):
            hand,arm="hand"+str(side),"arm"+str(side)
            # Use individual finger and thumb geometry already attached to the
            # family's real hand. Inflate from its own local axis, not the palm's.
            for n,(tracks,faces) in enumerate(self.body.groups["hands",hand]):
                points=tracks[0].copy()
                # Offset along smoothed outward normals, respecting folded fingers.
                center=points.mean(0)
                normal=np.zeros_like(points)
                tr=points[faces]
                ns=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
                flip=np.sum(ns*(tr.mean(1)-center),axis=1)<0
                ns[flip]*=-1
                for j in range(3):np.add.at(normal,faces[:,j],ns)
                normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],.00001)
                points+=normal*padding*(1 if n==0 else .64)
                uv=np.column_stack([.5+np.arctan2(points[:,1]-center[1],points[:,0]-center[0])/TAU,
                    np.clip((points[:,2]-points[:,2].min())/max(1,np.ptp(points[:,2])),0,1)])
                # The paired physical finger never binds to its neighbouring digit.
                self.parts.append(Patch(points,faces,uv,ground,"digit"+str(side)+":"+str(n)))
            outward=side*math.pi/2
            self.shell("palm"+str(side),[80.6,82.0,84.6,86.5],padding/self.body.scale+.34,
                       trim,(outward-.88,outward+.88),n=6,thickness=.25)
            if k>=1:
                self.shell(arm,[88.2,90.4,93.0],[.85+padding,.98+padding,.65+padding],ground,n=12)
                self.trim(arm,90.6,1.0+padding,mat=trim,width=1.4,n=12)
            if k>=2:
                self.shell(arm,[91.8,96,102,106.8,108.5],
                           [.85+padding,1.35+padding,1.7+padding,1.55+padding,1.0+padding],
                           ground if k==3 else "leather",n=14,thickness=.7)
                self.shell(arm,[93,97,103,107.6],[1.7+padding,2+padding,2.25+padding,2.+padding],
                           "steel",(outward-1.43,outward+1.43),n=10,thickness=.72)
                self.trim(arm,104.7,2.0+padding,mat=trim,width=1.65,n=13)

    def footwear(self):
        k=self.kind
        ground="leather" if k<3 else "dark_iron"
        metal="gold" if k==0 else "steel"
        pad=[.42,.68,1.05,1.66][k]
        for side in (-1,1):
            foot="foot"+str(side)
            shin="shin"+str(side)
            self.shell(foot,[.28,1.9,3.2,5.7,8.4,10.4],
                       [pad+.30,pad+.55,pad+.30,pad,pad,pad*.5],ground,n=18,thickness=.65)
            self.shell(foot,[.26,1.25,2.52],[pad+.43,pad+.80,pad+.47],"lining",n=18)
            self.shell(foot,[2.5,4,6.5,8.2],[pad+.65,pad+.85,pad+.65,pad+.4],metal,
                       (-1.13,1.13),n=9,thickness=.58)
            if k>=1:
                self.shell(shin,[8.5,11.4,15.2,17.1],[pad-.10,pad+.14,pad+.52,pad+.25],ground,n=14)
                self.trim(shin,15,1.04+pad,mat=metal,width=1.65,n=13)
            if k>=2:
                self.shell(shin,[15.8,21.0,32,40.4,47.7],[1.1+pad,1.05+pad,.95+pad,.85+pad,.78+pad],
                           ground,n=16)
                self.shell(shin,[16.8,22,33,41.5,47.5],[1.65+pad,2.05+pad,2.1+pad,1.8+pad,1.33+pad],
                           "steel",(-1.42,1.42),n=13,thickness=.8)
                self.trim(shin,43.7,1.92+pad,mat="gold",width=1.7,n=13)
            if k==3:
                for h in [20.3,25.0,29.7]:
                    self.shell(shin,[h,h+1.35,h+5.1],[2.8+pad,2.75+pad,1.75+pad],
                               "steel",(-1.5,1.5),n=10,thickness=.9)
