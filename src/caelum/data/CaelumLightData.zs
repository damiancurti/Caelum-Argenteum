// #1133. Referencia de una calle de Barracas, en unidades de luz del sector.
class CaelumLightData : Object
{
    const REF_DAY=208;
    const REF_NIGHT=144;
    const REF_STORM=112;
    const CLEAR_AIM=192;
    const MAX_LOSS=0.5;
    const RECOVERY=0.5;
    const DARK_SECONDS=30;
    const LIGHT_SECONDS=5;

    // Tamaño máximo y centro de CAWISP y CAEMBER en live_materials.gldefs.
    const WISP_SIZE=94;
    const WISP_Z=50;
    const EMBER_SIZE=72;
    const EMBER_Z=72;
    const FIRE=0;
    const LIGHT=1;
    // GZDoom duplica el tamaño nativo al calcular el radio en el mundo.
    const RADIUS_SCALE=2;
    const EXTRA_LIGHT_UNIT=16;

    static int Daylight(CaelumWeatherSample sample,double hour)
    {
        double span=CaelumSceneryData.TWILIGHT;
        double sun=Clamp((Min(hour-sample.DawnHour,sample.DuskHour-hour)+span)/(2*span),0.,1.);
        sun=sun*sun*(3-2*sun);
        double threshold=CaelumSceneryData.CLOUD_COVER;
        double cover=sample.PrecipitationMmPerHour>0 ? 1. :
            Clamp((sample.CloudFraction-threshold)/(1.-threshold),0.,1.);
        return int(Floor(.5+REF_NIGHT+sun*(REF_DAY-REF_NIGHT)-cover*(REF_NIGHT-REF_STORM)));
    }
}
