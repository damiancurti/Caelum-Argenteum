// El parte se compone al abrir el ejemplar. No genera sucesos ni supone victorias.
class CaelumGazetteMenu : CaelumFolio
{
    int SignIndex,PageCount,Losses;
    bool PortKnown,Shut;
    String Masthead,Town,Edition,Lead;
    Array<String> Report,Routes;
    static String L(String key){return StringTable.Localize("CA_GAZETTE_"..key,false);}
    static String T(String key){return StringTable.Localize(key,false);}
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);
        if(Reader==null)return;
        int sheet=CaelumChartRoute.Here(level.MapName);
        let date=CaelumCalendarState(Reader.FindInventory("CaelumCalendarState"));
        let clock=CaelumWorldClock(Reader.FindInventory("CaelumWorldClock"));
        Edition=L("DAY");
        if(date!=null && clock!=null && date.DateSerial(clock)>=0)
            Edition=Edition.."    ·    "..date.FormatDate(clock);
        Masthead=sheet>0?CaelumChartData.Region(sheet):level.LevelName;
        Town=sheet>0?CaelumChartData.Title(sheet):level.LevelName;
        int port=CaelumChartRoute.Here("CABARRAS");
        PortKnown=CaelumChartRoute.Known(Reader,port);
        let city=CaelumBattleConsequences.View(Reader);
        Lead=L("NOREPORT");
        if(PortKnown && city!=null && city.Observed)
        {
            Shut=CaelumBattleConsequences.Closed(Reader);
            int flag=CaelumChartRoute.Control(Reader,port);
            Lead=T(flag==2?"CA_CHART_ZUPAY":flag==1?"CA_CHART_UNIT":"CA_CHART_UNKNOWN");
            String text=CaelumBattleConsequences.Text(Reader);
            let lines=Font.GetFont("CaelumPress").BreakLines(text==""?L("OBS"):text,298);
            for(int i=0;i<lines.Count();i++)Report.Push(lines.StringAt(i));
            for(int i=0;i<CaelumCityData.SHOP_COUNT;i++)if(city.DeadShop[i])Losses++;
        }
        for(int i=0;i<CaelumChartData.LINKS;i++)
        {
            if(CaelumChartData.FromSheet(i)!=sheet)continue;
            int to=CaelumChartData.ToSheet(i);
            if(!CaelumChartRoute.Known(Reader,to))continue;
            String obstacle=CaelumChartRoute.Barrier(Reader,sheet,to);
            double km=CaelumChartData.Km(i);
            String measure=km>0?String.Format("%.1f km",km):T("CA_CHART_SPECIAL");
            Routes.Push(CaelumChartData.Title(to).."   ·   "..(obstacle==""?measure:T(obstacle)));
        }
        PageCount=CaelumShopCatalogue.CLOTHING+1;
    }
    void PrintAt(double x,double y,double w,String words,double size=2)
    {
        let face=Font.GetFont("CaelumPress");
        double scale=Zoom*Min(size,w/Max(1,face.StringWidth(words)));
        Screen.DrawText(face,Font.CR_UNTRANSLATED,MarginX+x*Zoom,MarginY+y*Zoom,words,DTA_SCALEX,scale,DTA_SCALEY,scale);
    }
    void TextBlock(int x,int y,String words)
    {
        let lines=Font.GetFont("CaelumPress").BreakLines(words,231);
        for(int i=0;i<lines.Count();i++)PrintAt(x,y+27*i,477,lines.StringAt(i));
    }
    override void Drawer()
    {
        if(Reader==null || PageCount==0)return;
        Zoom=Min(Screen.GetWidth()/1280.,Screen.GetHeight()/720.);
        MarginX=(Screen.GetWidth()-1280*Zoom)*.5;MarginY=(Screen.GetHeight()-720*Zoom)*.5;
        Screen.Dim(0x160e08,.85,0,0,Screen.GetWidth(),Screen.GetHeight());
        Box(41,28,1200,665,0x372311);Box(35,22,1200,665,0xba925b);Box(42,29,1186,651,0xe4cea1);
        for(int j=0;j<31;j++)Box(46,33+j*21,1178,8,0xf5dfaa,.12);
        Box(66,53,1140,3,0x533419);Box(66,60,1140,1,0x533419);
        Art(79,69,91,91,"graphics/caelum/ui/ca_sun_selector.png");
        PrintAt(184,76,613,L("TITLE"),4.6);
        PrintAt(187,133,607,Masthead);
        PrintAt(810,82,375,Town,2.25);
        PrintAt(810,132,375,Edition);
        Box(66,177,1140,2,0x533419);Box(66,182,1140,4,0x533419);
        Box(684,204,1,386,0x75512c);
        PrintAt(80,203,579,L("PORT"),2.5);
        PrintAt(80,245,575,Lead,2.25);
        for(int r=0;r<Report.Size();r++)PrintAt(80,282+r*22,579,Report[r],1.9);
        if(Losses>0)PrintAt(80,403,579,L("LOST").."    "..Losses);
        Box(80,439,575,1,0x75512c);
        PrintAt(80,456,579,L("HEAD"),2.2);
        if(!Routes.Size())PrintAt(80,502,570,L("EMPTY"));
        for(int j=0;j<Routes.Size();j++)PrintAt(80,494+j*27,575,Routes[j]);
        PrintAt(711,203,454,L("ADS"),2.5);
        if(PortKnown)
        {
            Art(713,259,468,117,String.Format("graphics/caelum/shop_signs/CASG%02d.png",SignIndex));
            PrintAt(713,408,470,T("CA_CITY_SHOP_"..SignIndex),2.5);
            TextBlock(713,463,L(Shut?"WAIT":"NOTE"));
            PrintAt(713,557,465,String.Format("<   %d / %d   >",SignIndex+1,PageCount));
        }
        else TextBlock(713,267,L("NOADS"));
        Box(66,605,1140,1,0x533419);Box(66,610,1140,3,0x533419);
        PrintAt(80,635,1117,L("HELP"),1.9);
    }
    override bool MenuEvent(int key,bool controller)
    {
        if(key==MKEY_Back){Close();return true;}
        if(key==MKEY_Enter){Close();Menu.SetMenu("CaelumChartMenu");return true;}
        if(PageCount>0 && PortKnown && (key==MKEY_Left || key==MKEY_Right))
            SignIndex=(SignIndex+(key==MKEY_Left?-1:1)+PageCount)%PageCount;
        return true;
    }
}
