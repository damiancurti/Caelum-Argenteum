// Presentación modular. Los índices proceden del perfil ya validado por el juego.
class CaelumFamilyModels : Object play
{
    static void BindSlot(CaelumPlayer body,int slot,String mesh,String skin,bool visible=true,String pose="")
    {
        SetPiece(body,slot,mesh,skin,body.VisualActionBank,body.VisualMotionBank,visible,pose);
    }

    static void SetPiece(Actor body,int slot,String mesh,String skin,bool actionBank,bool motionBank,bool visible,String pose)
    {
        String bank=actionBank?"actions":"players";
        String folder=pose==""?"models/caelum/"..bank:"models/caelum/held/"..bank.."/"..pose;
        bool portrait=slot==5 && (skin.Left(6)=="head0_" || skin.Left(6)=="head1_");
        bool exposed=skin=="hskin0.png" || skin=="hskin1.png" || skin=="hskin2.png";
        if(portrait)folder="models/caelum/portraits/"..bank;
        String skins=portrait || exposed?"models/caelum/portraits/players":"models/caelum/players";
        // La tela usa las coordenadas de reposo también en los gestos.
        bool cloth=slot<5 && skin.Left(5)!="hskin";
        if(motionBank || cloth)
        {
            folder.Replace("models/caelum/",motionBank || actionBank ? "models/caelum/rig/" : "models/caelum/rig/idle/");
            if(motionBank)mesh.Replace(".md3",".iqm");
            if(cloth)skins="models/caelum/rig";
        }
        body.A_ChangeModel('None',slot,folder,Name(mesh),slot,skins,Name(skin),visible?0:CMDL_HIDEMODEL);
    }

    // El detalle comparte los movimientos de la cabeza. El casco cerrado lo oculta.
    static void BindDetail(Actor body,int slot,int id,int face,int detail,bool motion,bool inAction)
    {
        String folder="models/caelum/portraits/detail";
        String mesh=String.Format("d%d_%d_%d",id,face,Max(detail,1));
        String skin=String.Format("s%d_%d.png",id%2,Max(detail,1));
        String path=motion?folder:folder..(inAction?"/actions":"/players");
        body.A_ChangeModel('None',slot,path,Name(mesh..(motion?".iqm":".md3")),slot,folder,Name(skin),
            detail>0?0:CMDL_HIDEMODEL);
    }

    static bool WearsArmor(CaelumPlayer body,int slot)
    {
        int key=body.WornVisualKeys[2+slot];
        if(body.health<=0 && key!=0)return key>0;
        return body.ArmorModel!=null && body.ArmorModel.ArmorType[slot]!=CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
    }

    static void Bind(CaelumPlayer body,CaelumCharacterProfile profile,bool gloves,int weaponKey)
    {
        int id=CaelumAppearance.Identity(profile.Race,profile.Sex,profile.BeastForm);
        int tone=Clamp(profile.SkinTone,0,2);
        int face=Clamp(profile.Face,0,CaelumAppearance.FACE_COUNT-1);
        int hair=Clamp(profile.HairStyle,0,CaelumAppearance.HAIR_COUNT-1);
        int color=id<6?Clamp(profile.HairColor,0,5):0;
        int key=(((((id*3+tone)*CaelumAppearance.FACE_COUNT+face)*CaelumAppearance.HAIR_COUNT+hair)
            *CaelumAppearance.HAIR_COLOR_COUNT+color)*2+int(gloves))+1;
        bool boots=WearsArmor(body,CaelumConstants.ARMOR_SLOT_FEET);
        bool armouredTorso=WearsArmor(body,CaelumConstants.ARMOR_SLOT_BODY);
        bool armouredHands=WearsArmor(body,CaelumConstants.ARMOR_SLOT_HANDS);
        int headType=body.ArmorModel!=null?body.ArmorModel.ArmorType[CaelumConstants.ARMOR_SLOT_HEAD]:CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
        int savedHead=body.WornVisualKeys[2+CaelumConstants.ARMOR_SLOT_HEAD];
        if(body.health<=0 && savedHead!=0)
            headType=savedHead<0?CaelumConstants.ARMOR_TYPE_BASE_CLOTHING:(savedHead-1)%(CaelumConstants.ARMOR_TYPE_HEAVY+1);
        bool helmet=headType!=CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
        bool enclosed=headType==CaelumConstants.ARMOR_TYPE_HEAVY;
        key=key*8+int(boots)*4+int(helmet)*2+int(enclosed);
        key=key*4+int(armouredTorso)*2+int(armouredHands);
        key=key*2+int(body.VisualActionBank);
        int kind=weaponKey>0?(weaponKey-1)/3:-1;
        key=key*(CaelumConstants.WEAPON_TYPE_COUNT+1)+kind+1;
        if(body.VisualMotionBank)key=-key;
        int detail=enclosed?0:Clamp(profile.FaceDetail,0,CaelumAppearance.DETAIL_COUNT-1);
        if(body.FamilyVisualKey==key && body.FaceDetailVisualKey==detail)return;
        body.FaceDetailVisualKey=detail;
        BindDetail(body,14,id,face,detail,body.VisualMotionBank,body.VisualActionBank);
        body.FamilyVisualKey=key;
        // Al cambiar de cuerpo se vuelve a ajustar cada pieza, incluso si conserva tipo y tier.
        bool gauntlets=kind==CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS;
        if(body.health>0)
        {
            if(gauntlets)body.WornVisualKeys[0]=0;
            for(int slot=0;slot<CaelumConstants.ARMOR_SLOT_COUNT;slot++)body.WornVisualKeys[2+slot]=0;
        }
        String base=String.Format("b%d",id);
        String cloth=base..".png";
        String pose=CaelumWornEquipment.Grip(weaponKey);
        String shirt=body.VisualMotionBank && armouredTorso?"_liner.md3":"_shirt.md3";
        BindSlot(body,0,base..shirt,cloth,true,CaelumWornEquipment.Sleeve(pose));
        BindSlot(body,1,base.."_trousers.md3",cloth);
        BindSlot(body,2,base.."_belt.md3",cloth,!armouredTorso);
        int skin=id>=6?6+((id-6)/2)*3+tone:id>=2 && id<=3?3+tone:tone;
        BindSlot(body,3,base..(boots?"_ankles.md3":"_boots.md3"),boots?String.Format("hskin%d.png",skin):cloth);
        BindSlot(body,4,base..(gloves?"_gloves.md3":"_hands.md3"),
            gloves?cloth:String.Format("hskin%d.png",skin),!armouredHands && !gauntlets,pose);
        BindHead(body,id,face,tone,hair,color,helmet,enclosed,body.VisualMotionBank,body.VisualActionBank);
    }

    static void BindHead(Actor body,int id,int face,int tone,int hair,int color,bool helmet,bool enclosed,
                         bool motion,bool inAction)
    {
        String head=String.Format("head%d_%d",id,face);
        String cut=enclosed?"tuck/":helmet?"open/":"";
        SetPiece(body,5,cut..head..".md3",String.Format("%s_%d.png",head,tone),inAction,motion,true,"");
        String style=String.Format("hair%d_%d",id<6?id:0,hair);
        String tint=String.Format("%s_%d.png",style,color);
        if(id>=6 && hair>0)
        {
            style=String.Format("mane%d_%d",id,hair);
            tint=String.Format("head%d_0_%d.png",id,tone);
        }
        SetPiece(body,6,(helmet?"tuck/":"")..style..".md3",tint,inAction,motion,id<6 || hair>0,"");
    }
}
