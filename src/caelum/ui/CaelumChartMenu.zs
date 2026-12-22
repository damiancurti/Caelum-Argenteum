class CaelumChartMenu : ListMenu
{
    CaelumChartRoute Route;
    int Selected,Leg,Press,KnownCount;
    String Source;
    double ScaleFactor,LeftEdge,TopEdge;
    static String L(String key){return StringTable.Localize("CA_CHART_"..key,false);}
    static CaelumPlayer User(){return CaelumExplorationNavigation.Subject();}
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);DontDim=true;DontBlur=true;
        Source=level.MapName;Press=-1;
        Route=new("CaelumChartRoute");
        SelectPlace(Max(1,CaelumChartRoute.Here(Source)));
    }
    void SelectPlace(int sheet)
    {
        Selected=sheet;Leg=0;KnownCount=0;
        for(int i=1;i<=CaelumAtlasData.COUNT;i++)if(CaelumChartRoute.Known(User(),i))KnownCount++;
        Route.Trace(User(),Selected);
    }
    override void Ticker()
    {
        if(gamestate!=GS_LEVEL || Source!=level.MapName || User()==null || User().health<=0){Close();return;}
        let vote=CaelumCooperativeTravel.View(User());
        if(vote!=null && vote.Opened){Close();return;}
    }
    void Propose()
    {
        if(Route.Blocked!="" || TooLong())return;
        EventHandler.SendNetworkEvent("ca_chart_propose",Route.StartSheet,Selected);
        CaelumExplorationNavigation.CloseMenus();
    }
    override bool MenuEvent(int key,bool fromcontroller)
    {
        if(key==MKEY_Back){Close();return true;}
        if(key==MKEY_Enter){Propose();return true;}
        if(key==MKEY_Left || key==MKEY_Right)
            SelectPlace(1+(Selected-1+(key==MKEY_Right?1:CaelumAtlasData.COUNT-1))%CaelumAtlasData.COUNT);
        if((key==MKEY_Up || key==MKEY_Down) && Route.EdgeCount>0)
            Leg=(Leg+(key==MKEY_Down?1:Route.EdgeCount-1))%Route.EdgeCount;
        return true;
    }
    override bool MouseEvent(int type,int x,int y)
    {
        if(ScaleFactor<=0)return true;
        double u=(x-LeftEdge)/ScaleFactor,v=(y-TopEdge)/ScaleFactor;
        int hit=-1;double closest=18*18;
        double dx=u-CaelumChartData.AMBA_X,dy=v-CaelumChartData.AMBA_Y;
        bool locator=dx*dx+dy*dy<=CaelumChartData.AMBA_RADIUS*CaelumChartData.AMBA_RADIUS;
        int firstLocal=-1;
        for(int n=1;n<=CaelumAtlasData.COUNT;n++)
        {
            if(locator)
            {
                // El círculo recorre el detalle. Cada punto del recuadro sigue siendo seleccionable.
                if(!CaelumChartData.Metropolitan(n))continue;
                if(firstLocal<0)firstLocal=n;
                if(n>Selected){hit=n;break;}
                continue;
            }
            double a=u-CaelumChartData.LongitudeX(n),b=v-CaelumChartData.LatitudeY(n);
            if(a*a+b*b<closest){closest=a*a+b*b;hit=n;}
        }
        if(locator && hit<0)hit=firstLocal;
        if(u>=1110 && u<=1535 && v>=699 && v<=779)hit=0;
        if(type==MOUSE_Click)Press=hit;
        if(type==MOUSE_Release && hit==Press)
        {
            Press=-1;
            if(hit==0)Propose();
            else if(hit>0)SelectPlace(hit);
        }
        return true;
    }
    void Caption(double y,String txt,int color=Font.CR_WHITE,double size=1.4,double x=1120,double width=403)
    {
        let face=Font.GetFont("CaelumSmall");
        double s=ScaleFactor*Min(size*1.34,width/Max(1,face.StringWidth(txt)));
        Screen.DrawText(face,color,LeftEdge+x*ScaleFactor,TopEdge+y*ScaleFactor,txt,DTA_SCALEX,s,DTA_SCALEY,s);
    }
    void MapMark(double x,double y,double radius,int color)
    {
        Screen.Dim(color,1.0,int(LeftEdge+(x-radius)*ScaleFactor),int(TopEdge+(y-radius)*ScaleFactor),
            Max(1,int(2*radius*ScaleFactor)),Max(1,int(2*radius*ScaleFactor)));
    }
    void DottedLine(double x,double y,double endX,double endY,int color)
    {
        double dx=endX-x,dy=endY-y;
        int steps=Max(1,int(Sqrt(dx*dx+dy*dy)/9));
        for(int k=1;k<steps;k++)MapMark(x+dx*k/steps,y+dy*k/steps,2.3,color);
    }
    void PathLine(int a,int b,int color)
    {
        double x=CaelumChartData.LongitudeX(a),y=CaelumChartData.LatitudeY(a);
        double u=CaelumChartData.LongitudeX(b),v=CaelumChartData.LatitudeY(b);
        bool localA=CaelumChartData.Metropolitan(a)!=0;
        bool localB=CaelumChartData.Metropolitan(b)!=0;
        if(localA!=localB)
        {
            // La ruta nacional llega al círculo. Los tramos internos se dibujan en el detalle.
            double cx=CaelumChartData.AMBA_X,cy=CaelumChartData.AMBA_Y;
            DottedLine(localA?u:x,localA?v:y,cx,cy,color);
            MapMark(cx,cy,4,color);
        }
        else if(Min(x,u)>=CaelumChartData.AMBA_LEFT && Max(x,u)<=CaelumChartData.AMBA_RIGHT
            && Min(y,v)<CaelumChartData.AMBA_TOP && Max(y,v)>CaelumChartData.AMBA_BOTTOM)
        {
            // El enlace entre otros recuadros pasa por el margen, sin cruzar el AMBA.
            double lane=CaelumChartData.AMBA_LANE;
            double nearY=y<v?CaelumChartData.AMBA_TOP:CaelumChartData.AMBA_BOTTOM;
            double farY=y<v?CaelumChartData.AMBA_BOTTOM:CaelumChartData.AMBA_TOP;
            DottedLine(x,y,lane,nearY,color);
            DottedLine(lane,nearY,lane,farY,color);
            DottedLine(lane,farY,u,v,color);
        }
        else DottedLine(x,y,u,v,color);
    }
    static int Ink(int flag){return flag==1?0x225889:flag==2?0x9D271C:0x483121;}
    static String OwnerLabel(int flag){return L(flag==1?"UNIT":flag==2?"ZUPAY":"UNKNOWN");}
    void Mark(int n)
    {
        double x=CaelumChartData.LongitudeX(n),y=CaelumChartData.LatitudeY(n);
        int faction=CaelumChartRoute.Control(User(),n);
        if(n==Route.Obstacle)MapMark(x,y,7,0xb42a1f);
        if(Selected==n){MapMark(x,y,10,0x822d1e);MapMark(x,y,8,0xffdf83);}
        if(n==Route.StartSheet){MapMark(x,y,7,0xfdf3bc);MapMark(x,y,6,0x236852);}
        MapMark(x,y,4.6,Ink(faction));
        MapMark(x,y,2.5,CaelumChartRoute.Known(User(),n)?(faction==0?0x136349:Ink(faction)):0xe5be79);
    }
    bool TooLong()
    {
        double rate=CaelumJourneyRules.ChartPace(User());
        return Route.RoadKm>CaelumJourneyRules.MAX_WALK_HOURS*rate
            || Route.SeaKm>CaelumJourneyRules.MAX_WALK_HOURS*CaelumJourneyRules.SHIP_KNOTS*CaelumJourneyRules.KM_PER_NAUTICAL_MILE;
    }
    String Duration()
    {
        if(Route.Distance()<=0)return Route.Special>0?L("SPECIAL"):"-";
        double pace=CaelumJourneyRules.ChartPace(User());
        if(pace<=0 && Route.RoadKm>0)return "-";
        int hour=CaelumWorldClock.TicsPerHour();
        int walk=int(Ceil(Route.RoadKm*hour/Max(pace,0.001)));
        int sea=int(Ceil(Route.SeaKm*hour/(CaelumJourneyRules.SHIP_KNOTS*CaelumJourneyRules.KM_PER_NAUTICAL_MILE)));
        return CaelumJourneyRules.Duration(walk+CaelumJourneyRules.SleepCount(walk)*CaelumJourneyRules.SLEEP_HOURS*hour+sea);
    }
    override void Drawer()
    {
        if(Route==null || User()==null)return;
        ScaleFactor=Min(Screen.GetWidth()/1600.,Screen.GetHeight()/900.);
        LeftEdge=(Screen.GetWidth()-1600*ScaleFactor)*.5;TopEdge=(Screen.GetHeight()-900*ScaleFactor)*.5;
        Screen.Dim(0x120e09,1.,0,0,Screen.GetWidth(),Screen.GetHeight());
        let tex=TexMan.CheckForTexture("CACHART",TexMan.Type_Any);
        if(tex.IsValid())Screen.DrawTexture(tex,true,LeftEdge,TopEdge,DTA_DESTWIDTHF,1600*ScaleFactor,DTA_DESTHEIGHTF,900*ScaleFactor);
        int active=Route.EdgeCount-1-Leg;
        for(int j=0;j<Route.EdgeCount;j++)
        {
            int a=Route.Legs[j+1],b=Route.Legs[j];
            PathLine(a,b,b==Route.Obstacle?0xb42a1f:j==active?0x0d6659:0x8b412b);
        }
        for(int n=1;n<=CaelumAtlasData.COUNT;n++)if(n!=Selected)Mark(n);
        Mark(Selected);
        int flag=CaelumChartRoute.Control(User(),Selected);
        Caption(63,L("ROUTE"),Font.CR_GOLD,2.0);
        Caption(101,String.Format("%s   %d / %d",L("PLACES"),KnownCount,CaelumAtlasData.COUNT),Font.CR_TAN,1.16);
        Caption(150,String.Format("%s   %02d",L("TOWN"),Selected),Font.CR_GOLD,1.2);
        Caption(180,CaelumChartData.Title(Selected),Font.CR_WHITE,1.75);
        Caption(218,CaelumChartData.Region(Selected),Font.CR_TAN,1.28);
        Caption(250,OwnerLabel(flag),flag==2?Font.CR_RED:flag==1?Font.CR_LIGHTBLUE:Font.CR_GRAY,1.15);
        Caption(300,L("ORIGIN").."   "..CaelumChartData.Title(Route.StartSheet),Font.CR_WHITE);
        Caption(340,String.Format("%s   %.1f km",L("LENGTH"),Route.Distance()),Font.CR_TAN);
        Caption(378,L("TIME").."   "..Duration(),Font.CR_GOLD,1.6);
        Caption(420,String.Format("%s   %d",L("LEGS"),Route.EdgeCount),Font.CR_TAN,1.2);
        if(Route.Special>0)Caption(457,String.Format("%s   %d",L("SPECIAL"),Route.Special),Font.CR_TAN,1.17);
        if(active<0)
        {
            Caption(520,L("KNOWN"),Font.CR_WHITE,1.2,1150,360);MapMark(1128,530,7,0x31906e);
            Caption(560,L("UNSEEN"),Font.CR_WHITE,1.2,1150,360);MapMark(1128,570,7,0xe5be79);
            Caption(600,L("UNIT"),Font.CR_WHITE,1.2,1150,360);MapMark(1128,610,7,Ink(1));
            Caption(640,L("ZUPAY"),Font.CR_WHITE,1.2,1150,360);MapMark(1128,650,7,Ink(2));
        }
        if(active>=0)
        {
            int edge=Route.Edges[active];
            Caption(515,String.Format("%s %d / %d     %s",L("STEP"),Leg+1,Route.EdgeCount,
                L(CaelumChartData.Km(edge)<=0?"SPECIAL":CaelumChartData.Ship(edge)?"SEA":"MODE")),Font.CR_GOLD);
            Caption(554,CaelumChartData.Title(Route.Legs[active+1]));
            Caption(584,">  "..CaelumChartData.Title(Route.Legs[active]));
            Caption(627,String.Format("%.1f km   |   %s",CaelumChartData.Km(edge),
                OwnerLabel(CaelumChartRoute.Control(User(),Route.Legs[active]))),Font.CR_TAN,1.2);
            Caption(655,L("ARROWS"),Font.CR_GRAY,1.08);
        }
        if(Route.Blocked=="" && !TooLong())
        {
            Screen.Dim(0x246054,.94,int(LeftEdge+1110*ScaleFactor),int(TopEdge+704*ScaleFactor),
                int(426*ScaleFactor),int(74*ScaleFactor));
            Caption(714,L("GO"),Font.CR_GOLD,1.55);
            Caption(749,L("COST"),Font.CR_WHITE,1.06);
        }
        else
        {
            Caption(715,Route.Blocked==""?L("LONG"):StringTable.Localize(Route.Blocked,false),Font.CR_ORANGE,1.5);
            if(Route.Obstacle>0)Caption(751,CaelumChartData.Title(Route.Obstacle),Font.CR_TAN,1.2);
        }
        Caption(811,L("HELP"),Font.CR_WHITE,1.2);
        Caption(835,L("HELP2"),Font.CR_TAN,1.2);
    }
}
