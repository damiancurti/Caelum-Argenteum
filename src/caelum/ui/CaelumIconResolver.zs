// Convención visual entregada para objetos equipables: T1 usa el nombre base
// y T2/T3 agregan el sufijo correspondiente antes de .png.
class CaelumIconResolver : Object
{
    static clearscope String ResolveTierPath(String basePath, int tier)
    {
        int resolvedTier = Clamp(tier, 1, 3);
        String supportPrefix="graphics/caelum/icons/support_sprites/";
        if(basePath.Left(supportPrefix.Length())==supportPrefix)
            return basePath.Left(basePath.Length()-5)..String.Format("%d.png",resolvedTier);
        if(basePath=="CA_SHOTGUN_T1")return String.Format("CA_SHOTGUN_T%d",resolvedTier);
        if (resolvedTier <= 1 || basePath.Length() < 5)
        {
            return basePath;
        }
        return basePath.Left(basePath.Length() - 4)
            .. String.Format("_t%d.png", resolvedTier);
    }

    static clearscope String GetWeaponBasePath(int weaponType)
    {
        String supportIcon=CaelumSupportArt.Icon(weaponType);
        if(supportIcon!="")return supportIcon;
        switch (weaponType)
        {
            case CaelumConstants.WEAPON_TYPE_SWORD: return "graphics/caelum/icons/ca_sword.png";
            case CaelumConstants.WEAPON_TYPE_STAFF: return "graphics/caelum/icons/ca_staff.png";
            case CaelumConstants.WEAPON_TYPE_CARBINE: return "graphics/caelum/icons/ca_carbine.png";
            case CaelumConstants.WEAPON_TYPE_DAGGER: return "graphics/caelum/icons/ca_dagger.png";
            case CaelumConstants.WEAPON_TYPE_HATCHET: return "graphics/caelum/icons/ca_hatchet.png";
            case CaelumConstants.WEAPON_TYPE_MACHETE: return "graphics/caelum/icons/ca_machete.png";
            case CaelumConstants.WEAPON_TYPE_JAVELIN: return "graphics/caelum/icons/ca_javelin.png";
            case CaelumConstants.WEAPON_TYPE_UTILITY_STAFF: return "CA_UTILITY_STAFF_ICON";
            case CaelumConstants.WEAPON_TYPE_BOLAS: return "CA_BOLAS_ICON";
            case CaelumConstants.WEAPON_TYPE_PICKAXE: return "graphics/caelum/icons/ca_pickaxe.png";
            case CaelumConstants.WEAPON_TYPE_AXE: return "graphics/caelum/icons/ca_axe.png";
            case CaelumConstants.WEAPON_TYPE_FLAIL: return "graphics/caelum/icons/ca_flail.png";
            case CaelumConstants.WEAPON_TYPE_SPEAR: return "graphics/caelum/icons/ca_spear.png";
            case CaelumConstants.WEAPON_TYPE_GREATSWORD: return "graphics/caelum/icons/ca_greatsword.png";
            case CaelumConstants.WEAPON_TYPE_WAR_AXE: return "graphics/caelum/icons/ca_war_axe.png";
            case CaelumConstants.WEAPON_TYPE_HALBERD: return "graphics/caelum/icons/ca_halberd.png";
            case CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS: return "graphics/caelum/icons/ca_giant_gauntlets.png";
            case CaelumConstants.WEAPON_TYPE_SHOTGUN: return "CA_SHOTGUN_T1";
            case CaelumConstants.WEAPON_TYPE_LONGBOW: return "graphics/caelum/icons/ca_longbow.png";
            case CaelumConstants.WEAPON_TYPE_CROSSBOW: return "graphics/caelum/icons/ca_crossbow.png";
            case CaelumConstants.WEAPON_TYPE_BELL: return "graphics/caelum/icons/ca_bell.png";
            case CaelumConstants.WEAPON_TYPE_BOOK: return "graphics/caelum/icons/ca_book.png";
            default: return "graphics/caelum/icons/ca_statuette.png";
        }
    }

    static clearscope String GetShieldBasePath(int shieldType)
    {
        switch (shieldType)
        {
            case CaelumConstants.SHIELD_TYPE_BUCKLER: return "graphics/caelum/icons/ca_shield_buckler.png";
            case CaelumConstants.SHIELD_TYPE_KITE: return "graphics/caelum/icons/ca_shield_kite.png";
            case CaelumConstants.SHIELD_TYPE_TOWER: return "graphics/caelum/icons/ca_shield_tower.png";
            default: return "graphics/caelum/icons/ca_shield_magic.png";
        }
    }

    static clearscope String GetArmorBasePath(int armorSlot, int armorType)
    {
        if (armorType == CaelumConstants.ARMOR_TYPE_MAGIC)
        {
            if (armorSlot == CaelumConstants.ARMOR_SLOT_HEAD) return "graphics/caelum/icons/ca_helmet_magic.png";
            if (armorSlot == CaelumConstants.ARMOR_SLOT_HANDS) return "graphics/caelum/icons/ca_gloves.png";
            if (armorSlot == CaelumConstants.ARMOR_SLOT_FEET) return "graphics/caelum/icons/ca_boots.png";
            return "graphics/caelum/icons/ca_armor_magic.png";
        }
        if (armorType == CaelumConstants.ARMOR_TYPE_MEDIUM)
        {
            if (armorSlot == CaelumConstants.ARMOR_SLOT_HEAD) return "graphics/caelum/icons/ca_helmet_medium.png";
            if (armorSlot == CaelumConstants.ARMOR_SLOT_HANDS) return "graphics/caelum/icons/ca_gloves_medium.png";
            if (armorSlot == CaelumConstants.ARMOR_SLOT_FEET) return "graphics/caelum/icons/ca_boots_medium.png";
            return "graphics/caelum/icons/ca_armor_medium.png";
        }
        if (armorType == CaelumConstants.ARMOR_TYPE_HEAVY)
        {
            if (armorSlot == CaelumConstants.ARMOR_SLOT_HEAD) return "graphics/caelum/icons/ca_helmet.png";
            if (armorSlot == CaelumConstants.ARMOR_SLOT_HANDS) return "graphics/caelum/icons/ca_gloves_heavy.png";
            if (armorSlot == CaelumConstants.ARMOR_SLOT_FEET) return "graphics/caelum/icons/ca_boots_heavy.png";
            return "graphics/caelum/icons/ca_armor_heavy.png";
        }
        if (armorSlot == CaelumConstants.ARMOR_SLOT_HEAD) return "graphics/caelum/icons/ca_helmet_light.png";
        if (armorSlot == CaelumConstants.ARMOR_SLOT_HANDS) return "graphics/caelum/icons/ca_gloves_light.png";
        if (armorSlot == CaelumConstants.ARMOR_SLOT_FEET) return "graphics/caelum/icons/ca_boots_light.png";
        return "graphics/caelum/icons/ca_armor_light.png";
    }

    static clearscope String GetAmuletBasePath(int amuletType)
    {
        if (amuletType == CaelumConstants.AMULET_SAPPHIRE) return "graphics/caelum/icons/jewelry/ca_amulet_sapphire.png";
        if (amuletType == CaelumConstants.AMULET_EMERALD) return "graphics/caelum/icons/jewelry/ca_amulet_emerald.png";
        if (amuletType == CaelumConstants.AMULET_TOPAZ) return "graphics/caelum/icons/jewelry/ca_amulet_topaz.png";
        return "graphics/caelum/icons/jewelry/ca_amulet_ruby.png";
    }

    static clearscope String GetSealBasePath(int sealType)
    {
        if (sealType == CaelumConstants.SEAL_WATER) return "graphics/caelum/icons/jewelry/ca_seal_water.png";
        if (sealType == CaelumConstants.SEAL_EARTH) return "graphics/caelum/icons/jewelry/ca_seal_earth.png";
        if (sealType == CaelumConstants.SEAL_AIR) return "graphics/caelum/icons/jewelry/ca_seal_air.png";
        if (sealType == CaelumConstants.SEAL_QUINTESSENCE) return "graphics/caelum/icons/jewelry/ca_seal_quintessence.png";
        return "graphics/caelum/icons/jewelry/ca_seal_fire.png";
    }

    // El acceso directo y el mate dibujan el objeto que aparece en el Diario.
    static clearscope TextureID QuickItemTexture(Inventory item)
    {
        let material = CaelumMaterialPickup(item);
        String path = material != null
            ? InventoryPath(CaelumConstants.EQUIPMENT_KIND_MATERIAL, material.args[0], 0, 1, material.GetClassName())
            : CaelumInventoryModelArt.ByClass(item.GetClassName());
        if (path == "") return item.Icon;
        return TexMan.CheckForTexture(path, TexMan.Type_MiscPatch);
    }

    // La clase física distingue munición y documentos que comparten sprite o tipo.
    static clearscope String InventoryPath(int kind, int itemType, int slot, int tier, Name actual='None')
    {
        if (kind == CaelumConstants.EQUIPMENT_KIND_CONTAINER)
        {
            if (CaelumSunCargo.Display(itemType)) return CaelumInventoryModelArt.ByClass('CaelumHazardRockVisual');
            if (itemType == CaelumWardrobeData.DISPLAY_TYPE) return CaelumInventoryModelArt.ByClass('CaelumWardrobeItem');
            if (itemType == CaelumStorageFurnitureData.CUPBOARD_DISPLAY) return CaelumInventoryModelArt.ByClass('CaelumCupboardItem');
            if (itemType == CaelumStoredReadingData.DISPLAY_TYPE) return CaelumInventoryModelArt.ByClass('CaelumBookcaseItem');
            if (actual == 'CaelumStashChestLockedVisual' || actual == 'CaelumStashChestOpenVisual')
                return CaelumInventoryModelArt.ByClass(actual);
            return CaelumInventoryModelArt.ByClass('CaelumStashChestClosedVisual');
        }
        if (kind == CaelumConstants.EQUIPMENT_KIND_MATERIAL && actual != 'CaelumIronIngot')
        {
            String image=CaelumInventoryModelArt.ByMaterial(Name(CaelumMaterialPickup.MaterialSpriteName(itemType)));
            return image!="" ? image : CaelumMaterialPickup.GetMaterialIconPathForType(itemType);
        }
        if (kind == CaelumConstants.EQUIPMENT_KIND_KEY_ITEM && itemType == CaelumConstants.KEY_ITEM_PIPE)
            return "graphics/caelum/icons/pipe.png";
        if (kind == CaelumConstants.EQUIPMENT_KIND_KEY_ITEM && itemType == CaelumConstants.KEY_ITEM_TAROT_DECK)
            return "graphics/caelum/icons/ca_tarot_back.png";

        if (kind == CaelumConstants.EQUIPMENT_KIND_KEY_ITEM && (actual == 'CaelumLockItem' || actual == 'None')
            && itemType >= CaelumLockRules.FIRST_ITEM
            && itemType <= CaelumLockRules.FIRST_ITEM + CaelumLockRules.MASTER)
        {
            int frame = CaelumLockRules.VisualFrame(itemType - CaelumLockRules.FIRST_ITEM);
            return CaelumInventoryModelArt.ByLockFrame(frame == 1 ? 'CKEYB' : frame == 2 ? 'CKEYC' : 'CKEYA');
        }
        String model=CaelumInventoryModelArt.ByClass(actual);
        if (model!="") return model;
        Name cls='None';
        switch (kind)
        {
            case CaelumConstants.EQUIPMENT_KIND_AMMUNITION:
                cls=CaelumInventoryService.GetAmmunitionClassName(null,itemType); break;
            case CaelumConstants.EQUIPMENT_KIND_CONSUMABLE:
                cls=CaelumInventoryService.GetConsumableClassName(null,itemType); break;
            case CaelumConstants.EQUIPMENT_KIND_KEY:
                // Las llaves del laberinto usan el mismo estado CKEY que la llave de plata.
                return itemType == CaelumConstants.KEY_SILVER ? CaelumInventoryModelArt.ByClass('CaelumSilverKey')
                    : CaelumInventoryModelArt.ByLockFrame('CKEYA');
            case CaelumConstants.EQUIPMENT_KIND_KEY_ITEM:
                if (itemType==CaelumConstants.KEY_ITEM_RECIPE_BOOK) cls='CaelumRecipeBook';
                else cls=CaelumInventoryService.GetSpecialItemClassName(null,kind,itemType);
                break;
            case CaelumConstants.EQUIPMENT_KIND_CURRENCY:
                cls=CaelumEconomyRules.GetCurrencyClassName(itemType); break;
            default:
                return ResolveEquipmentPath(kind,itemType,slot,tier);
        }
        return CaelumInventoryModelArt.ByClass(cls);
    }

    static clearscope String ResolveEquipmentPath(
        int equipmentKind, int itemType, int armorSlot, int tier
    )
    {
        // Cada ilustración se hornea con el modelo y acabado que equipa el personaje.
        String key="";
        if(equipmentKind==CaelumConstants.EQUIPMENT_KIND_WEAPON && itemType>=0 && itemType<CaelumConstants.WEAPON_TYPE_COUNT)
            key=String.Format("w%d",itemType);
        else if(equipmentKind==CaelumConstants.EQUIPMENT_KIND_SHIELD && itemType>=0 && itemType<CaelumConstants.SHIELD_TYPE_COUNT)
            key=String.Format("s%d",itemType);
        else if(equipmentKind==CaelumConstants.EQUIPMENT_KIND_ARMOR && itemType>=0 && itemType<CaelumConstants.ARMOR_TYPE_BASE_CLOTHING
            && armorSlot>=CaelumConstants.ARMOR_SLOT_HEAD && armorSlot<=CaelumConstants.ARMOR_SLOT_FEET)
            key=String.Format("a%d_%d",armorSlot,itemType);
        if(key!="")return String.Format("graphics/caelum/equipment_illustrations/%s_t%d.png",key,Clamp(tier,1,3));
        String basePath = "";
        switch (equipmentKind)
        {
            case CaelumConstants.EQUIPMENT_KIND_CLOTHING: return String.Format("graphics/caelum/equipment_illustrations/wc%02d_t1.png",Clamp(itemType,0,CaelumClothingData.COUNT-1));
            case CaelumConstants.EQUIPMENT_KIND_WEAPON:
                basePath = GetWeaponBasePath(itemType);
                break;
            case CaelumConstants.EQUIPMENT_KIND_SHIELD:
                basePath = GetShieldBasePath(itemType);
                break;
            case CaelumConstants.EQUIPMENT_KIND_ARMOR:
                basePath = GetArmorBasePath(armorSlot, itemType);
                break;
            case CaelumConstants.EQUIPMENT_KIND_AMULET:
                basePath = GetAmuletBasePath(itemType);
                break;
            case CaelumConstants.EQUIPMENT_KIND_SEAL:
                basePath = GetSealBasePath(itemType);
                break;
            default:
                return "";
        }
        if(equipmentKind==CaelumConstants.EQUIPMENT_KIND_AMULET || equipmentKind==CaelumConstants.EQUIPMENT_KIND_SEAL)
        {
            String prefix="graphics/caelum/icons/jewelry/ca_";
            if(basePath.Left(prefix.Length())==prefix)
                return "graphics/caelum/equipment_illustrations/"..basePath.Mid(prefix.Length(),basePath.Length()-prefix.Length()-4)..String.Format("_t%d.png",Clamp(tier,1,3));
        }
        return ResolveTierPath(basePath, tier);
    }
}
