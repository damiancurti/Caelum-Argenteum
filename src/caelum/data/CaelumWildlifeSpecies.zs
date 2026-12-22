class CaelumWildCapybara : CaelumAtlasWildlife
{
    Default { Radius 15; Height 27; Tag "$CA_WILD_CAPYBARA"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: ACPY ABCD 8 { Observe(); } Loop;
    Walk: ACPY EFGHIJKL 3 { Roam(); } Loop;
    Run:
        ACPY M 1 { Roam(); }
        ACPY NO 1;
        ACPY P 1 { Roam(); }
        ACPY QR 1;
        ACPY S 1 { Roam(); }
        ACPY TU 1;
        ACPY V 1 { Roam(); }
        ACPY WX 1;
        Loop;
    }
}

class CaelumWildRhea : CaelumAtlasWildlife
{
    Default { Radius 13; Height 58; Tag "$CA_WILD_RHEA"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: ARHE ABCD 8 { Observe(); } Loop;
    Walk: ARHE EFGHIJKL 3 { Roam(); } Loop;
    Run:
        ARHE M 1 { Roam(); }
        ARHE NO 1;
        ARHE P 1 { Roam(); }
        ARHE QR 1;
        ARHE S 1 { Roam(); }
        ARHE TU 1;
        ARHE V 1 { Roam(); }
        ARHE WX 1;
        Loop;
    }
}

class CaelumWildGuanaco : CaelumAtlasWildlife
{
    Default { Radius 17; Height 66; Tag "$CA_WILD_GUANACO"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: AGUA ABCD 8 { Observe(); } Loop;
    Walk: AGUA EFGHIJKL 3 { Roam(); } Loop;
    Run:
        AGUA M 1 { Roam(); }
        AGUA NO 1;
        AGUA P 1 { Roam(); }
        AGUA QR 1;
        AGUA S 1 { Roam(); }
        AGUA TU 1;
        AGUA V 1 { Roam(); }
        AGUA WX 1;
        Loop;
    }
}

