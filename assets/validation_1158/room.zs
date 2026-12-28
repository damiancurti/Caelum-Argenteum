class CA1158Queen : Actor
{
    Default { +NOINTERACTION +NOGRAVITY RenderRadius 220; }
    States { Spawn: QSLN A -1; Stop; }
}
class CA1158Witness : Actor
{
    Default { +NOINTERACTION +NOGRAVITY RenderRadius 56; }
    States { Spawn: QSLW A -1; Stop; }
}
class CA1158Court : Actor
{
    Default { +NOINTERACTION +NOGRAVITY RenderRadius 440; }
    States { Spawn: QSLC A -1; Stop; }
}

class CA1158Room : EventHandler
{
    Actor queen, witness, lens;
    int view, age;
    double azimuth;
    bool paused, looping, playing, hide;
    const FRAMES=@FRAMES@;
    const PERIOD=2*(FRAMES-1);

    void Present()
    {
        double t=double(age)/PERIOD;
        double drive=Clamp((t-.16)/.72,0.,1.);
        double swing=360*drive*drive*(3-2*drive)-24*Sin(t*360)*Sin(t*180);
        queen.Angle=180+azimuth+swing;
        queen.frame=Clamp((age+1)/2,0,FRAMES-1);
        witness.bInvisible=view!=0;
        static const double distances[]={237,156,66,171,3,92};
        static const double heights[]={80,107,134,81,310,79};
        lens.SetOrigin((-distances[view],view==0?-32:0,heights[view]),false);
        lens.Angle=0;
        lens.Pitch=view==4?89:0;
    }

    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='sl_close')while(Menu.GetCurrentMenu()!=null) Menu.GetCurrentMenu().Close();
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='sl_open' && queen==null)
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=user.bNotarget=true;
            user.CurrentHunger=user.CurrentThirst=user.CurrentSleep=user.CurrentLucidity=100;
            user.PersistCharacterState();
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            user.player.cheats|=CF_TOTALLYFROZEN;
            user.SetOrigin((-365,0,0),false);
            lens=Actor.Spawn("MapSpot",(-300,0,90),NO_REPLACE);
            lens.bNoGravity=true;
            user.player.camera=lens;
            queen=Actor.Spawn("CA1158Queen",(0,0,0),NO_REPLACE);
            witness=Actor.Spawn("CA1158Witness",(0,-144,0),NO_REPLACE);
            witness.Angle=160;
            Actor.Spawn("CA1158Court",(0,0,0),NO_REPLACE);
            let stats=new("CaelumDerivedStats");
            double height=stats.GetActorHeightForTier(CaelumConstants.BASE_SIZE_TIER);
            double scale=height/CaelumAppearanceRegistry.StandingHeight(3,false);
            witness.Scale=(scale,scale);
            queen.Scale=witness.Scale*@RATIO@;
            Console.Printf("SELENE HEIGHT %.4f %.4f RATIO %.2f",height,height*@RATIO@,queen.Scale.Y/witness.Scale.Y);
        }
        if(queen==null)return;
        if(e.Name=='sl_zoom')view=(view+1)%6;
        if(e.Name=='sl_turn')azimuth+=e.Args[0];
        if(e.Name=='sl_hide')hide=!hide;
        if(e.Name=='sl_spin'){age=0;playing=true;paused=false;}
        if(e.Name=='sl_loop'){looping=!looping;playing=looping;age=0;paused=false;}
        if(e.Name=='sl_pause')paused=!paused;
        if(e.Name=='sl_step'){paused=true;age=(age+2)%(PERIOD+2);}
        if(e.Name=='sl_home'){view=age=0;azimuth=0;paused=playing=looping=hide=false;}
        if(e.Name=='sl_pose')
        {
            view=Clamp(e.Args[0],0,5);azimuth=e.Args[1];age=Clamp(e.Args[2],0,PERIOD);paused=true;
            Console.Printf("SELENE VIEW %d %d %d",view,e.Args[1],age);
        }
        Present();
    }

    override void WorldTick()
    {
        if(queen==null || paused || !playing)return;
        if(age<PERIOD)age++;
        else
        {
            Console.Printf("SELENE SWEEP COMPLETE");
            age=0;playing=looping;
        }
        Present();
    }

    ui void Row(double y,String text,int ink,double sc)
    {
        double k=Screen.GetHeight()/720.;
        double w=SmallFont.StringWidth(text);
        double a=Min(k*sc,(Screen.GetWidth()-24)/Max(1,w));
        Screen.DrawText(SmallFont,ink,Screen.GetWidth()*.5-w*a*.5,y*k,text,
            DTA_ScaleX,a,DTA_ScaleY,a,DTA_Shadow,true,DTA_Localize,false);
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(queen==null || hide)return;
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x0D1120,.94,0,0,w,int(47*k));
        Screen.Dim(0xBD9C63,1,0,int(47*k),w,1);
        Screen.Dim(0x0D1120,.96,0,int(652*k),w,h);
        Screen.Dim(0xBD9C63,1,0,int(652*k),w,1);
        static const String views[]={"Escala   3 a 1","Manto y corona","Rostro","Media luna","Vista superior","Empuñadura"};
        Row(12,"SELENE     /     REINA DE LOS CAELITH      ·      "..views[view],Font.CR_GOLD,2.2);
        Row(665,"Espacio   Ataque       G   Repetir giro       P   Pausa       F   Avanzar un paso",Font.CR_WHITE,1.83);
        Row(692,"Enter   Cambiar vista       Izq. / der.   Girar       H   Ocultar ayuda       Inicio   Restablecer",Font.CR_GOLD,1.65);
    }
}
