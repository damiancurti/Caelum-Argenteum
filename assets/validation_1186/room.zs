class CACast1186 : EventHandler
{
    Actor figure,lens;
    int choice, clip, phase, zoom;
    double turn;
    bool playing,hudVisible,rotateView,measuring;
    int ClipCount()
    {
        static const int counts[]={@COUNTS@};
        return counts[choice];
    }
    void SetPose()
    {
        // Los índices de las pistas de fauna empiezan después de las humanas.
        static const int first[]={@FIRST@};
        static const int count[]={@LENGTH@};
        static const int duration[]={@TICS@};
        int track=clip+(ClipCount()==8?24:0);
        int length=count[track];
        int span=max(length,duration[track]);
        int index=first[track]+(phase%span)*length/span;
        figure.sprite=Actor.GetSpriteIndex(String.Format("YW%02d",index/26));
        figure.frame=index%26;
    }
    void Place()
    {
        static const int eye[]={@EYE@};
        bool low=eye[choice]<45;
        double d=zoom==0?(clip==3 || clip==4?127:94):zoom==1?52:zoom==2?25:148;
        double z=zoom==0?eye[choice]*.55:zoom==1?eye[choice]*.76:zoom==2?eye[choice]*.915:28.;
        if(low && zoom==0)z+=5;
        lens.SetOrigin((d,0,z),false);
        lens.Angle=180;
        lens.Pitch=0;
        figure.Angle=-turn;
        figure.ClearInterpolation();
        SetPose();
    }
    void SelectFigure(int slot)
    {
        // La sala conserva un solo cuerpo activo, incluso al recorrer la lista completa.
        int previous=ClipCount();
        choice=(slot+@TOTAL@)%@TOTAL@;
        if(figure!=null)figure.Destroy();
        figure=Actor.Spawn(String.Format("CAExhibit1186_%d",choice+1),(0,0,0),NO_REPLACE);
        if(previous!=ClipCount())clip=0;
        zoom=phase=0;
        turn=ClipCount()==8?-49:-22;
        rotateView=false;
    }
    override void WorldTick()
    {
        if(lens==null)return;
        if(rotateView)
        {
            turn=(turn+1)%360;
            figure.Angle=-turn;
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

            lens=Actor.Spawn("MapSpot",(75,0,36),NO_REPLACE);
            lens.bNoGravity=true;
            u.player.camera=lens;
            hudVisible=playing=true;
            SelectFigure(74);
        }
        if(lens==null)return;
        if(e.Name=='stage_role')SelectFigure(e.Args[0]-1);
        if(e.Name=='stage_cycle')SelectFigure(choice+e.Args[0]);
        if(e.Name=='stage_clip'){clip=(clip+ClipCount()+e.Args[0])%ClipCount();phase=0;}
        if(e.Name=='stage_guard' && ClipCount()==24)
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
            if(choice!=e.Args[0]-1)SelectFigure(e.Args[0]-1);
            clip=clamp(e.Args[1],0,ClipCount()-1);
            phase=max(0,e.Args[2]);
            playing=false;
        }
        if(e.Name=='stage_measure')measuring=!measuring;
        turn=(turn+360)%360;
        Place();
        Console.Printf("CA1186 VIEW %d %d %d %d",choice,clip,phase,figure.sprite);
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
        if(measuring)Console.Printf("CA1186 RENDER %d %d %.4f",choice,level.time,MSTimeF());
        if(!hudVisible)return;
        static const int limits[]={@COUNTS@};
        static const String names[]={@ROLES@};
        static const String actions[]={@CLIPS@};
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x101620,.97,0,0,w,int(k*56));
        Screen.Dim(0xBD955F,1,0,int(k*56),w,2);
        Screen.Dim(0x101620,.97,0,int(k*649),w,h);
        Screen.Dim(0xBD955F,1,0,int(k*649),w,2);

        Label(15,String.Format("%03d / @TOTAL@    %s          %02d   %s%s",choice+1,names[choice],clip+1,actions[clip+(limits[choice]==8?24:0)],playing?"":"     [Pausa]"),Font.CR_GOLD,2.16);
        Label(659,"Re Pág / Av Pág   Modelo      Flechas   Acción y zoom      A D   Giro      R   Rotar      G   Guardia      Espacio   Pausa      N   Paso      H   Panel",Font.CR_GOLD,1.53);
        Label(690,"1  Jugables     2  Bestiario     3  Residentes     4  Prisioneros     5  Puerto     6  Clones     7  Domingo     8  Palomo     9  Fauna     0  Caella",Font.CR_WHITE,1.56);
    }
}
