#define WAISTCOAT 1
#define ROWS 4.0
// #1046. Garment coordinates live in the MD3 rest pose across every frame.
// Preserve the base dye and use the sampled strands as a luminance variation.
float thread46(vec2 p,float tile,float mean)
{
    vec2 patchId=vec2(mod(tile,3.),floor(tile/3.));
    vec2 uv=1.-abs(mod(p,2.)-1.);
    vec3 swatch=texture(weaveTex,(patchId+.038+.924*uv)/3.).rgb;
    return clamp(dot(swatch,vec3(.30,.58,.12))/mean-1.,-.66,.76);
}
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    ivec2 atlas=textureSize(tex,0);
    vec2 grid=vec2(8.,atlas.x<2*atlas.y?8.:ROWS);
    vec2 cell=floor(uv*grid);
    float id=cell.x+8.*cell.y;
    // #1121. Brass, steel, skin and horn use separate samples.
    if (id==18. || id==17. || id==30. || id==23. || id==24. || id==0. || id==1. || id==2. || id==22. || id==3. || id==8. || id==9.)
    {
        vec2 local=clamp((uv*grid-cell-.035)/.93,0.,1.);
        bool hair=id==3.||id==8.||id==9.;
        bool horn=id==23.||id==24.;
        bool metal=id==17.||id==30.;
        vec2 repeatUV=local*(hair?vec2(2.,1.):(horn?vec2(4.,7.):vec2(3.5,2.3)));
        repeatUV+=.009*sin(6.1*repeatUV.yx);
        vec2 wrap=1.-abs(mod(repeatUV,2.)-1.);
        float sampleId=hair?1.:(metal?2.:0.);
        vec3 detail=texture(studyTex,(vec2(sampleId,0.)+.033+.934*wrap)/3.).rgb;
        vec3 meanColor=metal?vec3(.497,.362,.167):(hair?vec3(.187,.105,.071):vec3(.68,.454,.329));
        float grain=dot(detail-meanColor,vec3(.3,.58,.12));
        if(id==18.){
            vec3 fur=texture(studyTex,(vec2(0.,1.)+.04+.92*wrap)/3.).rgb;
            grain=(dot(fur,vec3(.3,.58,.12))-.277)*1.4;
        }
        if(metal || horn){
            vec2 t=id==17.?vec2(0.,3.):(horn?vec2(1.,2.):vec2(3.,3.));
            vec3 finish=texture(hardwareTex,(t+.04+.92*wrap)/4.).rgb;
            grain=dot(finish,vec3(.3,.58,.12))-(id==17.?.45:(horn?.26:.505));
        }
        vec3 normal=normalize(vWorldNormal.xzy);
        float diffuse=clamp(.62+dot(normal,vec3(.24,-.34,.46)),.12,.99);
        SetMaterialProps(material,(cell+vec2(.5,.25))/grid);
        material.Bright=vec4(0.);
        vec3 dyed=material.Base.rgb*clamp(1.+(hair?3.2:1.65)*grain,.53,1.59);
        if(metal)dyed*=id==30.?.74:.89;
        float shine=pow(max(0.,dot(normal,normalize(vec3(.72,-.42,.56)))),14.);
        material.Base.rgb=clamp(dyed*(.56+.63*diffuse)+shine*(metal?.10:(horn?.055:.012)),0.,1.);
        return;
    }
    if (id<10. || id>16.)
    {
        SetMaterialProps(material,uv);
        material.Bright=vec4(0.);
        return;
    }
    vec2 yarn=(uv*grid-cell-vec2(.035,.04))/vec2(.93,.92);
    vec3 n=normalize(vWorldNormal.xzy);
    float light=clamp(.52+dot(n,vec3(.24,-.34,.49)),.045,.96);
    // The painted ramp contains a highlight stripe that used to zigzag
    // over bent sleeves. Use its dye sample and light the woven fabric once.
    vec2 baseUV=(cell+vec2(.5,.125))/grid;
    SetMaterialProps(material,baseUV);
    material.Bright=vec4(0.);
    vec3 dye=material.Base.rgb*(.46+.67*light);
    float tile=0.;
    float mean=.657;
    float amount=1.04;
    float gather=1.18;
    float sheen=.04;
    vec2 scale=vec2(8.,8.8);
#if defined(MANTLE) || defined(UNIFORM)
    tile=2.;mean=.101;amount=.60;gather=1.0;
#ifdef MANTLE
    scale=vec2(7.4,8.2);
#endif
#elif defined(RUSTIC)
    tile=6.;mean=.467;amount=.93;gather=1.3;
#endif
    if(id==11.){tile=4.;mean=.192;amount=.64;gather=.86;}
    if(id==12.){tile=0.;mean=.657;amount=1.1;gather=.82;}
#if defined(MANTLE)
    if(id==12.){tile=5.;mean=.37;amount=.64;gather=.35;sheen=.15;}
#endif
    if(id==13.){tile=3.;mean=.156;amount=.68;gather=1.1;sheen=.09;}
    if(id==14.){tile=4.;mean=.192;amount=.54;gather=1.32;scale=vec2(7.,7.6);}
    if(id==15. || id==16.)
    {
        tile=8.;mean=.176;amount=.80;gather=.35;sheen=.09;scale=vec2(6.,6.5);
#ifdef WAISTCOAT
        tile=1.;mean=.147;amount=.58;gather=.55;scale=vec2(6.8,7.2);
#endif
    }
    vec2 p=vec2(yarn.x,1.-yarn.y);
    vec2 drape=p*vec2(3.0,2.1);
    drape.x+=.032*sin(25.*p.y+10.*p.x);
    float folds=thread46(drape+vec2(.37,.62),7.,.708);
    vec2 weave=p*scale+vec2(.24,.18);
    weave+=.008*sin(weave.yx*12.);
    float grain=thread46(weave,tile,mean);
    // Reduce local contrast when one fragment spans multiple individual threads.
    float coverage=max(length(dFdx(weave)),length(dFdy(weave)));
    grain*=1.-.48*smoothstep(.007,.025,coverage);
    float rim=pow(max(0.,dot(n,normalize(vec3(.77,-.44,.47)))),12.);
    vec3 color=dye*clamp(1.+.56*amount*grain+0.97*gather*folds,.36,1.66);
    color+=vec3(.94,.82,.64)*sheen*rim*(.64+grain);
    material.Base.rgb=clamp(color,0.,1.);
}
