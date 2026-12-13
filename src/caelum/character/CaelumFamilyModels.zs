// Presentación modular. Los índices proceden del perfil ya validado por el juego.
class CaelumFamilyModels : Object play
{
    static void BindSlot(CaelumPlayer body,int slot,String mesh,String skin,bool visible=true,String pose="")
    {
        String bank=body.VisualActionBank?"actions":"players";
        String folder=pose==""?"models/caelum/"..bank:"models/caelum/held/"..bank.."/"..pose;
        body.A_ChangeModel('None',slot,folder,Name(mesh),slot,
            "models/caelum/players",Name(skin),visible?0:CMDL_HIDEMODEL);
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
        int face=id<6?Clamp(profile.Face,0,3):0;
        int hair=id<6?Clamp(profile.HairStyle,0,3):0;
        int color=id<6?Clamp(profile.HairColor,0,5):0;
        int key=(((((id*3+tone)*4+face)*4+hair)*6+color)*2+int(gloves))+1;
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
        if(body.FamilyVisualKey==key)return;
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
        BindSlot(body,0,base.."_shirt.md3",cloth,true,CaelumWornEquipment.Sleeve(pose));
        BindSlot(body,1,base.."_trousers.md3",cloth);
        BindSlot(body,2,base.."_belt.md3",cloth,!armouredTorso);
        int skin=id>=6?6+((id-6)/2)*3+tone:id>=2 && id<=3?3+tone:tone;
        BindSlot(body,3,base..(boots?"_ankles.md3":"_boots.md3"),boots?String.Format("hskin%d.png",skin):cloth);
        BindSlot(body,4,base..(gloves?"_gloves.md3":"_hands.md3"),
            gloves?cloth:String.Format("hskin%d.png",skin),!armouredHands && !gauntlets,pose);
        String head=String.Format("head%d_%d",id,face);
        String cut=enclosed?"tuck/":helmet?"open/":"";
        BindSlot(body,5,cut..head..".md3",String.Format("%s_%d.png",head,tone));
        String style=String.Format("hair%d_%d",id<6?id:0,hair);
        BindSlot(body,6,(helmet?"tuck/":"")..style..".md3",String.Format("%s_%d.png",style,color),id<6);
    }
}
