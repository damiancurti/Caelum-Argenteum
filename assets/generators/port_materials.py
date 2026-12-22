"""Bind the approved garment weave and stable UV details to port troops and rats."""
import struct
import sys

import numpy as np
from character_mesh_frames import read_model
from generate_native_creatures import rodent
from period_mesh import SRC, emit

CHECK='--check' in sys.argv
SHADERS='shaders/caelum'
STUDY='graphics/ca_period/portstudy.png'
WEAVE='models/caelum/rig/weave46.png'
TROOPS='models/caelum/troops'
RATS='models/caelum/creatures/rat'


def rat_uv(uv,parts):
    # These sculpts store a light value in V. Recover the authored coordinates
    # for precisely the vertices used for the fur and exposed skin.
    start=0
    for part in parts:
        section=uv[start:start+len(part.uv)]
        original=part.uv
        assert np.allclose(section[:,0],original[:,0],atol=1e-6)
        assert np.array_equal(np.floor(section[:,1]*4),np.floor(original[:,1]*4))
        mat=int(original[0,0]*8)+8*int(original[0,1]*4)
        if 18<=mat<=22:section[:,1]=original[:,1]
        if mat==22:
            # Tail shares its original dye with ears and paws. Separate the two
            # halves of that tile for directional rings versus fine bare skin.
            section[:,1]=(2+(original[:,1]*4-2)*.5+(.5 if part.joint=='tail' else 0))/4
        start+=len(part.uv)


def uniform_uv(uv,points):
    # Chart the bind pose in the material's own cell. Keep the eye, glint,
    # lip and equipment coordinates unaltered and separate face from hands.
    cells=np.floor(uv*8).astype(int)
    ids=cells[:,0]+8*cells[:,1]
    for material in (0,1,3,8,9,10,11,12,13,14,15,16,17,22):
        masks=[ids==material]
        if material==0:
            z=points[:,2]
            masks=[(ids==0)&(z>130),(ids==0)&(z<=130)]
        for mask in masks:
            if not np.any(mask):continue
            p=points[mask].astype(float)
            chart=np.column_stack([p[:,1]+.32*p[:,0],-p[:,2]+.14*p[:,0]])
            chart-=chart.min(axis=0)
            chart/=np.maximum(chart.max(axis=0),1.)
            uv[mask]=(cells[mask]+.04+.92*chart)/8


def map_models():
    parts=rodent()
    names=set()
    files=sorted((SRC/TROOPS).glob('uniform*.md3'))
    files+=sorted((SRC/RATS).glob('rat*.md3'))
    files+=[SRC/RATS/'slrta.md3',SRC/'models/caelum/enemy_attacks/rat.md3']
    for src in files:
        data=bytearray(src.read_bytes())
        surfaces=read_model(bytes(data))
        assert len(surfaces)==1
        uv=surfaces[0].uv
        if src.parent.name=='troops':uniform_uv(uv,surfaces[0].positions[0])
        else:rat_uv(uv,parts)
        surface=struct.unpack_from('<I',data,100)[0]
        offset=surface+struct.unpack_from('<I',data,surface+96)[0]
        data[offset:offset+uv.nbytes]=uv.astype('<f4').tobytes()
        target=src.with_name('woven_'+src.name)
        if CHECK:assert target.read_bytes()==data,target
        else:target.write_bytes(data)
        names.add(src.name)
    registered=set()
    for binding in ('port_troops','painted_figures','native_creatures','enemy_attacks'):
        p=SRC/'caelum/data'/(binding+'.modeldef')
        b=p.read_bytes()
        for name in sorted(names):
            old=f'"{name}"'.encode()
            new=f'"woven_{name}"'.encode()
            if old in b:b=b.replace(old,new)
            if new in b:registered.add(name)
        if CHECK:assert p.read_bytes()==b,p
        else:p.write_bytes(b)
    assert registered==names
    print(len(names),'UV layouts. Original poses and triangles retained.')


def uniform():
    # Reuse the tested shirt and leather response on the upper half of the
    # combined port atlas. The lower half holds weapon and shield materials.
    text=(SRC/SHADERS/'cloth_shirt.fp').read_text(encoding='utf8')
    text=text.replace('#define SHIRT 1','#define UNIFORM 1').replace('ROWS 4.0','ROWS 8.0')
    text=text.replace('brighttexture','weaveTex').replace('1.65*gather*folds','1.02*gather*folds')
    assert text.count('if (id<10. || id>16.)')==1
    return text.replace('if (id<10. || id>16.)',"""if(uv.y>=.5)
    {
        // Preserve the equipment atlas and its emblems. Fine surface detail
        // follows its existing UVs without making blue paint reflective.
        SetMaterialProps(material,uv);
        vec3 color=material.Base.rgb;
        vec2 g=vec2(fract(uv.x*3.),uv.y*2.-1.);
        bool paint=(color.b>color.r*1.24 || color.r>color.g*1.65);
        bool brass=!paint && color.r>color.b*1.47 && color.r>.48;
        bool timber=!paint && !brass && color.r>color.b*1.18;
        float swatch=paint?13.:(brass?12.:(timber?9.:15.));
        float mean=paint?.19:(brass?.45:(timber?.26:.505));
        vec2 mirror=1.-abs(mod(g*vec2(4.5,5.4),2.)-1.);
        vec3 patina=texture(hardwareTex,(vec2(mod(swatch,4.),floor(swatch/4.))+.04+.92*mirror)/4.).rgb;
        float roughness=clamp(dot(patina,vec3(.3,.58,.12))/mean,.48,1.55);
        vec3 normal=normalize(vWorldNormal.xzy);
        float diffuse=clamp(.96+dot(normal,vec3(.11,-.17,.18)),.69,1.18);
        float spec=pow(max(0.,dot(normal,normalize(vec3(.74,-.25,.64)))),16.);
        material.Base.rgb=clamp(color*roughness*diffuse+spec*((paint||timber)?.012:.14),0.,1.);
        return;
    }
    if (id==0. || id==1. || id==2. || id==3. || id==8. || id==9. || id==17. || id==22.)
    {
        vec2 local=clamp((uv*grid-cell-.035)/.93,0.,1.);
        bool hair=(id==3. || id==8. || id==9.);
        bool brass=id==17.;
        float swatch=brass?2.:(hair?1.:0.);
        vec2 repeatUV=local*(hair?vec2(3.,1.):vec2(3.5,2.3));
        repeatUV+=.016*sin(6.1*repeatUV.yx);
        vec2 wrap=1.-abs(mod(repeatUV,2.)-1.);
        vec3 detail=texture(studyTex,(vec2(swatch,0.)+.033+.934*wrap)/3.).rgb;
        vec3 meanColor=brass?vec3(.497,.362,.167):(hair?vec3(.187,.105,.071):vec3(.68,.454,.329));
        float grain=dot(detail-meanColor,vec3(.3,.58,.12));
        vec3 normal=normalize(vWorldNormal.xzy);
        float diffuse=clamp(.59+dot(normal,vec3(.24,-.34,.46)),.08,.99);
        SetMaterialProps(material,(cell+vec2(.5,.12))/grid);
        material.Bright=vec4(0.);
        float k=hair?3.2:(brass?1.55:1.38);
        vec3 dyed=material.Base.rgb*clamp(1.+k*grain,.49,1.64);
        float shine=pow(max(0.,dot(normal,normalize(vec3(.72,-.42,.56)))),14.);
        material.Base.rgb=clamp(dyed*(.53+.64*diffuse)+shine*(brass?.20:(hair?.029:.009)),0.,1.);
        return;
    }
    if (id<10. || id>16.)""")


def main():
    map_models()
    folders=[(TROOPS,sorted(p.name for p in (SRC/TROOPS).glob('uniform*.png'))),
             (RATS,sorted(p.name for p in (SRC/RATS).glob('*.png')))]
    assert all((SRC/p).is_file() for p in (STUDY,WEAVE))
    lines=['// #1107. Fibras, piel y pelaje sobre las coordenadas de cada modelo.']
    for folder,names in folders:
        assert names
        for name in names:
            lines.extend([f'material texture "{folder}/{name}"','{',
                          f'    texture studyTex "{STUDY}"'])
            if folder==TROOPS:
                lines.extend([f'    texture weaveTex "{WEAVE}"',
                              '    texture hardwareTex "graphics/ca_period/surfaces.png"'])
            shader='port_uniform' if folder==TROOPS else 'rat_fur'
            lines.extend([f'    shader "{SHADERS}/{shader}.fp"','}'])
        print(folder,len(names),'skins')
    emit('caelum/data/port_materials.gldefs','\n'.join(lines)+'\n',CHECK)
    emit(SHADERS+'/port_uniform.fp',uniform(),CHECK)


if __name__=='__main__':
    main()
