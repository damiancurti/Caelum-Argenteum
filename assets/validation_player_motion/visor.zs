version "4.14.2"
class StageEye : Actor
{
    bool forceFrame, viewHands, guardDemo;
    int showKind, showTime;
    int selectedSprite,selectedFrame,selectedPose,projected;
    override void Tick()
    {
        Super.Tick();
        if(!forceFrame && !viewHands)return;
        let p=CaelumPlayer(players[0].mo);
        if(!p || !p.CharacterProfile)return;
        if(viewHands)
        {
            let show=LocalScreening(StaticEventHandler.Find('LocalScreening'));
            if(show)
            {
                p.A_ClearOverlays(10,53);
                show.FirstPerson(p,showKind,showTime);
                for(int layer=10;layer<=53;layer++)
                {
                    let overlay=p.player.FindPSprite(layer);
                    if(overlay==null)continue;
                    overlay.oldx=overlay.x;overlay.oldy=overlay.y;
                    overlay.bInterpolate=false;overlay.bAddBob=false;
                }
            }
            return;
        }
        p.VisualGestureDuration=0;
        // The room has no inventory. Only the visual pass needs the sample.
        p.ShieldModel.Equipped=guardDemo;
        p.sprite=selectedSprite;p.frame=selectedFrame;
        CaelumAppearance.Apply(p,projected);
        p.ShieldModel.Equipped=false;
        if(guardDemo && p.WornVisualKeys[1]<=0)Console.Printf("SHIELD MISMATCH");
        if(!p.VisualMotionBank || p.frame!=projected%26 || p.sprite!=CaelumPlayerMotion.BankSprite(projected))
            Console.Printf("MOTION MISMATCH %d %d",projected,p.frame);
        if(p.AppearancePose!=selectedPose)Console.Printf("POSE MISMATCH %d %d",selectedPose,p.AppearancePose);
    }
    Default { +NOGRAVITY +NOINTERACTION CameraHeight 0; Height 1; }
    States { Spawn: TNT1 A -1; Stop; }
}
class StageDomingo : CaelumDomingoPilotBody
{
    override void Tick() {}
    void Project(int clip,int progress)
    {
        int motion=(clip>=11 && clip<=14)?clip-10:clip>=24?5+clip%2:0;
        SyncMealBindings(motion>=5?motion:0);
        State visible;
        if(motion>0)
        {
            int f=CaelumRestMotionData.StateIndex(motion,progress*CaelumRestMotionData.Duration(motion)/1000,clip>=26);
            visible=FindStateByString(String.Format("RM%d",f));
        }
        else visible=FindStateByString(String.Format("F%d",Start(clip)+Min(Count(clip)-1,progress*Count(clip)/1000)));
        if(visible){sprite=visible.sprite;frame=visible.frame;}
    }
}
class LocalScreening : StaticEventHandler
{
    StageEye eye;
    StageDomingo pilot;
    CaelumFirstPersonView hands;
    int groupId, clip, elapsed, turn, form, zoom, tier, indexInPose;
    bool paused, manual, hidden, slow, first, logScene, original, armored;
    bool IsPilot(){return groupId==2 && original;}
    int Project(int id,int progress)
    {
        int motion=(id>=11 && id<=14)?id-10:id>=24?5+id%2:0;
        if(motion>0)return CaelumPlayerMotion.RestFrame(motion,progress*CaelumRestMotionData.Duration(motion)/1000,id>=26);
        int count=CaelumDomingoPilotFrames.Count(id);
        return CaelumDomingoPilotFrames.Start(id)+Min(count-1,progress*count/1000);
    }
    static clearscope int SizeOfGroup(int which)
    {
        static const int counts[]={@COUNTS@};
        return counts[which];
    }
    int Span()
    {
        if(groupId==2 && (clip>=11 && clip<=17 || clip>=21))return 140;
        if(groupId==2 && clip>=6 && clip<=7)return 105;
        if(groupId==3)return 105;
        if(groupId==1)return 70;
        if(groupId==0 && (clip==8 || clip==9))return 70;
        return 35;
    }
    void Go(int g,int i)
    {
        groupId=(g+4)%4;clip=(i+SizeOfGroup(groupId))%SizeOfGroup(groupId);
        elapsed=0;logScene=true;paused=false;
        if(groupId!=1)first=false;
        if(groupId!=2)original=false;
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="VESTIDOR")return;
        @CHECKS@
        if(e.Name=='show_group'){original=false;Go(e.Args[0],0);manual=false;}
        else if(e.Name=='show_original'){if(groupId!=2)Go(2,0);original=!original;logScene=true;}
        else if(e.Name=='show_armor'){armored=!armored;logScene=true;}
        else if(e.Name=='show_demo')
        {
            form=Clamp(e.Args[0],0,13);original=false;Go(2,e.Args[1]);manual=true;
            paused=true;elapsed=Span()*e.Args[2]/100;
        }
        else if(e.Name=='show_pick'){Go(e.Args[0],e.Args[1]);manual=true;}
        else if(e.Name=='show_next'){Go(groupId,clip+e.Args[0]);manual=true;}
        else if(e.Name=='show_form'){form=(form+14+e.Args[0])%14;logScene=true;}
        else if(e.Name=='show_turn')turn+=e.Args[0];
        else if(e.Name=='show_auto'){manual=false;paused=false;elapsed=0;}
        else if(e.Name=='show_pause')paused=!paused;
        else if(e.Name=='show_hud')hidden=!hidden;
        else if(e.Name=='show_step'){paused=true;elapsed=(elapsed+Span()+e.Args[0])%Span();}
        else if(e.Name=='show_zoom')zoom=(zoom+1)%3;
        else if(e.Name=='show_slow')slow=!slow;
        else if(e.Name=='show_tier')tier=(tier+1)%3;
        else if(e.Name=='show_view' && groupId==1)first=!first;
        else if(e.Name=='show_start'){Go(0,0);manual=false;}
    }
    void BasePose(CaelumPlayer p,int progress)
    {
        static const int seq[]={@SEQ@};
        static const int begins[]={@BASE@};
        static const int sizes[]={@COUNTSB@};
        static const int banks[]={@SPR@};
        static const int frames[]={@FR@};
        static const String names[]={"DOID","DOWK","DORN","RSDO","DOMI","CAGN","CAGC","SHGW"};
        int s=seq[begins[clip]+Min(sizes[clip]-1,progress*sizes[clip]/1000)];
        eye.selectedSprite=Actor.GetSpriteIndex(Name(names[banks[s]]));eye.selectedFrame=frames[s];eye.selectedPose=s;
        static const int map[]={1,2,0,10,10,3,4,5,6,7,8,9,1,4,4,10,4,4};
        eye.projected=Project(map[clip],progress);
        if(clip==4)
        {
            int n=CaelumMotionFrames.COUNT-CaelumMotionFrames.CROUCHWALK;
            eye.projected=CaelumMotionFrames.CROUCHWALK+Min(n-1,progress*n/1000);
        }
        indexInPose=s;
    }
    void FirstPerson(CaelumPlayer p,int kind,int progress)
    {
        if(!hands)hands=new('CaelumFirstPersonView');
        let baseView=p.player.GetPSprite(1);
        if(!baseView)return;
        baseView.x=0;baseView.y=32;
        p.HUDHasActiveWeapon=true;p.HUDActiveWeaponType=kind;p.HUDActiveWeaponItemId=kind+1;p.HUDActiveWeaponTier=tier+1;
        p.AttackAnimationKind=kind;p.AttackAnimationItemId=kind+1;
        p.AttackAnimationSecondary=progress>=500;
        p.AttackAnimationDurationTics=35;
        p.AttackAnimationStartTic=level.time-(progress%500)*55/500;
        bool reloading=p.RangedReloadActive;
        int prior=p.RangedReloadWeaponType;
        p.RangedReloadActive=progress>=720;p.RangedReloadWeaponType=kind;
        p.RangedAimModeActive=progress>=390 && progress<500;
        hands.Update(p.player.ReadyWeapon,p,baseView);
        p.RangedReloadActive=reloading;p.RangedReloadWeaponType=prior;p.RangedAimModeActive=false;
        if(groupId==1)
        {
            int old=p.ClassPreparationTics;
            if(clip==4 || clip==5)p.ClassPreparationTics=Max(1,(1000-progress)*CaelumClassCastLayout.SECONDS*TICRATE/1000);
            CaelumClassCastView.Apply(p);
            p.ClassPreparationTics=old;
        }
    }
    override void WorldTick()
    {
        if(level.MapName!="VESTIDOR")return;
        let p=CaelumPlayer(players[0].mo);
        if(!p || !p.CharacterProfile || !p.WeaponModel || !p.ArmorModel || !p.ShieldModel)return;
        if(!eye)
        {
            eye=StageEye(Actor.Spawn('StageEye',(0,0,0),NO_REPLACE));
            pilot=StageDomingo(Actor.Spawn('StageDomingo',(0,0,0),NO_REPLACE));
            if(!eye || !pilot)return;
            pilot.Scale=CaelumAppearance.ScaleFor(CaelumConstants.RACE_HUMAN,0,0,GetDefaultByType('CaelumPlayer').Height);
            pilot.bMasterNoSee=false;pilot.Angle=270;
            Go(0,0);
        }
        if(!paused && (!slow || level.time%3==0))elapsed++;
        int span=Span();
        if(!manual && elapsed>=Max(140,span*2))
        {
            if(clip+1<SizeOfGroup(groupId))Go(groupId,clip+1);
            else Go(groupId+1,0);
            span=Span();
        }
        int progress=(elapsed%span)*1000/Max(1,span-1);
        if(groupId==2 && (clip==3 || clip==4 || clip==5 || clip==15 || clip==16 || clip==21 || clip==22))progress=Min(1000,progress*2);
        int sample=Min(4,progress*5/1000);
        static const int props[]={@PROPS@};
        int kind=groupId==2 && (clip==3 || (clip>=18 && clip<=23))?CaelumConstants.WEAPON_TYPE_SWORD:groupId==3?clip:groupId==0?props[clip]:groupId==1 && clip==11?2:groupId==1 && clip>=8?0:-1;
        p.CharacterCreationComplete=true;p.CreationWizardOpen=false;
        let hud=CaelumHUDOverlay(EventHandler.Find('CaelumHUDOverlay'));
        if(hud)hud.HUDFont=null;
        p.SetOrigin((0,0,0),false);p.Vel=(0,0,0);p.Angle=270;p.Pitch=0;
        let look=p.CharacterProfile;
        look.Race=form<2?CaelumConstants.RACE_HUMAN:form<4?CaelumConstants.RACE_CAELITH:form<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN;
        look.Sex=form%2;look.BeastForm=form<6?0:(form-6)/2;
        p.WeaponModel.Equipped=kind>=0;p.WeaponModel.WeaponType=Max(0,kind);p.WeaponModel.Tier=tier+1;
        eye.guardDemo=groupId==2 && clip>=18 && clip<=23;
        p.ShieldModel.Equipped=false;
        p.ShieldModel.ShieldType=CaelumConstants.SHIELD_TYPE_BUCKLER;
        p.ShieldModel.Tier=tier+1;
        for(int i=0;i<CaelumConstants.ARMOR_SLOT_COUNT;i++)
        {
            p.ArmorModel.ArmorType[i]=armored?CaelumConstants.ARMOR_TYPE_LIGHT:CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
            p.ArmorModel.Tier[i]=tier+1;
        }
        p.bInvisible=IsPilot();pilot.bInvisible=!IsPilot();
        CaelumPlayerActionMotion.ObserveWeapon(p);
        bool reloadDemo=groupId==0 && (clip==14 || clip==17);
        p.VisualGestureDuration=groupId==1 || reloadDemo?50:0;
        p.VisualGesture=reloadDemo?CaelumPlayerActionMotion.RELOAD:groupId==1?clip:0;
        p.VisualGestureStart=level.time-sample*10;
        eye.forceFrame=(groupId==0 && !reloadDemo) || (groupId==2 && !original);
        if(groupId==0 && !reloadDemo)BasePose(p,progress);
        else
        {
            p.UpdateWorldCarbineVisual();
            if(groupId==2)
            {
                if(original)pilot.Project(clip,progress);
                else
                {
                    eye.selectedSprite=Actor.GetSpriteIndex('DOID');eye.selectedFrame=0;eye.selectedPose=0;
                    eye.projected=Project(clip,progress);
                }
            }
        }
        double height=IsPilot()?GetDefaultByType('CaelumPlayer').Height:CaelumAppearanceRegistry.StandingHeight(form,false)*p.Scale.Y;
        bool low=(groupId==0 && (clip==10 || clip==11 || clip==3 || clip==4 || clip==15)) || (groupId==2 && (clip==8 || clip==9 || clip==10 || clip>=24));
        double angle=300+turn*15;
        double radius=height*(zoom==1?.94:zoom==2?1.89:1.24);
        double lift=height*(low?.32:.48);
        if(groupId==0 && (clip==8 || clip==9 || clip==11) || groupId==2 && (clip==6 || clip==7 || clip==9 || clip==13 || clip==14 || clip>=26))
        {lift=height*.95;eye.Pitch=20;radius=radius*1.18;}
        else eye.Pitch=0;
        eye.SetOrigin((cos(angle)*radius,sin(angle)*radius,lift),false);eye.Angle=angle+180;eye.ClearInterpolation();
        eye.viewHands=groupId==3 || first;eye.showKind=Max(0,kind);eye.showTime=progress;
        if(eye.viewHands)players[0].Camera=p;
        else players[0].Camera=eye;
        if((groupId==1 || reloadDemo) && !p.VisualActionBank)
            Console.Printf("GESTURE MISMATCH %d %d",groupId,clip);
        if(logScene)
        {
            Console.Printf("SCREENING %d %d form=%d pose=%d visual=%d",groupId,clip,form,indexInPose,p.VisualActionBank);
            logScene=false;
        }
    }
    static ui void Caption(String line,int y,int shade)
    {
        Screen.DrawText(SmallFont,shade,320-SmallFont.StringWidth(line)/2,y,line,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(level.MapName!="VESTIDOR" || hidden)return;
        static const String labels[]={@NAMES@};
        static const String bodies[]={"Humano","Humana","Caelith M","Caelith F","Duende M","Duende F","Lobo","Loba","Oso","Osa","Puma M","Puma F","Jaguar M","Jaguar F"};
        static const String chapters[]={"Cuerpo","Gestos","Secuencias","Primera persona"};
        int k=clip;
        for(int i=0;i<groupId;i++)k+=SizeOfGroup(i);
        String who=groupId==2 && original?"Domingo (original)":bodies[form];
        Caption(String.Format("%s    /    %02d de %02d    /    %s",chapters[groupId],clip+1,SizeOfGroup(groupId),labels[k]),8,Font.CR_GOLD);
        String mode=paused?"Pausa":manual?"Repetir":"Automático";
        if(slow)mode=mode.." lento";
        if(groupId==3)who=who..String.Format("   Nivel %d",tier+1);
        Caption(who.."     |     "..mode,20,Font.CR_WHITE);
        Caption("1 Cuerpo    2 Gestos    3 Secuencias    4 Manos    5 Domingo    |    A/D Elegir    Espacio Pausa    R Automático",330,Font.CR_WHITE);
        Caption("F2/F3 Personaje    Flechas Girar / avanzar    Z Zoom    S Lento    V Vista    B Armadura    T Nivel    H Ocultar",342,Font.CR_GRAY);
    }
}
