class CaelumDomesticDogCriolloTawny : CaelumDomesticAnimal
{
    Default { Radius 5; Height 26; RenderRadius 27; Tag "$CA_DOMESTIC_DOGCRIOLLOTAWNY"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D001 ABCD 8 { Observe(); } Loop;
    Walk: D001 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticDogCriolloBlack : CaelumDomesticAnimal
{
    Default { Radius 5; Height 26; RenderRadius 27; Tag "$CA_DOMESTIC_DOGCRIOLLOBLACK"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D002 ABCD 8 { Observe(); } Loop;
    Walk: D002 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticDogGreyhoundFawn : CaelumDomesticAnimal
{
    Default { Radius 5; Height 27; RenderRadius 33; Tag "$CA_DOMESTIC_DOGGREYHOUNDFAWN"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D003 ABCD 8 { Observe(); } Loop;
    Walk: D003 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticDogGreyhoundBrindle : CaelumDomesticAnimal
{
    Default { Radius 5; Height 27; RenderRadius 33; Tag "$CA_DOMESTIC_DOGGREYHOUNDBRINDLE"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D004 ABCD 8 { Observe(); } Loop;
    Walk: D004 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticDogMastiffPied : CaelumDomesticAnimal
{
    Default { Radius 9; Height 27; RenderRadius 30; Tag "$CA_DOMESTIC_DOGMASTIFFPIED"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D005 ABCD 8 { Observe(); } Loop;
    Walk: D005 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticDogMastiffSable : CaelumDomesticAnimal
{
    Default { Radius 9; Height 27; RenderRadius 30; Tag "$CA_DOMESTIC_DOGMASTIFFSABLE"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D006 ABCD 8 { Observe(); } Loop;
    Walk: D006 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticCatShorthairTabby : CaelumDomesticAnimal
{
    Default { Radius 3; Height 13; RenderRadius 15; Tag "$CA_DOMESTIC_CATSHORTHAIRTABBY"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D007 ABCD 8 { Observe(); } Loop;
    Walk: D007 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticCatShorthairTuxedo : CaelumDomesticAnimal
{
    Default { Radius 3; Height 13; RenderRadius 15; Tag "$CA_DOMESTIC_CATSHORTHAIRTUXEDO"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D008 ABCD 8 { Observe(); } Loop;
    Walk: D008 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticCatAngoraCream : CaelumDomesticAnimal
{
    Default { Radius 3; Height 14; RenderRadius 16; Tag "$CA_DOMESTIC_CATANGORACREAM"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D009 ABCD 8 { Observe(); } Loop;
    Walk: D009 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticCatAngoraBlue : CaelumDomesticAnimal
{
    Default { Radius 3; Height 14; RenderRadius 16; Tag "$CA_DOMESTIC_CATANGORABLUE"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D010 ABCD 8 { Observe(); } Loop;
    Walk: D010 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigeonRockBlue : CaelumDomesticAnimal
{
    Default { Radius 3; Height 11; RenderRadius 12; Tag "$CA_DOMESTIC_PIGEONROCKBLUE"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D011 ABCD 8 { Observe(); } Loop;
    Walk: D011 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigeonRockRed : CaelumDomesticAnimal
{
    Default { Radius 3; Height 11; RenderRadius 12; Tag "$CA_DOMESTIC_PIGEONROCKRED"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D012 ABCD 8 { Observe(); } Loop;
    Walk: D012 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigeonCropperBlack : CaelumDomesticAnimal
{
    Default { Radius 4; Height 12; RenderRadius 13; Tag "$CA_DOMESTIC_PIGEONCROPPERBLACK"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D013 ABCD 8 { Observe(); } Loop;
    Walk: D013 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigeonCropperPied : CaelumDomesticAnimal
{
    Default { Radius 4; Height 12; RenderRadius 13; Tag "$CA_DOMESTIC_PIGEONCROPPERPIED"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D014 ABCD 8 { Observe(); } Loop;
    Walk: D014 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigeonFantailWhite : CaelumDomesticAnimal
{
    Default { Radius 5; Height 12; RenderRadius 11; Tag "$CA_DOMESTIC_PIGEONFANTAILWHITE"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D015 ABCD 8 { Observe(); } Loop;
    Walk: D015 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigeonFantailBronze : CaelumDomesticAnimal
{
    Default { Radius 5; Height 12; RenderRadius 11; Tag "$CA_DOMESTIC_PIGEONFANTAILBRONZE"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D016 ABCD 8 { Observe(); } Loop;
    Walk: D016 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticEweCream : CaelumDomesticAnimal
{
    Default { Radius 11; Height 31; RenderRadius 35; Tag "$CA_DOMESTIC_EWECREAM"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D017 ABCD 8 { Observe(); } Loop;
    Walk: D017 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticRamBrown : CaelumDomesticAnimal
{
    Default { Radius 13; Height 37; RenderRadius 39; Tag "$CA_DOMESTIC_RAMBROWN"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D018 ABCD 8 { Observe(); } Loop;
    Walk: D018 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticCowOvero : CaelumDomesticAnimal
{
    Default { Radius 18; Height 58; RenderRadius 55; Tag "$CA_DOMESTIC_COWOVERO"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D019 ABCD 8 { Observe(); } Loop;
    Walk: D019 EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumDomesticPigRose : CaelumDomesticAnimal
{
    Default { Radius 8; Height 20; RenderRadius 29; Tag "$CA_DOMESTIC_PIGROSE"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: D020 ABCD 8 { Observe(); } Loop;
    Walk: D020 EFGHIJKL 3 { Roam(); } Loop;
    }
}
