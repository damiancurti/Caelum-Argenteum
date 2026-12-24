// Llamas sobre el lomo. Las raíces acompañan los vértices de cada pose.
void SetupMaterial(inout Material material)
{
    SetMaterialProps(material,vec2(.5));
    float u=vTexCoord.x*6.283185, v=vTexCoord.y;
    float t=timer*6.;
    float lick=.093*sin(3.*u-8.*v+t)+.072*sin(5.*u+10.*v-1.73*t)+.085*sin(2.*u-18.*v+2.1*t);
    float heat=1.-v+lick*(.28+v);
    if(heat<.08) discard;
    vec3 red=vec3(.95,.081,.012);
    vec3 flame=mix(red,vec3(1.,.56,.052),smoothstep(.15,.78,heat));
    material.Base=vec4(mix(flame,vec3(1.,.93,.53),smoothstep(.64,1.,heat)),1.);
    material.Bright=vec4(1.);
}
