class CAFolkRoom : EventHandler
{
    Actor lens, figure;
    int number, zoom, pose, phase;
    double turn;
    bool rotating, previous, clearView;

    CaelumSmokingPipe samplePipe;
    CaelumSocialBody bodies[2];
    int mode, family, armour;
    void Finish(CaelumPlayer user)
    {
        if(!mode)return;
        for(int i=0;i<2;i++)if(bodies[i]!=null)
        {
            if(bodies[i].Master!=null)bodies[i].Master.Destroy();
            bodies[i].Destroy();
            bodies[i]=null;
        }
        mode=0;
        user.VisualPipeUntil=0;
        user.SetOrigin((-340,0,0),false);
        figure.bInvisible=false;
        clearView=false;
        turn=0;
        Place();
    }
    void Preview(CaelumPlayer user,bool pipe)
    {
        Finish(user);
        rotating=false;
        clearView=true;
        mode=pipe?1:2;
        figure.bInvisible=true;
        lens.Pitch=0;
        lens.SetOrigin((0,0,pipe?46:31),false);
        if(pipe)
        {
            user.SetOrigin((38,0,0),false);
            user.Angle=230;
            if(samplePipe!=null && samplePipe.Owner==null)samplePipe.CallTryPickup(user);
            let item=user.FindInventory("CaelumSmokingPipe");
            Console.Printf("FOLK PIPE %d",item!=null && user.UseInventory(item));
            return;
        }
        for(int i=0;i<2;i++)
        {
            let a=Actor.Spawn("MapSpot",(76,i?-22:22,0),NO_REPLACE);
            let v=CaelumSocialBody(Actor.Spawn("CaelumSocialBody",a.Pos,NO_REPLACE));
            if(v==null || a==null){Console.Printf("FOLK FAIL");return;}
            bodies[i]=v;
            v.Master=a;
            v.HiddenVisual=a;
            v.OutfitLook(CaelumGestures.FirstPlayer+family*2+i);
            if(armour<CaelumConstants.ARMOR_TYPE_BASE_CLOTHING)
            {
                int id=family*2+i;
                String mesh=String.Format("a1_%d",armour);
                String suit=id>0?mesh..String.Format("_b%d",id):mesh;
                v.A_ChangeModel('None',0,"models/caelum/rig/players",Name(String.Format("b%d_liner.iqm",id)),0,
                    "models/caelum/rig",Name(String.Format("b%d.png",id)));
                v.A_ChangeModel('None',3,"models/caelum/rig/players/gear",Name(suit..".iqm"),3,
                    "models/caelum/players/gear",Name(mesh..".png"));
            }
            v.Stool(false);
            v.Cards(false);
            v.Ready=true;
            v.LastFrame=-1;
            v.Angle=180;
            v.Scale=(.36,.36);
            v.Present();
        }
        family=(family+1)%7;
    }

    void Show()
    {
        if(figure!=null)figure.Destroy();
        static const Class<Actor> figures[]={@CLASSES@};
        figure=Actor.Spawn(figures[previous?58:number],(0,0,0),NO_REPLACE);
        if(figure==null){Console.Printf("FOLK FAIL");return;}
        Console.Printf("FOLK READY %02d prior %d",number+1,previous);
        Place();
    }
    void Place()
    {
        // El encuadre depende del volumen del modelo y no del radio de colisión.
        static const double heights[]={@HEIGHTS@};
        static const double spans[]={@SPANS@};
        double h=heights[number];
        double span=spans[number];
        double distance=(zoom>0 && zoom<4?Min(span,h*1.55):span)*(zoom==1?.63:zoom==2?.75:zoom==3?.68:zoom==4?1.85:1.185);
        double center=h*(zoom==1?.625:zoom==2?.355:zoom==3?.122:.31);
        if(span>1.55*h && zoom==0)center=Max(1.,.31*h-.068*span);
        if(number==49 && zoom==0)distance*=1.09;
        double side=clearView?0:distance*.61;
        double tilt=span>1.55*h?19:0;
        lens.Pitch=tilt;
        lens.SetOrigin((0,0,center+distance*tan(tilt)),false);
        figure.SetOrigin((distance,side,0),false);
        double start=0;
        if(number==28||number==29||number==42||number==43||number==49||number==56)start=34;
        if(number==0||number==55)start=68;
        if(number==12||number==37||number==50)start=43;
        if(number==54)start=72;
        figure.Angle=180+atan2(side,distance)+turn+start;
        SetPose();
    }
    void SetPose()
    {
        static const String clips[]={@CLIPS@};
        String bank=clips[number*3+pose];
        int key=(phase%(bank.Length()/5))*5;
        figure.sprite=Actor.GetSpriteIndex(bank.Mid(key,4));
        figure.frame=bank.CharCodeAt(key+4)-65;
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='folk_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='folk_setup')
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
            lens=Actor.Spawn("MapSpot",(0,0,120),NO_REPLACE);
            lens.bNoGravity=true;
            lens.Angle=0;
            user.player.camera=lens;
            let table=CaelumDiningTable(Actor.Spawn("CaelumDiningTable",(-240,-230,0),NO_REPLACE));
            samplePipe=CaelumSmokingPipe.OnTable(table);
            armour=CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
            number=e.Args[0]-1;
            Show();
        }
        if(figure==null)return;
        if(e.Name=='folk_seated')
        {
            if(mode!=2)Preview(user,false);
            for(int i=0;i<2;i++)
            {
                bodies[i].Seated=true;
                bodies[i].Stool(true);
                bodies[i].Act(CaelumGestures.G_SMOKE);
            }
            return;
        }
        if(e.Name=='folk_armour')
        {
            if(mode==2)family=(family+6)%7;
            armour=(armour+1)%CaelumConstants.ARMOR_TYPE_COUNT;
            Preview(user,false);
            return;
        }
        if(e.Name=='folk_pipe' || e.Name=='folk_bodies'){Preview(user,e.Name=='folk_pipe');return;}
        if(mode && e.Name=='folk_turn')
        {
            if(mode==1)user.Angle+=e.Args[0]*15;
            else for(int i=0;i<2;i++)bodies[i].Angle+=e.Args[0]*15;
            return;
        }
        Finish(user);
        if(e.Name=='folk_pick'||e.Name=='folk_mikilo')
        {
            number=e.Name=='folk_mikilo'?8:(number+58+e.Args[0])%58;
            previous=false;zoom=0;phase=0;turn=0;
            Show();
        }
        if(e.Name=='folk_old' && number==8){previous=!previous;Show();}
        if(e.Name=='folk_turn'){rotating=false;turn+=e.Args[0]*15;Place();}
        if(e.Name=='folk_spin')rotating=!rotating;
        if(e.Name=='folk_zoom'){zoom=(zoom+1)%5;Place();}
        if(e.Name=='folk_pose'){pose=(pose+1)%3;phase=0;SetPose();}
        if(e.Name=='folk_hide'){clearView=!clearView;Place();}
        if(e.Name=='folk_reset'){clearView=false;zoom=0;pose=0;rotating=false;turn=0;phase=0;Place();}
    }
    override void WorldTick()
    {
        if(figure==null)return;
        if(pose!=0 && level.maptime%6==0){phase++;SetPose();}
        if(rotating){turn+=1;Place();}
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(mode)
        {
            static const String names[]={"Humanos","Caelith","Duendes","Lobos","Osos","Pumas","Jaguares"};
            static const String coats[]={"Magica","Ligera","Media","Pesada","Ropa"};
            String title=mode==1?"P   Fumar en pipa":String.Format("B   %s     A   %s     S   Fumar",names[(family+6)%7],coats[armour]);
            Screen.DrawText(SmallFont,Font.CR_GOLD,20,20,title.."     R   Volver",DTA_ScaleX,2.,DTA_ScaleY,2.,DTA_Shadow,true,DTA_Localize,false);
            return;
        }
        if(figure==null||clearView)return;
        int w=Screen.GetWidth(), h=Screen.GetHeight();
        let card=TexMan.CheckForTexture(String.Format("graphics/folk/f%02d.png",previous?59:number+1));
        Screen.DrawTexture(card,false,w*.515,0,DTA_DestWidthF,w*.485,DTA_DestHeightF,double(h));
        let help=TexMan.CheckForTexture("graphics/folk/keys.png");
        Screen.DrawTexture(help,false,0,h*.88,DTA_DestWidthF,w*.515,DTA_DestHeightF,h*.12);
        static const String motion[]={"Reposo","Marcha","Ataque"};
        static const String view[]={"Entero","Superior","Centro","Inferior","Lejos"};
        String state=String.Format("%s     /     %s     %s",motion[pose],view[zoom],previous?"    ANTERIOR":(number==8?"    NUEVO":""));
        double sc=Min(w/800.,h/450.);
        Screen.DrawText(SmallFont,Font.CR_GOLD,w*.022,h*.027,state,DTA_ScaleX,sc,DTA_ScaleY,sc,DTA_Shadow,true,DTA_Localize,false);
    }
}
