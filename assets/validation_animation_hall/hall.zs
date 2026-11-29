version "4.14.2"

// Actores de exposición. Las pistas sólo cambian la presentación de cada figura.
class HallVisitor : DoomPlayer
{
    override void GiveDefaultInventory() {}
}

class HallFigure : Actor
{
    Default { +NOBLOCKMAP +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}

class HallPlayer : HallFigure
{
    int Identity;

    void Dress(int form)
    {
        Identity=form;
        Scale=CaelumAppearance.ScaleFor(form<2?CaelumConstants.RACE_HUMAN:form<4?CaelumConstants.RACE_CAELITH:
            form<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN,form%2,Max(0,(form-6)/2),GetDefaultByType('CaelumPlayer').Height);
    }

    int RaceClip()
    {
        if(Identity<2)return CaelumPlayerActionMotion.RESOLVE;
        if(Identity<4)return CaelumPlayerActionMotion.REACH;
        if(Identity<6)return CaelumPlayerActionMotion.TRICK;
        return CaelumPlayerActionMotion.INSTINCT;
    }

    void Show(int clip,int pose,int lunarTool=0)
    {
        int sample=clip<0?pose:clip*CaelumPlayerActionMotion.SAMPLES+pose;
        sprite=clip<0?CaelumAppearance.RegisteredSprite(String.Format("P%03d",sample/26)):CaelumPlayerActionMotion.BankSprite(sample);
        if(lunarTool==1)sprite=CaelumAppearance.RegisteredSprite(String.Format("Q%03d",sample/26));
        else if(lunarTool==2)sprite=CaelumAppearance.RegisteredSprite(String.Format("P%03d",2+sample/26));
        frame=sample%26;
    }
}

class HallDomingo : CaelumDomingoPilotBody
{
    override void Tick() {}
    void ShowRest(int step,int tic,int span)
    {
        static const int moves[]={CaelumRestMotionData.SIT_DOWN,CaelumRestMotionData.EAT,CaelumRestMotionData.DRINK,
            CaelumRestMotionData.STAND_UP,CaelumRestMotionData.LIE_DOWN,CaelumRestMotionData.GET_UP};
        int motion=moves[step];
        int at=CaelumRestMotionData.StateIndex(motion,tic*CaelumRestMotionData.Duration(motion)/span);
        SyncMealBindings(motion==CaelumRestMotionData.EAT || motion==CaelumRestMotionData.DRINK?motion:0);
        let visible=FindStateByString(String.Format("RM%d",at));
        if(visible){sprite=visible.sprite;frame=visible.frame;}
    }
}

// Este maniquí usa las poses de la guardia sin participar en el combate del puerto.
class HallGuard : CaelumPortDefender
{
    Default { +NOINTERACTION +NOBLOCKMAP +NOGRAVITY }
    override void PostBeginPlay() {}
    override void Tick() {}

    void Prepare()
    {
        A_ChangeModel('CaelumPortDefender');
        WardrobeCarbineSprite=GetSpriteIndex("CAGN");
        WardrobeCrouchSprite=GetSpriteIndex("CAGC");
        WardrobeWalkSprite=GetSpriteIndex("DOWK");
        WardrobeMeleeSprite=GetSpriteIndex("DOMI");
        double ratio=CaelumPortData.DEFENDER_HEIGHT/CaelumAppearanceRegistry.StandingHeight(0,true);
        Scale=(ratio,ratio);
    }

    void ShowFace(int face)
    {
        frame=CaelumPortWardrobeData.FrameFor(self);
        sprite=CaelumPortWardrobeData.SpriteFor(self,face);
    }
}

class HallGuide : EventHandler
{
    const TOTAL = @TOTAL@;
    const FORMS = 14;
    const GUARD = @FIRST_TROOP@;
    const LAST_TROOP = @LAST_TROOP@;
    const DOMINGO = 105;
    const PALOMO = 106;
    const BEATS = 70;
    Actor figures[TOTAL];
    int viewed, clockTics, guardFace;
    bool ready, paused, manual, overview, testing;
    int testStart;
    int seen[TOTAL], prevSprite[TOTAL], prevFrame[TOTAL], changes[TOTAL];
    int playerSamples[14], playerHistory[14];

    static clearscope String TitleOf(int i)
    {
        static const String names[] = {@NAMES@};
        return names[i];
    }

    static Class<Actor> Source(int i)
    {
        static const Name types[] = {@TYPES@};
        return (Class<Actor>)(types[i]);
    }

    static clearscope Vector2 Spot(int i)
    {
        static const int xs[] = {@XS@};
        static const int ys[] = {@YS@};
        return (xs[i],ys[i]);
    }

    static int Family(int i)
    {
        if(i<FORMS)return i;
        int lunar=i-91;
        // El registro lunar usa duende antes de caelith.
        return lunar>=2 && lunar<4 ? lunar+2 : lunar>=4 && lunar<6 ? lunar-2 : lunar;
    }

    static clearscope bool Zupay(int s) { return s==18 || s==71 || s==74 || s==75; }

    void SetUp()
    {
        for(int i=0;i<TOTAL;i++)
        {
            let pos=Spot(i);
            let defaults=GetDefaultByType(Source(i));
            if(i==GUARD)
            {
                let body=HallGuard(Actor.Spawn('HallGuard',(pos.x,pos.y,0),NO_REPLACE));
                if(!body)continue;
                body.Prepare();
                figures[i]=body;
            }
            else if(i==DOMINGO)
            {
                let body=Actor.Spawn('HallDomingo',(pos.x,pos.y,0),NO_REPLACE);
                if(!body)continue;
                body.Scale=CaelumAppearance.ScaleFor(CaelumConstants.RACE_HUMAN,0,0,GetDefaultByType('CaelumPlayer').Height);
                body.bMasterNoSee=false;
                body.bInvisible=false;
                figures[i]=body;
            }
            else if(i<FORMS || (i>=91 && i<DOMINGO))
            {
                let body=HallPlayer(Actor.Spawn((Class<Actor>)(Name(String.Format("HallForm%d",Family(i)))),(pos.x,pos.y,0),NO_REPLACE));
                if(!body)continue;
                body.Dress(Family(i));
                figures[i]=body;
            }
            else
            {
                int s=i-FORMS;
                let body=Actor.Spawn('HallFigure',(pos.x,pos.y,0),NO_REPLACE);
                if(!body)continue;
                Class<Actor> model=Source(i);
                if(Zupay(s)) model='CaelumZupayColossus';
                else if(s==72 || s==73) model='CaelumBullModelBody';
                else if(s==76) model='CaelumAutomatonModelBody';
                body.A_ChangeModel(GetDefaultByType(model).GetClassName());
                body.Scale=defaults.Scale;
                figures[i]=body;
            }
            figures[i].Angle=270;
        }
        ready=true;
        overview=true;
        Console.Printf("HALL roster %d",TOTAL);
    }

    static int PlayerClip(HallPlayer body,int step)
    {
        return step==0 ? body.RaceClip() : step+3;
    }

    static void NativeFrame(Actor fig, State first,int pos,int span)
    {
        // Se leen los dibujos de la secuencia sin ejecutar sus acciones de combate.
        State current=first;
        State last=null;
        for(int k=0;current && k<25;k++)
        {
            if(current.Tics!=0 && current.sprite!=fig.GetSpriteIndex("TNT1"))
            {
                last=current;
                if(pos<=0 || current.Tics<0)break;
                pos-=Max(1,current.Tics);
            }
            State next=current.NextState;
            if(next==first || next==current)break;
            current=next;
            if(k+1>=span && last)break;
        }
        if(last){fig.sprite=last.sprite;fig.frame=last.frame;}
    }

    static void Display(Actor fig,String bank,int sample)
    {
        fig.sprite=fig.GetSpriteIndex(bank);
        fig.frame=sample;
    }

    void Enemy(int i,int step,int tick)
    {
        int s=i-FORMS;
        let fig=figures[i];
        let base=GetDefaultByType(Source(i));
        int part=Clamp(tick*8/BEATS,0,7);
        if(s>=77)
        {
            let clone=HallPlayer(fig);
            int pose;
            if(step<2)pose=CaelumAppearance.PoseFor(CaelumAppearance.RegisteredSprite("SourceDOMI"),10+part);
            else if(step==2)pose=2+part%2;
            else if(step==3)pose=11;
            else if(step==4)pose=12+Min(3,part/2);
            else pose=part/4;
            clone.Show(-1,pose,step==0?1:step==1?2:0);
        }
        else if(s==72 || s==73)
        {
            static const int poses[]={CaelumBullModelFrames.GORE,CaelumBullModelFrames.CHARGE,CaelumBullModelFrames.WALK,CaelumBullModelFrames.PAIN,CaelumBullModelFrames.DEATH,CaelumBullModelFrames.IDLE};
            int pose=poses[step];
            int f=CaelumBullModelFrames.FrameFor(pose,tick*CaelumBullModelFrames.Duration(pose)/BEATS);
            let state=GetDefaultByType('CaelumBullModelFrames').FindStateByString(String.Format("F%d",f));
            if(state){fig.sprite=state.sprite;fig.frame=state.frame;}
        }
        else if(s==76)
        {
            int f=step<2?10+Min(5,tick*6/BEATS):step==2?2+part:step==3?16:step==4?16+part/2:1;
            Display(fig,"TAM0",f);
        }
        else if(step>=2)
        {
            if(step==2)NativeFrame(fig,base.SeeState,tick%32,10);
            else if(step==3)NativeFrame(fig,tick<BEATS/2 && base.FindState('Pain')?base.FindState('Pain'):base.SpawnState,0,6);
            else if(step==4)NativeFrame(fig,base.FindState('Death'),tick,20);
            else NativeFrame(fig,base.SpawnState,tick%8,4);
        }
        else if(Zupay(s))
        {
            if(step==0)Display(fig,"ZSLM",Min(24,tick*25/BEATS));
            else Display(fig,"ZUPY",12+Min(5,tick*6/BEATS));
        }
        else if(s<59)
        {
            Display(fig,s==58?"RABT":step==0?"BAMT":"BACT",part);
        }
        else if((s==67 || s==69 || s==70) && (step==1 || s==69))
        {
            Display(fig,"CAGN",part<2?0:part<5?3:part-3);
        }
        else
        {
            State attack=step==1 && base.MissileState?base.MissileState:base.MeleeState;
            if(attack)
            {
                static const int frames[]={0,2,3,3,4,4,3,0};
                NativeFrame(fig,attack,0,6);
                if(s<=66)fig.frame=frames[part];
                else NativeFrame(fig,attack,tick*18/BEATS,6);
            }
        }
    }

    static clearscope int StepCount(int i)
    {return i==PALOMO?14:i<FORMS?9:6;}

    void PalomoFrame(Actor body,int step,int tick)
    {
        static const String tracks[]={"IdleBreathing","Walk","Run","Talk","Laugh","Anger","Joy","Surprise",
            "Sadness","Thought","Pain","Death","RestSeated","RestLying"};
        let base=GetDefaultByType('CaelumPalomo');
        if(step==11)
        {
            if(tick<10)NativeFrame(body,base.FindState("Death"),0,6);
            else if(tick<44)NativeFrame(body,base.FindState("DeathFall"),(tick-10)*12/34,6);
            else NativeFrame(body,base.FindState("DeathRest"),0,2);
        }
        else NativeFrame(body,base.FindStateByString(tracks[step]),tick,20);
    }

    int GroupStep(int i)
    {
        return (clockTics/BEATS)%StepCount(i);
    }

    void Paint()
    {
        int t=clockTics%BEATS;
        for(int i=0;i<TOTAL;i++)
        {
            let fig=figures[i];
            if(!fig)continue;
            int step=GroupStep(i);
            if(i<FORMS)
            {
                let body=HallPlayer(fig);
                body.Show(PlayerClip(body,step),Min(4,t*5/BEATS));
            }
            else if(i==DOMINGO)HallDomingo(fig).ShowRest(step,t,BEATS);
            else if(i==PALOMO)PalomoFrame(fig,step,t);
            else
            {
                Enemy(i,step,t);
                if(i==GUARD)HallGuard(fig).ShowFace(guardFace);
            }
            if(testing)
            {
                seen[i]|=1<<step;
                if(prevFrame[i]!=fig.frame || prevSprite[i]!=fig.sprite)changes[i]++;
                prevFrame[i]=fig.frame;prevSprite[i]=fig.sprite;
                if(i<FORMS)
                {
                    int pose=PlayerClip(HallPlayer(fig),step);
                    playerHistory[i]|=1<<pose;
                    playerSamples[i]|=1<<(t*5/BEATS);
                }
            }
        }
    }

    void Focus(int i,int who)
    {
        let viewer=players[who].mo;
        if(!viewer || !figures[i])return;
        viewed=i;overview=false;
        let at=Spot(i);
        double h=i<FORMS || (i>=91 && i<DOMINGO)?GetDefaultByType('CaelumPlayer').Height:GetDefaultByType(Source(i)).Height;
        if(i>=GUARD && i<=LAST_TROOP)h=CaelumPortData.DEFENDER_HEIGHT;
        double r=GetDefaultByType(Source(i)).Radius;
        double d=Clamp(Max(h*1.65,r*2.5),40,250);
        viewer.SetOrigin((at.x+d*.20,at.y-d,0),false);
        viewer.Vel=(0,0,0);viewer.ClearInterpolation();
        viewer.Angle=viewer.AngleTo(figures[i]);viewer.Pitch=0;
        viewer.ViewHeight=Clamp(h*.55,9,125);viewer.player.ViewHeight=viewer.ViewHeight;
        Console.Printf("HALL station %d",i+1);
    }

    void Panorama(int who)
    {
        let viewer=players[who].mo;
        if(!viewer)return;
        viewer.SetOrigin((0,-360,0),false);viewer.Vel=(0,0,0);viewer.ClearInterpolation();
        viewer.Angle=90;viewer.Pitch=7;viewer.ViewHeight=83;viewer.player.ViewHeight=83;
        overview=true;viewed=0;
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="SALA976" || !ready)return;
        if(e.Name=='hall_focus')Focus(Clamp(e.Args[0]-1,0,TOTAL-1),e.Player);
        else if(e.Name=='hall_residents')
        {
            int first=FORMS+59,last=FORMS+66;
            Focus(viewed>=first && viewed<last?viewed+1:viewed==last?PALOMO:first,e.Player);
        }
        else if(e.Name=='hall_troops')
        {
            Focus(viewed>=GUARD && viewed<LAST_TROOP?viewed+1:GUARD,e.Player);
        }
        else if(e.Name=='hall_guard_face')
        {
            if(viewed!=GUARD || overview)Focus(GUARD,e.Player);
            guardFace=(guardFace+1)%CaelumPortWardrobeData.FACE_COUNT;
            Console.Printf("HALL guard face %d",guardFace);
        }
        else if(e.Name=='hall_next')Focus((viewed+TOTAL+e.Args[0])%TOTAL,e.Player);
        else if(e.Name=='hall_home')Panorama(e.Player);
        else if(e.Name=='hall_action'){clockTics=((GroupStep(viewed)+e.Args[0]+StepCount(viewed))%StepCount(viewed))*BEATS;manual=true;paused=false;}
        else if(e.Name=='hall_auto'){manual=false;paused=false;clockTics=0;}
        else if(e.Name=='hall_pause')paused=!paused;
        else if(e.Name=='hall_sample'){clockTics=Clamp(e.Args[0],0,StepCount(viewed)-1)*BEATS+Clamp(e.Args[1],0,BEATS-1);paused=true;}
        else if(e.Name=='hall_hide')figures[viewed].bInvisible=e.Args[0]!=0;
        else if(e.Name=='hall_test'){testing=true;testStart=level.time;clockTics=0;manual=false;paused=false;}
    }

    override void WorldTick()
    {
        if(level.MapName!="SALA976" || !players[0].mo)return;
        if(!ready){SetUp();Panorama(0);}
        Paint();
        if(!paused)clockTics=manual?(clockTics/BEATS)*BEATS+(clockTics+1)%BEATS:clockTics+1;
        if(testing && level.time-testStart==14*BEATS)
        {
            for(int i=0;i<TOTAL;i++)
                Console.Printf("HALL audit %d %d %d %d %d %d",i+1,figures[i]!=null,seen[i],changes[i],
                    i<FORMS?playerSamples[i]:0,i<FORMS?playerHistory[i]:0);
            testing=false;
        }
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(level.MapName!="SALA976" || !ready)return;
        static const String playerNames[]={"Habilidad de raza","Invocación de clase","Descarga de clase","Sello","Tarot","Aturdimiento","Esquiva","Cambio de arma","Recarga"};
        static const String enemyNames[]={"Ataque","Ataque alternativo","Marcha","Dolor","Caída","Reposo"};
        int stage=(clockTics/BEATS)%StepCount(viewed);
        String title=overview?"Sala de animaciones":TitleOf(viewed);
        if(viewed==GUARD && !overview)title=String.Format("%s · Rostro %d/%d (F)",title,guardFace+1,CaelumPortWardrobeData.FACE_COUNT);
        static const String palomoMoves[]={"Respirar","Caminar","Correr","Hablar","Reír","Enojo","Alegría","Sorpresa","Tristeza","Reflexión","Dolor","Caída","Sentado","Acostado"};
        String motion=viewed==PALOMO?palomoMoves[stage]:viewed<FORMS?playerNames[stage]:enemyNames[stage];
        if(viewed<FORMS && stage==0 && !overview)
        {
            static const String racial[]={"Resolución humana","Alcance caelith","Ardid duende","Instinto animal"};
            motion=racial[Min(3,viewed/2)];
        }
        if(viewed>=FORMS && viewed<DOMINGO && stage<2)
        {
            int enemy=viewed-FORMS;
            if(Zupay(enemy))motion=stage==0?"Golpe contra el suelo":"Lanzamiento";
            else if(enemy==58)motion="Mordida";
            else if(enemy==72 || enemy==73)motion=stage==0?"Cornada":"Embestida";
            else if(enemy==76)motion="Golpe de maza";
            else if(enemy>=77)motion=stage==0?"Espada":"Invocación con estatuilla";
            else if(enemy<58)motion=stage==0?"Cuerpo a cuerpo":"Ataque a distancia";
        }
        static const String restNames[]={"Sentarse","Comer","Beber","Levantarse","Acostarse","Incorporarse"};
        if(viewed==DOMINGO)motion=restNames[stage];
        String line=overview?String.Format("%d figuras en movimiento",TOTAL):String.Format("%d/%d  ·  %s",viewed+1,TOTAL,motion);
        if(paused)line=line.."  ·  Pausa";
        else if(manual)line=line.."  ·  Repetición";
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(title)/2,8,title,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(line)/2,21,line,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        String help="1 Sala  2 Jugadores  3 Mandinga  4 Zupay  5 Rata  6 Clones  7 Domingo  8 Residentes  9 Palomo  G Tropa";
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(help)/2,331,help,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        help="RePág/AvPág Figura   Izq/Der Gesto   Espacio Pausa   R Automático";
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(help)/2,344,help,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
