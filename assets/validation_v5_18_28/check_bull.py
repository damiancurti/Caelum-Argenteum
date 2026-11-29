"""Verify the bull mesh and the production visual owner states on MAP01."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'assets/validation_v5_18_22'))
from run_layouts import run

PROBE='''class BullAnatomyReview : StaticEventHandler {
    CaelumBull animal;
    CaelumM00Bull trial;
    void Report(CaelumBull owner) {
        owner.EnsureBullModel();
        let body=owner.BullModel;
        if(body==null || body.Master!=owner) return;
        body.UpdateVisual();
        Console.Printf("BULL949 %s pose=%d frame=%d radius=%.1f height=%.1f",
            owner.GetClassName(),body.Pose,body.ModelFrame,owner.Radius,owner.Height);
    }
    override void NetworkProcess(ConsoleEvent e) {
        if(e.Name!="bull_review")return;
        let user=players[e.Player].mo;
        int step=e.Args[0];
        if(step==0){
            animal=CaelumBull(Actor.Spawn("CaelumBull",user.Pos+(128,0,0),NO_REPLACE));
            trial=CaelumM00Bull(Actor.Spawn("CaelumM00Bull",user.Pos+(0,160,0),NO_REPLACE));
            if(animal==null || trial==null)return;
            animal.SetStateLabel("IdleBreathing");
            Report(animal);
            trial.SetState(trial.MeleeState);
            Report(trial);
            return;
        }
        if(animal==null)return;
        if(step==1)animal.SetState(animal.MeleeState);
        if(step==2){animal.BullChargeActive=true;animal.SetStateLabel("BullChargeLoop");}
        if(step==3){animal.BullChargeActive=false;animal.BullModelGoreUntil=level.time+4;}
        if(step==4){animal.BullModelGoreUntil=0;animal.health=0;animal.Die(null,null);}
        Report(animal);
    }
}'''

def header(data):
    num=struct.unpack_from('<i',data,76)[0]
    offset=struct.unpack_from('<i',data,92)[0]
    return [struct.unpack_from('<6f',data,offset+56*i) for i in range(num)]


def surface(art, bounds):
    start=struct.unpack_from('<i',art,100)[0]
    _,_,_,_,_,verts,tris,tri_offset,_,uv_offset,xyz_offset,_=struct.unpack_from('<4s64s10i',art,start)
    topology=art[start+tri_offset:start+tri_offset+tris*12]
    uv=art[start+uv_offset:start+uv_offset+verts*8]
    # Check the actual quantized vertex stream against each animation bound.
    for frame,box in enumerate(bounds):
        offset=start+xyz_offset+frame*verts*8
        coordinates=[point[:3] for point in struct.iter_unpack('<hhhH',art[offset:offset+verts*8])]
        for dimension,values in enumerate(zip(*coordinates)):
            assert abs(min(values)/64-box[dimension])<.009
            assert abs(max(values)/64-box[dimension+3])<.009
    return {'vertices':verts,'triangles':tris,'uv_topology_sha256':hashlib.sha256(topology+uv).hexdigest()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('game',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--previous',type=Path,required=True)
    args=parser.parse_args();folder=args.output.resolve();folder.mkdir(parents=True,exist_ok=True)
    game=args.game.resolve()
    report={}
    files=('models/caelum/bull/bull.md3','models/caelum/bull/bull_skin.png')
    for label,path in [('previous',args.previous),('updated',game)]:
        with zipfile.ZipFile(path) as pack:
            art=pack.read(files[0])
            bounds=header(art)
            binding=pack.read('MODELDEF').decode('utf8').split('// BEGIN BULL 3D MODEL',1)[1].split('// END BULL 3D MODEL',1)[0]
            poses=re.findall(r'FrameIndex\s+(\w+)\s+(\w)\s+0\s+(\d+)',binding)
            assert len(bounds)==136 and [int(i) for _,_,i in poses]==list(range(136))
            assert all(a<=b for frame in bounds for a,b in zip(frame[:3],frame[3:]))
            report[label]={**surface(art,bounds),'skin_sha256':hashlib.sha256(pack.read(files[1])).hexdigest(),
                           'model_sha256':hashlib.sha256(art).hexdigest(),'frames':len(bounds),
                           'standing_bounds':[round(v,3) for v in bounds[0]],
                           'corpse_floor':round(bounds[105][2],3)}
    assert report['previous']['uv_topology_sha256']==report['updated']['uv_topology_sha256']
    assert report['previous']['skin_sha256']==report['updated']['skin_sha256']
    assert report['previous']['standing_bounds'][5]>report['updated']['standing_bounds'][5]
    assert abs(report['updated']['corpse_floor'])<.1
    probe=folder/'poses.pk3'
    with zipfile.ZipFile(probe,'w') as pack:
        pack.writestr(zipfile.ZipInfo('ZSCRIPT'),'version "4.14.2"\n'+PROBE)
        pack.writestr(zipfile.ZipInfo('MAPINFO'),'gameinfo {AddEventHandlers="BullAnatomyReview"}')
    commands=['wait 75','netevent bull_review 0','wait 2','netevent bull_review 1','wait 1','netevent bull_review 2',
              'wait 1','netevent bull_review 3','wait 1','netevent bull_review 4','wait 30','netevent bull_review 5','wait 4','quit']
    text=run(game,folder,['+map','MAP01'],'; '.join(commands),[probe])
    hits=re.findall(r'BULL949 (Caelum\w+) pose=(\d+) frame=(\d+) radius=([\d.]+) height=([\d.]+)',text)
    assert [(kind,int(pose)) for kind,pose,*_ in hits]==[('CaelumBull',0),('CaelumM00Bull',4),('CaelumBull',3),
            ('CaelumBull',5),('CaelumBull',6),('CaelumBull',8),('CaelumBull',9)],hits
    assert all(radius=='15.6' and height=='51.8' for _,pose,_,radius,height in hits if int(pose)<8),hits
    report['native_states']=hits
    (folder/'bull.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print(json.dumps(report))


if __name__=='__main__':
    main()
