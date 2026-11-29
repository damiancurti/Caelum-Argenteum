"""Check the distributable graph and native source assets without PDF editor dependencies."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import struct

try:
    from .campaign_atlas import destinations
    from .atlas_spatial_nodes import shipped_nodes
except ImportError:
    from campaign_atlas import destinations
    from atlas_spatial_nodes import shipped_nodes

ROOT=Path(__file__).resolve().parents[2]


def verify(root=ROOT):
    rows=destinations(root)
    layouts=json.loads((root/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    node_dir=root/"assets/campaign/spatial_nodes"
    node_maps=json.loads((node_dir/"index.json").read_bytes())["maps"]
    if node_maps.keys()-layouts.keys():
        raise ValueError("Spatial nodes refer to unknown atlas maps")
    if len(layouts)!=78 or sorted(v["sheet"] for v in layouts.values())!=list(range(3,81)):
        raise ValueError("Expected two extensions and 76 new campaign maps")
    definitions=(root/"src/caelum/data/atlas_layouts.mapinfo").read_text("utf8")
    connections=defaultdict(set)
    for name,data in layouts.items():
        n=data["sheet"]
        if n>4 and rows[n-1]["lump"]!=name:raise ValueError("Wrong atlas binding: "+name)
        if not re.search(r"(?m)^map "+name+r" ",definitions):raise ValueError("Missing MAPINFO: "+name)
        blob=(root/f"src/maps/{name}.wad").read_bytes()
        if hashlib.sha256(blob).hexdigest()!=data["sha256"]:raise ValueError("Layout checksum: "+name)
        marker,count,offset=struct.unpack_from("<4sii",blob)
        expected=[name,"TEXTMAP",*(["ZNODES"] if name in node_maps else []),"ENDMAP"]
        if marker!=b"PWAD" or count!=len(expected) or offset<12 or offset+16*count!=len(blob):
            raise ValueError("Invalid UDMF container: "+name)
        payload={}
        cursor=12
        for i,label in enumerate(expected):
            pos,size,actual=struct.unpack_from("<II8s",blob,offset+16*i)
            if pos!=cursor or pos+size>offset or actual!=label.encode().ljust(8,b"\0"):
                raise ValueError(f"{name}: inconsistent UDMF member {label}")
            payload[label]=blob[pos:pos+size]
            cursor+=size
        if cursor!=offset or payload[name] or payload["ENDMAP"]:
            raise ValueError("Invalid UDMF map markers: "+name)
        if payload.get("ZNODES")!=shipped_nodes(name,payload["TEXTMAP"],node_maps,node_dir):
            raise ValueError("Packaged spatial nodes do not match the validated bake: "+name)
        text=payload["TEXTMAP"].decode()
        things=[dict(re.findall(r"(\w+)=(-?\d+);",part)) for part in re.findall(r"thing \{(.*?)\}",text)]
        starts={int(t.get("arg0",0)) for t in things if t["type"]=="1"}
        if not {0,1,2}<=starts:raise ValueError("Missing entry number: "+name)
        if not any(t.get("id")=="32000" and t.get("arg1")=="0" for t in things):raise ValueError("Missing journal: "+name)
        for t in things:
            if t["type"]=="31971":connections[n].add(int(t["arg1"]))
    connections[83].add(3);connections[84].add(4)
    for n,exits in connections.items():
        for other in exits:
            if n not in connections[other]:raise ValueError(f"Missing return path {other} to {n}")
    reached={3};todo=[3]
    while todo:
        for other in connections[todo.pop()]-reached:reached.add(other);todo.append(other)
    if reached!=set(range(3,81))|{83,84}:raise ValueError("Unreachable campaign map or extension")


if __name__=="__main__":verify()
