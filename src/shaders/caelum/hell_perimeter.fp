void SetupMaterial(inout Material material)
{
    vec3 ray = normalize(pixelpos.xyz - uCameraPos.xyz);
    float azimuth = abs(atan(ray.z, ray.x)) / 3.14159265;
    SetMaterialProps(material, vec2(azimuth, clamp(0.75 - 1.55 * ray.y, 0.01, 0.98)));
    material.Bright.rgb = vec3(1.0);
}
