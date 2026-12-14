void SetupMaterial(inout Material material)
{
    SetMaterialProps(material,vTexCoord.st);
    float height=1.-smoothstep(0.,118.,abs(pixelpos.y-40.));
    material.Base=vec4(mix(vec3(.052,.064,.074),vec3(.19,.205,.228),height),1.);
}
