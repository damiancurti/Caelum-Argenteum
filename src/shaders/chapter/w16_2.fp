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
    if(row==0){ base=vec3(0.70588,0.48627,0.34510); sheet=0; cell=vec2(0.,0.); grid=vec2(3.,3.); mean=0.506; span=10.0; strength=0.45; kind=0; }
    else if(row==1){ base=vec3(0.52157,0.26275,0.19608); sheet=0; cell=vec2(0.,0.); grid=vec2(3.,3.); mean=0.506; span=10.0; strength=0.45; kind=0; }
    else if(row==2){ base=vec3(0.27843,0.18824,0.13725); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==3){ base=vec3(0.27843,0.18824,0.13725); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==4){ base=vec3(0.09804,0.07451,0.07843); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==5){ base=vec3(0.46275,0.33333,0.26275); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==6){ base=vec3(0.41176,0.20392,0.08235); }
    else if(row==7){ base=vec3(0.72157,0.62353,0.52941); }
    else if(row==8){ base=vec3(0.06275,0.05490,0.04706); }
    else if(row==9){ base=vec3(0.13333,0.10980,0.12549); sheet=1; cell=vec2(0.,1.); grid=vec2(3.,3.); mean=0.156; span=16.0; strength=0.62; kind=5; }
    else if(row==10){ base=vec3(0.25098,0.15294,0.11765); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==11){ base=vec3(0.61176,0.42745,0.25098); sheet=1; cell=vec2(2.,1.); grid=vec2(3.,3.); mean=0.37; span=7.0; strength=0.76; kind=4; }
    else if(row==12){ base=vec3(0.69020,0.54118,0.29804); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==13){ base=vec3(0.18824,0.14510,0.15294); sheet=1; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.101; span=18.0; strength=0.66; kind=5; }
    else if(row==14){ base=vec3(0.89412,0.82745,0.70980); sheet=1; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.101; span=18.0; strength=0.66; kind=5; }
    else if(row==15){ base=vec3(0.62353,0.52157,0.42353); sheet=1; cell=vec2(2.,1.); grid=vec2(3.,3.); mean=0.37; span=7.0; strength=0.76; kind=4; }
    else if(row==16){ base=vec3(0.31765,0.21569,0.17255); sheet=1; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.101; span=18.0; strength=0.66; kind=5; }
    else if(row==17){ base=vec3(0.70588,0.48627,0.34510); sheet=0; cell=vec2(1.,0.); grid=vec2(3.,3.); mean=0.127; span=11.0; strength=0.58; kind=1; }
    else if(row==18){ base=vec3(0.55294,0.13333,0.13725); sheet=1; cell=vec2(0.,1.); grid=vec2(3.,3.); mean=0.156; span=16.0; strength=0.62; kind=5; }
    else if(row==19){ base=vec3(0.30196,0.27451,0.22353); sheet=1; cell=vec2(1.,1.); grid=vec2(3.,3.); mean=0.192; span=16.0; strength=0.89; kind=5; }
    else if(row==20){ base=vec3(0.69804,0.70588,0.71373); sheet=2; cell=vec2(0.,0.); grid=vec2(3.,2.); mean=0.395; span=30.0; strength=1.28; kind=2; }
    else if(row==21){ base=vec3(0.64706,0.46667,0.31373); sheet=1; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.101; span=18.0; strength=0.66; kind=5; }
    else if(row==22){ base=vec3(0.09020,0.07059,0.10196); }
    else if(row==23){ base=vec3(0.45098,0.25490,0.14510); sheet=2; cell=vec2(2.,0.); grid=vec2(3.,2.); mean=0.281; span=22.0; strength=0.99; kind=7; }
    else if(row==24){ base=vec3(0.80000,0.58039,0.27451); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==25){ base=vec3(0.22353,0.26275,0.31373); sheet=2; cell=vec2(1.,0.); grid=vec2(3.,2.); mean=0.228; span=23.0; strength=0.93; kind=2; }
    else if(row==26){ base=vec3(1.00000,0.88235,0.60784); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==27){ base=vec3(0.70588,0.23922,0.16078); sheet=0; cell=vec2(2.,0.); grid=vec2(3.,3.); mean=0.38; span=12.0; strength=0.74; kind=3; }
    else if(row==28){ base=vec3(0.26667,0.30980,0.38431); sheet=2; cell=vec2(0.,0.); grid=vec2(3.,2.); mean=0.395; span=30.0; strength=1.28; kind=2; }
    else if(row==29){ base=vec3(0.59608,0.33333,0.19216); sheet=2; cell=vec2(2.,0.); grid=vec2(3.,2.); mean=0.281; span=22.0; strength=0.99; kind=7; }
    else if(row==30){ base=vec3(0.89412,0.90980,0.92157); sheet=2; cell=vec2(0.,0.); grid=vec2(3.,2.); mean=0.395; span=31.0; strength=0.74; kind=2; }
    else if(row==31){ base=vec3(0.14902,0.21176,0.34902); sheet=2; cell=vec2(1.,0.); grid=vec2(3.,2.); mean=0.228; span=23.0; strength=0.93; kind=2; }
    else if(row==32){ base=vec3(0.69412,0.58824,0.41961); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==33){ base=vec3(0.20000,0.13725,0.14510); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==34){ base=vec3(0.74902,0.52157,0.31373); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==35){ base=vec3(0.37647,0.23529,0.17647); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
    else if(row==36){ base=vec3(0.34510,0.18039,0.13725); sheet=2; cell=vec2(0.,1.); grid=vec2(3.,2.); mean=0.3; span=19.0; strength=1.1; kind=6; }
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
