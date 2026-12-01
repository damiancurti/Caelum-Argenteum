// Generado desde los refugios domésticos publicados.
class CaelumDomesticAnimalHomes : Object
{
    const REVISION=1;
    static int MapIndex(String mapName)
    {
        static const String maps[]={"CABARRAS", "CABAPLAN", "CAAT15", "CAAT27", "CAAT33", "CAAT07", "CAAT08", "CAAT09", "CABAIRES", "MAP03"};
        for(int i=0;i<maps.Size();i++)if(maps[i]==mapName)return i;
        return -1;
    }
    static int CountFor(int mapIndex)
    {
        static const int sizes[]={3, 3, 3, 3, 3, 2, 2, 3, 3, 3};
        return sizes[mapIndex];
    }
    static int Offset(int mapIndex)
    {
        static const int values[]={0, 3, 6, 9, 12, 15, 17, 19, 22, 25};
        return values[mapIndex];
    }
    static vector3 Spot(int mapIndex,int slot)
    {
        static const int coordinates[]={-2975, -17567, 105, 445, 973, 195, -2587, -3121, 135, 8494, -7962, 75, 3054, -2639, 195, -914, 737, 225, 1419, -861, 345, 8510, -8730, 120, 3487, -4844, 75, -12362, -8903, 135, -6821, -1228, 105, 3988, 1214, 315, -5911, -1908, 15, 2455, 1792, 195, -11928, -6578, 105, 24943, 750, 75, 25122, 80, 315, 9366, 6559, 255, 24115, -5170, 165, -7442, -2389, 75, -25497, -4654, 135, -25110, -5324, 285, 2031, 1604, 255, 3288, 2176, 0, 2184, 3408, 90, -25208, 3774, 60, -12216, -9538, 60, -26424, 3774, 60};
        int i=(Offset(mapIndex)+slot)*3;
        return (coordinates[i],coordinates[i+1],coordinates[i+2]);
    }
    static Class<Actor> Breed(int mapIndex,int slot)
    {
        switch(Offset(mapIndex)+slot)
        {
            case 0:return "CaelumDomesticDogCriolloTawny";
            case 1:return "CaelumDomesticCatShorthairTabby";
            case 2:return "CaelumDomesticPigeonRockBlue";
            case 3:return "CaelumDomesticDogMastiffPied";
            case 4:return "CaelumDomesticCatAngoraCream";
            case 5:return "CaelumDomesticPigeonCropperBlack";
            case 6:return "CaelumDomesticDogGreyhoundBrindle";
            case 7:return "CaelumDomesticCatShorthairTuxedo";
            case 8:return "CaelumDomesticPigeonFantailWhite";
            case 9:return "CaelumDomesticDogGreyhoundFawn";
            case 10:return "CaelumDomesticCatAngoraBlue";
            case 11:return "CaelumDomesticPigeonRockRed";
            case 12:return "CaelumDomesticDogCriolloBlack";
            case 13:return "CaelumDomesticCatShorthairTabby";
            case 14:return "CaelumDomesticPigeonCropperPied";
            case 15:return "CaelumDomesticEweCream";
            case 16:return "CaelumDomesticRamBrown";
            case 17:return "CaelumDomesticEweCream";
            case 18:return "CaelumDomesticPigRose";
            case 19:return "CaelumDomesticCowOvero";
            case 20:return "CaelumDomesticCowOvero";
            case 21:return "CaelumDomesticPigRose";
            case 22:return "CaelumDomesticDogMastiffSable";
            case 23:return "CaelumDomesticCatAngoraBlue";
            case 24:return "CaelumDomesticPigeonFantailBronze";
            case 25:return "CaelumDomesticDogCriolloTawny";
            case 26:return "CaelumDomesticCatShorthairTuxedo";
            case 27:return "CaelumDomesticPigeonRockBlue";
        }
        return null;
    }
}
