// Usa las cadencias ya aceptadas con un generador aleatorio propio del poblado.
class CaelumDomesticAnimal : CaelumAtlasWildlife
{
    override int WildlifeRoll(int lo,int hi) { return Random[DomesticFauna](lo,hi); }
}

// El registro es local al mapa y viaja con el estado del hub. Los índices
// publicados de cada animal son permanentes, incluso si se mueve de lugar.
class CaelumDomesticAnimalRoster : Actor
{
    const ROSTER_TID = 32897;
    int InstalledSlots;
    int PopulationRevision;
    static void Install()
    {
        int mapIndex=CaelumDomesticAnimalHomes.MapIndex(level.MapName);
        if(mapIndex<0)return;
        let roster=CaelumDomesticAnimalRoster(ActorIterator.Create(ROSTER_TID,"CaelumDomesticAnimalRoster").Next());
        if(roster==null)
        {
            // El primer ejemplar fija el punto del registro en suelo conocido.
            vector3 home=CaelumDomesticAnimalHomes.Spot(mapIndex,0);
            let floorSector=level.PointInSector(home.XY);
            if(floorSector==null)return;
            roster=CaelumDomesticAnimalRoster(Actor.Spawn("CaelumDomesticAnimalRoster",(home.X,home.Y,floorSector.floorplane.ZatPoint(home.XY)),NO_REPLACE));
            if(roster==null)return;
            roster.ChangeTID(ROSTER_TID);
        }
        if(roster.PopulationRevision>=CaelumDomesticAnimalHomes.REVISION)return;
        int count=CaelumDomesticAnimalHomes.CountFor(mapIndex);
        for(int i=0;i<count;i++)
        {
            int slot=1<<i;
            if((roster.InstalledSlots&slot)!=0)continue;
            vector3 home=CaelumDomesticAnimalHomes.Spot(mapIndex,i);
            let floorSector=level.PointInSector(home.XY);
            if(floorSector==null)continue;
            let animal=Actor.Spawn(CaelumDomesticAnimalHomes.Breed(mapIndex,i),(home.X,home.Y,floorSector.floorplane.ZatPoint(home.XY)),NO_REPLACE);
            if(animal==null)continue;
            animal.Angle=home.Z;
            roster.InstalledSlots|=slot;
        }
        if(roster.InstalledSlots==((1<<count)-1))
            roster.PopulationRevision=CaelumDomesticAnimalHomes.REVISION;
    }
    Default { +NOINTERACTION +NOBLOCKMAP +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
