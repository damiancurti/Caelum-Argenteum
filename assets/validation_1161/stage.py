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
    room(-176,4272,3504,4528,-3380,384,wall="LUXDEPTH",tag=81,tint='lightcolor=10154495;')
    room(5010,4100,5120,4210,-3380,1,special="special=160; arg0=81; arg1=2; arg3=0;",tint="lightcolor=10154495;")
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
        rgb=(.97+.03*z[:,:,None])*np.array([255,255,249])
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
    return sprite(np.clip(pixels,0,255).astype('uint8'),80)


def glare():
    # Additive warm corona. The apparent solar diameter remains set by the ephemeris.
    y,x=np.mgrid[-256:256,-256:256]+.5
    r=np.hypot(x,y)/256
    theta=np.arctan2(y,x)
    glow=(.85*np.exp(-14*r)+.42*np.exp(-4.5*r)+.11*np.exp(-2*r))
    spikes=.17*np.maximum(0,np.cos(10*theta))**42*np.exp(-6*r)
    spikes+=.08*np.maximum(0,np.cos(14*theta+.8))**60*np.exp(-4*r)
    alpha=np.clip((glow+spikes)*(1-r*r).clip(0,1)**2,0,1)
    rgba=np.empty((512,512,4),dtype='uint8')
    rgba[:,:,:3]=[255,226,164]
    rgba[:,:,3]=np.round(255*alpha)
    return sprite(rgba,256)


def gauge():
    # One world metre per 32 texels. The centre line moves with the actual eye level.
    y,x=np.mgrid[:4096,:512]
    noise=np.random.default_rng(1161).normal(0,8,x.shape)
    stone=158+noise+10*np.sin(.14*x+.078*y)+7*np.cos(.13*y-.009*x)
    stone-=(y%32<2)*45+((x+32*(y//32%2))%64<2)*33
    rgb=(stone[:,:,None]*np.array([.86,.96,1.])).clip(0,255).astype('uint8')
    from PIL import ImageDraw
    wall=Image.fromarray(rgb)
    pen=ImageDraw.Draw(wall)
    pen.rectangle((214,0,297,4095),fill=(32,60,70))
    for i in range(101):
        cy=384+i*32
        width=33 if i%5==0 else 12
        pen.rectangle((214,cy-1,214+width,cy+1),fill=(240,232,193))
        if i%5==0:
            pen.rectangle((0,cy-2,213,cy+2),fill=(193,146,80))
            pen.rectangle((298,cy-2,511,cy+2),fill=(193,146,80))
            for n,letter in enumerate(str(i)):
                bits=(119,36,93,109,46,107,123,37,127,111)[int(letter)]
                for k,(a,b,c,d) in enumerate(((1,0,9,1),(0,0,1,9),(9,0,10,9),(1,9,9,10),
                                                (0,10,1,19),(9,10,10,19),(1,18,9,19))):
                    if bits&(1<<k):
                        u,v=252+n*14,cy-10
                        pen.rectangle((u+a,v+b,u+c,v+d),fill=(255,248,216))
    buf=io.BytesIO()
    wall.save(buf,'PNG')
    return buf.getvalue()


def sprite(pixels,center):
    buf=io.BytesIO()
    Image.fromarray(pixels).save(buf,"PNG")
    blob=buf.getvalue()
    import zlib
    chunk=b'grAb'+struct.pack('>ii',center,center)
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
    files={"sprites/QZGLA0.png":glare(),"textures/LUXDEPTH.png":gauge()}
    methods.append('class CALuxGlare : Actor { Default { +NOINTERACTION +NOGRAVITY +FORCEXYBILLBOARD RenderStyle "Add"; RenderRadius 320; } States { Spawn: QZGL A -1 Bright; Stop; } }')
    states=[]
    for i in range(83):
        name=f"QZ{i:02d}"
        files[f"sprites/{name}A0.png"]=disc(i)
        states.append(f"Body{i}: {name} A -1 Bright; Stop;")
    methods.append('class CALuxDisc : Actor { Default { +NOINTERACTION +NOGRAVITY +ROLLSPRITE +FORCEXYBILLBOARD RenderRadius 96; } States { Spawn: TNT1 A -1; Stop;\n'+'\n'.join(states)+'\n} }')
    files['sky.zs']='\n'.join(methods)+'\n'
    return files
