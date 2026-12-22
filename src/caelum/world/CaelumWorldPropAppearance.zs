// Una marca por nivel evita buscar nuevamente las piezas de un guardado migrado.
class CaelumWorldArtRevision : Actor
{
    Default { +NOINTERACTION +NOGRAVITY +NOBLOCKMAP +NOSECTOR }
    States { Spawn: TNT1 A -1; Stop; }
}

class CaelumWorldPropAppearance : StaticEventHandler
{
    static int SiteForm(Vector3 point,int count=3)
    {
        // Zona, piso y posición dan un resultado reproducible aun en casas apiladas.
        int x=int(Floor(point.X/8)), y=int(Floor(point.Y/8)), z=int(Floor(point.Z/8));
        String map=level.MapName;
        int mapSalt=0;
        for(int i=0;i<int(map.Length());i++)mapSalt=(mapSalt*31+map.ByteAt(i))&65535;
        int h=(x*73856093)^(y*19349663)^(z*83492791)^mapSalt;
        return ((h^(h>>11))&0x7fffffff)%count;
    }

    static void ApplyForm(Actor item,String key,int form)
    {
        if(key.Length()!=0 && form!=0)
            item.A_ChangeModel('None',0,"models/caelum/world/forms",Name(String.Format("%s_%d.obj",key,form)));
    }

    static void Apply(Actor item)
    {
        if(item==null)return;
        if(item is 'CA454Facade31800')
        {
            int look=SiteForm(item.Pos,6);
            item.Scale=(1,1.2);
            item.A_ChangeModel('None',0,"models/caelum/architecture/period",Name(String.Format("town%d.obj",look)));
            return;
        }
        String key=CaelumWorldPropForms.ModelKey(item.GetClassName());
        if(key.Length()==0)return;
        if(key.Left(20)=="environment_ca_tree_" || key.Left(20)=="environment_ca_rock_" || key=="land_resources_fiber_bush")
        {
            item.A_ChangeModel('None',0,"models/caelum/world/natural",Name(String.Format("%s_%d.obj",key,SiteForm(item.Pos,6))));
            return;
        }
        if(item is 'CaelumStashChestVisual')
        {
            let owner=CaelumStashChest(item.master);
            // Al crear un ayudante, el cofre todavía no le asignó su dueño.
            // RefreshChestVisual aplica el acabado conservado tras enlazarlo.
            if(owner!=null)ApplyStorage(owner,item);
            return;
        }
        ApplyForm(item,key,SiteForm(item.Pos));
    }

    static void ApplyStorage(CaelumStashChest owner,Actor visual)
    {
        if(owner.WorldPropFormStamp==0)owner.WorldPropFormStamp=1+SiteForm(owner.Pos);
        ApplyForm(visual,CaelumWorldPropForms.ModelKey(visual.GetClassName()),owner.WorldPropFormStamp-1);
    }

    override void WorldThingSpawned(WorldEvent event)
    {
        Apply(event.Thing);
    }

    override void WorldLoaded(WorldEvent event)
    {
        // Una sola instalación por mapa, incluido un mapa anterior restaurado.
        let hubEvents=CaelumHouseHubEvents(EventHandler.Find("CaelumHouseHubEvents"));
        if(level.MapName=="MAP03" && hubEvents!=null && hubEvents.ShopArtRevision<1)
        {
            CaelumShopArchitecture.Place();
            hubEvents.ShopArtRevision=1;
        }
        if(hubEvents!=null && hubEvents.StreetArtRevision<2)
        {
            if(event.IsSaveGame || event.IsReopen)
            {
                let facades=ThinkerIterator.Create("CA454Facade31800");
                Actor facade;
                while((facade=Actor(facades.Next()))!=null)Apply(facade);
            }
            if(hubEvents.StreetArtRevision<1)CaelumStreetArchitecture.Place();
            hubEvents.StreetArtRevision=2;
        }
        let marks=ThinkerIterator.Create("CaelumWorldArtRevision");
        bool existing=marks.Next()!=null;
        if(hubEvents!=null && hubEvents.NatureArtRevision<2)
        {
            // Sólo en mapas anteriores ya migrados, una vez por nivel.
            if(existing && (event.IsSaveGame || event.IsReopen))
            {
                Actor prop;
                if(hubEvents.NatureArtRevision<1)
                {
                    // La fibra ya deriva de árbol. La primera migración la incluye.
                    let trees=ThinkerIterator.Create("CaelumTreeEnvironmentProp");
                    let rocks=ThinkerIterator.Create("CaelumRockEnvironmentProp");
                    while((prop=Actor(trees.Next()))!=null)Apply(prop);
                    while((prop=Actor(rocks.Next()))!=null)Apply(prop);
                }
                else
                {
                    let fiber=ThinkerIterator.Create("CaelumFiberBush");
                    while((prop=Actor(fiber.Next()))!=null)Apply(prop);
                }
                let garden=ThinkerIterator.Create("CaelumMansionSceneryShrub");
                while((prop=Actor(garden.Next()))!=null)Apply(prop);
            }
            hubEvents.NatureArtRevision=2;
        }
        if(existing)return;
        if(event.IsSaveGame || event.IsReopen)
        {
            // Sólo una vez por mapa histórico: las piezas anteriores carecen de
            // selección visual. GZDoom conserva la malla por instancia al guardar.
            let objects=ThinkerIterator.Create("Actor");
            Actor item;
            while((item=Actor(objects.Next()))!=null)Apply(item);
        }
        Actor.Spawn("CaelumWorldArtRevision",(0,0,0),NO_REPLACE);
    }
}
