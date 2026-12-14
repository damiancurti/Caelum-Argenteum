// Cada pieza toma su tipo del equipo real. Las ranuras sólo afectan al modelo.
class CaelumWornEquipment : Object play
{
    static void UpdateSlot(CaelumPlayer body, int part, int key, String mesh, String skin = "",String pose = "",bool covered=false)
    {
        if(skin == "") skin=mesh;
        body.WornVisualKeys[part] = key;
        int slot = 7 + part;
        String bank=body.VisualActionBank?"actions":"players";
        String folder="models/caelum/"..bank.."/gear";
        if(pose!="")folder="models/caelum/held/"..bank;
        if(pose!="" && part!=0)folder=folder.."/"..pose.."/gear";
        if(body.VisualMotionBank && key>0)folder.Replace("models/caelum/","models/caelum/rig/");
        String suffix=body.VisualMotionBank && key>0?".iqm":".md3";
        body.A_ChangeModel('None', slot, folder, Name(mesh..suffix),
            slot, "models/caelum/players/gear", Name(skin..".png"), key < 0 || covered ? CMDL_HIDEMODEL : 0);
    }

    static String TierSkin(String base,int quality)
    {
        return quality>1?String.Format("%s_t%d",base,quality):base;
    }

    static String Grip(int key)
    {
        if(key<=0)return "";
        String pose=CaelumHeldPoses.ForWeapon((key-1)/3);
        return pose=="pair"?"":pose;
    }

    static String Sleeve(String pose)
    {
        if(pose=="" || pose=="wide" || pose=="close" || pose=="bow")return pose;
        return "single";
    }

    static int WeaponKey(CaelumPlayer body)
    {
        if(body.health<=0 && body.WornVisualKeys[0]!=0)return body.WornVisualKeys[0];
        let weapon=body.WeaponModel;
        if(weapon==null || !weapon.Equipped)return -1;
        let rest=CaelumRestState.Get(body);
        if(rest!=null && CaelumRestState.MotionLocked(body)
            && (rest.MotionPhase==CaelumRestMotionData.EAT || rest.MotionPhase==CaelumRestMotionData.DRINK))return -1;
        return weapon.WeaponType*3+Clamp(weapon.Tier,1,3);
    }

    static void Sync(CaelumPlayer body,int key,bool force=false)
    {
        bool frozen=body.health<=0 && body.WornVisualKeys[0]!=0;
        if(frozen && !force)return;
        let shield=body.ShieldModel;
        let armor=body.ArmorModel;
        int kind=key>0?(key-1)/3:0;
        int tier=key>0?1+(key-1)%3:1;
        String pose=Grip(key);
        bool gauntlets=kind==CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS;
        if(force || body.WornVisualKeys[0]!=key)
        {
            bool tierMesh=kind==CaelumConstants.WEAPON_TYPE_SCEPTER || kind==CaelumConstants.WEAPON_TYPE_ORB
                || CaelumSupportImplementData.IsSupport(kind);
            String mesh=key<0?"w0_1":String.Format("w%d_%d",kind,tierMesh?tier:1);
            String skin=TierSkin(mesh,key<0?1:tier);
            if(gauntlets)
            {
                let profile=body.health<=0 && body.AppearanceDeathProfile!=null?body.AppearanceDeathProfile:body.CharacterProfile;
                int identity=CaelumAppearance.Identity(profile.Race,profile.Sex,profile.BeastForm);
                if(identity>0)mesh=mesh..String.Format("_b%d",identity);
            }
            UpdateSlot(body,0,key,mesh,skin,pose);
        }
        key=shield!=null && shield.Equipped?1+shield.ShieldType+(Clamp(shield.Tier,1,3)-1)*CaelumConstants.SHIELD_TYPE_COUNT:-1;
        if(frozen)key=body.WornVisualKeys[1];
        if(force || body.WornVisualKeys[1]!=key)
        {
            kind=key>0?(key-1)%CaelumConstants.SHIELD_TYPE_COUNT:0;
            tier=key>0?1+(key-1)/CaelumConstants.SHIELD_TYPE_COUNT:1;
            String mesh=String.Format("s%d",kind);
            UpdateSlot(body,1,key,mesh,TierSkin(mesh,tier));
        }
        for(int i=0;i<CaelumConstants.ARMOR_SLOT_COUNT;i++)
        {
            kind=armor!=null?armor.ArmorType[i]:CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
            int kinds=CaelumConstants.ARMOR_TYPE_HEAVY+1;
            key=kind==CaelumConstants.ARMOR_TYPE_BASE_CLOTHING?-1:1+kind+(Clamp(armor.Tier[i],1,3)-1)*kinds;
            if(frozen)key=body.WornVisualKeys[i+2];
            if(force || body.WornVisualKeys[i+2]!=key)
            {
                kind=key>0?(key-1)%kinds:0;
                int quality=key>0?1+(key-1)/kinds:1;
                String skin=String.Format("a%d_%d",i,kind);
                String mesh=skin;
                if(key>0)
                {
                    let look=body.health<=0 && body.AppearanceDeathProfile!=null?body.AppearanceDeathProfile:body.CharacterProfile;
                    int id=CaelumAppearance.Identity(look.Race,look.Sex,look.BeastForm);
                    if(i==CaelumConstants.ARMOR_SLOT_HEAD)
                    {
                        if(id/2>0)mesh=mesh..String.Format("_f%d",id/2);
                    }
                    else if(id>0)mesh=mesh..String.Format("_b%d",id);
                }
                String fit="";
                if(key>0 && i==CaelumConstants.ARMOR_SLOT_BODY)fit=Sleeve(pose);
                if(key>0 && i==CaelumConstants.ARMOR_SLOT_HANDS)fit=pose;
                // Los guanteletes cubren el guante equipado y conservan su clave para restaurarlo.
                UpdateSlot(body,i+2,key,mesh,TierSkin(skin,quality),fit,
                    gauntlets && i==CaelumConstants.ARMOR_SLOT_HANDS);
            }
        }
    }
}

