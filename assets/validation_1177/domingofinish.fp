// Surface library for the isolated Domingo model. The original horizontal
// ramp retains the portrait shading. Physical grain lives in model space.
float fieldSample(vec2 uv, int sheet, vec2 cell, vec2 grid)
{
    vec2 local=1.-abs(mod(uv,2.)-1.);
    vec2 coord=(cell+.043+.914*local)/grid;
    vec3 detail;
    if(sheet==0) detail=texture(periodTex,coord).rgb;
    else if(sheet==1) detail=texture(weaveTex,coord).rgb;
    else if(sheet==2) detail=texture(equipmentTex,coord).rgb;
    else detail=texture(fittingsTex,coord).rgb;
    return dot(detail,vec3(.30,.58,.12));
}
float fibre(vec3 p,vec3 weight,int sheet,vec2 cell,vec2 grid)
{
    return dot(weight,vec3(fieldSample(p.zy,sheet,cell,grid),
                           fieldSample(p.xz,sheet,cell,grid),
                           fieldSample(p.xy,sheet,cell,grid)));
}
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    int row=int(floor(uv.y*ROWCOUNT));
    SetMaterialProps(material,uv);
    material.Bright=vec4(0.);
    int sheet=-1;
    vec2 cell=vec2(0.);
    vec2 grid=vec2(1.);
    float mean=1., span=20., strength=1.;
    int kind=-1;
    ROWSCHEDULE
    if(sheet<0)return;
    vec3 n=normalize(vWorldNormal.xyz);
    vec3 v=normalize(uCameraPos.xyz-pixelpos.xyz);
    if(dot(n,v)<0.)n=-n;
    vec3 p=(inverse(ModelMatrix)*vec4(pixelpos.xyz,1.)).xzy;
    vec3 w=abs(normalize(transpose(mat3(ModelMatrix))*n)).xzy;
    w*=w;w*=w;
    w/=max(.0001,w.x+w.y+w.z);
    vec3 q=p/span+vec3(.731,.323,.411);
    if(kind==1)q.z*=.67;
    q+=sin(q.yzx*5.)*.037;
    float grain=clamp(fibre(q,w,sheet,cell,grid)/mean-1.,-.61,.8);
    vec3 base=material.Base.rgb;
    vec3 key=normalize(vec3(.74,.67,-.31));
    float light=dot(key,n);
    float edge=1.-clamp(dot(n,v),0.,1.);
    float rim=edge*edge*edge;
    vec3 r=reflect(-v,n);
    float shine=pow(max(dot(key,r),0.),10.);
    vec3 color=base;
    if(kind==2 || kind==3)
    {
        // Sky and horizon rolls, with a softer, warm falloff for brass.
        vec3 tint=texture(tex,vec2(.267,uv.y)).rgb;
        float horizon=.5+.5*tanh(5.5*r.y);
        float window=exp(-18.*pow(abs(r.y-.41+dot(r.xz,vec2(.22,-.31))),2.));
        float bounce=exp(-36.*pow(abs(r.y+.17),2.));
        float wear=grain*strength;
        float reflectivity=(kind==3?.82:1.)*(sheet==2 && cell.x==1.?.51:1.);
        vec3 sky=kind==3?vec3(1.,.77,.41):vec3(.83,.91,1.);
        color=tint*clamp(.46+.29*light+.25*horizon+wear,.16,1.48);
        color+=sky*(.11*rim+.26*window+.27*shine+.07*bounce)*reflectivity*clamp(1.-wear,.32,1.7);
        color+=vec3(.050,.032,.021)*(1.-horizon);
    }
    else if(kind==5)
    {
        float folds=clamp(fibre(q*.41+.44,w,1,vec2(1.,2.),vec2(3.))/.708-1.,-.38,.47);
        color=base*clamp(.92+strength*grain+.61*folds+.055*light,.35,1.85);
        color+=vec3(.97,.81,.62)*(.023*rim+.024*shine);
    }
    else if(kind==0)
    {
        color=base*clamp(.91+.12*light+grain*strength,.68,1.27)+vec3(.97,.73,.48)*.044*shine;
    }
    else if(kind==1)
    {
        float band=exp(-15.*pow(abs(r.y-.44),2.));
        color=base*clamp(.86+grain*strength+.21*light,.42,1.65);
        color+=vec3(.87,.79,.72)*(.055*band+.036*rim+.046*shine)*max(.36,1.+grain);
    }
    else
    {
        float gloss=kind==4?.085:.052;
        color=base*clamp(1.+grain*strength,.42,1.72);
        color+=vec3(.94,.83,.71)*gloss*(shine+rim+.12)*max(.35,1.+grain);
    }
    material.Base.rgb=clamp(color,0.,1.);
}
