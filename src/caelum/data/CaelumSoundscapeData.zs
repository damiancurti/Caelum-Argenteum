// Mezcla local relativa al volumen general del jugador. Cada muestra ya forma parte del juego.
class CaelumSoundscapeData : Object
{
    const OUTSIDE=.28;
    const INSIDE=.08;
    const CANOPY=.17;
    const ROOM=.15;
    const LAYER=.65;
    const FADE_TICS=TICRATE;
    static Sound Place(int sheet,int location)
    {
        if(location==CaelumWorldCatalogue.LOCATION_MANSION || sheet==1)return "caelum/ambience/fire";
        if(location==CaelumWorldCatalogue.LOCATION_SEWERS || location==CaelumWorldCatalogue.LOCATION_MAINTENANCE
           || location==CaelumWorldCatalogue.LOCATION_RESERVOIR || sheet==2 || sheet==37 || sheet==38)return "caelum/ambience/sewer_water";
        if(location==CaelumWorldCatalogue.LOCATION_PORT || location==CaelumWorldCatalogue.LOCATION_COAST
           || sheet==3 || sheet==6 || (sheet>=59 && sheet<=63))return "caelum/ambience/rio_waves";
        if(location==CaelumWorldCatalogue.LOCATION_BUENOS_AIRES || sheet==4 || sheet==5)return "caelum/ambience/crowd_murmur";
        if((sheet>=7 && sheet<=26) || (sheet>=39 && sheet<=49))return "caelum/stock/cricket";
        if(sheet>=50 && sheet<=52)return "caelum/ambience/fire";
        if(sheet>=27 && sheet<=67)return "caelum/weather/wind";
        return "";
    }
}
