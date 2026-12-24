    // #1121. Brass, steel, skin and horn use separate samples.
    if (id==18. || id==17. || id==30. || id==23. || id==24. || id==0. || id==1. || id==2. || id==22. || id==3. || id==8. || id==9.)
    {
        vec2 local=clamp((uv*grid-cell-.035)/.93,0.,1.);
        bool hair=id==3.||id==8.||id==9.;
        bool horn=id==23.||id==24.;
        bool metal=id==17.||id==30.;
        vec2 repeatUV=local*(hair?vec2(2.,1.):(horn?vec2(4.,7.):vec2(3.5,2.3)));
        repeatUV+=.009*sin(6.1*repeatUV.yx);
        vec2 wrap=1.-abs(mod(repeatUV,2.)-1.);
        float sampleId=hair?1.:(metal?2.:0.);
        vec3 detail=texture(studyTex,(vec2(sampleId,0.)+.033+.934*wrap)/3.).rgb;
        vec3 meanColor=metal?vec3(.497,.362,.167):(hair?vec3(.187,.105,.071):vec3(.68,.454,.329));
        float grain=dot(detail-meanColor,vec3(.3,.58,.12));
        if(id==18.){
            vec3 fur=texture(studyTex,(vec2(0.,1.)+.04+.92*wrap)/3.).rgb;
            grain=(dot(fur,vec3(.3,.58,.12))-.277)*1.4;
        }
        if(metal || horn){
            vec2 t=id==17.?vec2(0.,3.):(horn?vec2(1.,2.):vec2(3.,3.));
            vec3 finish=texture(hardwareTex,(t+.04+.92*wrap)/4.).rgb;
            grain=dot(finish,vec3(.3,.58,.12))-(id==17.?.45:(horn?.26:.505));
        }
        vec3 normal=normalize(vWorldNormal.xzy);
        float diffuse=clamp(.62+dot(normal,vec3(.24,-.34,.46)),.12,.99);
        SetMaterialProps(material,(cell+vec2(.5,.25))/grid);
        material.Bright=vec4(0.);
        vec3 dyed=material.Base.rgb*clamp(1.+(hair?3.2:1.65)*grain,.53,1.59);
        if(metal)dyed*=id==30.?.74:.89;
        float shine=pow(max(0.,dot(normal,normalize(vec3(.72,-.42,.56)))),14.);
        material.Base.rgb=clamp(dyed*(.56+.63*diffuse)+shine*(metal?.10:(horn?.055:.012)),0.,1.);
        return;
    }
