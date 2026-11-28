"""Model the working scale, mill wheel, flood gauges and lunar boarding vessel."""
import math
from pathlib import Path
import tempfile
from generate_station_models import Mesh


def scale(balanced):
    m=Mesh("MarketScale")
    m.table()
    m.rod("brass",(0,27,0),(0,51,0),2.3,1.4)
    tilt=0 if balanced else 4
    m.rod("iron",(-15,48-tilt,0),(15,48+tilt,0),1.3)
    m.ball("brass",(0,51,0),(2,2.6,2))
    for side in (-1,1):
        pivot=(side*13,48+side*tilt,0)
        bottom=36+side*tilt
        for x,z in ((-4,3),(4,3),(0,-4)):
            m.rod("brass",pivot,(side*13+x,bottom,z),.32,sides=4)
        m.rod("brass",(side*13,bottom-1.8,0),(side*13,bottom,0),2.7,5.8,sides=12)
        m.rod("iron",(side*13,bottom+.2,0),(side*13,bottom+2.8,0),2.7,2.1,sides=8)
    return m


def wheel(index):
    m=Mesh("MillWheel");centre=(0,58,0)
    for side in (-1,1):
        z=side*14;m.rod("wood",(-22,0,z),(0,58,z),4.6);m.rod("wood",(22,0,z),(0,58,z),4.6)
    m.rod("iron",(0,58,-20),(0,58,20),4.6,sides=8)
    for z in (-8.5,8.5):m.ring("wood",(0,58,z),46,3,plane="xy",segments=16)
    for i in range(12):
        a=math.tau*(i/12+index/48);x,y=48*math.cos(a),48*math.sin(a)
        m.rod("wood",(0,58,0),(x,58+y,0),2.6,sides=4)
        m.rod("brass" if i==0 else "wood",(x,58+y,-11),(x,58+y,11),5.3,sides=4)
    return m


def gauge():
    m=Mesh("FloodGauge");m.box("wood",(0,44,0),(9,88,7))
    for i in range(9):
        y=7+i*9
        m.box("brass" if i in (2,6) else "paper",(-1.5 if i%2 else 0,y,3.8),(5 if i%2 else 8,2,1))
    m.rod("iron",(0,0,0),(0,8,0),9,7,sides=8)
    return m


def ship():
    m=Mesh("LunarFerry")
    # The silhouette follows the navigation deck in sheet 78. Faceted plates
    # and two mooring fins use the existing airborne Caelith material palette.
    sections=[(-92,2,12),(-68,19,17),(-18,30,21),(39,24,19),(76,12,16),(94,1,13)]
    rings=[]
    for z,w,h in sections:rings.append([(-w,28,z),(-w*.7,28-h*.65,z),(0,28-h,z),(w*.7,28-h*.65,z),(w,28,z),(w*.65,34,z),(-w*.65,34,z)])
    for i in range(len(rings)-1):
        for j in range(len(rings[i])):
            k=(j+1)%len(rings[i])
            material="graphics/ca_atlas/"+("CXCERAER.png" if j in (0,3,5) else "CXPLAHIE.png")
            m.add_polygon(material,[rings[i][j],rings[i][k],rings[i+1][k],rings[i+1][j]],[(0,0),(0,1),(1,1),(1,0)])
    m.ball("gem",(0,36,-8),(13,8,23),rings=4,segments=12)
    for side in (-1,1):
        m.rod("brass",(side*18,28,26),(side*47,43,56),3,1)
        m.rod("brass",(side*47,43,56),(side*15,28,66),1,3)
        m.rod("iron",(side*15,18,-50),(side*19,0,-50),2.4)
        m.rod("iron",(side*15,18,48),(side*19,0,48),2.4)
    return m


def resources():
    models={"scale_off":scale(False),"scale_level":scale(True),"flood_gauge":gauge(),"lunar_ferry":ship()}
    models.update({f"waterwheel_{i}":wheel(i) for i in range(4)})
    with tempfile.TemporaryDirectory() as folder:
        for name,mesh in models.items():
            path=Path(folder)/(name+".obj");mesh.write(path)
            yield "src/models/caelum/atlas/"+path.name,path.read_text("utf8").encode()
