// Generado por regional_horizons.py. Solo presentación, sin efectos sobre el clima.
class CaelumSceneryData : Object
{
    const CLOUD_COVER = 0.5;
    const WIND_SCROLL = 0.0035;
    const TWILIGHT = 0.65;
    static clearscope int Corridor(String map)
    {
        if(map.Left(6)=="TCOAST")return 6;
        if(map.Left(3)=="CAR")return 2;
        if(map.Left(4)=="CAT4")return 6;
        if(map.Left(3)=="CAT")return 2;
        return 0;
    }
    static clearscope int Landscape(int sheet)
    {
        static const int view[] = {0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 2, 2, 10, 9, 9, 9, 9, 9, 12, 12, 12, 2, 12, 12, 12, 12, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 0, 0, 5, 0, 10, 10, 10, 10, 5, 5, 5, 5, 5, -1, -1, -1, 11, 11, 3, 3, 11, 6, 6, 6, 6, 6, 6, 7, 0, 0, 0, 0, 0, 0, 0, 0, 8, 8, 8, 8, 8, 0, 0, 0};
        return sheet>=1 && sheet<=view.Size()?view[sheet-1]:0;
    }
}
