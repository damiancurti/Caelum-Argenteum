"""Export original native fauna and independent additive placements for existing saves."""
import json
import random
import sys
from shapely import get_point, maximum_inscribed_circle, union_all
from shapely.geometry import Point

from atlas_ecology import DATA, Habitat, inputs, vegetation, write_placements
from atlas_water import DATA as WATER
from campaign_atlas import ROOT, destinations
from wildlife_gait import letters, run_states
from generate_atlas_wildlife import WILDLIFE, build_model, spots_for

DATASET=json.loads((ROOT/'assets/campaign/ATLAS_NATIVE_FAUNA.json').read_bytes())['species']
SRC=ROOT/'src'


def water_points(plan,rng,used):
    # House return aprons and causeways can cut holes in the drawn water.
    # Select the actual swimmable sectors retained in the packaged street.
    from shapely.affinity import scale
    sys.path.insert(0,str(ROOT/'assets/validation_v5_18_29'))
    from check_urban_geometry import collision
    from check_urban_houses import blocks, textmap

    text=textmap((SRC/'maps'/f"CAAT{plan['sheet']:02d}.wad").read_bytes())
    _,shapes,_=collision(text)
    sectors=blocks(text,'sector')
    water=union_all([shape for shape,sector in zip(shapes,sectors)
                     if int(sector.get('id',0))==WATER['host_tag'] and int(sector.get('heightfloor',0))==-WATER['bed_depths_mu'][-1]])
    wet=scale(water,xfact=1/32,yfact=1/32,origin=(0,0)).buffer(-2.5)
    if wet.is_empty:raise ValueError(f"No aquatic habitat on sheet {plan['sheet']}")
    pools=sorted(getattr(wet,'geoms',[wet]),key=lambda area:(-area.area,area.bounds))
    result=[]
    for pool in pools:
        p=get_point(maximum_inscribed_circle(pool,tolerance=.2),0)
        if any(p.distance(other)<5 for other in used):continue
        result.append(p)
        if len(result)==WILDLIFE['groups_per_map']:break
    return result

def plan_additions():
    plans,catalogue=inputs()
    places={}
    for row in destinations():
        n=row['numero'];local=[(k,s) for k,s in DATASET.items() if n in s['sheets']]
        if not local:continue
        site=Habitat(plans[n],row,catalogue)
        existing=vegetation(site,row) if row['region_id'] in DATA['palettes'] and n not in DATA['excluded_sheets'] else []
        for kind,info in WILDLIFE['species'].items():
            if n in info['sheets']:existing.extend(spots_for(site,row,existing.copy(),kind,info))
        used=[Point(x/32,y/32) for _,x,y,_ in existing]
        rng=random.Random(97900+n)
        batch=[]
        for kind,info in local:
            if kind=='Caiman':
                pts=water_points(plans[n],rng,used)
            else:
                pts=[]
                for _ in range(1600):
                    point=site.sample(rng,WILDLIFE['road_offset_metres'])
                    if not site.free.contains(point) or any(point.distance(q)<5 for q in used+pts):continue
                    # Reserve a wider separation at the start of each group.
                    if (len(pts)%info['group']==0 and any(point.distance(q)<30 for q in pts)):continue
                    pts.append(point)
                    if len(pts)==info['group']*WILDLIFE['groups_per_map']:break
            if not pts:raise ValueError(f'Empty {kind} habitat on {n}')
            used.extend(pts)
            batch.extend([f'CaelumWild{kind}',round(q.x*32),round(q.y*32),rng.randrange(360)] for q in pts)
        places[n]=batch
    return places


def main():
    dest=SRC/'models/caelum/fauna';actors=[];bindings=[]
    for kind,info in DATASET.items():
        print(kind,flush=True)
        data,skin=build_model(kind,SRC/'sprites/caelum/fauna',info)
        name=kind.lower();sprite=info['sprite']
        (dest/(name+'.md3')).write_bytes(data);(dest/(name+'.png')).write_bytes(skin)
        bindings.extend([f'Model CaelumWild{kind}','{','    Path "models/caelum/fauna"',f'    Model 0 "{name}.md3"',f'    Skin 0 "{name}.png"','    CorrectPixelStretch','    DontCullBackFaces'])
        bindings.extend(f'    FrameIndex {sprite} {letter} 0 {i}' for i, letter in enumerate(letters(kind)));bindings.extend(['}',''])
        parent={'Caiman':'CaelumSwimmingWildlife','Condor':'CaelumSoaringWildlife'}.get(kind,'CaelumAtlasWildlife')
        actors.extend([f'class CaelumWild{kind} : {parent}','{',f'    Default {{ Radius {info["radius"]}; Height {info["height"]}; Tag "$CA_WILD_{kind.upper()}"; }}',
            f'    override double Stride() {{ return {info["step"]}; }}',f'    override double RangeFromHome() {{ return {info["range"]}; }}','    States','    {',
            f'    Spawn: {sprite} ABCD 8 {{ Observe(); }} Loop;',f'    Walk: {sprite} EFGHIJKL 3 {{ Roam(); }} Loop;',
            *run_states(kind, sprite),'    }','}',''])
    for name,lines in [('native_wildlife.modeldef',bindings),('CaelumNativeWildlifeSpecies.zs',actors)]:
        (SRC/'caelum/data'/name).write_bytes(('\n'.join(lines).rstrip()+'\n').encode())
    spots=plan_additions()
    write_placements(SRC/'caelum/data/CaelumNativeWildlifePlacement.zs','CaelumNativeWildlifePlacement',spots)
    print(sum(map(len,spots.values())),'neutral animals across',len(spots),'maps')


if __name__=='__main__':main()
