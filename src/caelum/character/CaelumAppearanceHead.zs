// Capa visual sin inventario, física, salud ni decisiones de juego propias.
// Las ocho vistas y sus anclajes pertenecen a TEXTURES, no a una cámara local.
class CaelumHairLayer : Actor
{
    Default {+NOBLOCKMAP +NOINTERACTION +NOGRAVITY}
    States {Spawn: TNT1 A -1; Stop;}
}

class CaelumFaceDetailLayer : CaelumHairLayer {}

// La cara, los detalles y el pelo se ordenan como capas independientes.
class CaelumLayeredHead : Actor
{
    CaelumHairLayer HairLayer;
    CaelumFaceDetailLayer DetailLayer;

    void HideLayers()
    {
        if(HairLayer!=null)HairLayer.bInvisible=true;
        if(DetailLayer!=null)DetailLayer.bInvisible=true;
    }

    void ShowHair(int id,CaelumCharacterProfile profile)
    {
        int option=profile.FaceDetail;
        if(option>0 && option<CaelumAppearance.DETAIL_COUNT)
        {
            if(DetailLayer==null)DetailLayer=CaelumFaceDetailLayer(Spawn('CaelumFaceDetailLayer',Pos,NO_REPLACE));
            if(DetailLayer!=null)
            {
                int n=(id*CaelumAppearance.FACE_COUNT+profile.Face)*(CaelumAppearance.DETAIL_COUNT-1)+option-1;
                let info=GetDefaultByType("CaelumDetailFrames");
                let image=info.FindStateByString(String.Format("Detail%d",n),true);
                if(image!=null)PlaceLayer(DetailLayer,image.sprite,0.9995);
                else DetailLayer.bInvisible=true;
            }
        }
        else if(DetailLayer!=null)DetailLayer.bInvisible=true;
        int style=CaelumAppearance.HairSprite(id,profile.SkinTone,profile.HairStyle,profile.HairColor);
        if(style<0)
        {
            if(HairLayer!=null)HairLayer.bInvisible=true;
            return;
        }
        if(HairLayer==null)
        {
            HairLayer=CaelumHairLayer(Spawn('CaelumHairLayer',Pos,NO_REPLACE));
            if(HairLayer==null)return;
        }
        PlaceLayer(HairLayer,style,0.999);
    }

    void PlaceLayer(CaelumHairLayer layer,int style,double opacity)
    {
        layer.Master=Master;
        layer.bMasterNoSee=bMasterNoSee;
        layer.RenderHidden=RenderHidden;
        layer.bInvisible=bInvisible;
        layer.sprite=style;layer.frame=frame;
        layer.Angle=Angle;layer.Scale=Scale;
        layer.WorldOffset=WorldOffset;layer.FloorClip=FloorClip;
        layer.SetOrigin(Pos,true);layer.Prev=Prev;
        // La capa recortada se dibuja después de la cara opaca.
        if(Alpha==1)layer.A_SetRenderStyle(opacity,STYLE_Translucent);
        else layer.A_SetRenderStyle(Alpha,GetRenderStyle());
    }

    override void OnDestroy()
    {
        if(HairLayer!=null)HairLayer.Destroy();
        if(DetailLayer!=null)DetailLayer.Destroy();
        Super.OnDestroy();
    }
}

class CaelumAppearanceHead : CaelumLayeredHead
{
    Default
    {
        RenderHidden 2;
        +NOBLOCKMAP
        +NOINTERACTION
        +NOGRAVITY
        +MASTERNOSEE
    }

    void UpdateVisual()
    {
        let body=CaelumPlayer(Master);
        // Al volver por un hub pueden restaurarse módulos antiguos cuyo Master
        // se reasigna al viajero. Sólo sobrevive la referencia que éste conserva.
        if(body==null || body.AppearanceHead!=self){Destroy();return;}
        let profile=body.health<=0 && body.AppearanceDeathProfile!=null
            ?body.AppearanceDeathProfile:body.CharacterProfile;
        bInvisible=profile==null || body.bInvisible;
        if(bInvisible){HideLayers();return;}
        WorldOffset=body.WorldOffset;
        FloorClip=body.FloorClip;
        Angle=body.Angle;
        int id=CaelumAppearance.Identity(profile.Race,profile.Sex,profile.BeastForm);
        sprite=CaelumAppearance.HeadSprite(id,profile.SkinTone,profile.Face);
        int sample=body.VisualActionBank?CaelumPlayerActionMotion.Sample(body):-1;
        int group; Vector3 center;
        [group,center]=CaelumPaintedPlayer.HeadPose(id,
            sample>=0?33+sample:body.AppearancePose);
        frame=group;
        Scale=body.Scale;
        // Misma compresión que P_CheckPlayerSprite (GZDoom 4.14.2): no duplicar
        // el agachado dibujado ni comprimir cuerpos que ya no son player.mo.
        if(body.player!=null && body.player.mo==body && body.player.crouchfactor<0.75
            && body.player.playerstate!=PST_DEAD
            && !((body.sprite==body.SpawnState.sprite || body.sprite==body.crouchsprite) && body.crouchsprite>0))
            Scale.Y*=0.5;
        // El punto de unión acompaña el cuello en los tres ejes, incluso al caer.
        Vector2 facing=AngleToVector(body.Angle), side=AngleToVector(body.Angle+90);
        Vector2 shift=(facing*center.X+side*center.Y)*Scale.X;
        Vector3 mount=(shift.X,shift.Y,center.Z*Scale.Y/1.2);
        SetOrigin(body.Pos+mount,true);
        Prev=body.Prev+mount;
        SpriteOffset=(0,0);
        A_SetRenderStyle(body.Alpha,body.GetRenderStyle());
        ShowHair(id,profile);
    }

    override void Tick(){Super.Tick();UpdateVisual();}

    States
    {
    Spawn:
        TNT1 A -1;
        Stop;
    }
}
