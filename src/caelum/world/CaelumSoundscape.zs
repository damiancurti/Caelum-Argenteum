// Cada jugador usa sólo su propia muestra meteorológica. Un aviso o una compra
// tiene prioridad y la pista se recupera al quedar libre el canal.
class CaelumSoundscape : Object play
{
    Sound Place,Accent,Playing[2];
    double Gain[2],Wanted[2];
    int LastShelter,SampleAt,RetryAt[2];
    String World;
    void Sample(CaelumPlayer user,CaelumWeatherState weather,int shelter)
    {
        int sheet=CaelumChartRoute.Here(level.MapName);
        int id=CaelumWorldCatalogue.LocationForMap(level.MapName);
        if(World!=level.MapName || level.maptime<SampleAt){RetryAt[0]=0;RetryAt[1]=0;}
        World=level.MapName;SampleAt=level.maptime;LastShelter=shelter;
        Place=CaelumSoundscapeData.Place(sheet,id);Accent="";
        bool room=shelter==CaelumWeatherRules.UNDERGROUND || shelter==CaelumWeatherRules.LIMBO;
        bool outside=shelter==CaelumWeatherRules.OPEN;
        bool port=id==CaelumWorldCatalogue.LOCATION_PORT || sheet==3;
        if(CaelumHouseHubData.HouseForMap(level.MapName)>=0)outside=false;
        double levelGain=room?CaelumSoundscapeData.ROOM:outside?CaelumSoundscapeData.OUTSIDE:
            shelter==CaelumWeatherRules.CANOPY?CaelumSoundscapeData.CANOPY:CaelumSoundscapeData.INSIDE;
        if(port && outside && !CaelumBattleConsequences.Closed(user))Accent="caelum/ambience/crowd_murmur";
        if(!room && Place!="" && weather!=null && weather.Outside!=null && weather.Outside.Available)
        {
            if(weather.Outside.PrecipitationMmPerHour>0)Accent="caelum/weather/rain_soft";
            else if(Accent=="" && Place!="caelum/weather/wind" && weather.Outside.WindSpeedKmh>0)
                Accent="caelum/weather/wind";
        }
        let slider=CVar.GetCVar("ca_ambience",user.player);
        Wanted[0]=levelGain*(slider==null?1.:Clamp(slider.GetFloat(),0.,1.));
        Wanted[1]=Wanted[0]*CaelumSoundscapeData.LAYER;
    }
    void Mix(CaelumPlayer user,int n,int channel,Sound cue)
    {
        if(Playing[n]!="" && !user.IsActorPlayingSound(channel,Playing[n])){Playing[n]="";Gain[n]=0;}
        if(Playing[n]=="" && (cue=="" || Wanted[n]<=0 || level.maptime<RetryAt[n] || user.IsActorPlayingSound(channel)))return;
        if(Playing[n]=="")Playing[n]=cue;
        double target=cue==Playing[n]?Wanted[n]:0;
        double step=CaelumSoundscapeData.OUTSIDE/CaelumSoundscapeData.FADE_TICS;
        double old=Gain[n];Gain[n]+=Clamp(target-Gain[n],-step,step);
        if(Gain[n]<=0){user.A_StopSound(channel);Playing[n]="";return;}
        if(old<=0)
        {
            RetryAt[n]=level.maptime+TICRATE;
            user.A_StartSound(Playing[n],channel,CHANF_LOOP|CHANF_UI,Gain[n],ATTN_NONE);
        }
        else if(old!=Gain[n])user.A_SoundVolume(channel,Gain[n]);
    }
    void Step(CaelumPlayer user)
    {
        if(consoleplayer<0 || players[consoleplayer].mo!=user || user.player==null || !user.CharacterCreationComplete)return;
        let weather=CaelumWeatherState(user.FindInventory("CaelumWeatherState"));
        int shelter=weather==null?CaelumWeatherRules.OPEN:weather.Shelter;
        if(World!=level.MapName || LastShelter!=shelter || level.maptime-SampleAt>=TICRATE || level.maptime<SampleAt)
            Sample(user,weather,shelter);
        Mix(user,0,CHAN_7,Place);Mix(user,1,CHAN_6,Accent);
    }
}
