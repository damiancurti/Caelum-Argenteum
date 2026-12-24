// #1121. Coordenadas de la cabeza en reposo, sin depender del mapa ni de la cámara.
void SetupMaterial(inout Material material)
{
    vec2 cell=floor(vTexCoord.st*vec2(8.,4.));
    float id=cell.x+8.*cell.y;
    vec2 bind=(fract(vTexCoord.st*vec2(8.,4.))-.04)/.92;
    vec2 yz=bind*vec2(.32,.34)+vec2(-.16,.70);
    vec2 eye=vec2(.033-abs(yz.x),yz.y-.8897);
    vec3 n=normalize(vWorldNormal.xzy);
    float key=clamp(.90+.23*dot(n,normalize(vec3(.51,-.57,.66))),.64,1.13);
    if(id>=4. && id<=7.)
    {
        SetMaterialProps(material,vec2(.11,.1));
        vec2 p=eye/vec2(.0061,.0040);
        p.y=(p.y+.14+.27*p.x)*1.12;
        float r=length(p);
        float speck=sin(atan(p.y,p.x)*33.+r*3.);
        vec3 iris=mix(vec3(.79,.42,.10),vec3(.22,.082,.027),smoothstep(.58,1.,r))*(.93+.09*speck-.39*p.y);
        vec3 white=vec3(.79,.66,.53)*(1.-.32*smoothstep(.55,1.1,length(p*vec2(.42,.94)))-.26*p.y);
        vec3 c=id==4.?white*.86:(id==5.?iris:vec3(.052,.026,.018));
        float shine=1.-smoothstep(.08,.23,length(p-vec2(.28*sign(yz.x),.36)));
        c*=.90-.36*smoothstep(-.20,.78,p.y);
        material.Base.rgb=mix(c,vec3(.99,.95,.89),shine);
        return;
    }
    float dy=-eye.y;
    vec2 face=vec2(.505-yz.x*5.34,.367+dy*7.62);
    face.y+=.037*smoothstep(.002,.010,-dy)*(1.-smoothstep(.011,.038,-dy));
    face.y+=.026*smoothstep(.028,.048,dy);
    face.x+=.08*(face.x-.505)*smoothstep(.032,.046,dy);
    float fade=(1.-smoothstep(.051,.063,abs(yz.x)))*smoothstep(.0,.09,face.y)*(1.-smoothstep(.833,.96,face.y));
    fade*=1.-smoothstep(.205,.292,abs(face.x-.505))*smoothstep(.57,.77,face.y);
    SetMaterialProps(material,vec2(.5,0.)+clamp(face,.01,.99)*vec2(.5,1.));
    vec3 skin=material.Base.rgb;
    vec3 copper=texture(dyeTex,(cell+vec2(.5,.32))/vec2(8.,4.)).rgb;
    float lid=1.-smoothstep(.91,1.45,length(eye/vec2(.016,.0058)));
    skin=mix(1.21*skin,copper*.53,lid);
    material.Base.rgb=clamp(mix(copper*.91,skin,.81*fade)*key,0.,1.);
}
