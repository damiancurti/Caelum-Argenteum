// La proyección angular mantiene el horizonte continuo en recintos de distinta altura.
void SetupMaterial(inout Material material)
{
    // Dos escalas de roca cruzadas para romper la repetición en las bóvedas altas.
    vec2 uvRock = vTexCoord.st;
    SetMaterialProps(material, mat2(0.13, 0.08, -0.08, 0.13) * uvRock);
    vec3 blocks = material.Base.rgb;
    SetMaterialProps(material, uvRock * 0.61);
    material.Base.rgb = mix(blocks, material.Base.rgb, 0.38);
    vec3 ray = normalize(pixelpos.xyz - uCameraPos.xyz);
    float elevation = abs(ray.y);
    float azimuth = abs(atan(ray.z, ray.x)) / 3.14159265;
    vec2 uv = vec2(azimuth, clamp(0.75 - 1.55 * elevation, 0.01, 0.98));
    vec3 fire = texture(flames, uv).rgb;
    float glow = 1.0 - smoothstep(0.16, 0.40, elevation);
    vec3 rock = material.Base.rgb * vec3(1.18, 0.79, 0.61);
    material.Base.rgb = mix(rock, fire, glow);
    material.Bright.rgb = vec3(glow);
}
