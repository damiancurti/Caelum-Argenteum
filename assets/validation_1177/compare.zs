class CAOld1169 : Actor
{
    Default { Height 70; Radius 18; Scale 0.409091; +NOGRAVITY +NOINTERACTION }
    States { Spawn: QO69 A -1; Stop; }
}

class CAPlain1169 : CAOld1169
{
    States { Spawn: QP69 A -1; Stop; }
}

class CANew1169 : Actor
{
    Default { Height 70; Radius 18; Scale 0.409091; +NOGRAVITY +NOINTERACTION }
    States { Spawn: QD69 A -1; Stop; }
}

class CACompare1169 : EventHandler
{
    Actor previous, study, lens, pilot, plain;
    int choice, zoom;
    double turn;
    bool rotateView, hudVisible;
    void Place()
    {
        if(lens==null)return;
        double dist=zoom==0?81.:zoom==1?43.:zoom==2?23.:118.;
        double z=zoom==0?26.5:zoom==1?40.7:zoom==2?50.:24.;
        double offset=choice==0 ? dist*.578 : 0.;
        lens.SetOrigin((dist,0,z),false);
        lens.Angle=180;
        lens.Pitch=0;
        let parked=previous==plain ? pilot : plain;
        parked.SetOrigin((400,0,0),false);
        previous.SetOrigin((0,choice==2?-260:-offset,0),false);
        study.SetOrigin((0,choice==1?260:offset,0),false);
        previous.Angle=previous.AngleTo(lens)-turn;
        study.Angle=study.AngleTo(lens)-turn;
    }
    override void WorldTick()
    {
        if(lens!=null && rotateView)
        {
            turn+=1;
            if(turn>=360)turn-=360;
            previous.Angle=previous.AngleTo(lens)-turn;
            study.Angle=study.AngleTo(lens)-turn;
        }
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='pair_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(e.Name=='pair_start' && lens==null)
        {
            u.CharacterCreationComplete=true;
            u.CreationWizardOpen=false;
            u.bInvulnerable=true;
            u.bNotarget=true;
            u.CurrentHunger=u.CurrentThirst=u.CurrentSleep=u.CurrentLucidity=100;
            u.PersistCharacterState();
            u.player.cheats|=CF_TOTALLYFROZEN;
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            u.SetOrigin((360,0,0),false);
            pilot=Actor.Spawn("CAOld1169",(400,0,0),NO_REPLACE);
            plain=Actor.Spawn("CAPlain1169",(0,-37,0),NO_REPLACE);
            previous=plain;
            study=Actor.Spawn("CANew1169",(0,37,0),NO_REPLACE);
            lens=Actor.Spawn("MapSpot",(75,0,36),NO_REPLACE);
            lens.bNoGravity=true;
            u.player.camera=lens;
            hudVisible=true;
            turn=18;
        }
        if(lens==null)return;
        if(e.Name=='pair_pilot'){previous=previous==plain ? pilot : plain;choice=0;}
        if(e.Name=='pair_mode')choice=Clamp(e.Args[0],0,2);
        if(e.Name=='pair_angle'){rotateView=false;turn+=15*e.Args[0];}
        if(e.Name=='pair_rotate')rotateView=!rotateView;
        if(e.Name=='pair_zoom')zoom=(zoom+4+e.Args[0])%4;
        if(e.Name=='pair_reset'){choice=zoom=0;turn=0;rotateView=false;hudVisible=true;}
        if(e.Name=='pair_hud')hudVisible=!hudVisible;
        turn=(turn+360)%360;
        Place();
        Console.Printf("CA1169 VIEW %d %d %.1f",choice,zoom,turn);
    }
    ui void Label(double center,double y,String text,int ink,double size)
    {
        double k=Screen.GetHeight()/720.;
        double w=SmallFont.StringWidth(text);
        double a=Min(k*size,(Screen.GetWidth()-34)/Max(1,w));
        Screen.DrawText(SmallFont,ink,Screen.GetWidth()*center-w*a*.5,y*k,text,
            DTA_ScaleX,a,DTA_ScaleY,a,DTA_Shadow,true,DTA_Localize,false);
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(lens==null || !hudVisible)return;
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x101620,.97,0,0,w,int(k*63));
        Screen.Dim(0xBD955F,1,0,int(k*63),w,2);
        Screen.Dim(0x101620,.97,0,int(k*649),w,h);
        Screen.Dim(0xBD955F,1,0,int(k*649),w,2);
        if(choice==0)Screen.Dim(0xBD955F,.46,w/2,0,1,int(k*649));
        if(choice!=2)Label(choice==0?.25:.5,19,previous==pilot?"DOMINGO    /    ORIGINAL":"DOMINGO    /    BASE",Font.CR_GOLD,2.27);
        if(choice!=1)Label(choice==0?.75:.5,19,"DOMINGO    /    TEXTURAS",Font.CR_GOLD,2.27);
        Label(.5,660,"1   Ambos     2   Izquierda     3   Texturas     4   Original / Base     Flechas   Giro y zoom",Font.CR_WHITE,1.85);
        Label(.5,688,rotateView ? "Espacio   Pausar giro       Inicio   Frente       H   Ocultar panel       Esc   Menú" : "Espacio   Giro automático       Inicio   Frente       H   Ocultar panel       Esc   Menú",Font.CR_GOLD,1.7);
    }
}
