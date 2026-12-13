// Material study for stationary exhibits in the native comparison room.
// The camera orbits the sculpt. Its feet remain at the fixed stage origin.
vec3 sample44(vec2 p,float index)
{
    vec2 tile=vec2(mod(index,3.),floor(index/3.));
    p+=.027*sin(8.*p.yx+1.3*sin(p*4.));
    vec2 wrap=1.-abs(mod(p,2.)-1.);
#if defined(TYPE_DEVIL) || defined(TYPE_KING)
    // Sample the existing horn, hair and skin regions of the portrait plate.
    vec2 uv=vec2(.178,.070)+wrap*vec2(.143,.15);
    if(index==8.)uv=vec2(.516,.005)+wrap*vec2(.053,.108);
    if(index==1.)uv=vec2(.210,.898)+wrap*vec2(.104,.090);
    return texture(brighttexture,uv).rgb;
#else
    return texture(brighttexture,(tile+.036+wrap*.928)/3.).rgb;
#endif
}
float contrast44(vec2 p,float index)
{
    vec3 c=sample44(p,index);
    float light=dot(c,vec3(.30,.58,.12));
    float ref=.45;
    if(index==0.)ref=.46;
    if(index==1.)ref=.34;
    if(index==2.)ref=.60;
    if(index==3.)ref=.36;
    if(index==4.)ref=.307;
    if(index==5.)ref=.305;
    if(index==6.)ref=.34;
    if(index==7.)ref=.23;
    if(index==8.)ref=.52;
#if defined(TYPE_DEVIL) || defined(TYPE_KING)
    if(index==1.)ref=.115;
    if(index==8.)ref=.38;
    if(index==6. || index==7.)ref=.36;
#endif
    return clamp((light-ref)/max(.24,ref),-.58,.68);
}
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    SetMaterialProps(material,uv);
    material.Bright=vec4(0.);
    vec3 base=material.Base.rgb;
    vec3 pos=vec3(pixelpos.x,pixelpos.z,pixelpos.y-96.)/BODY_HEIGHT;
    vec3 n=normalize(vWorldNormal.xzy);
    vec3 plane=pow(abs(n),vec3(3.0));
    plane/=max(.001,plane.x+plane.y+plane.z);
    float key=clamp(dot(n,normalize(vec3(.51,-.57,.66))),-1.,1.);
    float rim=1.-abs(dot(n,normalize(uCameraPos.xzy-pixelpos.xzy)));
    float materialId=floor(uv.x*9.);
    float tile=0.;
    float amount=.54;
    float repeat=2.4;
    float tilt=.72;
    float warm=0.;
    bool protect=materialId>=5. || materialId==3.;
#if defined(TYPE_DEVIL) || defined(TYPE_KING) || defined(TYPE_RAT)
    materialId=floor(uv.x*8.)+8.*floor(uv.y*4.);
    protect=true;
    if(materialId==0. || materialId==1. || materialId==22.)
    {
        protect=false;
        tilt=.04;
        repeat=8.7;
        tile=6.;
        amount=.21;
        warm=.0;
#ifdef TYPE_KING
        tile=7.;
        amount=.26;
#endif
    }
    if(materialId>=10. && materialId<=17.)
    {
        protect=false;
        tile=materialId==17.||materialId==12.?8.:6.;
        amount=tile==8.?.32:.34;
        tilt=.16;
        repeat=9.5;
    }
#if defined(TYPE_DEVIL) || defined(TYPE_KING)
#ifdef TYPE_KING
    vec2 center=vec2(.033,.8897);
    float column=1.;
#else
    vec2 center=vec2(.0295,.89826);
    float column=0.;
#endif
    vec2 eye=(vec2(abs(pos.y),pos.z)-center)*vec2(-1.,1.);
    if(materialId>=4. && materialId<=7.)
    {
        // Keep iris, pupil and sclera on their separate original surfaces.
        vec2 local=eye/vec2(.0061,.0040);
#ifdef STUDY48
        local.y=(local.y+.14+.27*local.x)*1.12;
#endif
        float r=length(local);
        float speck=sin(atan(local.y,local.x)*33.+r*3.);
        float edge=smoothstep(.58,1.,r);
        vec3 iris=mix(vec3(.79,.42,.10),vec3(.22,.082,.027),edge)*(.93+.09*speck-.39*local.y);
        vec3 sclera=vec3(.79,.66,.53)*(1.-.32*smoothstep(.55,1.1,length(local*vec2(.42,.94)))-.26*local.y);
        vec3 eyeColor=materialId==4.?sclera:(materialId==5.?iris:vec3(.052,.026,.018));
        float glint=1.-smoothstep(.08,.23,length(local-vec2(.28*sign(pos.y),.36)));
#ifdef STUDY48
        eyeColor*=.90-.36*smoothstep(-.20,.78,local.y);
        if(materialId==4.)eyeColor*=.86;
#endif
        material.Base.rgb=mix(eyeColor,vec3(.99,.95,.89),glint);
        return;
    }
#ifdef STUDY48
    if(materialId==3.)material.Base.rgb=min(material.Base.rgb,vec3(.31,.21,.15));
#endif
    if(materialId==2.){protect=false;tile=6.;amount=.13;repeat=10.;}
#endif
    if(materialId==23. || materialId==24.)
    {
        protect=false;tile=8.;tilt=.06;repeat=14.;amount=.89;
    }
    if(materialId==8. || materialId==9. || materialId==3.)
    {
        protect=false;tile=1.;repeat=15.;tilt=.1;amount=1.40;
    }
    if(materialId>=18. && materialId<=20.)
    {
        protect=false;tile=0.;repeat=1.95;amount=.78;
    }
#elif defined(TYPE_BULL)
    protect=max(base.r,max(base.g,base.b))<.12;
    repeat=1.7;
#elif defined(TYPE_LONG) || defined(TYPE_WOLF) || defined(TYPE_ROUGH)
    tile=1.;amount=.49;repeat=3.35;
#ifdef TYPE_ROUGH
    repeat=1.82;
#endif
#elif defined(TYPE_WOOL)
    tile=2.;amount=.96;repeat=2.7;
    if(pos.x>.43 || pos.z<.34){tile=0.;amount=.5;}
#elif defined(TYPE_PIG)
    tile=6.;amount=.34;tilt=.03;
#elif defined(TYPE_HORSE)
    protect=materialId>=3.;
    tile=materialId==2.?1.:0.;tilt=materialId==2.?.12:.72;
#elif defined(TYPE_CAIMAN)
    tile=5.;amount=.89;repeat=1.7;tilt=.05;
#elif defined(TYPE_RHEA) || defined(TYPE_PIGEON) || defined(TYPE_BIRD) || defined(TYPE_CONDOR)
    tile=3.;amount=.82;repeat=3.2;tilt=.41;
    if(pos.z>.73){repeat=6.25;amount=.50;}
    if(pos.x<-.2){tile=4.;repeat=1.28;tilt=1.4;}
#ifdef TYPE_RHEA
    if(pos.z>.61){tile=1.;amount=.39;}
#endif
#ifdef TYPE_CONDOR
    if(abs(pos.y)>.44){tile=4.;tilt=.0;repeat=1.05;protect=false;}
#endif
#endif
#ifdef IRIS_SWATCH
    // Preserve the sculpted aperture, the original iris hue and the pupil shape.
    vec2 lens=(pos.xz*BODY_HEIGHT-IRIS_BOUNDS.xy)/IRIS_BOUNDS.zw;
    float radius=length(lens);
    if(radius<1.24 && (materialId==IRIS_SWATCH || materialId==3.))
    {
        float glint=1.-smoothstep(.055,.20,length(lens-vec2(.22,.35)));
        float strand=sin(atan(lens.y,lens.x)*28.+radius*5.);
        vec3 iris=base*(1.14-.37*lens.y+.12*strand)*(1.-.65*smoothstep(.62,1.,radius));
        vec3 dark=base*.45+vec3(.014,.018,.025);
        vec3 eyeColor=materialId==3.?dark:iris;
        material.Base.rgb=mix(eyeColor,vec3(.92,.94,.97),glint);
        return;
    }
#endif
    if(protect)return;
    vec3 q=pos*repeat;
    vec2 st=vec2(.617,.251);
    mat2 turn=mat2(cos(tilt),-sin(tilt),sin(tilt),cos(tilt));
    float relief=dot(plane,vec3(contrast44(vec2(q.y,-q.z)+st,tile),
        contrast44(turn*vec2(q.x,-q.z)+st,tile),contrast44(vec2(q.y,-q.x)+st,tile)));
#if defined(TYPE_PIGEON) || defined(TYPE_BIRD)
    // Fade the feather detail under the chin to soften the change of scale.
    amount*=.40+.60*smoothstep(.0,.075,abs(pos.z-.73));
#endif
    float light=.95+key*.105+rim*rim*.055;
    vec3 color=base*light*(1.+amount*relief);
    color+=vec3(1.,.78,.56)*pow(max(0.,key),8.)*.045;
#if defined(TYPE_DEVIL) || defined(TYPE_KING)
    if(materialId<=2. && pos.z>.802 && pos.x>-.015)
    {
        // Model-space landmarks tie the face to the existing cheek and nose.
        float dy=center.y-pos.z;
        vec2 face=vec2(.505-pos.y*mix(5.78,5.34,column),.367+dy*mix(7.55,7.62,column));
        // Match the modeled brow ridge and closed mouth without a second contour.
#ifdef STUDY48
        face.y+=mix(.024,.037,column)*smoothstep(.002,.010,-dy)*(1.-smoothstep(.011,.038,-dy));
#else
        face.y+=mix(.027,.043,column)*smoothstep(.002,.011,-dy)*(1.-smoothstep(.011,.038,-dy));
#endif
        face.y+=.026*smoothstep(.028,.048,dy);
        face.x+=.08*(face.x-.505)*smoothstep(.032,.046,dy);
        float socket=length(eye/vec2(.016,.0058));
        float cheek=1.-smoothstep(.051,.063,abs(pos.y));
        float fade=smoothstep(-.015,.031,pos.x)*cheek*smoothstep(.0,.09,face.y)*(1.-smoothstep(.833,.96,face.y));
#ifdef STUDY48
        // As the jaw narrows the outer corners of the portrait contain
        // background. Blend to the sculpt's own skin before the edge.
        fade*=1.-smoothstep(.205,.292,abs(face.x-.505))*smoothstep(.57,.77,face.y);
#endif
        float lid=1.-smoothstep(.91,1.45,socket);
        vec3 skin=texture(brighttexture,vec2((column+clamp(face.x,.01,.99))*.5,clamp(face.y,.01,.99))).rgb;
        skin=mix(1.21*skin,color*.53,lid);
        color=mix(color*.91,skin,.81*fade);
    }
#else
    color=mix(color,vec3(dot(color,vec3(.30,.58,.12))),.105);
#ifdef TYPE_WOLF
    color*=vec3(.88,.9,.93);
#endif
#endif
    material.Base.rgb=clamp(color*vec3(1.+warm,1.,1.-warm*.35),0.,1.);
}
