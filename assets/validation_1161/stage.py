"""Reproducible UDMF ranges, sky portal and procedurally shaded astronomical disks."""
import io
import json
import struct
from pathlib import Path
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def stage():
    sectors, vertices, sides, lines = [], {}, [], {}

    def room(x1,y1,x2,y2,z1=0,z2=512,wall="CMIN01",ceiling="CMST02",tag=0,special="",tint=""):
        sector=len(sectors)
        sectors.append(f'sector {{ heightfloor={z1}; heightceiling={z2}; texturefloor="CMST01"; textureceiling="{ceiling}"; lightlevel=208; id={tag}; {tint} }}')
        ring = [(x1,y1),(x1,y2),(x2,y2),(x2,y1)]
        for j,(a,b) in enumerate(zip(ring,ring[1:]+ring[:1])):
            u=vertices.setdefault(a,len(vertices))
            v=vertices.setdefault(b,len(vertices))
            if (v,u) in lines:
                index,_,_=lines[v,u]
                sides[index]=sides[index].replace(wall,"-")
                lines[v,u]=(index,len(sides),"")
                sides.append(f'sidedef {{ sector={sector}; texturemiddle="-"; }}')
            else:
                lines[u,v]=(len(sides),None,special if not j or special=="special=9;" else "")
                sides.append(f'sidedef {{ sector={sector}; texturemiddle="{wall}"; }}')

    room(-192,-608,3504,608)
    for n in range(21):
        room(160*n-80,2200-236,160*n+80,2200+236,0,214,"CMST02")
    room(-176,3792,3504,5008,-3380,384,tag=81,tint='lightcolor=11002623; fadecolor=264726;')
    room(5010,4100,5120,4210,-3380,0,special="special=160; arg0=81; arg1=2; arg3=128;")
    room(-1200,5340,4470,7860,0,4096,ceiling="F_SKY1",special="special=9;")
    room(7100,-1300,9700,1300,-1300,1300,ceiling="F_SKY1",special="special=9;")
    output=['namespace="ZDoom";','thing { x=0.0; y=0.0; type=1; angle=0; skill1=true; skill2=true; skill3=true; skill4=true; skill5=true; single=true; }']
    output.extend(f"vertex {{ x={x}.0; y={y}.0; }}" for x,y in vertices)
    for (u,v),(front,back,action) in lines.items():
        flags="blocking=true;" if back is None else f"twosided=true; sideback={back};"
        output.append(f"linedef {{ v1={u}; v2={v}; sidefront={front}; {flags} {action} }}")
    data=("\n".join(output+sides+sectors)+"\n").encode()
    directory=b''.join(struct.pack('<ii8s',12,n,label) for label,n in
                       [(b'MAROOM',0),(b'TEXTMAP',len(data)),(b'ENDMAP',0)])
    return struct.pack('<4sii',b'PWAD',3,12+len(data))+data+directory


def disc(index):
    y,x=np.mgrid[0:160,0:160]
    x=(x-79.5)/72
    y=(y-79.5)/72
    r=x*x+y*y
    alpha=np.clip((1-r)*42,0,1)
    z=np.sqrt(np.maximum(0,1-r))
    if index==0:
        rgb=(.8+.2*z[:,:,None])*np.array([255,250,207])
        alpha=np.maximum(alpha,.42*np.exp(-21*np.abs(r-1)))
    else:
        rng=np.random.default_rng(1161)
        stone=.91+.042*rng.normal(size=r.shape)
        for _ in range(85):
            cx,cy=rng.uniform(-.95,.95,2)
            rad=rng.uniform(.015,.22)
            d=np.hypot(x-cx,y-cy)/rad
            stone-=.12*np.exp(-d**4)
            stone+=.07*np.exp(-((d-1)*10)**2)
        if index<=65:
            lit=(index-1)/64
            cosa=lit*2-1
            outward=x*np.sqrt(max(0,1-cosa*cosa))+z*cosa
            factor=np.clip(outward*8,0,1)*(.65+.35*z)
            alpha*=np.where(outward>0,1,.04)
            rgb=stone[:,:,None]*factor[:,:,None]*[245,247,255]
        else:
            cover=(index-66)/16
            umbra=np.clip((1-2*cover-x)*14+.5,0,1)[:,:,None]
            rgb=stone[:,:,None]*(.72+.28*z[:,:,None])*(umbra*[241,240,220]+(1-umbra)*[188,52,25])
    pixels=np.concatenate((rgb,alpha[:,:,None]*255),axis=2)
    buf=io.BytesIO()
    Image.fromarray(np.clip(pixels,0,255).astype('uint8')).save(buf,"PNG")
    blob=buf.getvalue()
    import zlib
    chunk=b'grAb'+struct.pack('>ii',80,80)
    return blob[:33]+struct.pack('>I',8)+chunk+struct.pack('>I',zlib.crc32(chunk))+blob[33:]


def skyfiles():
    sample=json.loads((HERE/'ephemeris.json').read_bytes())
    rows=sample['dates']
    methods=['class CALuxSky : Object play {',f"const DAYS={len(rows)}; const STEP={sample['step']};",
             'static clearscope String Date(int n) { static const String names[]={' +
             ','.join('"'+k+'"' for k,_ in rows)+'};return names[n];}']
    cases=[]
    for i,(_,seq) in enumerate(rows):
        numbers=','.join(str(float(v)) for line in seq for v in line)
        methods.append(f"static double Day{i}(int ix) {{ static const double data[]={{"+numbers+"};return data[ix];}")
        cases.append(f"case {i}:return Day{i}(ix);")
    methods.append("static double Read(int day,int ix) {switch(day){"+''.join(cases)+"}return 0.;}")
    methods.append("""static double Value(int day,int minute,int field)
    {
        int k=minute/STEP*11+field;
        double a=Read(day,k),b=Read(day,k+11);
        if((field==0 || field==2 || field==5) && Abs(b-a)>180.)b+=(a>b?360.:-360.);
        return a+(b-a)*(minute%STEP)/STEP;
    }
}""")
    files={}
    states=[]
    for i in range(83):
        name=f"QZ{i:02d}"
        files[f"sprites/{name}A0.png"]=disc(i)
        states.append(f"Body{i}: {name} A -1 Bright; Stop;")
    methods.append('class CALuxDisc : Actor { Default { +NOINTERACTION +NOGRAVITY +ROLLSPRITE +FORCEXYBILLBOARD RenderRadius 96; } States { Spawn: TNT1 A -1; Stop;\n'+'\n'.join(states)+'\n} }')
    files['sky.zs']='\n'.join(methods)+'\n'
    return files
