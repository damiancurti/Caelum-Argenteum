// Muestra local de las clases de campaña. El modo libre devuelve el control a Observe.
class FaunaQA : EventHandler
{
    CaelumAtlasWildlife specimens[3];
    vector3 anchors[3];
    int page, mode, turn, tick;
    double heading;
    vector2 center;
    bool active, frozen, hideHelp;

    void Group()
    {
        static const Name kinds[]={
            'CaelumWildCapybara','CaelumWildGuanaco','CaelumWildRhea',
            'CaelumWildManedWolf','CaelumWildPuma','CaelumWildJaguar',
            'CaelumDomesticDogCriolloTawny','CaelumDomesticDogGreyhoundFawn','CaelumDomesticDogMastiffPied',
            'CaelumDomesticDogCriolloBlack','CaelumDomesticDogGreyhoundBrindle','CaelumDomesticDogMastiffSable',
            'CaelumDomesticCatShorthairTabby','CaelumDomesticCatAngoraCream','CaelumWildHornero',
            'CaelumDomesticCatShorthairTuxedo','CaelumDomesticCatAngoraBlue','CaelumDomesticPigRose',
            'CaelumDomesticPigeonRockBlue','CaelumDomesticPigeonCropperBlack','CaelumDomesticPigeonFantailWhite',
            'CaelumDomesticPigeonRockRed','CaelumDomesticPigeonCropperPied','CaelumDomesticPigeonFantailBronze',
            'CaelumDomesticEweCream','CaelumDomesticCowOvero','CaelumDomesticRamBrown'
        };
        vector2 f=(Cos(heading),Sin(heading));
        double distance=page>=4 && page<=7?75:126;
        for(int i=0;i<3;i++)
        {
            if(specimens[i])specimens[i].Destroy();
            vector2 p=center+distance*f+(i-1)*distance*.61*(f.Y,-f.X);
            let ground=level.PointInSector(p);
            if(ground==null)continue;
            anchors[i]=(p.X,p.Y,ground.floorplane.ZatPoint(p));
            specimens[i]=CaelumAtlasWildlife(Actor.Spawn(kinds[3*page+i],anchors[i],NO_REPLACE));
        }
        Preview(mode);
    }

    void Preview(int next)
    {
        mode=next;
        tick=0;
        frozen=false;
        for(int i=0;i<3;i++)
        {
            let b=specimens[i];
            if(!b)continue;
            b.SetOrigin(anchors[i],false);
            b.ClearInterpolation();
            b.Angle=heading-90+turn*45;
            b.Rest=0;
            b.Steps=0;
            if(mode==3)
            {
                b.SetState(b.SpawnState,true);
                b.Observe();
            }
            else
            {
                State pose=mode==2?b.FindState("Run"):mode==1?b.FindState("Walk"):b.SpawnState;
                if(pose==null){Console.Printf("FAIL pose %s",b.GetClassName());continue;}
                b.SetState(pose,true);
                b.tics=-1;
            }
            Console.Printf("GAIT group=%d mode=%d actor=%s frame=%d steps=%d",page+1,mode,b.GetClassName(),b.frame,b.Steps);
        }
    }

    override void WorldTick()
    {
        if(!active || mode==3 || frozen)return;
        tick++;
        if(tick%(mode==0?8:mode==1?3:1))return;
        for(int i=0;i<3;i++)
        {
            let b=specimens[i];
            if(b)
            {
                b.SetState(b.CurState.NextState,true);
                b.tics=-1;
            }
        }
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='qa_show_fauna')
        {
            let user=players[e.Player].mo;
            if(!user || active)return;
            user.Angle+=90;
            heading=user.Angle;
            center=user.Pos.XY;
            mode=2;
            active=true;
            Group();
        }
        if(!active)return;
        if(e.Name=='qa_roam')Preview(3);
        if(e.Name=='qa_gait')Preview(Clamp(e.Args[0],0,2));
        if(e.Name=='qa_next' || e.Name=='qa_prev'){page=(page+(e.Name=='qa_next'?1:8))%9;Group();}
        if(e.Name=='qa_turn'){turn=(turn+1)%8;Preview(mode);}
        if(e.Name=='qa_freeze' && mode!=3)frozen=!frozen;
        if(e.Name=='qa_help')hideHelp=!hideHelp;
        if(e.Name=='qa_sample')
        {
            for(int i=0;i<3;i++)
            {
                let b=specimens[i];
                if(b)Console.Printf("SAMPLE %s frame=%d steps=%d range=%.1f",b.GetClassName(),b.frame,b.Steps,(b.Pos.XY-b.Home).Length());
            }
        }
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(!active || hideHelp)return;
        static const String gaits[]={"REPOSO","CAMINATA","CARRERA","LIBRE"};
        String title=String.Format("%d / 9    %s",page+1,gaits[mode]);
        if(frozen)title=title.."  (pausa)";
        for(int i=0;i<3;i++)if(specimens[i])title=title.."    |    "..specimens[i].GetTag("");
        String help="Flechas  grupo   C  reposo   T  caminar   R  correr   L  libre   V  girar   F  pausa   H  ayuda";
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(title)/2,12,title,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(help)/2,27,help,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
