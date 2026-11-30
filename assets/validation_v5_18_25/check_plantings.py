"""Check the exact class and position of every added plant on representative native maps."""
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"assets/validation_v5_18_22"))
from run_layouts import run


def records():
    source=(ROOT/"src/caelum/data/CaelumAtlasPlantings.zs").read_text()
    names=dict((int(i),n) for i,n in re.findall(r'case (\d+): return "(\w+)";',source))
    result={}
    for n,data in re.findall(r'static void Sheet(\d+)\(\)\s*\{\s*static const int \w+\[\]\s*=\s*\{([^}]+)',source):
        values=[int(v) for v in re.findall(r'-?\d+',data)]
        result[int(n)]=[(names[k],x,y) for k,x,y,_ in zip(*[iter(values)]*4)]
    return result


def probe(path,sheets):
    locations=records()
    script=['version "4.14.2"','class CaelumPlantInspection : StaticEventHandler {',
            'int AtSpot(Class<Actor> kind,int x,int y) { int count=0;let it=ThinkerIterator.Create(kind);Actor a;',
            'while((a=Actor(it.Next()))!=null){if(a.GetClass()==kind && Abs(a.Pos.X-x)<0.01 && Abs(a.Pos.Y-y)<0.01)count++;} return count; }',
            'override void NetworkProcess(ConsoleEvent e) { if(e.Name!="plant_inspect")return;',
            'let site=CaelumAtlasSite.Journal();int count=0;int errors=0;if(site==null)return;switch(site.args[0]) {']
    for n in sheets:
        script += [f'case {n}:']
        for kind,x,y in locations.get(n,[]):
            script += [f'count=AtSpot("{kind}",{x},{y}); if(count!=1)errors++;']
        script += ['break;']
    script+=['} Console.Printf("FLORA942 sheet=%d revision=%d errors=%d",site.args[0],site.PlantingRevision,errors); }}']
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('ZSCRIPT','\n'.join(script))
        z.writestr('MAPINFO','gameinfo { AddEventHandlers="CaelumPlantInspection" }')


if __name__=="__main__":
    game=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
    sheets=(3,15,24,47,79);probe(out/"plants.pk3",sheets)
    names=["CABARRAS","CAAT15","CAAT24","CAAT47","CAAT79"]
    cmd="; ".join((f"map {name}; " if i else "")+"wait 70; netevent plant_inspect; wait 12" for i,name in enumerate(names))+"; quit"
    log=run(game,out,["+map",names[0]],cmd,[out/"plants.pk3"],timeout=420)
    lines=[l for l in log.splitlines() if l.startswith("FLORA942")]
    (out/"evidence.json").write_text(json.dumps(lines,indent=2)+"\n")
    if len(lines)!=len(names) or not all("revision=1 errors=0" in l for l in lines):raise SystemExit(1)
