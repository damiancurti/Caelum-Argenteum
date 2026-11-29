"""Read the editable vector plan and map annotations from the author's layout atlas."""
import hashlib
import json
import math
import re
from pathlib import Path

import pymupdf

PDF = Path("assets/references/campaign_layouts_937/Atlas_bocetos_Caelum_80.pdf")
SHA256 = "0191629763210cff634d04970955717ab8d2b5e0367934e17d246b12eb40e98d"
MAIN = (18, 99, 90)
OPTIONAL = (152, 113, 46)
RIVER = {(94, 153, 146), (152, 195, 189)}
STREETS = {(242, 231, 206), (229, 222, 198), (187, 171, 143), (193, 181, 151), (237, 219, 172)}
HOUSES = {(129, 89, 66), (157, 134, 109)}
MARKERS = set("1234abXPEHABCD")
HOUSE_FILL = tuple(json.loads((Path(__file__).resolve().parents[2]/"assets/campaign/URBAN_HOUSES.json").read_bytes())["additional_house_roofs"]["atlas_fill_rgb"])


def rgb(value):
    return tuple(round(v * 255) for v in value) if value else None


def outlines(drawing, convert):
    paths = []
    points = []
    for item in drawing["items"]:
        kind = item[0]
        if kind == "re":
            r = item[1]
            paths.append([convert(p) for p in (r.tl, r.tr, r.br, r.bl, r.tl)])
            continue
        if kind == "qu":
            q = item[1]
            paths.append([convert(p) for p in (q.ul, q.ur, q.lr, q.ll, q.ul)])
            continue
        if kind not in ("l", "c"):
            continue
        start, end = convert(item[1]), convert(item[-1])
        if not points or points[-1] != start:
            if len(points) >= 2:
                paths.append(points)
            points = [start]
        if kind == "c":
            controls = [start, convert(item[2]), convert(item[3]), end]
            length = sum(math.dist(a,b) for a,b in zip(controls,controls[1:]))
            steps = max(3, min(48, math.ceil(length / 8)))
            for i in range(1, steps):
                t=i/steps; s=1-t
                points.append(tuple(s**3*a+3*s*s*t*b+3*s*t*t*c+t**3*d for a,b,c,d in zip(*controls)))
        points.append(end)
    if len(points) >= 2:
        paths.append(points)
    return paths


def extract_page(page):
    lines = page.get_text().splitlines()
    sheet = int(re.match(r"FICHA (\d+)", lines[0])[1])
    drawings = page.get_drawings()
    bounds = drawings[3]["rect"]
    size = re.search(r"Huella\s+([\d.]+)\s*×\s*([\d.]+)\s*m", "\n".join(lines))
    width, height = (int(x.replace(".","")) for x in size.groups())
    detail = "SECCIÓN" in lines[0]
    if detail:
        width *= 2; height *= 2
    def convert(p):
        return ((p[0]-bounds.x0)/bounds.width*width - width/2,
                height/2 - (p[1]-bounds.y0)/bounds.height*height)
    shapes = []
    house_roofs = []
    other_buildings = []
    for x in drawings[4:]:
        r=x["rect"]
        if r.y0 > 545 or r.x0 > 620 or not bounds.intersects(r + (-.1,-.1,.1,.1)):
            continue
        fill, edge = rgb(x["fill"]), rgb(x["color"])
        if not fill and edge in (MAIN, OPTIONAL):
            role = "main" if edge == MAIN else "return"
        elif edge in RIVER and (fill or (x["width"] or 0)>1):
            role = "water"
        elif fill and edge in HOUSES:
            role = "building"
        elif fill and edge == (174,172,135):
            role = "field"
        elif fill and edge == (113,142,110):
            role = "tree"
        elif fill and edge in {(198,191,174),(169,159,146),(151,151,128),(152,143,117),(153,135,118)}:
            role = "rock"
        elif not fill and edge in STREETS and (x["width"] or 0)>2:
            role = "street"
        else:
            continue
        for pts in outlines(x,convert):
            if role=="building":
                (house_roofs if fill==HOUSE_FILL else other_buildings).append(pts)
            shapes.append((role, bool(fill), (x["width"] or 0)*width/bounds.width, pts))
    markers = []
    for x0,y0,x1,y1,label,*_ in page.get_text("words"):
        centre=((x0+x1)/2,(y0+y1)/2)
        if label in MARKERS and 24 < centre[0] < 617 and 98 < centre[1] < 544 and bounds.contains(centre):
            markers.append((label, convert(centre)))
    # Only the right-hand legend provides prose. A place name may span lines.
    blocks=page.get_text("blocks",clip=pymupdf.Rect(623,90,925,590))
    legend="\n".join(b[4].strip() for b in blocks if len(b)>4)
    return dict(sheet=sheet, width=width, height=height, shapes=shapes, house_roofs=house_roofs, other_buildings=other_buildings, markers=markers,
                legend=legend, lines=lines, page=page.number+1, detail=detail)


def read(root):
    path = root / PDF
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Unexpected layout atlas revision")
    pages,details={},{}
    with pymupdf.open(path) as pdf:
        for page in pdf.pages(2,len(pdf)):
            data=extract_page(page)
            if data["detail"]:
                details.setdefault(data["sheet"],[]).append(data)
            else:
                pages[data["sheet"]]=data
    if len(pages)!=80 or sorted(map(len,details.values()))!=[4,4]:
        raise ValueError("Expected 80 plans and four enlargements for each city")
    for sheet, sections in details.items():
        for section in sections:
            for label,xy in section["markers"]:
                if label in ("H","P","X","E"):
                    pages[sheet].setdefault("district_sites",[]).append((label,xy,section["page"]))
        pages[sheet]["districts"]=sections
    return pages
