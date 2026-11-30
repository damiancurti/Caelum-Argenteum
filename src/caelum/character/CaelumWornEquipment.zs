// Cada pieza toma su tipo del equipo real. Las ranuras sólo afectan al modelo.
class CaelumWornEquipment : Object play
{
    static void UpdateSlot(CaelumPlayer body, int part, int key, String mesh, String skin = "")
    {
        if(skin == "") skin=mesh;
        body.WornVisualKeys[part] = key;
        int slot = 7 + part;
        body.A_ChangeModel('None', slot, body.VisualActionBank?"models/caelum/actions/gear":"models/caelum/players/gear", Name(mesh..".md3"),
            slot, "models/caelum/players/gear", Name(skin..".png"), key < 0 ? CMDL_HIDEMODEL : 0);
    }

    static String TierSkin(String base,int quality)
    {
        return quality>1?String.Format("%s_t%d",base,quality):base;
    }

    static void Sync(CaelumPlayer body,bool force=false)
    {
        bool frozen=body.health<=0 && body.WornVisualKeys[0]!=0;
        if(frozen && !force)return;
        let weapon = body.WeaponModel;
        let shield = body.ShieldModel;
        let armor = body.ArmorModel;
        int kind = weapon!=null ? weapon.WeaponType : 0;
        int tier=weapon!=null?Clamp(weapon.Tier,1,3):1;
        let rest = CaelumRestState.Get(body);
        bool meal = rest!=null && CaelumRestState.MotionLocked(body)
            && (rest.MotionPhase==CaelumRestMotionData.EAT || rest.MotionPhase==CaelumRestMotionData.DRINK);
        int key=weapon!=null && weapon.Equipped && !meal?kind*3+tier:-1;
        if(frozen)
        {
            key=body.WornVisualKeys[0];
            kind=key>0?(key-1)/3:0;
            tier=key>0?1+(key-1)%3:1;
        }
        if(force || body.WornVisualKeys[0]!=key)
        {
            bool tierMesh=kind==CaelumConstants.WEAPON_TYPE_SCEPTER || kind==CaelumConstants.WEAPON_TYPE_ORB
                || CaelumSupportImplementData.IsSupport(kind);
            String mesh=key<0?"w0_1":String.Format("w%d_%d",kind,tierMesh?tier:1);
            UpdateSlot(body,0,key,mesh,TierSkin(mesh,key<0?1:tier));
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
                UpdateSlot(body,i+2,key,mesh,TierSkin(skin,quality));
            }
        }
    }
}

