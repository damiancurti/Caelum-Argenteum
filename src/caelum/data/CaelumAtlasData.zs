// Generado a partir de las fichas regionales del autor.
class CaelumAtlasData : Object
{
    const COUNT = 80;
    static clearscope String Destination(int sheet)
    {
        static const String maps[] = {"MAP01", "MAP02", "MAP03", "CABAIRES", "CAAT05", "CAAT06", "CAAT07", "CAAT08", "CAAT09", "CAAT10", "CAAT11", "CAAT12", "CAAT13", "CAAT14", "CAAT15", "CAAT16", "CAAT17", "CAAT18", "CAAT19", "CAAT20", "CAAT21", "CAAT22", "CAAT23", "CAAT24", "CAAT25", "CAAT26", "CAAT27", "CAAT28", "CAAT29", "CAAT30", "CAAT31", "CAAT32", "CAAT33", "CAAT34", "CAAT35", "CAAT36", "CAAT37", "CAAT38", "CAAT39", "CAAT40", "CAAT41", "CAAT42", "CAAT43", "CAAT44", "CAAT45", "CAAT46", "CAAT47", "CAAT48", "CAAT49", "CAAT50", "CAAT51", "CAAT52", "CAAT53", "CAAT54", "CAAT55", "CAAT56", "CAAT57", "CAAT58", "CAAT59", "CAAT60", "CAAT61", "CAAT62", "CAAT63", "CAAT64", "CAAT65", "CAAT66", "CAAT67", "CAAT68", "CAAT69", "CAAT70", "CAAT71", "CAAT72", "CAAT73", "CAAT74", "CAAT75", "CAAT76", "CAAT77", "CAAT78", "CAAT79", "CAAT80"};
        return sheet >= 1 && sheet <= COUNT ? maps[sheet-1] : "";
    }
    static clearscope int Card(int sheet)
    {
        static const int cards[] = {0, 36, 60, 22, 65, 37, 51, 11, 64, 38, 66, 9, 23, 50, 24, 52, 4, 39, 40, 67, 2, 53, 1, 41, 5, 7, 42, 68, 3, 43, 6, 25, 54, 26, 69, 10, 70, 8, 27, 28, 55, 44, 71, 12, 56, 45, 72, 29, 57, 73, 13, 15, 46, 58, 30, 14, 74, 47, 59, 31, 75, 16, 48, 61, 32, 17, 76, 49, 62, 18, 33, 77, 63, 19, 34, 20, 35, -1, 21, -1};
        return sheet >= 1 && sheet <= COUNT ? cards[sheet-1] : -1;
    }
}
