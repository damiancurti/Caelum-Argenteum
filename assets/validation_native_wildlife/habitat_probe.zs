version "4.14.2"
class NativeWildlifeAudit : StaticEventHandler
{
    override void NetworkProcess(ConsoleEvent event)
    {
        if(event.Name != "wildlife979") return;
        let site = CaelumAtlasSite.Journal();
        let iterator = ThinkerIterator.Create("CaelumAtlasWildlife");
        CaelumAtlasWildlife animal;
        int count = 0;
        while ((animal = CaelumAtlasWildlife(iterator.Next())) != null)
        {
            count++;
            double submersion = -9999, depth = 0;
            let sector = level.PointInSector(animal.Pos.XY);
            int invalid = animal.Target != null || animal.bSolid || animal.bCountKill ||
                animal.bShootable || animal.bIsMonster || sector == null;
            if (sector != null)
            {
                for (int i = 0; i < sector.Get3DFloorCount(); i++)
                {
                    let water = sector.Get3DFloor(i);
                    if (water == null || !(water.flags & F3DFloor.FF_EXISTS) ||
                        !(water.flags & F3DFloor.FF_SWIMMABLE)) continue;
                    double top = water.top.ZatPoint(animal.Pos.XY);
                    double bottom = water.bottom.ZatPoint(animal.Pos.XY);
                    if (animal.Pos.Z + animal.Height < bottom || animal.Pos.Z > top) continue;
                    submersion = top - animal.Pos.Z;
                    depth = top - bottom;
                    break;
                }
            }
            Console.Printf("SPECIES979 %s %.0f %.0f %.2f %.2f %.2f %.2f %.2f %.2f %.2f %.2f %.2f %d %d",
                animal.GetClassName(),animal.Home.X,animal.Home.Y,animal.Pos.X,animal.Pos.Y,
                animal.Pos.Z,animal.Height,animal.Pos.Z-animal.FloorZ,
                animal.CeilingZ-animal.Pos.Z-animal.Height,submersion,depth,animal.RangeFromHome(),
                animal.WaterLevel,invalid);
        }
        Console.Printf("WILD979 %s count=%d revision=%d",level.MapName,count,site==null?-1:site.WildlifeRevision);
    }
}
