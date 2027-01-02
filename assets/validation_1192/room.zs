class CAWeaponStudy : EventHandler
{
    Actor lens, model;
    int selection, tier, group, mode, motion, frame, nextTime;
    double turn;
    bool running, touring, turning, panel;

    int Hands(int i)
    {
        static const int values[]={@HANDS@};
        return values[i];
    }
    int Levels()
    {
        static const int values[]={@TIERS@};
        return values[selection];
    }
    void Equip()
    {
        // Sólo la ficha activa necesita un actor en la sala.
        if(model)model.Destroy();
        if(tier>=Levels())tier=0;
        model=Actor.Spawn(String.Format("CAForged_%d_%d",selection,tier),(0,0,0),NO_REPLACE);
        frame=0;
        turn=Hands(selection)==2?-55:-44;
        if(mode==1)turn=-62;
        if(mode==2)turn=Hands(selection)==1?-122:51;
        nextTime=level.time+@PERIOD@*TICRATE;
        Console.Printf("ARMORY %d %d %d %d %d",selection+1,tier+1,Hands(selection),group,touring);
    }
    void Cycle(int step)
    {
        for(int j=0;j<@COUNT@;j++)
        {
            selection=(selection+step+@COUNT@)%@COUNT@;
            if(!group || group==Hands(selection))break;
        }
        Equip();
    }
    int Duration()
    {
        static const int values[]={@LENGTH@};
        return values[motion];
    }
    Vector3 Focus(int n)
    {
        // Datos muestreados de los dos puños tras decodificar la animación.
        static const int pos[]={@CONTACT@};
        int j=(selection*@SAMPLES@+n)*6;
        Vector3 p=(pos[j],pos[j+1],pos[j+2]);
        if(mode==2 || (mode==1 && Hands(selection)>1))
        {
            Vector3 other=(pos[j+3],pos[j+4],pos[j+5]);
            p=mode==2?other:(p+other)*.5;
        }
        return p*.001;
    }
    void Place()
    {
        static const int begin[]={@OFFSET@};
        static const int extents[]={@EXTENTS@};
        int sample=begin[motion]+frame%Duration();
        model.sprite=Actor.GetSpriteIndex(String.Format("FX%02d",sample/26));
        model.frame=sample%26;
        model.Angle=-turn;
        model.ClearInterpolation();
        double dist=extents[selection*2]*.01;
        double z=extents[selection*2+1]*.01;
        double side=0;
        if(mode!=0)
        {
            Vector3 p=Focus(sample);
            dist=(mode==1 && Hands(selection)>1?22.:14.)+p.x*cos(turn)+p.y*sin(turn);
            side=p.y*cos(turn)-p.x*sin(turn);
            z=p.z/1.2;
        }
        lens.SetOrigin((dist,side,z),false);
        lens.Angle=180;
        lens.Pitch=0;
        lens.ClearInterpolation();
    }
    override void WorldTick()
    {
        if(!lens)return;
        if(touring && level.time>=nextTime)Cycle(1);
        if(running)frame=(frame+1)%Duration();
        if(turning)turn=(turn+1)%360;
        Place();
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='arms_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='arms_start' && !lens)
        {
            let p=CaelumPlayer(players[0].mo);
            if(!p)return;
            p.CharacterCreationComplete=true;
            p.CreationWizardOpen=false;
            p.bInvulnerable=true;
            p.bNotarget=true;
            p.CurrentHunger=p.CurrentThirst=p.CurrentSleep=p.CurrentLucidity=100;
            p.PersistCharacterState();
            p.player.cheats|=CF_TOTALLYFROZEN;
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            p.SetOrigin((360,0,0),false);
            lens=Actor.Spawn("MapSpot",(75,0,36),NO_REPLACE);
            lens.bNoGravity=true;
            p.player.camera=lens;
            selection=@FIRST@;
            panel=running=true;
            Equip();
        }
        if(!lens)return;
        if(e.Name=='arms_cycle'){touring=false;Cycle(e.Args[0]);}
        if(e.Name=='arms_group'){group=e.Args[0];selection=@COUNT@-1;Cycle(1);}
        if(e.Name=='arms_turn'){touring=turning=false;turn+=15*e.Args[0];}
        if(e.Name=='arms_rotate'){touring=false;turning=!turning;}
        if(e.Name=='arms_level'){touring=false;tier=(tier+1)%Levels();Equip();}
        if(e.Name=='arms_motion'){touring=false;motion=e.Args[0];frame=0;running=true;}
        if(e.Name=='arms_pause'){touring=false;running=!running;}
        if(e.Name=='arms_next'){touring=running=false;frame=(frame+1)%Duration();}
        if(e.Name=='arms_camera')
        {
            touring=turning=false;
            mode=mode==e.Args[0]?0:e.Args[0];
            turn=mode==0?-44:mode==1?-62:Hands(selection)==1?-122:51;
        }
        if(e.Name=='arms_tour'){touring=!touring;nextTime=level.time+@PERIOD@*TICRATE;}
        if(e.Name=='arms_panel')panel=!panel;
        Place();
        Console.Printf("ARMPOSE %d %d %d %d %d %.3f %.3f %.3f",selection+1,tier+1,motion,frame,mode,lens.Pos.X,lens.Pos.Y,lens.Pos.Z);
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
        if(!lens || !panel)return;
        static const String names[]={@NAMES@};
        static const String poses[]={"Porte","Preparación","Gesto de uso"};
        static const String groups[]={"Todas","Una mano","Dos manos","Par"};
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x101620,.96,0,0,w,int(k*55));
        Screen.Dim(0xBD955F,1,0,int(k*55),w,2);
        Screen.Dim(0x101620,.96,0,int(k*646),w,h);
        Screen.Dim(0xBD955F,1,0,int(k*646),w,2);
        static const int finishes[]={@TIERS@};
        static const int grips[]={@HANDS@};
        String label=finishes[selection]==1?"Nivel único":String.Format("Nivel %d",tier+1);
        Label(16,String.Format("%02d / @COUNT@     %s     |     %s     |     %s     |     %s%s",selection+1,names[selection],groups[grips[selection]],label,poses[motion],touring?"    [Recorrido]":running?"":"    [Pausa]"),Font.CR_GOLD,2.05);
        Label(656,"A/D   Arma      Z   Agarre      I   Otro lado      Flechas   Girar      T   Nivel      Q/G/E   Postura      Espacio   Pausa      N   Paso",Font.CR_GOLD,1.55);
        Label(687,String.Format("0   Todas    1   Una mano    2   Dos manos    3   Par     |     %s     |     R   Rotar     V   Recorrido     H   Panel",groups[group]),Font.CR_WHITE,1.54);
    }
}
