// Generado desde los planos regionales del atlas.
class CaelumWildlifePlacement : Object play
{
    static Class<Actor> Species(int index)
    {
        switch(index)
        {
        case 0: return "CaelumWildCapybara";
        case 1: return "CaelumWildGuanaco";
        case 2: return "CaelumWildRhea";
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
            2,-12736,4096,350,
            2,-12928,4320,11,
            2,-12896,4032,107,
            2,6464,128,304,
            2,6592,352,1,
            2,6176,128,30
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet8()
    {
        static const int spots[] = {
            2,16192,1056,302,
            2,16384,1216,101,
            2,16032,832,19,
            2,-20256,-5408,135,
            2,-20032,-5248,302,
            2,-20288,-5600,338
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet9()
    {
        static const int spots[] = {
            2,-8480,-2464,69,
            2,-8320,-2560,353,
            2,-8448,-2624,250,
            2,992,2048,76,
            2,736,1984,285,
            2,896,2304,0
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet10()
    {
        static const int spots[] = {
            2,18912,-128,304,
            2,19104,64,335,
            2,19040,-352,200,
            2,14176,-960,246,
            2,13888,-960,219,
            2,13920,-1088,87
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet11()
    {
        static const int spots[] = {
            2,-8928,-5856,37,
            2,-8960,-6112,65,
            2,-9184,-5856,6,
            2,16704,15808,277,
            2,16768,15552,24,
            2,16832,16064,219
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet12()
    {
        static const int spots[] = {
            2,8096,1824,237,
            2,8032,1504,6,
            2,8256,1728,85,
            2,-9952,15008,209,
            2,-10016,14688,190,
            2,-10272,15040,152
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet13()
    {
        static const int spots[] = {
            2,15328,1888,204,
            2,15328,2144,155,
            2,15296,1600,350,
            2,16256,5600,352,
            2,16032,5440,276,
            2,16416,5632,258
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet19()
    {
        static const int spots[] = {
            0,10560,-928,275,
            0,10720,-832,225,
            0,10336,-800,83,
            0,12640,5120,330,
            0,12416,5088,186,
            0,12896,5248,69
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet20()
    {
        static const int spots[] = {
            0,9728,128,119,
            0,9536,128,321,
            0,9632,-64,199,
            0,896,10816,128,
            0,608,10784,256,
            0,1088,10976,274
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet21()
    {
        static const int spots[] = {
            0,13440,7296,285,
            0,13280,7424,354,
            0,13632,7488,342,
            0,-6816,3072,199,
            0,-7104,3040,66,
            0,-6656,2912,161
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet22()
    {
        static const int spots[] = {
            2,17888,6144,64,
            2,17888,6368,158,
            2,17920,5856,219,
            2,11648,-5984,329,
            2,11552,-5792,220,
            2,11424,-5760,338
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet23()
    {
        static const int spots[] = {
            0,20576,4704,295,
            0,20736,4960,26,
            0,20832,4608,336,
            0,9024,-8576,106,
            0,8832,-8576,125,
            0,9184,-8640,152
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet24()
    {
        static const int spots[] = {
            0,11968,64,289,
            0,11712,-32,210,
            0,11968,-128,120,
            0,-16736,2560,23,
            0,-16960,2528,73,
            0,-16896,2400,46
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet25()
    {
        static const int spots[] = {
            0,16576,-2144,185,
            0,16640,-1856,68,
            0,16480,-2016,59,
            0,17664,6624,120,
            0,17472,6784,27,
            0,17472,6432,168
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet26()
    {
        static const int spots[] = {
            0,-6496,3488,327,
            0,-6688,3456,223,
            0,-6560,3296,177,
            0,-9952,-8608,130,
            0,-10112,-8448,297,
            0,-9952,-8832,141
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet29()
    {
        static const int spots[] = {
            1,-15456,3360,150,
            1,-15296,3584,342,
            1,-15744,3392,36,
            1,-160,-11072,85,
            1,-128,-10752,228,
            1,-224,-11296,155
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet31()
    {
        static const int spots[] = {
            1,14496,-2528,302,
            1,14688,-2720,311,
            1,14368,-2720,209,
            1,7904,2496,21,
            1,7968,2304,134,
            1,7904,2816,222
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet34()
    {
        static const int spots[] = {
            1,7840,3584,109,
            1,7744,3328,60,
            1,8000,3712,25,
            1,-2464,-1792,159,
            1,-2176,-1824,117,
            1,-2272,-1952,258
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet42()
    {
        static const int spots[] = {
            0,-12032,2880,348,
            0,-11840,2976,278,
            0,-12256,2752,189,
            0,-5536,-8544,177,
            0,-5440,-8320,260,
            0,-5760,-8448,300
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet44()
    {
        static const int spots[] = {
            0,7584,-12320,37,
            0,7328,-12192,185,
            0,7744,-12448,248,
            0,-10592,-4352,272,
            0,-10752,-4096,250,
            0,-10432,-4224,276
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet53()
    {
        static const int spots[] = {
            1,-11968,6016,97,
            1,-11776,6080,205,
            1,-11936,5824,283,
            1,-13056,2080,250,
            1,-12832,1888,259,
            1,-13248,2240,284
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet54()
    {
        static const int spots[] = {
            1,-20672,-7360,9,
            1,-20800,-7616,320,
            1,-20960,-7328,354,
            1,-9888,-7328,349,
            1,-9952,-7552,344,
            1,-10048,-7424,83
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet56()
    {
        static const int spots[] = {
            1,-14336,8384,76,
            1,-14176,8160,322,
            1,-14464,8288,350,
            1,13024,2304,350,
            1,12864,2496,345,
            1,12768,2336,221
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet57()
    {
        static const int spots[] = {
            1,9696,320,208,
            1,9824,416,145,
            1,9696,160,349,
            1,-10208,5440,283,
            1,-10016,5216,212,
            1,-10208,5696,203
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Sheet58()
    {
        static const int spots[] = {
            1,-21408,128,177,
            1,-21440,-96,235,
            1,-21632,96,78,
            1,-12640,-5120,339,
            1,-12928,-5056,251,
            1,-12384,-5184,50
        };
        for(int i=0;i<spots.Size();i+=4) Place(spots[i],spots[i+1],spots[i+2],spots[i+3]);
    }
    static void Install(int sheet)
    {
        switch(sheet)
        {
        case 7: Sheet7(); break;
        case 8: Sheet8(); break;
        case 9: Sheet9(); break;
        case 10: Sheet10(); break;
        case 11: Sheet11(); break;
        case 12: Sheet12(); break;
        case 13: Sheet13(); break;
        case 19: Sheet19(); break;
        case 20: Sheet20(); break;
        case 21: Sheet21(); break;
        case 22: Sheet22(); break;
        case 23: Sheet23(); break;
        case 24: Sheet24(); break;
        case 25: Sheet25(); break;
        case 26: Sheet26(); break;
        case 29: Sheet29(); break;
        case 31: Sheet31(); break;
        case 34: Sheet34(); break;
        case 42: Sheet42(); break;
        case 44: Sheet44(); break;
        case 53: Sheet53(); break;
        case 54: Sheet54(); break;
        case 56: Sheet56(); break;
        case 57: Sheet57(); break;
        case 58: Sheet58(); break;
        }
    }
}
