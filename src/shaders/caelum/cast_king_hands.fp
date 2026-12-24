#define TYPE_KING 1
// Hand atlas #1048. The dorsal and palmar samples have separate landmarks.
vec3 scan48(vec2 pixel)
{
    return getTexel(pixel/vec2(1536.,1024.)).rgb;
}
void SetupMaterial(inout Material material)
{
    SetMaterialProps(material,vec2(.064,.105));
    material.Bright=vec4(0.);
    float tile=mod(floor(vTexCoord.x*16.),8.);
    float theta=(fract(vTexCoord.x*16.)-.025)/.95*6.2831853;
    float t=clamp((vTexCoord.y-.02)/.96,0.,1.);
    float side=vTexCoord.x<.5?-1.:1.;
    float width=cos(theta);
    float dorsal=sin(theta)*side;
    vec2 a,b;
    float shade=1.;
    // A separate arc for each side keeps the skin from smearing on the edge.
    width=asin(clamp(width,-1.,1.))*.63662;
    if(tile<4.)
    {
        dorsal=-dorsal;
        float x=tile==0.?211.:tile==1.?294.:tile==2.?379.:474.;
        float y=tile==0.?880.:tile==1.?971.:tile==2.?993.:956.;
        float px=tile==0.?1310.:tile==1.?1226.:tile==2.?1142.:1052.;
        float bend=mix(520.,y-82.,min(t/.665,1.))+max(0.,t-.665)*249.;
        a=vec2(x+width*(tile==0.?36.:41.),bend);
        b=vec2(px-width*38.,mix(548.,y,t));
        shade=.83+.17*abs(dorsal)-.11*exp(-170.*(t-.08)*(t-.08));
    }
    else if(tile==4.)
    {
        // The thumb's first spoke points sideways. Use the broader nail
        // bed on the plate for the turn towards the viewer.
        dorsal=sin(theta);
        width*=side;
        a=vec2(549.+width*34.+76.*t,318.+305.*t);
        b=vec2(965.-width*35.-84.*t,319.+313.*t);
        shade=.86+.08*dorsal;
    }
    else if(tile==5.)
    {
        float span=141.+52.*sin(2.8*t);
        a=vec2(354.+span*width,mix(109.,564.,t));
        b=vec2(1180.-span*width,mix(116.,572.,t));
        shade=.96-.16*smoothstep(.69,.94,t);
    }
    else
    {
        float w=width*138.;
        float z=107.+(t-1.)*422.+17.*sin(width*3.3+t*7.);
        float u=1.-abs(mod(z/153.,2.)-1.);
        a=vec2(354.+w+14.*sin(t*5.),8.+142.*u);
        b=vec2(1179.-w,8.+127.*u);
        shade=.99-.12*abs(width);
    }
    vec3 back=scan48(a);
    if(tile==4.)
    {
        // Interpolate between two skin samples without crossing the
        // empty gap between adjacent fingers in the reference.
        vec3 nail=scan48(vec2(378.+width*38.,706.+291.*t));
        back=mix(back,nail,smoothstep(.42,.68,t));
    }
    vec3 skin=mix(scan48(b),back,smoothstep(-.67,.67,dorsal));
    vec3 n=normalize(vWorldNormal.xzy);
    float key=dot(n,normalize(vec3(.6,-.42,.73)));
    float diffuse=.91+.21*key;
    vec3 tint=vec3(1.03,1.02,1.08);
#ifdef TYPE_KING
    tint=vec3(.90,.77,.83);
#endif
    vec3 color=skin*tint*diffuse*shade;
    color+=vec3(1.,.70,.55)*.038*pow(max(0.,key),12.);
    material.Base.rgb=clamp(color,0.,1.);
}
