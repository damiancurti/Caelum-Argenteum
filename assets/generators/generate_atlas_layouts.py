"""Build the atlas hub from the author's PDF. Requires PyMuPDF and Shapely 2.1.2."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path

from atlas_terrain import REVISIT,compile_map
from atlas_waymarks import signs
from campaign_atlas import ROOT, destinations
from read_campaign_plans import read

OUTSKIRTS = {3: "CABARRAS", 4: "CABAPLAN"}
LABELS = "1234abXPEHABCD"
SITE, PASSAGE, WITNESS, SEAL, ENCOUNTER = 31970, 31971, 31972, 31973, 31974
FOREST = dict(BA=18068, PA=18062, ES=18064, AT=18065, CM=18067, SE=18054, YU=18053, DE=18055, CH=18051, EP=18052, CU=18052,
              NO=18050, PU=18050, AN=18059, TU=18056, TF=18057, CO=18060)
# Extra physical connections are listed in the city detail sheets.
BRANCHES = {4: [(6,"B")], 6: [(4,"a")], 15: [(17,"D"),(18,"C")],
            17: [(15,"a")], 18: [(15,"a")]}
FOLK = {6:32,7:3,9:44,10:31,11:27,19:52,22:51,24:6,27:33,29:16,33:9,
        34:5,37:43,40:2,41:20,45:49,46:52,49:47,53:58,55:55,56:34,57:35,59:54}
BODIES = {8:"CaelumRulo",12:"CaelumRonnie",17:"CaelumArgento",21:"CaelumCaella",
          50:"CaelumMandinga",51:"CaelumZupayColossus"}


def lump(n):
    return OUTSKIRTS.get(n,f"CAAT{n:02d}")


def legend(lines):
    parts = re.split(r"(?m)^([1234XPEH])\n", lines)
    result = {}
    for key, value in zip(parts[1::2],parts[2::2]):
        value = re.split(r"\n(?:Esencia de la ficha|Reparo y regreso|Borde exterior)\n",value)[0]
        result[key] = " ".join(value.strip().splitlines())
    return result


def quote(value):
    return json.dumps(value,ensure_ascii=False)


def sites(plan,row):
    number = row["numero"]
    points = dict(plan["markers"])
    notes = legend(plan["legend"])
    notes.update(dict(zip("1234",row["hitos"])))
    notes.update(a=row["trazado"], b=row["objetivo"])
    for key in "ABCD":
        found=re.search(r"(?m)^"+key+r"\n([^\n]+)",plan["legend"])
        if found: notes[key]=found[1]
    entries = [(k, point, notes.get(k,row["objetivo"]),0) for k,point in sorted(points.items(), key=lambda item:LABELS.index(item[0]))]
    for district in plan.get("districts",[]):
        detail=legend(district["legend"])
        for key,point in dict(district["markers"]).items():
            if key in "XPEH":
                entries.append((key,point,detail.get(key,row["objetivo"]),district["page"]))
    return entries


def starts(x,y,heading,index):
    # Eight cooperative players have distinct positions on either side of the pavement.
    direction = math.radians(heading)
    normal = (-math.sin(direction),math.cos(direction))
    forward = (math.cos(direction),math.sin(direction))
    result=[]
    for i,typ in enumerate((1,2,3,4,4001,4002,4003,4004)):
        lateral=(i%2-.5)*1.25
        back=(i//2+1)*1.4+3.2
        result.append((typ,x+normal[0]*lateral-forward[0]*back,
                       y+normal[1]*lateral-forward[1]*back,heading,(index,),0))
    return result


def features(plan,row,catalogue):
    n=row["numero"]
    points=dict(plan["markers"])
    entries=sites(plan,row)
    # The three emblems are workshop markings. Their order follows the bearing
    # to the last landmark, so output uses no RNG or hidden campaign state.
    first,last=points["1"],points["4"]
    bearing=(math.degrees(math.atan2(last[1]-first[1],last[0]-first[0]))+360)%360
    seal=int(bearing//120)
    if n in (4,15):
        entries.append(("P",points["3"],row["objetivo"],0))
        key,point,note,page=entries[-1]
        entries[-1]=(key,(point[0]+3,point[1]+1),note,page)
    things=[]
    annotations=[]
    for i,(key,(x,y),note,page) in enumerate(entries):
        kind=LABELS.index(key)
        typ=WITNESS if key=="H" else ENCOUNTER if key=="E" and not page else SITE
        things.append((typ,x,y,0,(n,kind,i,page,seal),32000+i))
        annotations.append(note)
        if key=="b" and n in REVISIT:
            things.append((31975,x-2.4,y+2,0,(n,REVISIT[n]),32620))
        if key=="H":
            # Reuse only the service described by the settlement or refuge.
            roles=note.casefold()
            if any(word in roles for word in ("taller","astillero","carpinter","varadero")):
                things.append((18004,x-4,y-3,90,(),0))
            elif any(word in roles for word in ("refugio","casa de posta","campamento","parador","reparo de","posta de")):
                things.append((30987,x-4,y-3,90,(),0))
            elif "telar" in roles:
                things.append((18007,x-4,y-3,90,(),0))
        if key=="P" and (page or 4<=n<=77):
            for choice in range(3):
                things.append((SEAL,x+(choice-1)*1.65,y+2.2,270,(n,choice,i,page,seal),33000+i*3+choice))
    # Only real, named encounters or the approved existing human opponent are placed.
    # No replacement creature is assigned to an unnamed Caelith, deity or spirit.
    foe=BODIES.get(n,catalogue[FOLK[n]] if n in FOLK else "")
    enc=legend(plan["legend"]).get("E","").lower()
    if not foe and (n in (5,13,26,31,63) or "culto" in enc):
        foe="CaelumTravelBandit"
    def heading(a,b):
        return round(math.degrees(math.atan2(b[1]-a[1],b[0]-a[0])))%360
    for entry,first,towards in ((0,"1","2"),(1,"1","2"),(2,"4","3")):
        things+=starts(*points[first],heading(points[first],points[towards]),entry)
    def gate(target,key,entrynum,index):
        x,y=points[key]
        # The plaque sits off the landmark so the two use targets remain distinct.
        things.append((PASSAGE,x+2,y,180,(n,target,entrynum),32500+index))
    if n==3:
        gate(83,"1",0,0)
    else:
        gate(n-1,"1",2,0)
    if n==79:
        gate(80,"3",1,1)
        gate(78,"4",2,2)
    elif n<80:gate(n+1,"4",1,1)
    else:gate(79,"4",2,1)
    if n==4:gate(84,"2",0,2)
    for index,(target,key) in enumerate(BRANCHES.get(n,[]),3):
        gate(target,key,3 if n in (4,15) else (3 if n in (6,17) else 4),index)
        things+=starts(*points[key],heading(points[key],points["2"]),3 if index==3 else 4)
    return things,annotations,foe


def build(root,check):
    plans=read(root)
    rows=destinations(root)
    cats=json.loads((root/'assets/bestiary/CATALOGUE.json').read_bytes())['entries']
    catalogue={i:a.get("actor_class") for i,a in enumerate(cats,1)}
    english={}
    for line in (root/"assets/campaign/atlas_objectives_en.txt").read_text("utf8").splitlines():
        number,note=line.split(" ",1);english[int(number)]=note
    if sorted(english)!=list(range(1,81)):raise ValueError("Expected 80 English objectives")
    manifest={};declarations=[];scripts=[];foes=[];titles=[];briefs=[];spanish=[]
    def output(path,data):
        target=root/path
        if check:
            if not target.is_file() or target.read_bytes()!=data:raise ValueError(f"Stale {path}")
        else:
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    for filename,pixels in signs(root):output(filename,pixels)
    for row in rows[2:]:
        n=row["numero"];plan=plans[n];name=lump(n)
        things,annotations,foe=features(plan,row,catalogue)
        data,counts=compile_map(name,plan,row["materiales"],things,FOREST.get(row["region_id"],0))
        output(f"src/maps/{name}.wad",data)
        manifest[name]=dict(sheet=n,page=plan["page"],metres=[plan["width"],plan["height"]],
                            sha256=hashlib.sha256(data).hexdigest(),**counts)
        declarations.append(f'map {name} {quote(row["titulo"])}\n{{\n cluster = 434\n nointermission\n UnFreezeSinglePlayerConversations\n sky1 = "CABASKY", 0\n}}\n')
        scripts.append(f"case {n}: {{ static const String notes[] = {{{', '.join(map(quote,annotations))}}}; return idx>=0 && idx<notes.Size()?notes[idx]:\"\"; }}")
        foes.append(quote(foe))
        titles.append(quote(row["titulo"]))
        briefs.append(quote(english[n]))
        spanish.append(quote(row["objetivo"]))
        print(f'{name}: {counts}',flush=True)
    output("assets/campaign/ATLAS_LAYOUTS.json",(json.dumps(manifest,indent=2)+"\n").encode())
    declarations.append('DoomEdNums { 31970 = CaelumAtlasSite\n 31971 = CaelumAtlasPassage\n 31972 = CaelumAtlasWitness\n 31973 = CaelumAtlasSeal\n 31974 = CaelumAtlasEncounter\n 31975 = CaelumAtlasRevisit }\n')
    output("src/caelum/data/atlas_layouts.mapinfo",("\n".join(declarations)).encode())
    code='// Generado de las leyendas y las posiciones del atlas de trazados.\nclass CaelumAtlasLayoutData : Object {\n'
    for fn,vals in [('Opponent',foes),('Title',titles),('BriefEnglish',briefs),('BriefSpanish',spanish)]:
        code+=f' static clearscope String {fn}(int sheet) {{ static const String values[] = {{{", ".join(vals)}}}; return sheet>=3 && sheet<=80?values[sheet-3]:""; }}\n'
    code+=' static clearscope String Note(int sheet,int idx) { switch(sheet) {\n'+'\n'.join(scripts)+'\n} return ""; }\n}\n'
    output("src/caelum/data/CaelumAtlasLayoutData.zs",code.encode())
    catpath="assets/map_catalogue/MAPS.json"
    cat=json.loads((root/catpath).read_bytes())
    for name,item in manifest.items():
        cat["maps"]["atlas_"+name.lower()]=dict(lump=name,previous=name,kind="area" if item["sheet"]<=4 else "campaign")
    output(catpath,(json.dumps(cat,indent=2,ensure_ascii=False)+"\n").encode())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    build(ROOT,parser.parse_args().check)
