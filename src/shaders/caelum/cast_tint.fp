// #1121. Conservar el tono violáceo de Ronnie y las islas oculares del Caelith.
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    SetMaterialProps(material,uv);
    if(uv.x>.744 && (uv.y<.28 || uv.y>.78))return;
    vec3 skin=material.Base.rgb;
    float strength=dot(skin,vec3(.22,.35,.43));
    material.Base.rgb=clamp(strength*vec3(1.02,.91,1.21),0.,1.);
}
