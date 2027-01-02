// Projection in the bind pose keeps grain attached to the moving mesh.
float swatch(vec2 p,int sheet,vec2 cell,vec2 grid)
{
    vec2 uv=(cell+.043+.914*(1.-abs(mod(p,2.)-1.)))/grid;
    vec3 sampleColor;
    if(sheet==0)sampleColor=texture(periodTex,uv).rgb;
    else if(sheet==1)sampleColor=texture(weaveTex,uv).rgb;
    else if(sheet==2)sampleColor=texture(equipmentTex,uv).rgb;
    else sampleColor=texture(fittingsTex,uv).rgb;
    return dot(sampleColor,vec3(.30,.58,.12));
}
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    int row=int(floor(uv.x*8.))+8*int(floor(uv.y*8.));
    SetMaterialProps(material,uv);
    material.Bright=vec4(0.);
    vec3 base=vec3(.31);
    int sheet=-1,kind=-1;
    vec2 cell=vec2(0.),grid=vec2(1.);
    float mean=1.,span=20.,strength=1.,glow=0.;
    if(row==0){ base=vec3(0.69412,0.47843,0.23922); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==1){ base=vec3(0.90588,0.70588,0.39216); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==2){ base=vec3(0.75686,0.57255,0.33333); sheet=1; cell=vec2(2.,1.); grid=vec2(3.,3.); mean=0.37; span=7.0; strength=0.76; kind=4; }
    else if(row==3){ base=vec3(0.25882,0.14118,0.10980); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==4){ base=vec3(0.45882,0.25098,0.16471); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==5){ base=vec3(0.10196,0.07059,0.07843); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==6){ base=vec3(0.15294,0.09804,0.12941); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==7){ base=vec3(0.28235,0.14510,0.15294); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==8){ base=vec3(0.32157,0.17255,0.16471); sheet=0; cell=vec2(0.,0.); grid=vec2(3.,3.); mean=0.506; span=10.0; strength=0.45; kind=0; }
    else if(row==9){ base=vec3(0.27451,0.09020,0.11373); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==10){ base=vec3(0.19608,0.12941,0.14902); sheet=0; cell=vec2(0.,0.); grid=vec2(3.,3.); mean=0.506; span=10.0; strength=0.45; kind=0; }
    else if(row==11){ base=vec3(0.34902,0.26275,0.26667); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==12){ base=vec3(0.14902,0.10588,0.12941); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==13){ base=vec3(0.18824,0.14902,0.19216); sheet=2; cell=vec2(0.,0.); grid=vec2(3.,2.); mean=0.395; span=30.0; strength=1.28; kind=2; }
    else if(row==14){ base=vec3(0.58431,0.31765,0.20784); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==15){ base=vec3(0.88627,0.55686,0.27451); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==16){ base=vec3(0.98039,0.16078,0.01176); glow=1.; }
    else if(row==17){ base=vec3(1.00000,0.73725,0.24706); glow=1.; }
    else if(row==18){ base=vec3(0.05098,0.02745,0.03529); }
    vec3 n=normalize(vWorldNormal.xyz);
    vec3 v=normalize(uCameraPos.xyz-pixelpos.xyz);
    if(dot(n,v)<0.)n=-n;
    vec3 key=normalize(vec3(.74,.67,-.31));
    float light=dot(key,n);
    float rim=pow(clamp(1.-dot(n,v),0.,1.),3.);
    vec3 r=reflect(-v,n);
    float shine=pow(max(dot(key,r),0.),12.);
    vec2 q=fract(uv*8.)*360./span;
    if(kind==1)q.y*=.67;
    float grain=0.;
    if(sheet>=0)grain=clamp(swatch(q,sheet,cell,grid)/mean-1.,-.61,.80)*strength;
    vec3 color=base*clamp(.67+.33*light+.10*n.y+.71*grain,.35,1.37);
    if(kind==2 || kind==3)
    {
        float horizon=.5+.5*tanh(5.5*r.y);
        float window=exp(-18.*pow(abs(r.y-.41+dot(r.xz,vec2(.22,-.31))),2.));
        vec3 sky=kind==3?vec3(1.,.77,.41):vec3(.83,.91,1.);
        color=base*clamp(.43+.33*light+.32*horizon+grain,.16,1.48);
        color+=sky*(.12*rim+.31*window+.33*shine)*clamp(1.-grain,.32,1.7);
        color+=vec3(.050,.032,.021)*(1.-horizon);
    }
    else
    {
        if(kind==0)color=base*clamp(.73+.32*light+.4*grain,.42,1.17);
        if(kind==1)color+=vec3(.87,.79,.72)*.052*exp(-15.*pow(abs(r.y-.44),2.));
        color+=vec3(.97,.81,.62)*((kind==6?.088:.037)*shine+.052*rim);
    }
    material.Base.rgb=clamp(mix(color,base*1.5,glow),0.,1.);
    material.Bright.rgb=base*glow;
}
