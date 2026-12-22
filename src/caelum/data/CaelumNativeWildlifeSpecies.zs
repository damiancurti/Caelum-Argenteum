class CaelumWildManedWolf : CaelumAtlasWildlife
{
    Default { Radius 13; Height 46; Tag "$CA_WILD_MANEDWOLF"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: AGWZ ABCD 8 { Observe(); } Loop;
    Walk: AGWZ EFGHIJKL 3 { Roam(); } Loop;
    Run:
        AGWZ M 1 { Roam(); }
        AGWZ NO 1;
        AGWZ P 1 { Roam(); }
        AGWZ QR 1;
        AGWZ S 1 { Roam(); }
        AGWZ TU 1;
        AGWZ V 1 { Roam(); }
        AGWZ WX 1;
        Loop;
    }
}

class CaelumWildCaiman : CaelumSwimmingWildlife
{
    Default { Radius 18; Height 14; Tag "$CA_WILD_CAIMAN"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: AYAC ABCD 8 { Observe(); } Loop;
    Walk: AYAC EFGHIJKL 3 { Roam(); } Loop;
    }
}

class CaelumWildHornero : CaelumAtlasWildlife
{
    Default { Radius 4; Height 8; Tag "$CA_WILD_HORNERO"; }
    override double Stride() { return 3; }
    override double RangeFromHome() { return 175; }
    States
    {
    Spawn: AHOR ABCD 8 { Observe(); } Loop;
    Walk: AHOR EFGHIJKL 3 { Roam(); } Loop;
    Run:
        AHOR M 1 { Roam(); }
        AHOR NO 1;
        AHOR P 1 { Roam(); }
        AHOR QR 1;
        AHOR S 1 { Roam(); }
        AHOR TU 1;
        AHOR V 1 { Roam(); }
        AHOR WX 1;
        Loop;
    }
}

class CaelumWildPuma : CaelumAtlasWildlife
{
    Default { Radius 14; Height 35; Tag "$CA_WILD_PUMA"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: APUM ABCD 8 { Observe(); } Loop;
    Walk: APUM EFGHIJKL 3 { Roam(); } Loop;
    Run:
        APUM M 1 { Roam(); }
        APUM NO 1;
        APUM P 1 { Roam(); }
        APUM QR 1;
        APUM S 1 { Roam(); }
        APUM TU 1;
        APUM V 1 { Roam(); }
        APUM WX 1;
        Loop;
    }
}

class CaelumWildJaguar : CaelumAtlasWildlife
{
    Default { Radius 16; Height 37; Tag "$CA_WILD_JAGUAR"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: AJAG ABCD 8 { Observe(); } Loop;
    Walk: AJAG EFGHIJKL 3 { Roam(); } Loop;
    Run:
        AJAG M 1 { Roam(); }
        AJAG NO 1;
        AJAG P 1 { Roam(); }
        AJAG QR 1;
        AJAG S 1 { Roam(); }
        AJAG TU 1;
        AJAG V 1 { Roam(); }
        AJAG WX 1;
        Loop;
    }
}

class CaelumWildCondor : CaelumSoaringWildlife
{
    Default { Radius 16; Height 25; Tag "$CA_WILD_CONDOR"; }
    override double Stride() { return 5; }
    override double RangeFromHome() { return 225; }
    States
    {
    Spawn: ACND ABCD 8 { Observe(); } Loop;
    Walk: ACND EFGHIJKL 3 { Roam(); } Loop;
    }
}
