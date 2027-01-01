// La textura se ancla en las UV del modelo durante cada gesto.
// La iluminación conserva el tinte de la región y el brillo de los ojos.
float tile1180(vec2 uv,vec2 cell,int library,float mean)
{
    vec2 uv2=1.-abs(mod(uv,2.)-1.);
    vec2 s=cell+.047+.906*uv2;
    vec3 patchColor;
    if(library==0)patchColor=texture(study1180,s/3.).rgb;
    else if(library==1)patchColor=texture(cloth1180,s/3.).rgb;
    else patchColor=texture(gear1180,s/vec2(3.,2.)).rgb;
    float k=dot(patchColor,vec3(.30,.58,.12))/mean-1.;
    float footprint=max(length(dFdx(uv)),length(dFdy(uv)));
    return clamp(k,-.58,.72)*(1.-.78*smoothstep(.024,.16,footprint));
}

void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    SetMaterialProps(material,uv);
    vec3 base=material.Base.rgb;
    vec3 n=normalize(vWorldNormal.xyz);
    vec3 v=normalize(uCameraPos.xyz-pixelpos.xyz);
    if(dot(n,v)<0.)n=-n;
    vec3 key=normalize(vec3(-.39,.83,.44));
    vec3 refl=reflect(-v,n);
    float edge=pow(max(0.,1.-dot(n,v)),3.);
    float spec=pow(max(0.,dot(key,refl)),16.);
    float depth=.75+.31*dot(n,key)+.12*max(0.,dot(n,v));
    float luminosity=dot(base,vec3(.3,.58,.12));
    vec2 p=uv*vec2(13.,9.);
    float grain=0.,gloss=.04,wrap=.07;
    vec3 tone=vec3(.98,.83,.68);
#if FORM == 0
    // Las costuras tienen un relieve menor que el del paño.
    float folds=tile1180(p*.48,vec2(1.,2.),1,.708);
    float weave=tile1180(p*vec2(2.8,2.1),vec2(2.,0.),1,.101);
    float trim=tile1180(p,vec2(0.,1.),2,.30);
    float brown=smoothstep(.04,.19,base.r-base.b)*(1.-smoothstep(.28,.54,luminosity));
    grain=mix(.47*weave+.46*folds,trim*.80,brown);
    gloss=.021+.059*brown;
#elif FORM == 1
    grain=.58*tile1180(p*.66,vec2(0.),0,.506);
    depth=mix(depth,1.,.45);
    wrap=.041;
#elif FORM == 2
    // Los mechones se peinan siguiendo el corte de cada isla.
    p.x+=.055*sin(p.y*5.);
    grain=.62*tile1180(p*vec2(1.48,.46),vec2(1.,0.),0,.127);
    gloss=.066;
    wrap=.095;
#elif FORM == 3
    // Escamas imbricadas, anchas en la base y estrechas en la punta.
    vec2 q=p*vec2(3.,3.6);
    q.x+=.5*mod(floor(q.y),2.);
    vec2 a=fract(q)-.5;
    float arc=a.y+.88*a.x*a.x;
    float line=1.-smoothstep(.018,.103,abs(arc-.24));
    float fade=1.-smoothstep(.13,.53,max(length(dFdx(q)),length(dFdy(q))));
    float hide=tile1180(p,vec2(0.,1.),2,.30);
    float scales=1.-smoothstep(.34,.60,luminosity);
    grain=.48*hide+scales*fade*(.065-.19*line-.11*arc);
    tone=vec3(.76,.94,1.);
    gloss=.195;
#elif FORM == 4
    // Nervaduras de pluma y barbas oblicuas.
    float axis=fract(p.x*1.64)-.5;
    p.y-=abs(axis)*.64;
    grain=.55*tile1180(p*vec2(.63,1.64),vec2(1.,0.),0,.127);
    grain+=.12*(1.-smoothstep(.01,.048,abs(axis)));
    gloss=.092;
#elif FORM == 5
    vec2 delta=fract(uv*2.)-.5;
    p+=.063*sin(p.yx*3.);
    grain=.87*tile1180(p*.73,vec2(0.,1.),2,.30)+.055*sin(length(delta)*116.);
    gloss=.24;
    tone=vec3(.70,.85,.97);
#elif FORM == 6
    float stripe=tile1180(p*vec2(.74,1.75),vec2(0.,0.),2,.395);
    float sky=exp(-24.*pow(abs(refl.y+.14*refl.x-.42),2.));
    grain=.95*stripe;
    gloss=.31;
    wrap=.13;
    tone=mix(vec3(.8,.89,1.),vec3(1.,.75,.42),smoothstep(.05,.26,base.r-base.b));
    base+=tone*.16*sky;
#elif FORM == 7
    grain=tile1180(p*vec2(1.47,.32),vec2(2.,0.),2,.281);
    gloss=.018;
#elif FORM == 8
    grain=.68*tile1180(p,vec2(1.,2.),1,.708);
    tone=vec3(.63,.83,1.);
    wrap=.17;
    gloss=.085;
#else
    grain=.70*tile1180(p,vec2(0.,1.),2,.30);
    gloss=.12;
#endif
    vec3 color=base*clamp(depth+grain,.32,1.68);
    color+=tone*(gloss*spec+wrap*edge)*(.47+.53*luminosity);
    material.Base.rgb=clamp(color,0.,1.);
}
