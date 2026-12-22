"""Build the period travel chart and the shared game/preview route table (#1065)."""
import argparse
import hashlib
import json
import math
import random
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from campaign_atlas import destinations

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ROOT / "assets/campaign"
FONT = ROOT / "assets/source/ui/typography_465"
DATA = json.loads((SOURCES / "travel_chart.json").read_bytes())
ROWS = destinations()
POINTS = DATA["points"]
assert len(POINTS) == 80 and all(p["sheet"] == r["numero"] and p["label"] == r["titulo"]
                                 for p, r in zip(POINTS, ROWS))
COASTS = json.loads((SOURCES / "chart_coasts.json").read_bytes())["coasts"]
AMBA = DATA["amba"]


def geo(x, y):
    return (568 + (x + 64) * 20, 91 + (-y - 21) * 20.7)


def pin(point):
    """A local equirectangular projection keeps both axes at one ground scale."""
    if point.get("inset") != "amba":
        return tuple(point["pin"])
    lat, lon = point["south_west"]
    south, west = AMBA["center_south_west"]
    x, y = AMBA["center_xy"]
    k = AMBA["pixels_per_degree"]
    return round(x + (west - lon) * k * math.cos(math.radians(south))), round(y + (lat - south) * k)


def locator():
    south, west = AMBA["center_south_west"]
    return tuple(round(v) for v in geo(-west, -south))


def distance(a, b):
    if a is None or b is None:
        return 0.0
    u, x = map(math.radians, a)
    v, y = map(math.radians, b)
    h = math.sin((u-v)/2)**2 + math.cos(u)*math.cos(v)*math.sin((x-y)/2)**2
    return round(12742 * math.asin(math.sqrt(h)), 3)


def links():
    field = json.loads((SOURCES / "ATLAS_FIELD_DATA.json").read_bytes())
    # The atlas layout builder assigns starts 1 and 2 to onward and return gates.
    for i in range(3, 80):
        yield i, i+1, 1
        yield i+1, i, 2
    for source, edges in field["city_side_connections"].items():
        for target, _ in edges:
            reverse = field["city_side_connections"][str(target)]
            yield int(source), target, 3 + next(i for i, (n, _) in enumerate(reverse) if n == int(source))


def table():
    stations = json.loads((ROOT / "assets/climate/smn_1991_2020.json").read_bytes())["stations"]
    climate = []
    for p in POINTS:
        g = p["south_west"]
        climate.append(min(stations, key=lambda s: distance(g, (-s["latitude"], -s["longitude"])))["id"] if g else -1)
    edges = sorted(links())
    assert len(set((a,b) for a,b,_ in edges)) == len(edges)
    out = ["// Generado por generate_travel_chart.py a partir del atlas y sus portales.",
           "class CaelumChartData : Object", "{", f"    const LINKS = {len(edges)};"]

    def column(name, kind, values, key="sheet-1", fallback="0"):
        text = ", ".join(json.dumps(v, ensure_ascii=False) for v in values)
        out.extend([f"    static clearscope {kind} {name}(int sheet)", "    {",
                    f"        static const {kind} values[] = {{{text}}};",
                    f"        int i = {key}; return i >= 0 && i < {len(values)} ? values[i] : {fallback};", "    }"])

    x, y = locator()
    left, top, right, bottom = AMBA["frame"]
    for key, value in (("X", x), ("Y", y), ("RADIUS", AMBA["locator_radius"]),
                       ("LEFT", left), ("TOP", top), ("RIGHT", right),
                       ("BOTTOM", bottom), ("LANE", AMBA["margin_lane"])):
        out.append(f"    const AMBA_{key} = {value};")
    column("Metropolitan", "int", [int(p.get("inset") == "amba") for p in POINTS])
    column("LongitudeX", "int", [pin(p)[0] for p in POINTS])
    column("LatitudeY", "int", [pin(p)[1] for p in POINTS])
    column("Title", "String", [r["titulo"] for r in ROWS], fallback='""')
    column("Region", "String", [r["region"] for r in ROWS], fallback='""')
    column("Climate", "int", climate, fallback="-1")
    for i,key in enumerate(("FromSheet","ToSheet","Entry")):
        column(key, "int", [e[i] for e in edges], "sheet")
    column("Km", "double", [distance(POINTS[a-1]["south_west"],POINTS[b-1]["south_west"])
                            for a,b,_ in edges], "sheet")
    column("Ship", "int", [int(sorted([a,b]) in DATA["sea_legs"]) for a,b,_ in edges], "sheet")
    return ("\n".join(out) + "\n}\n").encode()


def metropolitan(d, frame, label, ink, oak, paper, gilt):
    """Connect the national locator to a separate, north-up riverfront detail."""
    x, y = locator()
    radius = AMBA["locator_radius"]
    left, top, right, bottom = AMBA["frame"]
    headline = top + AMBA["header_height"]
    carmine = "#853828"
    for corner in (top + 7, bottom - 7):
        # Join opposing sides of the ring without crossing the two leader lines.
        angle = math.atan2(corner - y, left - x)
        start = (x + radius * math.cos(angle), y + radius * math.sin(angle))
        d.line([start, (left, corner)], carmine, 2)
    for r, color, weight in [(radius + 2, paper, 3), (radius, carmine, 3), (radius - 4, oak, 1)]:
        d.ellipse((x-r, y-r, x+r, y+r), outline=color, width=weight)
    d.ellipse((x-3, y-3, x+3, y+3), fill=carmine)

    frame(left, top, right, bottom, ink, "#f2dba6")
    # The engraved grid and paths sit behind the river and the live travel layer.
    for i in range(1, 24):
        xx = left + i * 10
        d.line((xx, headline, xx + 20, 450 - 0.12 * (xx - left)), "#ddbe88")
    for yy in range(353, 463, 10):
        d.line((left+6, yy, right-6, yy-39), "#ddbe88")
    for path in [[(750, 424), (824, 400), (902, 367), (935, 364)],
                 [(760, 346), (818, 377), (840, 379), (902, 367)],
                 [(768, 530), (812, 490), (872, 447), (904, 368)],
                 [(882, 531), (917, 485), (901, 367)],
                 [(1010, 529), (949, 497), (918, 485), (881, 472), (755, 508)]]:
        d.line(path, "#b39160", 3)
        d.line(path, "#f9e5b3")
    water = "#acc6b9"
    river = "#527e7c"
    bank = [tuple(pt) for pt in AMBA["shore"]]
    d.polygon(bank + [(right-5, headline)], water)
    for yy in range(headline+4, 476, 6):
        east = next((a[0] + (b[0]-a[0]) * (yy-a[1]) / (b[1]-a[1])
                     for a, b in zip(bank, bank[1:]) if a[1] <= yy < b[1]), right)
        for xx in range(int(east)+5, right-16, 18):
            d.line((xx, yy, xx+10, yy), "#90afa4")
    d.line(bank, ink, 2)
    d.line([(a+4,b-2) for a,b in bank[:-1]], river)
    channel = [tuple(pt) for pt in AMBA["riachuelo"]]
    d.line(channel, river, 7, joint="curve")
    d.line(channel, water, 4, joint="curve")
    # Bind the bridge to the live route between the two sides of the Riachuelo.
    south, north = [pin(p) for p in POINTS if p.get("crossing")]
    bridge = [tuple(round(s + (n-s)*t) for s, n in zip(south, north)) for t in (.25, .42)]
    d.line(bridge, ink, 7)
    d.line(bridge, "#eed099", 4)
    d.rectangle((left+4,top+4,right-4,headline), "#234a43", ink, 2)
    d.line((left+10,headline-4,right-10,headline-4), gilt)
    label((left+right)//2, top+20, AMBA["heading"], 16, "#ffe4a7", True)
    for yy, text in [(346, "RÍO DE"), (363, "LA PLATA")]:
        label(978, yy, text, 13, "#385f60", True)
    label(801, 447, "Riachuelo", 13, river, True, halo=1)
    for point in POINTS:
        if point.get("inset") == "amba":
            px, py = pin(point)
            dx, dy = point["offset"]
            label(px+dx, py+dy, point["caption"], 13, ink, True, halo=1)
    frame(left, top, right, bottom, ink)


def background():
    rng = random.Random(1065)
    w,h = 1600,900
    im = Image.new("RGB",(w,h),"#242421")
    d = ImageDraw.Draw(im)
    ink, oak, gilt, paper = "#432e22", "#795637", "#c69b5a", "#edd6a1"
    def label(x,y,txt,size=17,c=ink,bold=False,align="mm",halo=0):
        f=ImageFont.truetype(str(FONT/("DejaVuSerif-Bold.ttf" if bold else "DejaVuSerif.ttf")),size)
        d.text((x,y),txt,font=f,fill=c,anchor=align,stroke_width=halo,stroke_fill="#eddaaf")
    def frame(x,y,X,Y,c,fill=None):
        d.rectangle((x,y,X,Y),fill,c,2)
        d.rectangle((x+5,y+5,X-5,Y-5),None,c,1)
        for a,b in ((x+5,y+5),(X-5,y+5),(x+5,Y-5),(X-5,Y-5)):
            d.polygon([(a-5,b),(a,b-5),(a+5,b),(a,b+5)],c)
    def polar(x,y,r,t):
        return (x+r*math.sin(t),y-r*math.cos(t))
    def rose(x,y,r):
        for a in (.18,.22,.69,.73,.87,.92):
            d.ellipse((x-r*a,y-r*a,x+r*a,y+r*a),outline=oak,width=1)
        for j in range(64):
            t=j*math.pi/32
            d.line([polar(x,y,r*.75,t),polar(x,y,r*(.89 if j%4==0 else .82),t)],ink)
        for j in range(16):
            t=j*math.pi/8
            tip=polar(x,y,r*(1.07 if j%4==0 else .72 if j%2==0 else .44),t)
            for side in [-1,1]:
                d.polygon([(x,y),polar(x,y,r*.19,t+side*math.pi/16),tip],ink if side<0 else "#e9b768",ink)
        d.ellipse((x-5,y-5,x+5,y+5),fill=ink)
        for i,point in enumerate("NESO"):
            label(*polar(x,y,r*1.26,i*math.pi/2),point,16,ink,True)
    frame(11,11,1588,888,gilt)
    d.rectangle((26,26,1573,873),fill=paper)
    for x in range(44,1060,76):
        d.line((x,38,x,860),"#d8bd86")
    for y in range(38,860,73):
        d.line((36,y,1064,y),"#d8bd86")
    def paint(country,transform,fill,edge):
        for ring in COASTS[country]:
            poly=[transform(x,y) for x,y in ring]
            d.polygon(poly,fill,edge)
            if country=="ARG":
                d.line(poly,edge,2)
    for country in ("CHL","BOL","PRY","URY","BRA"):
        paint(country,geo,"#d8c399","#958266")
    # Soft engraved bands suggest terrain without assigning political ownership.
    paint("ARG",geo,"#f4dda6",ink)
    for _ in range(190):
        gy=rng.uniform(100,789)
        gx=451-(gy-300)*.12+rng.uniform(-18,13)
        if gy<225: gx+=(225-gy)*.38
        if gy>696: gx+=(gy-696)*.5
        size=rng.randint(4,13)
        d.line([(gx-size,gy+size),(gx,gy),(gx+size,gy+size)],"#9e7849")
        for k in range(1,size,3):
            d.line((gx+k,gy+k,gx+k-4,gy+size),"#b08854")
    for chain in [[(758,182),(746,211),(720,226),(690,226),(675,219),(657,252),(641,294),(636,334),(644,349),(677,369)],
                  [(740,228),(718,253),(699,275),(687,312),(688,337),(680,354),(689,363)],
                  [(423,503),(475,481),(498,476),(560,484),(595,507)],
                  [(404,582),(480,572),(501,587),(565,565)]]:
        d.line(chain,"#557a77",2)
    for x,y,txt in [(594,111,"PUNA"),(607,251,"CHACO"),(493,385,"CUYO"),(561,282,"CÓRDOBA"),
                    (599,432,"PAMPA"),(778,267,"LITORAL"),(475,606,"PATAGONIA"),(524,832,"TIERRA DEL FUEGO"),
                    (406,369,"Mendoza"),(535,195,"Salta"),(692,672,"MAR  ARGENTINO")]:
        label(x,y,txt,14 if x!=692 else 16,oak if txt.isupper() else ink,not txt.isupper(),halo=1)
    for y in [33,856]:
        d.rectangle((26,y-7,1066,y+9),fill=paper)
    for x in (37,1056):
        for j in range(82):
            d.rectangle((x,39+10*j,x+4,49+10*j),oak if j%2==0 else paper,ink)
    d.rectangle((24,10,1067,25),fill="#242421")
    d.line((26,16,1067,16),gilt)
    frame(33,33,1062,866,ink)
    frame(60,61,322,214,oak,"#f2dfae")
    label(191,90,"C A R T A   D E   L A",15,oak)
    label(191,127,"ARGENTINA",30,ink,True)
    label(191,166,"Caminos y dominios",18,ink)
    label(191,192,"•   CÆLUM ARGENTEUM   •",12,oak)
    for x,y,X,Y,title in [(60,232,322,375,"SUBSUELO  ·  LIMBO"),(60,390,322,520,"INFIERNO"),
                          (60,536,322,698,"LUNA"),(812,61,1036,268,"CAELITH"),
                          (812,554,1036,706,"ISLAS MALVINAS"),(812,722,1036,844,"ANTÁRTIDA")]:
        frame(x,y,X,Y,oak,"#ecd6a6")
        label((x+X)/2,y+24,title,16,ink,True)
        d.line((x+19,y+40,X-19,y+40),oak)
    for x,y,s in [(115,310,"Limbo"),(176,310,"Aguas"),(238,310,"Galerías"),(148,360,"Minas"),(238,360,"Salamanca"),
                  (111,500,"Umbral"),(175,500,"Caldera"),(239,500,"Tribunal"),(130,665,"Cráter"),(222,665,"Palacio"),
                  (925,157,"En el aire"),(925,204,"Bajo el mar")]:
        label(x,y,s,12,oak,True)
    for x in range(78,300,12):
        height=rng.randint(14,33)
        d.polygon([(x-7,458),(x,458-height),(x+8,458)],"#bb794f",oak)
    d.ellipse((156,574,222,640),fill="#f9ecc9",outline=ink,width=2)
    for _ in range(28):
        t=rng.random()*2*math.pi
        a,b=polar(189,607,rng.random()*26,t)
        r=rng.randint(1,5)
        d.ellipse((a-r,b-r,a+r,b+r),outline="#b99f73")
    paint("FLK",lambda x,y:(925+(x+59.5)*48,650+(-y-51.8)*49),"#aeb289",ink)
    paint("FLK",geo,"#b6a979",ink)
    paint("ATA",lambda x,y:(932+(x+61)*4,776+(-y-61)*6),"#fbf1cd","#697d80")
    rose(692,571,62)
    metropolitan(d, frame, label, ink, oak, paper, gilt)
    label(192,741,"•   80  LÁMINAS   •",16,oak,True)
    for i in range(7):
        d.rectangle((83+i*31,773,114+i*31,782),fill=ink if i%2==0 else paper,outline=ink)
    label(190,804,"Croquis de itinerarios",16,ink)
    label(190,829,"Distancias aproximadas",13,oak)
    d.rectangle((1073,26,1573,873),fill="#142829")
    frame(1083,36,1563,864,"#cdab72")
    for y in (130,282,497,687,796):
        d.line((1115,y,1531,y),gilt)
        d.polygon([(1316,y),(1323,y-4),(1330,y),(1323,y+4)],gilt)
    noise=np.random.default_rng(1065)
    grain=noise.normal(0,3.4,(h,w))+noise.normal(0,1.6,(h,1))
    for i in (5,20,50):
        lay=Image.fromarray(noise.integers(0,255,(h//i,w//i),dtype=np.uint8)).resize((w,h),Image.Resampling.BILINEAR)
        grain+=(np.asarray(lay,dtype=float)-127)/32
    arr=np.clip(np.array(im,dtype=float)+grain[:,:,None],0,255).astype("uint8")
    buffer=BytesIO()
    Image.fromarray(arr).save(buffer,format="PNG",compress_level=9)
    return buffer.getvalue()


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check",action="store_true")
    opt=cli.parse_args()
    for path,content in [("src/graphics/ca_atlas/CACHART.png",background()),
                         ("src/caelum/data/CaelumChartData.zs",table())]:
        file=ROOT/path
        if opt.check:
            if file.read_bytes()!=content:
                raise SystemExit("Stale "+path)
        else:
            file.write_bytes(content)
        print(path,hashlib.sha256(content).hexdigest())
