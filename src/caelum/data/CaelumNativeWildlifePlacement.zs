// Generado desde los planos regionales del atlas.
class CaelumNativeWildlifePlacement : Object play
{
    static Class<Actor> Species(int index)
    {
        switch(index)
        {
        case 0: return "CaelumWildCaiman";
        case 1: return "CaelumWildCondor";
        case 2: return "CaelumWildHornero";
        case 3: return "CaelumWildJaguar";
        case 4: return "CaelumWildManedWolf";
        case 5: return "CaelumWildPuma";
        }
        return null;
    }
    static void Place(int kind,int x,int y,int angle)
    {
        vector2 point=(x,y);
        let surface=level.PointInSector(point);
        if(surface==null)return;
        double z=surface.floorplane.ZatPoint(point);
        let placed=Actor.Spawn(Species(kind),(x,y,z),NO_REPLACE);
        if(placed!=null)placed.Angle=angle;
    }
    static void Sheet7()
    {
        static const int spots[] = {
            2,11104,-6176,253,
            2,-21568,-2144,309,
            2,14976,-4224,351,
            2,-11872,6400,79
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet9()
    {
        static const int spots[] = {
            2,13952,10816,30,
            2,-9600,-10752,232,
            2,20480,-128,148,
            2,15520,9312,269
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet10()
    {
        static const int spots[] = {
            2,10752,3808,157,
            2,-6720,6752,234,
            2,14528,6560,202,
            2,-5664,1664,211
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet13()
    {
        static const int spots[] = {
            2,-6208,-6976,39,
            2,19008,5600,103,
            2,11776,-4576,178,
            2,13664,4800,137
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet16()
    {
        static const int spots[] = {
            5,-11808,10752,200,
            5,-15840,1344,94
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet19()
    {
        static const int spots[] = {
            0,5404,-16018,37,
            0,-27422,-1589,116
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet20()
    {
        static const int spots[] = {
            4,5568,5888,281,
            4,-7616,-7424,328
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet22()
    {
        static const int spots[] = {
            4,17280,2624,9,
            4,-7168,-1856,74,
            2,-14336,-5824,113,
            2,-9664,-4224,130,
            2,-4160,-9152,202,
            2,-11616,7808,165
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet24()
    {
        static const int spots[] = {
            4,-15008,-2112,223,
            4,-13056,-448,344,
            0,-15811,-5179,208,
            0,15933,6931,18
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet29()
    {
        static const int spots[] = {
            5,-6912,1824,171,
            5,-16672,-992,139,
            1,4800,-10432,176,
            1,19296,-4768,66
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet31()
    {
        static const int spots[] = {
            1,2240,1184,221,
            1,1152,-896,132
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet34()
    {
        static const int spots[] = {
            1,-4096,-2560,304,
            1,-16832,-5152,92
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet39()
    {
        static const int spots[] = {
            3,5664,-9696,114,
            3,-10272,4352,359
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet41()
    {
        static const int spots[] = {
            4,15808,11136,274,
            4,21952,11616,179,
            3,9088,-96,252,
            3,-4960,-8800,134
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet42()
    {
        static const int spots[] = {
            0,-1881,8268,140,
            0,-24099,-3608,111
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet44()
    {
        static const int spots[] = {
            4,13280,-6880,157,
            4,10656,-5024,323,
            0,-9030,-2401,0,
            0,-14630,12187,30
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet45()
    {
        static const int spots[] = {
            3,-7968,-6400,215,
            3,-9184,-2336,45
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet46()
    {
        static const int spots[] = {
            3,4768,-8000,109,
            3,-17088,-800,203
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet49()
    {
        static const int spots[] = {
            3,-3616,1536,37,
            3,-12928,4896,359
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet53()
    {
        static const int spots[] = {
            5,21856,6464,275,
            5,-21120,-5920,335
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet55()
    {
        static const int spots[] = {
            5,-13920,-5696,115,
            5,-7712,2720,306,
            1,22880,-32,108,
            1,480,10176,207
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet56()
    {
        static const int spots[] = {
            5,992,2976,37,
            5,416,-6496,342,
            1,17024,-1376,172,
            1,-17920,9664,13
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Install(int sheet)
    {
        switch(sheet)
        {
        case 7: Sheet7(); break;
        case 9: Sheet9(); break;
        case 10: Sheet10(); break;
        case 13: Sheet13(); break;
        case 16: Sheet16(); break;
        case 19: Sheet19(); break;
        case 20: Sheet20(); break;
        case 22: Sheet22(); break;
        case 24: Sheet24(); break;
        case 29: Sheet29(); break;
        case 31: Sheet31(); break;
        case 34: Sheet34(); break;
        case 39: Sheet39(); break;
        case 41: Sheet41(); break;
        case 42: Sheet42(); break;
        case 44: Sheet44(); break;
        case 45: Sheet45(); break;
        case 46: Sheet46(); break;
        case 49: Sheet49(); break;
        case 53: Sheet53(); break;
        case 55: Sheet55(); break;
        case 56: Sheet56(); break;
        }
    }
}
