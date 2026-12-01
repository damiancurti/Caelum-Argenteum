version "4.10"
class WorldFormVisitor : DoomPlayer { override void GiveDefaultInventory() {} }
class WorldFormAnchor : Actor { Default { +NOINTERACTION +NOGRAVITY } States { Spawn: TNT1 A -1; Stop; } }
class WorldFormGallery : EventHandler
{
    Actor specimens[3], anchors[3];
    int choice,turns;
    static clearscope String Label(int i){ static const String rows[]={@LABELS@}; return rows[i]; }
    static String Kind(int i){ static const String rows[]={@ACTORS@}; return rows[i]; }
    static String AssetKey(int i){ static const String rows[]={@KEYS@}; return rows[i]; }
    static double DisplayScale(int i){ static const double rows[]={@SCALES@}; return rows[i]; }
    const TOTAL=@COUNT@;
    void Show(int selected)
    {
        choice=(selected+TOTAL)%TOTAL;
        for(int f=0;f<3;f++)
        {
            if(specimens[f])specimens[f].Destroy();
            Vector3 point=((f-1)*116,0,0);
            bool found=false;
            for(int j=0;j<12 && !found;j++)
            {
                point.Y=(j-5)*8;
                for(int k=0;k<5 && !found;k++)
                {
                    point.X=(f-1)*116+(k-2)*8;
                    found=CaelumWorldPropAppearance.SiteForm(point)==f;
                }
            }
            let item=Actor.Spawn(String.Format("WorldFormScenery%d",choice),point,NO_REPLACE);
            if(!found || !item){Console.Printf("WORLD1014 ERROR spawn %s",Kind(choice));continue;}
            specimens[f]=item;
            if(AssetKey(choice).Left(6)=="loose_")item.frame=f;
            else CaelumWorldPropAppearance.ApplyForm(item,AssetKey(choice),CaelumWorldPropAppearance.SiteForm(point));
            if(!anchors[f])anchors[f]=Actor.Spawn("WorldFormAnchor",point,NO_REPLACE);
            if(item is 'CaelumStashChestVisual')item.master=anchors[f];
            anchors[f].SetOrigin(((f-1)*116,0,0),false);
            anchors[f].Angle=70+turns*45;
            item.ChangeTID(31040+f);
            item.bNOGRAVITY=true;
            item.A_SetSize(1,item.Height);
            item.Scale=(DisplayScale(choice),DisplayScale(choice));
            item.Angle=70+turns*45;
            item.SetOrigin(((f-1)*116,0,0),false);
        }
        Console.Printf("WORLD1014 SHOW %d %s",choice,Kind(choice));
    }
    override void WorldTick()
    {
        if(level.MapName!="FORMAS" || !players[0].mo || specimens[0])return;
        let p=players[0].mo;
        p.SetOrigin((0,-190,0),false);p.Angle=90;p.Pitch=0;p.bNOTARGET=true;
        Show(0);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="FORMAS")return;
        if(e.Name=='formas_go')Show(e.Args[0]);
        else if(e.Name=='formas_focus')
        {
            for(int i=0;i<3;i++)if(specimens[i])
            {
                specimens[i].bInvisible=i!=e.Args[0];
                anchors[i].SetOrigin((0,0,0),false);
                specimens[i].SetOrigin((0,0,0),false);
            }
        }
        if(e.Name=='formas_next')Show(choice+e.Args[0]);
        if(e.Name=='formas_turn')
        {
            turns=(turns+1)%8;
            for(int i=0;i<3;i++)if(specimens[i]){specimens[i].Angle=70+turns*45;anchors[i].Angle=specimens[i].Angle;}
        }
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(level.MapName!="FORMAS")return;
        String title=String.Format("%d / %d   %s",choice+1,TOTAL,Label(choice));
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(title)/2,14,title,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        String controls="RePag / AvPag   pieza anterior o siguiente       R   girar";
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(controls)/2,337,controls,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}

@CLASSES@
