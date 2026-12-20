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
    static bool Hat(int style)
    {
        static const int hats[]={1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 0, 1, 1, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 0, 0};
        return hats[style]!=0;
    }
}
