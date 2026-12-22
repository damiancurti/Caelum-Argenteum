class CaelumDomesticDogCriolloTawny : CaelumDomesticAnimal
{
    Default { Radius 5; Height 26; RenderRadius 27; Tag "$CA_DOMESTIC_DOGCRIOLLOTAWNY"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: D001 ABCD 8 { Observe(); } Loop;
    Walk: D001 EFGHIJKL 3 { Roam(); } Loop;
    Run:
        D001 M 1 { Roam(); }
        D001 NO 1;
        D001 P 1 { Roam(); }
        D001 QR 1;
        D001 S 1 { Roam(); }
        D001 TU 1;
        D001 V 1 { Roam(); }
        D001 WX 1;
        Loop;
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
    Run:
        D002 M 1 { Roam(); }
        D002 NO 1;
        D002 P 1 { Roam(); }
        D002 QR 1;
        D002 S 1 { Roam(); }
        D002 TU 1;
        D002 V 1 { Roam(); }
        D002 WX 1;
        Loop;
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
    Run:
        D003 M 1 { Roam(); }
        D003 NO 1;
        D003 P 1 { Roam(); }
        D003 QR 1;
        D003 S 1 { Roam(); }
        D003 TU 1;
        D003 V 1 { Roam(); }
        D003 WX 1;
        Loop;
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
    Run:
        D004 M 1 { Roam(); }
        D004 NO 1;
        D004 P 1 { Roam(); }
        D004 QR 1;
        D004 S 1 { Roam(); }
        D004 TU 1;
        D004 V 1 { Roam(); }
        D004 WX 1;
        Loop;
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
    Run:
        D005 M 1 { Roam(); }
        D005 NO 1;
        D005 P 1 { Roam(); }
        D005 QR 1;
        D005 S 1 { Roam(); }
        D005 TU 1;
        D005 V 1 { Roam(); }
        D005 WX 1;
        Loop;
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
    Run:
        D006 M 1 { Roam(); }
        D006 NO 1;
        D006 P 1 { Roam(); }
        D006 QR 1;
        D006 S 1 { Roam(); }
        D006 TU 1;
        D006 V 1 { Roam(); }
        D006 WX 1;
        Loop;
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
    Run:
        D007 M 1 { Roam(); }
        D007 NO 1;
        D007 P 1 { Roam(); }
        D007 QR 1;
        D007 S 1 { Roam(); }
        D007 TU 1;
        D007 V 1 { Roam(); }
        D007 WX 1;
        Loop;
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
    Run:
        D008 M 1 { Roam(); }
        D008 NO 1;
        D008 P 1 { Roam(); }
        D008 QR 1;
        D008 S 1 { Roam(); }
        D008 TU 1;
        D008 V 1 { Roam(); }
        D008 WX 1;
        Loop;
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
    Run:
        D009 M 1 { Roam(); }
        D009 NO 1;
        D009 P 1 { Roam(); }
        D009 QR 1;
        D009 S 1 { Roam(); }
        D009 TU 1;
        D009 V 1 { Roam(); }
        D009 WX 1;
        Loop;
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
    Run:
        D010 M 1 { Roam(); }
        D010 NO 1;
        D010 P 1 { Roam(); }
        D010 QR 1;
        D010 S 1 { Roam(); }
        D010 TU 1;
        D010 V 1 { Roam(); }
        D010 WX 1;
        Loop;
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
    Run:
        D011 M 1 { Roam(); }
        D011 NO 1;
        D011 P 1 { Roam(); }
        D011 QR 1;
        D011 S 1 { Roam(); }
        D011 TU 1;
        D011 V 1 { Roam(); }
        D011 WX 1;
        Loop;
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
    Run:
        D012 M 1 { Roam(); }
        D012 NO 1;
        D012 P 1 { Roam(); }
        D012 QR 1;
        D012 S 1 { Roam(); }
        D012 TU 1;
        D012 V 1 { Roam(); }
        D012 WX 1;
        Loop;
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
    Run:
        D013 M 1 { Roam(); }
        D013 NO 1;
        D013 P 1 { Roam(); }
        D013 QR 1;
        D013 S 1 { Roam(); }
        D013 TU 1;
        D013 V 1 { Roam(); }
        D013 WX 1;
        Loop;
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
    Run:
        D014 M 1 { Roam(); }
        D014 NO 1;
        D014 P 1 { Roam(); }
        D014 QR 1;
        D014 S 1 { Roam(); }
        D014 TU 1;
        D014 V 1 { Roam(); }
        D014 WX 1;
        Loop;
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
    Run:
        D015 M 1 { Roam(); }
        D015 NO 1;
        D015 P 1 { Roam(); }
        D015 QR 1;
        D015 S 1 { Roam(); }
        D015 TU 1;
        D015 V 1 { Roam(); }
        D015 WX 1;
        Loop;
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
    Run:
        D016 M 1 { Roam(); }
        D016 NO 1;
        D016 P 1 { Roam(); }
        D016 QR 1;
        D016 S 1 { Roam(); }
        D016 TU 1;
        D016 V 1 { Roam(); }
        D016 WX 1;
        Loop;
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
    Run:
        D017 M 1 { Roam(); }
        D017 NO 1;
        D017 P 1 { Roam(); }
        D017 QR 1;
        D017 S 1 { Roam(); }
        D017 TU 1;
        D017 V 1 { Roam(); }
        D017 WX 1;
        Loop;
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
    Run:
        D018 M 1 { Roam(); }
        D018 NO 1;
        D018 P 1 { Roam(); }
        D018 QR 1;
        D018 S 1 { Roam(); }
        D018 TU 1;
        D018 V 1 { Roam(); }
        D018 WX 1;
        Loop;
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
    Run:
        D019 M 1 { Roam(); }
        D019 NO 1;
        D019 P 1 { Roam(); }
        D019 QR 1;
        D019 S 1 { Roam(); }
        D019 TU 1;
        D019 V 1 { Roam(); }
        D019 WX 1;
        Loop;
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
    Run:
        D020 M 1 { Roam(); }
        D020 NO 1;
        D020 P 1 { Roam(); }
        D020 QR 1;
        D020 S 1 { Roam(); }
        D020 TU 1;
        D020 V 1 { Roam(); }
        D020 WX 1;
        Loop;
    }
}
