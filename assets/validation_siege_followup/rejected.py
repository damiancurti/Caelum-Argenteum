"""Build two private counterexamples for endpoint-only visibility and raw-dose equality."""
import argparse
from pathlib import Path
from zipfile import ZipFile,ZipInfo

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("game",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    with ZipFile(a.game) as game:
        def source(path):return game.read(path).decode("utf8").replace("\r\n","\n")
        actor="caelum/actors/CaelumCombatActor.zs";vision="caelum/actors/CaelumVisualPerception.zs"
        s=source(actor);i=s.index("{",s.index("class CaelumCombatActor :"))+1
        s=s[:i]+"""
    transient int ProbeSightTic;
    transient Actor ProbeSightSubject;
    transient vector3 ProbeFrom,ProbeTo;
    transient bool ProbeResult;
    bool ProbeSight(Actor subject)
    {
        if(ProbeSightSubject==subject && ProbeSightTic==level.time && Pos==ProbeFrom && subject.Pos==ProbeTo)
            return ProbeResult;
        ProbeSightSubject=subject;ProbeSightTic=level.time;ProbeFrom=Pos;ProbeTo=subject.Pos;
        ProbeResult=CheckSight(subject);return ProbeResult;
    }
"""+s[i:]
        with ZipFile(a.out/"positions-only.pk3","w") as z:
            z.writestr(ZipInfo(actor),s)
            v=source(vision);assert v.count("return observer.CheckSight(candidate),false;")==1
            z.writestr(ZipInfo(vision),v.replace("return observer.CheckSight(candidate),false;","return observer.ProbeSight(candidate),false;"))
        contact="caelum/survival/CaelumContaminationState.zs";s=source(contact)
        pos=s.index("{",s.index("static void TransferNativeParts("))+1
        with ZipFile(a.out/"raw-equality.pk3","w") as z:
            z.writestr(ZipInfo(contact),s[:pos]+"""
        let left=GetCarrier(first,false,null),right=GetCarrier(second,false,null);
        if(left!=null && right!=null && left.Concentration==right.Concentration)return;
"""+s[pos:])

if __name__=="__main__":main()
