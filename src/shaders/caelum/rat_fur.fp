// Las coordenadas siguen las piezas de la malla incluso al morder y caer.
void SetupMaterial(inout Material material)
{
    vec2 uv=vTexCoord.st;
    vec2 grid=vec2(8.,4.);
    vec2 cell=floor(uv*grid);
    float id=cell.x+8.*cell.y;
    if (id<18. || id>22.)
    {
        SetMaterialProps(material,uv);
        return;
    }
    vec2 local=clamp((uv*grid-cell-.035)/.93,0.,1.);
    bool nose=id==21.;
    bool bare=id==22.;
    bool tail=bare && local.y>.5;
    if(bare)local.y=clamp((fract(uv.y*4.)*2.-(tail?1.:0.)-.035)/.93,0.,1.);
    float tile=tail?7.:(bare?6.:(nose?8.:(id==19.?5.:(id==20.?4.:3.))));
    vec2 offset=vec2(mod(tile,3.),floor(tile/3.));
    // Las bandas de pelo giran en torno al lomo y continúan hasta el hocico.
    vec2 scaleUV=id==18.?vec2(3.8,2.2):vec2(2.2,1.45);
    vec2 yarn=local*(tail?vec2(1.,4.):scaleUV);
    yarn+=.033*sin(7.*yarn.yx+1.7*sin(2.3*yarn));
    vec2 mirror=1.-abs(mod(yarn,2.)-1.);
    vec3 detail=texture(studyTex,(offset+.031+mirror*.938)/3.).rgb;
    vec3 n=normalize(vWorldNormal.xzy);
    float light=clamp(.58+dot(n,vec3(.23,-.32,.47)),.06,.98);
    SetMaterialProps(material,(cell+vec2(.5,.13))/grid);
    float mean=bare?.488:(nose?.202:(id==19.?.204:(id==20.?.476:.277)));
    float grain=dot(detail,vec3(.3,.58,.12))/mean;
    float coverage=max(length(dFdx(yarn)),length(dFdy(yarn)));
    grain=mix(grain,1.,.58*smoothstep(.01,.12,coverage));
    vec3 dye=material.Base.rgb;
    if(!bare && !nose)dye=mix(dye,detail,.22);
    float shine=pow(max(0.,dot(n,normalize(vec3(.62,-.52,.59)))),16.);
    vec3 shaded=dye*clamp(.32+.68*grain,.27,1.95)*(.48+.70*light);
    material.Base.rgb=clamp(shaded+shine*(nose?.25:(bare?.055:.024)),0.,1.);
}
