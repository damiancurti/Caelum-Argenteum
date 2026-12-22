// Parámetros gráficos en unidades de pantalla y tics. No alteran el clima.
class CaelumWeatherArt : Object
{
    const STEP=12;
    const STRIDE=18;
    const MARK_LIFE=4*TICRATE;
    const DROPS=3;
    const VAPOR=0xcfd6d7;
    const DUST=0xd7c39c;
    const MUD=0x492e20;
    const SNOW=0xa4b5be;
    const RAIN=0x9caab9;
    const PULSE=2*TICRATE;
    const FOOT_WIDTH=3.5;
    const DRIFT_LIMIT=0.42;
    const DRIFT_GAIN=0.012;
    // Los materiales aprobados del atlas (#906) no declaran tipos TERRAIN.
    static clearscope bool SoftGround(Name terrain,String flat)
    {
        return terrain=='CaelumGrass' || terrain=='CaelumSoil' || flat=="CXPASOLI"
            || flat=="CXGRASER" || flat=="CXHOJANE" || flat=="CXARCCHA" || flat=="CXLATERI"
            || flat=="CXPAJSEC" || flat=="CXMANTHO" || flat=="CXCOIRON" || flat=="CXHOJLEN"
            || flat=="CXTURFUE" || flat=="CXTUSSOC";
    }
    static clearscope bool SnowField(String flat){return flat=="CXNIEPOL";}
}
