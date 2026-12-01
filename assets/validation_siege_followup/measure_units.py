"""Profile the two troop families and audit repeated native visibility calls in the 5.18.57 siege."""
import argparse
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "validation_siege_queries"))
from run import compare, replace_once

BODY = "caelum/actors/CaelumCombatActor.zs"
VISION = "caelum/actors/CaelumVisualPerception.zs"
PORT = "caelum/world/CaelumPortSiege.zs"
# Timers include work in nested calls. Lost frame time in a probe is not a production measurement.
SCOPES = [
    ("caelum/actors/CaelumFolkloreCharacters.zs","CaelumMandinga","Tick","self",""),
    ("caelum/world/CaelumPortDefender.zs","CaelumPortDefender","Tick","self",""),
    (PORT,"CaelumPortSiege","Pulse","body","body"),
    (VISION,"CaelumVisualPerception","Candidate","observer","observer"),
    (VISION,"CaelumVisualPerception","SampleSight","observer","observer,candidate,knownDistance"),
    ("caelum/actors/CaelumCommunication.zs","CaelumCommunication","Pulse","body","body"),
    (PORT,"CaelumPortSiege","WalkTo","body","body,goal,point"),
    (BODY,"CaelumCombatActor","ThermalTryMove","self","destination"),
    (BODY,"CaelumCombatActor","CollidedWith","self","other,passive"),
]
FIELD = """
    transient int FollowCounts[20],FollowTic;
    transient double FollowMs[20];
    transient Array<Actor> FollowSeen;
    transient Array<double> FollowCoordinates;
    transient Array<bool> FollowResult;
    bool FollowSight(Actor other)
    {
        bool seen=CheckSight(other);
        if(level.time<3920 || level.time>=4218)return seen;
        FollowCounts[10]++;
        if(level.time!=FollowTic)
        {FollowTic=level.time;FollowSeen.Clear();FollowCoordinates.Clear();FollowResult.Clear();}
        int index=FollowSeen.Find(other);
        if(index==FollowSeen.Size())
        {FollowSeen.Push(other);FollowCoordinates.Resize((index+1)*6);FollowResult.Push(seen);}
        else
        {
            FollowCounts[11]++;
            if(FollowCoordinates[6*index]==Pos.X && FollowCoordinates[6*index+1]==Pos.Y && FollowCoordinates[6*index+2]==Pos.Z && FollowCoordinates[6*index+3]==other.Pos.X && FollowCoordinates[6*index+4]==other.Pos.Y && FollowCoordinates[6*index+5]==other.Pos.Z)
            {FollowCounts[12]++;if(FollowResult[index]!=seen)FollowCounts[13]++;}
            FollowResult[index]=seen;
        }
        FollowCoordinates[6*index]=Pos.X;FollowCoordinates[6*index+1]=Pos.Y;FollowCoordinates[6*index+2]=Pos.Z;
        FollowCoordinates[6*index+3]=other.Pos.X;FollowCoordinates[6*index+4]=other.Pos.Y;FollowCoordinates[6*index+5]=other.Pos.Z;
        return seen;
    }
"""

def wrap(source, owner, name, body, arguments, slot):
    start = re.search(r"(?mi)^\s*class\s+" + owner + r"\b", source).end()
    end = re.search(r"(?mi)^\s*class\s+", source[start:])
    block = source[start:start+end.start()] if end else source[start:]
    sig = re.search(r"(?m)^( +)((?:(?:override|static|virtual|play) +)*)(\w+(?:,\w+)?) +"+name+r"\(([^)]*)\)\s*\{",block)
    if not sig:raise ValueError((owner,name))
    indent,mod,returns,params = sig.groups()
    helper = "Measure" + owner.removeprefix("Caelum") + name
    call = helper+"("+arguments+")"
    statement = call+";" if returns=="void" else "[a,b]="+call+";" if returns=="bool,bool" else returns+" value="+call+";"
    tail = "" if returns=="void" else "return a,b;" if returns=="bool,bool" else "return value;"
    head = "bool a,b;" if returns=="bool,bool" else ""
    timer = f"if(level.time>=3920 && level.time<4218 && {body}!=null){{{body}.FollowCounts[{slot}]++;{body}.FollowMs[{slot}]+=MSTimeF()-t;}}"
    keep = "static " if "static" in mod else ""
    replacement = (sig[0]+f"double t=MSTimeF();{head}{statement}{timer}{tail}}}\n"
                   +f"{indent}{keep}{returns} {helper}({params})\n    {{")
    return source[:start+sig.start()]+replacement+source[start+sig.end():]


def patches(mode, overrides=None):
    def apply(read_base, archive):
        sources=dict(overrides or {})
        def read(path):
            return sources[path] if path in sources else read_base(path)
        sources[BODY]=read(BODY)
        marker = "class CaelumCombatActor :"
        start = sources[BODY].index("{",sources[BODY].index(marker))+1
        sources[BODY]=sources[BODY][:start]+FIELD+sources[BODY][start:]
        if mode=="timers":
            for idx,(path,owner,method,body,args) in enumerate(SCOPES):
                sources[path]=wrap(sources.get(path) or read(path),owner,method,body,args,idx)
            source=sources[PORT]
            a="groundStep=body.CheckPosition";b="&& fit.floorz<=Max(originalPoint.Z,body.FloorZ);"
            source=replace_once(source,a,"double ft=MSTimeF();"+a)
            sources[PORT]=replace_once(source,b,b+"if(level.time>=3920 && level.time<4218){body.FollowCounts[9]++;body.FollowMs[9]+=MSTimeF()-ft;}")
        elif mode=="sight":
            base=read(VISION)
            base=replace_once(base,"return observer.CheckSight(candidate),false;","return observer.FollowSight(candidate),false;")
            anchor="if((knownDistance>=0 ? knownDistance : observer.Distance3D(candidate))>Range(observer,candidate))return false,false;"
            base=replace_once(base,anchor,anchor.replace("return false,false;","{if(level.time>=3920 && level.time<4218)observer.FollowCounts[14]++;return false,false;}"))
            anchor="static bool OutsideGroupReach(CaelumCombatActor observer,Actor candidate,double sightUpper)"
            shim=anchor+"""
    {
        bool outside=ProbeOutsideReach(observer,candidate,sightUpper);
        if(level.time>=3920 && level.time<4218)
        {observer.FollowCounts[15]++;if(outside)observer.FollowCounts[16]++;}
        return outside;
    }
    static bool ProbeOutsideReach(CaelumCombatActor observer,Actor candidate,double sightUpper)"""
            sources[VISION]=replace_once(base,anchor,shim)
        for path,source in sorted(sources.items()):archive.writestr(path,source)
    return apply


def observer(source):
    emit="""if (!start) {
        for(int side=0;side<2;side++) {
            int counts[20];double ms[20];
            for(int i=0;i<20;i++){counts[i]=0;ms[i]=0;}
            let it=ThinkerIterator.Create(side==0?'CaelumMandinga':'CaelumPortDefender');
            CaelumCombatActor body;
            while((body=CaelumCombatActor(it.Next()))!=null)for(int i=0;i<20;i++){counts[i]+=body.FollowCounts[i];ms[i]+=body.FollowMs[i];}
            for(int i=0;i<20;i++)Console.Printf("FOLLOW1012 %d %d %d %.5f",side,i,counts[i],ms[i]);
        }
    }
    """
    return replace_once(source,'Console.Printf("T985',emit+'Console.Printf("T985')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ("game","fixtures","layer","output"):ap.add_argument(key,type=Path)
    ap.add_argument("mode",choices=("timers","sight"))
    ap.add_argument("--sources",type=Path)
    a=ap.parse_args()
    overrides={p.relative_to(a.sources).as_posix():p.read_text(encoding="utf8") for p in a.sources.rglob("*.zs")} if a.sources else {}
    compare.FIXTURES=a.fixtures.resolve();compare.DEFAULT_LAYER=a.layer.resolve()
    compare.run_case(a.game.resolve(),a.mode,"full",1,a.output.resolve(),300,
                     patches=patches(a.mode,overrides),observer=observer,camera_order=[0])

if __name__=="__main__":main()
