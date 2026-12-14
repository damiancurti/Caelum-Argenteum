// #1050. The actor is fixed on the fitting room floor. The eye orbits it.
// Each layout supplies its own atlas lookup. The sheet is never emissive.
float surface50(vec2 uv)
{
    float id=-1.;
    REGIONS50
    return id;
}
float grain50(vec2 uv, float id)
{
    vec2 tile=vec2(mod(id,3.),floor(id/3.));
    vec2 local=1.-abs(mod(uv,2.)-1.);
    vec3 sampleColor=texture(brighttexture,(tile+.034+.932*local)/vec2(3.,2.)).rgb;
    return dot(sampleColor,vec3(.27,.62,.11));
}
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    SetMaterialProps(material,uv);
    material.Bright=vec4(0.);
    float id=surface50(uv);
    if(id<0.)return;
    vec3 base=material.Base.rgb;
    vec3 normal=normalize(vWorldNormal.xyz);
    vec3 view=normalize(uCameraPos.xyz-pixelpos.xyz);
    if(dot(normal,view)<0.)normal=-normal;
    vec3 d=abs(normal);
    vec3 w=d*d*d*d;
    w/=max(.001,w.x+w.y+w.z);
    vec3 p=pixelpos.xyz;
    float span=id<2.?21.:id==2.?10.:id==3.?7.8:id==4.?6.:9.;
    p/=span;
    p+=vec3(.31,.18,.67);
    // Keep the grain running up vertical surfaces and the top faces distinct.
    float sampleY=grain50(p.xz,id);
    float shade=dot(w,vec3(grain50(p.zy,id),sampleY,grain50(p.xy,id)));
    float mid=id==0.?.395:id==1.?.228:id==2.?.281:id==3.?.30:id==4.?.618:.23;
    float grain=clamp((shade-mid)/mid,-.68,.85);
    vec3 key=normalize(vec3(-.44,.77,-.54));
    float light=dot(key,normal);
    float edge=1.-clamp(dot(normal,view),0.,1.);
    float fresnel=edge*edge*edge;
    vec3 r=reflect(-view,normal);
    float brightness=dot(base,vec3(.27,.62,.11));
    vec3 color;
    if(id<2.)
    {
        // Wide sky and ground reflections on a continuous satin plane.
        float polish=id==0.?1.:.58;
        // Keep hue and inlay boundaries while compressing the coarse
        // brightness variations painted on small metal cells.
        float blue=smoothstep(.005,.047,base.b-base.r);
        float warm=smoothstep(.045,.25,base.r-base.b);
        float value=mix(mix(.46,.65,blue),.57,warm);
        if(id==1.)value=mix(.245,value,smoothstep(.33,.51,brightness));
        base*=mix(1.,value/max(.12,brightness),.63*smoothstep(.07,.18,brightness));
        float pitch=dot(r,normalize(vec3(.24,.92,.29)));
        float horizon=.5+.5*tanh(5.*(pitch+.09));
        float panel=exp(-16.*(pitch-.46)*(pitch-.46));
        float softbox=pow(max(0.,dot(r,key)),7.);
        float streaks=grain*(id==0.?.68:.62);
        // A second, less frequent reflection follows the length of the panel.
        float windowLight=exp(-22.*pow(abs(dot(r,normalize(vec3(.64,.13,-.76)))+.4),2.));
        vec3 cool=vec3(.85,.922,1.);
        vec3 tint=mix(cool,base/max(.13,brightness),.54);
        float sheen=(.18*horizon+.27*panel+.37*softbox+.16*fresnel+.25*windowLight)*polish;
        color=base*(.61+.18*light+.19*horizon+streaks)+tint*sheen*(.46+.23*brightness);
        // Compress silver highlights without losing the original inlay color.
        float peak=max(color.r,max(color.g,color.b));
        if(peak>.77)color*=(.77+.21*(1.-exp(-4.7*(peak-.77))))/peak;
        color+=vec3(.96,.67,.42)*.044*(1.-horizon);
    }
    else
    {
        float relief=id==2.?.88:id==3.?1.18:1.19;
        float gloss=id==2.?.102:id==3.?.079:.025;
        color=base*(.88+.23*light+relief*grain);
        color+=vec3(1.,.87,.74)*gloss*(.23+fresnel+pow(max(0.,dot(r,key)),4.))*(1.+grain);
    }
    material.Base.rgb=clamp(color,0.,1.);
}
