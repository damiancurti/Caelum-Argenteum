// #1135. Sólo el cuerpo que ya toca agua consulta su volumen local.
class CaelumBuoyancy : Object play
{
    static double Density(int quality)
    {
        return CaelumWaterQuality.Valid(quality) && (quality & CaelumWaterQuality.SALT)
            ? CaelumHydroData.SEA_KG_M3 : CaelumHydroData.FRESH_KG_M3;
    }

    static double BodyVolume(double kg,double air)
    {
        double lungs=CaelumHydroData.RESIDUAL_M3_KG+Clamp(air,0.,1.)*
            (CaelumHydroData.FULL_M3_KG-CaelumHydroData.RESIDUAL_M3_KG);
        return kg*(1./CaelumHydroData.TISSUE_KG_M3+lungs);
    }

    // Velocidad en unidades por tic. La resistencia cuadrática implícita
    // disipa energía sin invertir la velocidad de entrada de un cuerpo rápido.
    static double Step(double speed,double grav,double kg,double displaced,double rho,double area)
    {
        double v=CaelumPhysicsUnits.VelocitySI(speed+grav*(rho*displaced/kg-1.));
        double drag=CaelumHydroData.DRAG_COEFFICIENT*rho*area/(2.*kg*TICRATE);
        return CaelumPhysicsUnits.VelocityEngine(v/(1.+drag*Abs(v)));
    }

    static double Composite(int primary,int tier,int secondary,double share)
    {
        double a=CaelumPhysicalSurfaceData.MaterialDensity(primary,tier);
        double b=CaelumPhysicalSurfaceData.MaterialDensity(secondary,1);
        if(share>=1.)return a;
        if(share<=0.)return b;
        return a>0 && b>0 ? 1./(share/a+(1.-share)/b) : 0;
    }

    static double ItemDensity(Inventory item)
    {
        if(item==null || item.Owner!=null)return 0;
        let material=CaelumSpecialInventoryItem(item);
        if(material!=null && material.GetSpecialCategory()==CaelumConstants.EQUIPMENT_KIND_MATERIAL)
            return CaelumPhysicalSurfaceData.MaterialDensity(material.GetSpecialType(),material.GetSpecialTier());
        let food=CaelumConsumableItem(item);
        if(food!=null && CaelumFoodInventory.IsFood(food))
            return CaelumPhysicalSurfaceData.FoodDensity(CaelumFoodInventory.Kind(food));
        let gear=CaelumEquipmentItem(item);
        if(gear==null)return 0;
        int kind=gear.PreviewEquipmentKind(), id=gear.PreviewItemType(), tier=gear.PreviewTier();
        if(kind==CaelumConstants.EQUIPMENT_KIND_ARMOR)
            return Composite(CaelumCraftingRules.GetArmorTierMaterial(id),tier,
                CaelumConstants.MATERIAL_STRAP,CaelumCraftingRules.GetArmorTierWeightRatio(gear.PreviewArmorSlot()));
        if(kind==CaelumConstants.EQUIPMENT_KIND_SHIELD)
            return Composite(CaelumCraftingRules.GetShieldPlateMaterial(id),tier,
                CaelumConstants.MATERIAL_STRAP,CaelumConstants.CRAFTING_DEFAULT_TIER_WEIGHT_RATIO);
        if(kind==CaelumConstants.EQUIPMENT_KIND_WEAPON)
        {
            int weapon=CaelumCraftingRules.GetCatalogueWeaponForPlayableType(id);
            if(weapon>=0)return Composite(CaelumCraftingRules.GetTierMaterial(weapon),tier,
                CaelumCraftingRules.GetBasicMaterial(weapon),CaelumCraftingRules.GetTierWeightRatio(weapon));
        }
        return 0;
    }

    static double, double Immersion(Actor body)
    {
        let host=body.CurSector;
        let source=host.GetHeightSec();
        double depth=body.WaterDepth;
        if(source!=null)depth=source.floorplane.ZatPoint(body.Pos.XY)-body.Pos.Z;
        else
        {
            for(int i=0;i<host.Get3DFloorCount();i++)
            {
                let layer=host.Get3DFloor(i);
                if(layer==null || !(layer.flags & F3DFloor.FF_EXISTS) || !(layer.flags & F3DFloor.FF_SWIMMABLE)
                    || (layer.flags & F3DFloor.FF_SOLID))continue;
                double bottom=layer.bottom.ZatPoint(body.Pos.XY), upper=layer.top.ZatPoint(body.Pos.XY);
                if(upper<=body.Pos.Z || bottom>body.Pos.Z+body.Height*0.5)continue;
                depth=Min(upper,body.Pos.Z+body.Height)-Max(bottom,body.Pos.Z);
                source=layer.model;
                break;
            }
        }
        if(source==null)source=host;
        return Clamp(depth,0.,body.Height),Density(CaelumWaterQuality.Volume(source,host));
    }

    static bool Apply(Actor body,double grav,bool resting)
    {
        if(body.CurSector==null || body.Height<=0 || grav<=0)return false;
        double kg=Max(1.,double(body.Mass)),volume=0;
        let user=CaelumPlayer(body);
        let npc=CaelumCombatActor(body);
        // Al morir queda el aire remanente. La física nunca regenera ni consume Aire.
        if(user!=null && user.DerivedStats!=null)
        {
            let stats=user.DerivedStats;
            kg=Max(stats.BaseMass,stats.TotalMass);
            volume=BodyVolume(stats.BaseMass,stats.MaximumAir>0 ? user.CurrentAir/stats.MaximumAir : 0);
        }
        else if(npc!=null && !(body is "CaelumTarotAutomaton"))
        {
            volume=BodyVolume(kg,npc.MaximumCombatAir>0 ? npc.CurrentCombatAir/npc.MaximumCombatAir : 0);
            kg+=Max(0.,npc.GetAttackCarriedWeight());
        }
        else
        {
            double density=body is "CaelumRockEnvironmentProp" || body is "CaelumTarotRock"
                ? CaelumPhysicsUnits.STONE_DENSITY_KG_M3 : ItemDensity(Inventory(body));
            if(density<=0)return false;
            // Para materiales homogéneos masa y volumen se cancelan: ninguna
            // cantidad de la pila altera la densidad ni la masa de colisión.
            volume=kg/density;
        }
        if(volume<=0 || kg<=0)return false;
        double depth,rho;
        [depth,rho]=Immersion(body);
        double fraction=depth/body.Height;
        if(user!=null && user.health>0 && user.player!=null)
        {
            double eyes=user.player.viewheight;
            if(eyes>0 && eyes<body.Height)
                fraction=depth<=eyes ? (1.-CaelumHydroData.ABOVE_EYES)*depth/eyes
                    : 1.-CaelumHydroData.ABOVE_EYES*(body.Height-depth)/(body.Height-eyes);
        }
        double wet=volume*fraction;
        double speed=Step(body.Vel.Z,grav,kg,wet,rho,wet/CaelumPhysicsUnits.Meters(body.Height));
        if(!resting || speed>0)body.Vel.Z=speed;
        return true;
    }
}

mixin class CaelumWaterMotion
{
    // El motor omite FallAndSink para cuerpos inmóviles apoyados en el fondo.
    void FloatFromBottom()
    {
        if(!bNOGRAVITY && Vel.Z==0 && Pos.Z<=FloorZ)CaelumBuoyancy.Apply(self,GetGravity(),true);
    }
    override void FallAndSink(double grav,double oldfloorz)
    {
        if(WaterLevel==0 || bNOGRAVITY || !CaelumBuoyancy.Apply(self,grav,false))
            Super.FallAndSink(grav,oldfloorz);
    }
}
