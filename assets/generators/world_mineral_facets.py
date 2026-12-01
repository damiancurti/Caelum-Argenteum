"""Paint directional facet atlases for small, unmounted geological specimens."""
from io import BytesIO
from functools import lru_cache

import numpy as np
from PIL import Image

# The five stops include the dark reflected planes and the brightest edge.
PALETTES = {
    "ruby": [(24,5,17),(84,5,32),(183,12,49),(247,48,77),(255,213,204)],
    "sapphire": [(8,14,42),(15,39,103),(34,89,176),(81,153,239),(223,244,255)],
    "emerald": [(5,27,23),(7,70,48),(19,134,83),(78,202,140),(218,255,225)],
    "topaz": [(46,19,7),(119,50,8),(204,117,22),(249,189,50),(255,248,196)],
    "opal": [(26,45,64),(75,110,117),(150,181,159),(206,211,171),(251,245,227)],
    "coal": [(10,12,13),(23,27,28),(43,47,46),(65,76,79),(119,130,126)],
    "copper": [(44,21,17),(97,45,28),(177,87,48),(227,139,85),(255,227,180)],
    "tin": [(29,37,42),(72,81,82),(127,141,137),(175,191,185),(238,243,225)],
    "iron": [(29,25,29),(61,43,36),(117,73,49),(161,122,88),(211,195,165)],
    "silver": [(21,28,35),(61,74,84),(119,140,150),(185,198,205),(253,252,247)],
    "gold": [(43,29,10),(114,76,12),(189,133,22),(243,191,57),(255,244,185)],
    "saltpeter": [(55,56,55),(114,120,115),(164,173,162),(205,210,189),(247,247,229)],
    "sulfur": [(61,47,12),(124,103,18),(197,169,37),(244,222,72),(255,251,182)],
    "host": [(30,28,29),(51,51,52),(77,76,72),(97,96,92),(130,128,119)],
}

COLUMNS=16
ROWS=4
CELL=24


@lru_cache(maxsize=None)
def paint(material):
    """Each cell corresponds to one lighting direction and one internal reflection."""
    values=np.arange(CELL,dtype=float)/(CELL-1)
    x,y=np.meshgrid(values,values)
    ramp=np.array(PALETTES[material],dtype=float)
    canvas=np.empty((CELL*ROWS,CELL*COLUMNS,3),dtype=np.uint8)
    gem=material in {"ruby","sapphire","emerald","topaz","opal"}
    for row in range(ROWS):
        for col in range(COLUMNS):
            light=.025+.9*col/(COLUMNS-1)
            gradient=(x-.40)*(.11 if gem else .075)+(y-.38)*-.085
            # A cut stone transmits light through a second internal plane.
            # Metal catches a narrow reflected streak across its broad planes.
            axis=x*.45+y
            reflected=(axis>.58+.08*row)*(.070 if gem else .018)
            edge=np.maximum(np.maximum(.075-x,.073-y),.105-np.abs(x+y-1))/.105
            edge=np.clip(edge,0,1)*(.085 if gem else .052)
            if material=="host":
                grain=np.sin(x*21+y*17+row)*np.sin(y*31-x*11)*.016
                reflected=0.;edge*=.42
            else:
                grain=np.sin(x*15+y*25+row)*.004
            brightness=np.clip(light+gradient+reflected+edge+grain,0,1)
            rgb=np.stack([np.interp(brightness,[0,.22,.50,.76,1],ramp[:,k]) for k in range(3)],axis=-1)
            canvas[row*CELL:(row+1)*CELL,col*CELL:(col+1)*CELL]=np.rint(rgb).astype(np.uint8)
    out=BytesIO()
    Image.fromarray(canvas).save(out,format="PNG",compress_level=9)
    return out.getvalue()


def face_uv(points,number,material):
    """Three independent UVs allow neighboring facets to meet with a sharp light break."""
    a,b,c=points
    normal=np.cross(b-a,c-a)
    normal/=max(np.linalg.norm(normal),1.e-8)
    # The signed Z and X terms retain recognizable planes on the front and sides.
    key=np.dot(normal,[-.62,-.42,.65])
    rim=np.dot(normal,[.75,.16,.64])
    phase=((number*37+19)%101)/100
    strength=.34+.42*key+.20*max(rim,0)**5+.11*phase
    if material!="host":
        strength+=.24*max(0,(phase-.63)/.37)*(.35+abs(normal[2])*.65)
        if phase<.16:strength-=.17
    column=int(np.clip(round(strength*(COLUMNS-1)),0,COLUMNS-1))
    row=(number*7+3)%ROWS
    corners=np.array([[.03,.03],[.97,.03],[.03,.97]])
    return ((corners+[column,row])/[COLUMNS,ROWS]).tolist()
