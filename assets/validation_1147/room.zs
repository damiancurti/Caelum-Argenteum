class CASocialFigure : Actor
{
    Default
    {
        +NOINTERACTION
        +NOGRAVITY
        Scale 0.409091;
        RenderRadius 100;
    }
    States
    {
    Spawn: TNT1 A -1; Stop;
    @BANKS@
    }
    bool hasCards;
    void Dress(int look, bool sit)
    {
        switch(look)
        {
            @COSTUME@
        }
        @SEAT@
        Cards(false);
        Counter(false);
    }
    bool hasCounter;
    void Counter(bool show)
    {
        hasCounter=show;
        A_ChangeModel('None',@COUNTER@,"models/caelum/rehearsal",'counter.iqm',@COUNTER@,
            "models/caelum/world/mate",'wood.png',show?0:CMDL_HIDEMODEL);
    }
    void Cards(bool show)
    {
        hasCards=show;
        @CARDS@
    }
    void Sample(int step, bool deal)
    {
        if(hasCards!=deal) Cards(deal);
        sprite=FindStateByString(String.Format("Bank%d",step/26)).sprite;
        frame=step%26;
    }
}

class CASocialRoom : EventHandler
{
    const Looks = @LOOKS@;
    const Last = @LAST@;
    const Fold = @FOLD@;
    const Yes = @YES@;
    const No = @NO@;
    const Deck = @DECK@;
    const Stride = @STRIDE@;
    CASocialFigure standing,sitting;
    Actor lens;
    int look,selected,bodyCue,headCue,bodyAge,headAge,zoom,queued;
    bool frozen,opening,guide;
    double spin;

    clearscope int LengthOf(int id)
    {
        static const int steps[]={@STEPS@};
        return steps[id];
    }
    int WidthOf(int id)
    {
        static const int widths[]={@WIDTHS@};
        return widths[id];
    }
    void Pose()
    {
        static const int offsets[]={@OFFSETS@};
        static const int nod[]={@NOD@};
        static const int shake[]={@SHAKE@};
        int head=headCue==Yes ? nod[headAge] : headCue==No ? shake[headAge] : 0;
        int step=offsets[bodyCue]+bodyAge*WidthOf(bodyCue)+head;
        bool cards=bodyCue==Deck && bodyAge>0 && bodyAge<LengthOf(Deck);
        bool strike=bodyCue==@SLAM@;
        if(sitting.hasCounter!=strike) sitting.Counter(strike);
        standing.Sample(strike ? 0 : step,cards);
        sitting.Sample(step+@HALF@,cards);
    }
    void Place()
    {
        static const double distances[]={@DISTANCES@};
        static const double centers[]={@CENTERS@};
        double x=distances[zoom];
        double y=x*.55;
        lens.SetOrigin((0,0,centers[zoom]),false);
        double z=0;
        standing.SetOrigin((x,y,z),false);
        sitting.SetOrigin((x,-y,z+(zoom==0 ? 0 : @RISE@)),false);
        standing.Angle=180+spin+atan2(y,x);
        sitting.Angle=180+spin-atan2(y,x);
        Pose();
    }
    void ChangeLook()
    {
        standing.Dress(look,false);
        sitting.Dress(look,true);
        Place();
        Console.Printf("SOCIAL MODEL %d",look);
    }
    void StartBody(int id)
    {
        bodyCue=id;
        bodyAge=0;
        if(WidthOf(id)==1) { headCue=0; headAge=0; }
    }
    void Perform(int id, bool solo=false)
    {
        selected=id;
        frozen=false;
        if(id==Yes || id==No)
        {
            // La lista muestra cada gesto aislado. S/N conservan la postura compatible.
            if(solo && bodyCue==Fold && bodyAge>0)
            {
                opening=true;
                queued=id;
                headCue=0;
            }
            else
            {
                if(solo || WidthOf(bodyCue)==1) { opening=false; StartBody(0); }
                if(opening) queued=0;
                headCue=id;
            }
            headAge=0;
        }
        else if(bodyCue==Fold && bodyAge>0)
        {
            // Descruzar sin saltar al fotograma de reposo.
            opening=true;
            queued=id;
        }
        else
        {
            opening=false;
            StartBody(id);
        }
        Pose();
    }
    void ToggleArms()
    {
        // B no cambia la selección de la cabeza ni reinicia su reloj.
        frozen=false;
        if(bodyCue==Fold)
        {
            opening=!opening && bodyAge>0;
            queued=0;
            if(!opening && bodyAge==0) StartBody(0);
        }
        else StartBody(Fold);
        if(selected!=Yes && selected!=No) selected=opening ? 0 : bodyCue;
        Pose();
    }
    void Advance()
    {
        if(headCue!=0 && ++headAge>=LengthOf(headCue)) { headAge=0; headCue=0; }
        if(opening)
        {
            bodyAge--;
            if(bodyAge<=0)
            {
                opening=false;
                if(queued==Yes || queued==No)
                {
                    StartBody(0);
                    headCue=queued;
                    headAge=0;
                }
                else StartBody(queued);
            }
        }
        else if(bodyAge<LengthOf(bodyCue)) bodyAge++;
        Pose();
    }
    override void WorldTick()
    {
        if(standing!=null && !frozen && level.maptime%Stride==0
           && (opening || bodyAge<LengthOf(bodyCue) || headCue!=0)) Advance();
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='soc_close') while(Menu.GetCurrentMenu()!=null) Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null) return;
        if(e.Name=='soc_setup' && standing==null)
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=true;
            user.bNotarget=true;
            user.CurrentHunger=user.CurrentThirst=100;
            user.CurrentSleep=user.CurrentLucidity=100;
            user.PersistCharacterState();
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null) hud.HUDFont=null;
            user.player.cheats|=CF_TOTALLYFROZEN;
            user.SetOrigin((-340,0,0),false);
            lens=Actor.Spawn("MapSpot",(0,0,160),NO_REPLACE);
            lens.bNoGravity=true;
            lens.Angle=0;
            user.player.camera=lens;
            standing=CASocialFigure(Actor.Spawn("CASocialFigure",(0,0,0),NO_REPLACE));
            sitting=CASocialFigure(Actor.Spawn("CASocialFigure",(0,0,0),NO_REPLACE));
            StartBody(0);
            ChangeLook();
            Console.Printf("SOCIAL READY");
        }
        if(standing==null) return;
        if(e.Name=='soc_model'){look=(look+Looks+e.Args[0])%Looks;ChangeLook();}
        if(e.Name=='soc_turn'){spin+=e.Args[0]*15;Place();}
        if(e.Name=='soc_zoom'){zoom=(zoom+1)%3;Place();}
        if(e.Name=='soc_reset'){spin=0;zoom=0;Place();}
        if(e.Name=='soc_guide') guide=!guide;
        if(e.Name=='soc_pause') frozen=!frozen;
        if(e.Name=='soc_step'){frozen=true;Advance();}
        if(e.Name=='soc_play') Perform(clamp(e.Args[0],0,Last));
        if(e.Name=='soc_solo') Perform(clamp(e.Args[0],0,Last),true);
        if(e.Name=='soc_next') Perform(selected==0 && e.Args[0]<0 ? Last : ((selected-1+Last+e.Args[0])%Last)+1,true);
        if(e.Name=='soc_cross') ToggleArms();
        if(e.Name=='soc_repeat') Perform(selected);
        @CHECKS@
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
        if(standing==null) return;
        static const String models[]={@NAMES@};
        static const String gestures[]={@LABELS@};
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        Screen.Dim(0x130F0D,.95,0,0,w,int(k*60));
        Screen.Dim(0xC39853,1,0,int(k*60),w,2);
        Screen.Dim(0xC39853,.48,w/2,int(k*62),1,int(k*565));
        Screen.Dim(0x130F0D,.97,0,int(k*627),w,h);
        Screen.Dim(0xC39853,1,0,int(k*627),w,2);
        String cue=gestures[selected];
        if(!opening && (selected==Yes || selected==No) && (bodyCue==Fold || bodyAge<LengthOf(bodyCue)))
            cue=gestures[bodyCue].." + "..cue;
        String status=frozen ? "Pausa" : opening ? "Abriendo" : headCue!=0 || bodyAge<LengthOf(bodyCue) ?
            "En curso" : bodyCue==Fold ? "Postura fija" : "Reposo";
        if(selected==@SLAM@) cue=cue.."  (solo sentado)";
        String title=selected==0 ? String.Format("%s    /    %s",models[look],cue) :
            String.Format("%s    /    %02d de %02d     %s",models[look],selected,Last,cue);
        Row(8,title,Font.CR_GOLD,2.25);
        Row(35,String.Format("DE PIE                 %s                 SENTADO",status),Font.CR_WHITE,1.75);
        Row(639,"A / D   Gesto       R   Repetir       B   Brazos       2 / 3   Sí / no solos       S / N   Combinar",Font.CR_GOLD,1.87);
        Row(665,"Arriba / abajo   Personaje       Izq. / der.   Girar       Enter   Acercar       Inicio   Vista inicial",Font.CR_WHITE,1.7);
        Row(691,"Espacio   Pausa       F   Un paso       H   Hablar       C   Cartas       V   Susurro       I   Lista",Font.CR_WHITE,1.7);
        if(guide)
        {
            static const String keys[]={@KEYS@};
            int dw=Min(w,int(k*610));
            Screen.Dim(0x100D0B,.97,(w-dw)/2,int(k*75),dw,int(k*536));
            Row(90,"GESTOS     /     I PARA CERRAR",Font.CR_GOLD,2.);
            for(int i=1;i<=Last;i++)
                Row(102+i*22,keys[i].."     "..gestures[i],i==selected ? Font.CR_GOLD : Font.CR_WHITE,1.82);
        }
    }
}
