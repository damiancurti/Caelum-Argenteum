// Una marca por nivel evita buscar nuevamente las piezas de un guardado migrado.
class CaelumWorldArtRevision : Actor
{
    Default { +NOINTERACTION +NOGRAVITY +NOBLOCKMAP +NOSECTOR }
    States { Spawn: TNT1 A -1; Stop; }
}

class CaelumWorldPropAppearance : StaticEventHandler
{
    static int SiteForm(Vector3 point)
    {
        // Zona, piso y posición dan un resultado reproducible aun en casas apiladas.
        int x=int(Floor(point.X/8)), y=int(Floor(point.Y/8)), z=int(Floor(point.Z/8));
        String map=level.MapName;
        int mapSalt=0;
        for(int i=0;i<int(map.Length());i++)mapSalt=(mapSalt*31+map.ByteAt(i))&65535;
        int h=(x*73856093)^(y*19349663)^(z*83492791)^mapSalt;
        return ((h^(h>>11))&0x7fffffff)%3;
    }

    static void ApplyForm(Actor item,String key,int form)
    {
        if(key.Length()!=0 && (form!=0 || key=="land_resources_fiber_bush"))
            item.A_ChangeModel('None',0,"models/caelum/world/forms",Name(String.Format("%s_%d.obj",key,form)));
    }

    static void Apply(Actor item)
    {
        if(item==null)return;
        String key=CaelumWorldPropForms.ModelKey(item.GetClassName());
        if(key.Length()==0)return;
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
        let marks=ThinkerIterator.Create("CaelumWorldArtRevision");
        if(marks.Next()!=null)return;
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
