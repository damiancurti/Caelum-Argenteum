void SetupMaterial(inout Material material)
{
    SetMaterialProps(material,vec2(.5));
    material.Base=vec4(1.,.24+.1*sin(timer*5.),.025,1.);
    material.Bright=vec4(1.);
}
