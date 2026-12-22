"""Use the original painted shop sign strips without altering actor offsets."""
from period_mesh import emit, ROOT
from PIL import Image
import json
import sys

LABELS=json.loads((ROOT/"assets/map06_port/HOUSE_HUBS.json").read_bytes())["sign_labels"]


def definitions():
    for index,label in enumerate(LABELS):
        page,row=divmod(index,4)
        source=f'graphics/ca_period/signs_{chr(97+page)}.png'
        with Image.open(ROOT/'src'/source) as art:
            assert art.height==art.width
            width=art.width
        top=round(row*width/4)+1
        height=round((row+1)*width/4)-top-1
        yield (f'// {label}\nSprite CSSG{chr(65+index)}0, {width}, {height} {{ '
               f'XScale {width/1024:.8f} YScale {height/256:.8f} Offset {width//2},{height} '
               f'Patch "{source}",0,{-top} }}')


if __name__=='__main__':
    assert len(LABELS)==8
    emit('caelum/data/shop_signs.textures','\n'.join(definitions())+'\n','--check' in sys.argv)
