class CaelumWildCapybara : CaelumAtlasWildlife
{
    Default { Radius 15; Height 27; Tag "$CA_WILD_CAPYBARA"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: ACPY ABCD 8 { Observe(); } Loop;
    Walk: ACPY EFGHIJKL 3 { Roam(); } Loop;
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
    }
}

