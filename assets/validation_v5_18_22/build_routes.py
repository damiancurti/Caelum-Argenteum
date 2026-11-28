"""Prepare reproducible collision walks along the atlas and both ways across each city seam."""
import argparse
from heapq import heappop, heappush
import json
import math
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/generators"))
from atlas_terrain import geometry,polygon_parts
from campaign_atlas import destinations
from generate_atlas_layouts import features,lump
from read_campaign_plans import read
from atlas_ecology import DATA, Habitat, vegetation
from shapely import union_all
from shapely.geometry import LineString,Point,Polygon,box
from shapely.prepared import prep
from PIL import Image,ImageDraw


class Navigation:
    def __init__(self,plan,things):
        self.scale=3
        self.w,self.h=plan["width"],plan["height"]
        areas,trees=geometry(plan)
        solids=[p for role,p in areas if role in ("rock","wall","window","doorway","chamber") or role.startswith("gate")]
        solids.extend(Point(x,y).buffer(3.2 if typ in (18004,18007,30987) else .65) for typ,x,y,ang,args,tid in things if (31970<=typ<31976) or typ in (18004,18007,30987))
        solids.extend(Point(x,y).buffer(1.2) for x,y in trees)
        blocked=union_all(solids).buffer(1.15,quad_segs=3)
        self.obstacles=prep(blocked)

    def mesh(self):
        from shapely import constrained_delaunay_triangles,get_parts,STRtree
        domain=box(-self.w/2+1,-self.h/2+1,self.w/2-1,self.h/2-1).difference(self.obstacles.context)
        self.free=max(polygon_parts(domain),key=lambda part:part.area)
        self.tris=list(get_parts(constrained_delaunay_triangles(self.free)))
        self.index=STRtree(self.tris)
        self.graph=[[] for t in self.tris]
        self.centres=[(t.centroid.x,t.centroid.y) for t in self.tris]
        edges={}
        for i,t in enumerate(self.tris):
            pts=list(t.exterior.coords)
            for a,b in zip(pts,pts[1:]):
                key=tuple(sorted((a,b)))
                if key in edges:
                    j=edges.pop(key);mid=((a[0]+b[0])/2,(a[1]+b[1])/2)
                    self.graph[i].append((j,mid));self.graph[j].append((i,mid))
                else:edges[key]=i

    def clear(self,p,q):
        return not self.obstacles.intersects(LineString([p,q]))

    def route(self,p,q):
        if self.clear(p,q):return [q]
        if not hasattr(self,"tris"):self.mesh()
        def triangle(pos):
            hits=self.index.query(Point(pos),predicate="intersects")
            if not len(hits):raise ValueError(f"Isolated endpoint {pos}")
            return int(hits[0])
        start,end=triangle(p),triangle(q)
        best={start:0};previous={};queue=[(math.dist(p,q),0,start)]
        while queue:
            _,travel,cell=heappop(queue)
            if cell==end:break
            if travel!=best[cell]:continue
            for v,mid in self.graph[cell]:
                score=travel+math.dist(self.centres[cell],self.centres[v])
                if score>=best.get(v,1e30):continue
                best[v]=score;previous[v]=(cell,mid)
                heappush(queue,(score+math.dist(self.centres[v],q),score,v))
        else:raise ValueError(f"No walk from {p} to {q}")
        steps=[];cursor=end
        while cursor!=start:
            cursor,mid=previous[cursor];steps.append(mid)
        points=list(reversed(steps))+[q];final=[];last=p;i=0
        while i<len(points):
            j=i
            while j+1<len(points) and self.clear(last,points[j+1]):j+=1
            final.append(points[j]);last=points[j];i=j+1
        return final


def route(plan,row,cats):
    things,_,_=features(plan,row,cats);nav=Navigation(plan,things)
    if row["region_id"] in DATA["palettes"] and row["numero"] not in DATA["excluded_sheets"]:
        planted=vegetation(Habitat(plan,row,cats),row)
        nav.obstacles=prep(union_all([nav.obstacles.context,*(Point(x/32,y/32).buffer(4) for _,x,y,_ in planted)]))
    points=dict(plan["markers"])
    start=next((x,y) for typ,x,y,_,args,_ in things if typ==1 and args==(0,))
    current=start;result=[];crossings=0
    def walk(end,event=0):
        nonlocal current
        for x,y in nav.route(current,end):result.append([round(x*32),round(y*32),0])
        result[-1][2]=event;current=end
    def approach(pos):
        for distance in (2.5,3,4,6):
            for a in (90,180,270,0,45,135,225,315):
                angle=math.radians(a);q=(pos[0]+math.cos(angle)*distance,pos[1]+math.sin(angle)*distance)
                if not nav.obstacles.intersects(Point(q)):return q
        raise ValueError(pos)
    for k in "123":
        walk(approach(points[k]))
    if row["numero"] in (4,15):
        for k in "ABCD":
            x,y=points[k]
            # Take the adjoining parallel lane, clear of the sign at the exact midpoint.
            a,b=((x-10,y+3),(x+10,y+3)) if k in "AC" else ((x+3,y-10),(x+3,y+10))
            if not nav.clear(a,b):
                a,b=((x-10,y-3),(x+10,y-3)) if k in "AC" else ((x-3,y-10),(x-3,y+10))
            walk(a);walk(b,1);walk(a,1);crossings+=2
    for k in "XPH":
        if k in points:walk(approach(points[k]))
    walk(approach(points["4"]),2)
    return result,crossings


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("out",type=Path)
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    plans=read(ROOT);rows=destinations()
    cats={i:a.get("actor_class") for i,a in enumerate(json.loads((ROOT/"assets/bestiary/CATALOGUE.json").read_bytes())["entries"],1)}
    issues=[]
    records={};code=["class Atlas937Route : Object {"]
    cases=[];count=[]
    for row in rows[2:]:
        n=row["numero"];name=lump(n)
        try:pts,crossings=route(plans[n],row,cats)
        except Exception as exc:
            issues.append(f"{name}: {exc}");print(issues[-1],flush=True);continue
        (out/(name+".json")).write_text(json.dumps(pts))
        records[name]=dict(waypoints=len(pts),crossings=crossings)
        if not pts:raise ValueError(name)
        cases.append(f'case {n}: {{ static const int coords[] = {{'+", ".join(f"{x},{y},{e}" for x,y,e in pts)+'}; return (coords[i*3],coords[i*3+1],coords[i*3+2]); }')
        count.append(str(len(pts)))
        print(name,len(pts),flush=True)
    code.append('static vector3 Point(int sheet,int i) {switch(sheet) {'+'\n'.join(cases)+'}return (0,0,0);}')
    code.append('static int Count(int sheet) {static const int counts[] = {'+', '.join(count)+'};return counts[sheet-3];}}')
    if issues:raise ValueError("; ".join(issues))
    with zipfile.ZipFile(out/"routes.pk3","w",zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("MAPINFO",'gameinfo { AddEventHandlers="Atlas937Walk" }\n')
        archive.writestr("ZSCRIPT",'version "4.14.2"\n'+'\n'.join(code)+'\n'+(Path(__file__).parent/"route_probe.zs").read_text('utf8'))
    (out/"routes.json").write_text(json.dumps(records,indent=2)+"\n")


if __name__=="__main__":main()
