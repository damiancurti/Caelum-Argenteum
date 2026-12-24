class CACastRoom : EventHandler
{
    Actor lens,legacy,current;
    int index,zoom,mode,phase;
    double spin;
    bool turning;
    void Show()
    {
        if(legacy!=null)legacy.Destroy();
        if(current!=null)current.Destroy();
        static const Class<Actor> before[]={@OLD@};
        static const Class<Actor> after[]={@NEW@};
        legacy=Actor.Spawn(before[index],(0,0,0),NO_REPLACE);
        current=Actor.Spawn(after[index],(0,0,0),NO_REPLACE);
        if(legacy==null||current==null){Console.Printf("CAST FAIL");return;}
        Console.Printf("CAST READY %d",index+1);
        Place();
    }
    void Place()
    {
        // La cámara conserva el encuadre de las dos generaciones.
        static const double height[]={@HEIGHT@};
        static const double eyes[]={.744,.791,.791,.732,.757,.765,.759};
        double h=height[index];
        double range=zoom==1?.39:zoom==2?.78:zoom==3?2.6:1.17;
        double center=zoom==1?eyes[index]:zoom==2?.467:.436;
        double distance=h*range;
        double y=distance*.57;
        double z=160-h*center;
        double x=distance;
        legacy.SetOrigin((x,y,z),false);
        current.SetOrigin((x,-y,z),false);
        legacy.Angle=180+spin+atan2(y,x);
        current.Angle=180+spin-atan2(y,x);
        SetPose();
    }
    void SetPose()
    {
        static const String poses[]={@POSES@};
        int slot=index*3+mode;
        String bank=poses[slot];
        int pose=(phase%(bank.Length()/5))*5;
        int pic=Actor.GetSpriteIndex(bank.Mid(pose,4));
        legacy.sprite=pic;current.sprite=pic;
        int which=bank.CharCodeAt(pose+4)-65;
        legacy.frame=which;current.frame=which;
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='cast_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='cast_setup')
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=true;
            user.bNotarget=true;
            user.CurrentHunger=user.CurrentThirst=100;
            user.CurrentSleep=user.CurrentLucidity=100;
            user.PersistCharacterState();
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            user.player.cheats|=CF_TOTALLYFROZEN;
            user.SetOrigin((-340,0,0),false);
            lens=Actor.Spawn("MapSpot",(0,0,160),NO_REPLACE);
            lens.bNoGravity=true;lens.Angle=0;
            user.player.camera=lens;
            Show();
        }
        if(current==null)return;
        if(e.Name=='cast_pick'){index=(index+7+e.Args[0])%7;phase=0;Show();}
        if(e.Name=='cast_turn'){turning=false;spin+=e.Args[0]*15;Place();}
        if(e.Name=='cast_spin')turning=!turning;
        if(e.Name=='cast_zoom'){zoom=(zoom+1)%4;Place();}
        if(e.Name=='cast_motion'){mode=(mode+1)%3;phase=0;Place();}
        if(e.Name=='cast_reset'){zoom=0;mode=0;turning=false;spin=0;phase=0;Place();}
    }
    override void WorldTick()
    {
        if(current==null)return;
        if(mode!=0 && level.maptime%6==0){phase++;SetPose();}
        if(turning){spin+=1;Place();}
    }
    ui void Row(double x,double y,String text,int ink,double sc)
    {
        double k=Screen.GetHeight()/720.;
        double w=SmallFont.StringWidth(text);
        double a=Min(k*sc,(Screen.GetWidth()-24)/Max(1,w));
        Screen.DrawText(SmallFont,ink,Screen.GetWidth()*.5+x*k-w*a*.5,y*k,text,DTA_ScaleX,a,DTA_ScaleY,a,DTA_Shadow,true,DTA_Localize,false);
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(current==null)return;
        static const String names[]={@NAMES@};
        static const String views[]={"Cuerpo","Rostro","Vestuario","Distancia de juego"};
        static const String moves[]={"Reposo","Marcha","Ataque"};
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x100E0C,.96,0,0,w,int(k*63));
        Screen.Dim(0xBA9558,1,0,int(k*62),w,2);
        Screen.Dim(0xBA9558,.55,w/2,int(k*63),2,int(k*586));
        Screen.Dim(0x100E0C,.96,0,int(k*649),w,h);
        Screen.Dim(0xBA9558,1,0,int(k*649),w,2);
        Row(0,9,String.Format("%02d / 07     %s      -      %s     /     %s",index+1,names[index],views[zoom],moves[mode]),Font.CR_GOLD,2.2);
        Row(-273,38,"ANTES",Font.CR_WHITE,2.);
        Row(273,38,"NUEVOS MATERIALES",Font.CR_GOLD,2.);
        Row(0,662,"Arriba / abajo   Personaje       Izq. / der.   Girar       Enter   Acercar",Font.CR_WHITE,1.96);
        Row(0,691,"Espacio   Cambiar pose       T   Giro continuo       R   Restablecer       Esc   Menú",Font.CR_WHITE,1.82);
    }
}
