"""Compare published Barracas hubs with the regenerated map and check every street entrance."""
import argparse
from collections import Counter
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'assets/validation_v5_18_29'), str(ROOT/'assets/generators'),str(ROOT/'build/atlas-lib'),str(ROOT)]
from check_urban_geometry import audit
from check_urban_houses import things,textmap,positions
from read_campaign_plans import read
from shapely import set_precision
from shapely.geometry import box
from atlas_save_compat import overlay_for,textmap_md5


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('previous',type=Path);ap.add_argument('current',type=Path);ap.add_argument('out',type=Path)
    ap.add_argument('--overlay',type=Path,action='append',default=[])
    args=ap.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    with ExitStack() as stack:
        prior=stack.enter_context(zipfile.ZipFile(args.previous))
        layers=[stack.enter_context(zipfile.ZipFile(path)) for path in (args.current,*args.overlay)]
        def get(name):
            for layer in reversed(layers):
                if name in layer.namelist():return layer.read(name)
            raise KeyError(name)
        def rows(wad,kind):
            return {r['arg0']:(r['x'],r['y'],r['angle']) for r in things(textmap(wad)) if r['type']==kind}
        core='maps/MAP03.wad';street='maps/CABARRAS.wad'
        old=prior.read(street);new=get(street);assert prior.read(core)==get(core)
        before,after=rows(old,31977),rows(new,31977)
        assert len(rows(get(core),31052))==160 and len(before)==20
        assert all(after[i]==v for i,v in before.items())
        matched=0
        for i in before:
            home=f'maps/UH03{i:03}.wad'
            assert prior.read(home)==get(home);matched+=1
        core_homes=0
        for i in range(160):
            home=f'maps/CAH{i:03}.wad';assert prior.read(home)==get(home);core_homes+=1
        plan=read(ROOT)[3]
        original_shapes=sum(role=='building' and filled and len(points)>=3 for role,filled,_,points in plan['shapes'])
        assert len(after)==original_shapes==315
        rect=set_precision(box(-506,338,-466,382),1/32)
        demo=[rect.area,rect.buffer(-.45,join_style='mitre').area,set_precision(rect,0).buffer(-.45,join_style='mitre').area]
        assert demo[2]>1600
        exterior=things(textmap(new));faults=audit(textmap(new),'CABARRAS',31977)
        for unit in sorted(after):
            name=f'UH03{unit:03}';room=textmap(get('maps/'+name+'.wad'));objects=things(room)
            assert [(r['arg0'],r['arg1'],r['arg2']) for r in objects if r['type']==31977]==[(unit,1,3)]
            positions(exterior,unit+16);positions(objects,0)
            faults+=audit(room,name,31977)
        if faults:raise ValueError(f'Native geometry/arrival defects: {faults[:12]}')
        fixture=out/'checksums-only.zds';target=out/'current-map-only.pk3'
        with zipfile.ZipFile(fixture,'w') as z:z.writestr('cabarras.map.json',json.dumps({'checksum':list(bytes.fromhex(textmap_md5(old)))}))
        with zipfile.ZipFile(target,'w') as z:z.writestr(street,new)
        selected=overlay_for(fixture,target,out/'cache')
        with zipfile.ZipFile(selected) as z:assert z.namelist()==[street] and z.read(street)==old
        districts=Counter(('N' if y>=0 else 'S')+('E' if x>=0 else 'W') for x,y,_ in after.values())
        report={'previous_doors':len(before),'current_doors':len(after),'quadrants':dict(sorted(districts.items())),
                'source_building_polygons':original_shapes,'unchanged_previous_UH03_interiors':matched,'unchanged_MAP03_homes':core_homes,
                'unchanged_core_with_siege_gates_sha256':hashlib.sha256(get(core)).hexdigest(),
                'eight_slot_arrivals_tested':16*len(after),'collision_facing_defects':faults,
                'historical_CABARRAS_verified_bytewise':True,'rect_area_grid_inset_floating_inset_square_metres':demo,
                'current_CABARRAS_sha256':hashlib.sha256(new).hexdigest()}
        (out/'coverage.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report))


if __name__=='__main__':main()

