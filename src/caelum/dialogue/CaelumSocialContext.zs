// Una consulta por intercambio. Sólo se vuelven a comprobar los hechos
// necesarios al pasar al turno siguiente, sin poblar ni reponer comercios.
class CaelumSocialContext : Object play
{
    bool Port, Aires, Square, Wind, Shut, Restoring, OpenAgain, Casualty;
    int Sky, Control, Food, Water, GameTopic, PlayTopic;
    CaelumCityMerchant Vendor;

    static bool InsideSquare(vector3 p)
    {
        return p.X>=CaelumDailyRules.SquareLeft && p.X<=CaelumDailyRules.SquareRight
            && p.Y>=CaelumDailyRules.SquareBottom && p.Y<=CaelumDailyRules.SquareTop;
    }
    void Weather(CaelumWeatherSample s)
    {
        Sky=0;Wind=false;
        if(s==null || !s.Available)return;
        if(s.PrecipitationMmPerHour>0)Sky=s.AirTemperatureC<=0?CaelumAuthoredData.TOPIC_SNOW:CaelumAuthoredData.TOPIC_RAIN;
        else Sky=s.CloudFraction>=CaelumSceneryData.CLOUD_COVER?CaelumAuthoredData.TOPIC_CLOUDY:CaelumAuthoredData.TOPIC_CLEAR;
        Wind=s.WindSpeedKmh>=CaelumWeatherRules.CALM_KMH;
    }
    static bool KnowsPort(CaelumPlayer u)
    {
        return CaelumChartRoute.Known(u,CaelumChartRoute.Here("CABARRAS"));
    }
    static bool News(int topic)
    {
        return topic==CaelumAuthoredData.TOPIC_UNITARIANS || topic==CaelumAuthoredData.TOPIC_OCCUPIED ||
            topic==CaelumAuthoredData.TOPIC_CLOSED || topic==CaelumAuthoredData.TOPIC_REBUILDING ||
            topic==CaelumAuthoredData.TOPIC_REOPENED || topic==CaelumAuthoredData.TOPIC_LOSS;
    }
    void Reports(CaelumBattleConsequences city,bool known,int owner,bool closed)
    {
        Control=0;Shut=false;Restoring=false;OpenAgain=false;Casualty=false;
        if(!known || city==null || !city.Observed)return;
        Control=owner;
        Shut=closed;
        Restoring=city.Defeated && city.Won && closed;
        OpenAgain=city.Defeated && city.Won && !closed;
        for(int i=0;i<CaelumCityData.SHOP_COUNT;i++)
            if(city.DeadShop[i]){Casualty=true;break;}
    }
    static int Quote(CaelumPlayer u,CaelumCityMerchant v,int topic)
    {
        if(u==null || v==null || v.DomesticMarketParked || !v.StockInitialized ||
            !CaelumBattleConsequences.MerchantAvailable(u,v))return 0;
        let item=topic==CaelumAuthoredData.TOPIC_FOOD?v.FindInventory("CaelumFoodRation"):v.FindInventory("CaelumWaterRation");
        if(item==null || item.Amount<=0 || !v.Accepts(item))return 0;
        return CaelumFactionServices.Price(u,v.AccessCondition,CaelumCityTradeSession.Value(item),1,false);
    }
    void Market(CaelumPlayer u,Actor a,Actor b)
    {
        Vendor=null;Food=0;Water=0;
        double limit=u.UseRange*CaelumDailyRules.RangeFactor;
        let search=BlockThingsIterator.Create(a,limit);
        while(search.Next())
        {
            let v=CaelumCityMerchant(search.thing);
            if(v==null || v.bInvisible || a.Distance3D(v)>limit || b.Distance3D(v)>u.UseRange*CaelumDailyRules.RangeFactor ||
               !a.CheckSight(v) || !b.CheckSight(v))continue;
            int meal=Quote(u,v,CaelumAuthoredData.TOPIC_FOOD);
            int drink=Quote(u,v,CaelumAuthoredData.TOPIC_WATER);
            if(meal<=0 && drink<=0)continue;
            Vendor=v;Food=meal;Water=drink;limit=a.Distance3D(v);
        }
    }
    void Cards(CaelumSocialCards game)
    {
        GameTopic=game.Complete()?0:game.Topic();
        PlayTopic=game.EventTopic();
    }
    static CaelumSocialContext Read(CaelumPlayer u,Actor a,Actor b)
    {
        let view=new("CaelumSocialContext");
        if(b==null)return view;
        let ca=CaelumCivilian(a);
        let cb=CaelumCivilian(b);
        let game=ca!=null && ca.Game!=null?ca.Game:cb!=null?cb.Game:null;
        if(game!=null){view.Cards(game);return view;}
        view.Port=level.MapName=="MAP03" && CaelumBarracasData.IsCurrent();
        view.Aires=CaelumBuenosAiresData.IsMap(level.MapName);
        view.Square=view.Aires && InsideSquare(a.Pos) && InsideSquare(b.Pos);
        let s=CaelumWeatherState.Get(u);
        if(s!=null && s.SourceMap==level.MapName && s.Profile>CaelumWeatherRules.PROFILE_LIMBO)view.Weather(s.Outside);
        if(view.Port || view.Aires)
        {
            view.Reports(CaelumBattleConsequences.View(u),KnowsPort(u),
                CaelumChartRoute.Control(u,CaelumChartRoute.Here("CABARRAS")),CaelumBattleConsequences.Closed(u));
            view.Market(u,a,b);
        }
        return view;
    }
    bool Allows(int topic)
    {
        switch(topic)
        {
        case CaelumAuthoredData.TOPIC_ALWAYS:return true;
        case CaelumAuthoredData.TOPIC_WIND:return Wind;
        case CaelumAuthoredData.TOPIC_PORT:return Port;
        case CaelumAuthoredData.TOPIC_AIRES:return Aires && !Square;
        case CaelumAuthoredData.TOPIC_PLAZA:return Square;
        case CaelumAuthoredData.TOPIC_FOOD:return Food>0;
        case CaelumAuthoredData.TOPIC_WATER:return Water>0;
        case CaelumAuthoredData.TOPIC_UNITARIANS:return Control==1;
        case CaelumAuthoredData.TOPIC_OCCUPIED:return Control==2;
        case CaelumAuthoredData.TOPIC_CLOSED:return Shut;
        case CaelumAuthoredData.TOPIC_REBUILDING:return Restoring;
        case CaelumAuthoredData.TOPIC_REOPENED:return OpenAgain;
        case CaelumAuthoredData.TOPIC_LOSS:return Casualty;
        }
        return topic>0 && (topic==Sky || topic==GameTopic || topic==PlayTopic);
    }

    // Una oportunidad por tema, aunque el autor haya escrito muchas variantes.
    int Choose(int kind,int previous)
    {
        Array<int> topics;
        int old=previous>=0?CaelumAuthoredData.DailyTopic(previous):-1;
        int priority=-1;
        for(int i=0;i<CaelumAuthoredData.DailyGroups;i++)
        {
            if(CaelumAuthoredData.DailyKind(i)!=kind)continue;
            int topic=CaelumAuthoredData.DailyTopic(i);
            if(!Allows(topic))continue;
            // El hecho puntual gana. Alternar los demás temas evita que la
            // combinación fija de lugar y clima desplace toda la charla común.
            int weight=topic>0 && topic==PlayTopic?4:
                topic==old?0:topic>0 && (topic==GameTopic || topic==CaelumAuthoredData.TOPIC_PLAZA)?3:
                topic==CaelumAuthoredData.TOPIC_ALWAYS && old<0?1:2;
            if(weight<priority)continue;
            if(weight>priority){priority=weight;topics.Clear();}
            if(topics.Find(topic)==topics.Size())topics.Push(topic);
        }
        if(!topics.Size())return -1;
        int chosen=topics[Random[CASocial](0,int(topics.Size())-1)];
        int pick=-1,n=0,backup=-1;
        for(int i=0;i<CaelumAuthoredData.DailyGroups;i++)
        {
            if(CaelumAuthoredData.DailyKind(i)!=kind || CaelumAuthoredData.DailyTopic(i)!=chosen)continue;
            if(i==previous){backup=i;continue;}
            if(Random[CASocial](1,++n)==1)pick=i;
        }
        return pick>=0?pick:backup;
    }
}
