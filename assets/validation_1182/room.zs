class CARehearsal1182 : EventHandler
{
    Actor figures[6], lens;
    int choice, clip, phase, zoom;
    double turn;
    bool playing, hudVisible, rotateView, measuring;

    void SetPose()
    {
        static const int first[]={@FIRST@};
        static const int count[]={@LENGTH@};
        static const int duration[]={@TICS@};
        int length=count[clip];
        // Los saltos tienen más muestras que tics. La pausa permite recorrerlas todas.
        int span=max(length,duration[clip]);
        int index=first[clip]+(phase%span)*length/span;
        Actor figure=figures[choice];
        figure.sprite=Actor.GetSpriteIndex(String.Format("YQ%02d",index/26));
        figure.frame=index%26;
    }
    void Place()
    {
        bool tall=(clip==3 || clip==4) && choice!=5;
        double dist=zoom==0?(tall?125.:83.):zoom==1?46.:zoom==2?24.:142.;
        double z=zoom==0?(tall?40.:28.):zoom==1?42.:zoom==2?51.:26.;
        lens.SetOrigin((dist,0,z),false);
        lens.Angle=180;
        lens.Pitch=0;
        for(int i=0;i<6;i++)
        {
            figures[i].SetOrigin((i==choice?0:400,0,0),false);
            figures[i].Angle=-turn;
            figures[i].ClearInterpolation();
        }
        SetPose();
    }
    override void WorldTick()
    {
        if(lens==null)return;
        if(rotateView)
        {
            turn=(turn+1)%360;
            figures[choice].Angle=-turn;
        }
        if(playing)
        {
            phase++;
            SetPose();
        }
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='stage_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(e.Name=='stage_start' && lens==null)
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
            for(int i=0;i<6;i++)
                figures[i]=Actor.Spawn(String.Format("CAStudy1182_%d",i),(400,0,0),NO_REPLACE);
            lens=Actor.Spawn("MapSpot",(75,0,36),NO_REPLACE);
            lens.bNoGravity=true;
            u.player.camera=lens;
            hudVisible=playing=true;
            turn=-22;
        }
        if(lens==null)return;
        if(e.Name=='stage_role'){choice=clamp(e.Args[0],0,5);phase=0;}
        if(e.Name=='stage_clip'){clip=(clip+24+e.Args[0])%24;phase=0;}
        if(e.Name=='stage_guard')
        {
            // Conservar la fase al pasar entre las versiones de una misma acción.
            int idleClip=clip>=18?clip-18:clip;
            if(clip>=18)clip=idleClip<3?idleClip:idleClip+12;
            else if(clip<3)clip+=18;
            else if(clip>=15)clip+=6;
            else {clip=18;phase=0;}
        }
        if(e.Name=='stage_pause')playing=!playing;
        if(e.Name=='stage_next'){playing=false;phase++;}
        if(e.Name=='stage_zoom')zoom=(zoom+4+e.Args[0])%4;
        if(e.Name=='stage_turn'){rotateView=false;turn+=15*e.Args[0];}
        if(e.Name=='stage_spin')rotateView=!rotateView;
        if(e.Name=='stage_hud')hudVisible=!hudVisible;
        if(e.Name=='stage_home'){phase=clip=zoom=0;turn=0;rotateView=false;hudVisible=playing=true;}
        if(e.Name=='stage_test')
        {
            choice=clamp(e.Args[0],0,5);
            clip=clamp(e.Args[1],0,23);
            phase=max(0,e.Args[2]);
            playing=false;
        }
        if(e.Name=='stage_measure')measuring=!measuring;
        turn=(turn+360)%360;
        Place();
        Console.Printf("CA1182 VIEW %d %d %d %d",choice,clip,phase,figures[choice].sprite);
    }
    ui void Label(double y,String text,int ink,double size)
    {
        double k=Screen.GetHeight()/720.;
        double w=SmallFont.StringWidth(text);
        double a=Min(k*size,(Screen.GetWidth()-34)/Max(1,w));
        Screen.DrawText(SmallFont,ink,(Screen.GetWidth()-w*a)*.5,y*k,text,
            DTA_ScaleX,a,DTA_ScaleY,a,DTA_Shadow,true,DTA_Localize,false);
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(lens==null)return;
        if(measuring)Console.Printf("CA1182 RENDER %d %d %.4f",choice,level.time,MSTimeF());
        if(!hudVisible)return;
        static const String names[]={@ROLES@};
        static const String actions[]={@CLIPS@};
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x101620,.97,0,0,w,int(k*56));
        Screen.Dim(0xBD955F,1,0,int(k*56),w,2);
        Screen.Dim(0x101620,.97,0,int(k*649),w,h);
        Screen.Dim(0xBD955F,1,0,int(k*649),w,2);
        Label(16,String.Format("%d   %s        /        %02d   %s%s",choice+1,names[choice],clip+1,actions[clip],playing?"":"     [Pausa]"),Font.CR_GOLD,2.3);
        Label(660,"1   Domingo      2   Caella      3   Argento      4   Ronnie      5   Rulo      6   Minotauro",Font.CR_WHITE,1.85);
        Label(690,"Flechas   Acción y zoom    G   Guardia    A D   Giro    R   Rotar    Espacio   Pausa    N   Paso    H   Panel    Inicio   Reiniciar",Font.CR_GOLD,1.59);
    }
}
