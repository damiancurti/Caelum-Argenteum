// Resplandor frío con pulsos de intensidad y un borde de luz.
void SetupMaterial(inout Material material)
{
    SetMaterialProps(material,vTexCoord.st);
    vec3 eye=normalize(uCameraPos.xyz-pixelpos.xyz);
    float edge=1.-abs(dot(eye,normalize(vWorldNormal.xyz)));
    float pulse=.5+.5*sin(timer*3.927+vTexCoord.y*9.);
    float glow=smoothstep(.12,.92,edge)+pulse*.23;
    vec3 teal=mix(vec3(.03,.34,.37),vec3(.68,1.,.96),clamp(glow,0.,1.));
    material.Base.rgb=mix(material.Base.rgb,teal,.63);
    material.Bright=vec4(vec3(.66+.30*pulse),1.);
}
