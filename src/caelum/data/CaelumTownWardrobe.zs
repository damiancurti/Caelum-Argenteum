// Generado a partir de wardrobes.txt. Cada oficio tiene tres cortes.
class CaelumTownWardrobe : Object
{
    const CUTS=3;
    const GROCER=0;
    const BLADES=1;
    const GUNS=2;
    const JEWELER=3;
    const ARMORER=4;
    const ARCANE=5;
    const BOOKS=6;
    const TAILOR=7;
    const WITNESS=8;
    const RENTAL=9;
    const ARENA=10;
    const SPIRIT=11;
    const GUIDE=12;
    const MOON=13;
    const FIRST=101;
    const SAMPLES=42;
    const HOLD=3;
    static int Gesture(int role)
    {
        static const int poses[]={3, 0, 1, 2, 1, 2, 4, 4, 4, 3, 5, 5, 4, -1};
        return role<0 || role>=14?-1:poses[role];
    }
    static String Prop(int role)
    {
        switch(Gesture(role))
        {
            case 0: return "hammer.iqm";
            default: return "";
        }
    }
    static String ToolGrip(int role)
    {
        switch(Gesture(role))
        {
            case 0: return "edge";
            default: return "";
        }
    }
    static bool Hat(int style)
    {
        static const int hats[]={1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0};
        return hats[style]!=0;
    }
}
