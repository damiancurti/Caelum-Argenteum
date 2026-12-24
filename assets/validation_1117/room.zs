// Banco privado de escucha. Este archivo no se empaqueta con el juego.
class CA1117Room : EventHandler
{
    CaelumCombatActor body;
    int pick, mode, nextPlay;
    bool run, testing, longTest;
    const TOTAL = 52;

    static Sound Cue(int index)
    {
        switch(index)
        {
@CUES@
        }
        return 0;
    }

    static double Duration(int index)
    {
        switch(index)
        {
@LENGTHS@
        }
        return 0;
    }

    static clearscope String Label(int index)
    {
        switch(index)
        {
@LABELS@
        }
        return "";
    }

    void Place(CaelumPlayer user, int scene)
    {
        run=false;
        mode=scene;
        if(body!=null)
        {
            CaelumDemonService.StopBreath(body,false,false);
            body.A_StopSound(CHAN_VOICE);
            body.A_StopSound(CHAN_WEAPON);
            body.Destroy();
        }
        user.vel=(0,0,0);
        user.SetOrigin((0,0,0),false);
        user.angle=0;
        user.pitch=0;
        int distance=scene==3?44:scene==7?280:scene==2||scene==4?352:112;
        if(scene==7)body=CaelumCombatActor(Actor.Spawn("CaelumZupayColossus",(distance,0,0),NO_REPLACE));
        else body=CaelumCombatActor(Actor.Spawn("CaelumMandinga",(distance,0,0),NO_REPLACE));
        if(body==null){Console.Printf("CA1117 FAIL spawn");return;}
        body.angle=180;
        if(!body.CombatProfileInitialized)body.PostBeginPlay();
        body.tics=-1;
        if(scene==1)return;
        if(scene==7){body.A_StartSound(body.GetCaelumRecognitionSound(),CHAN_VOICE);return;}
        if(scene==5)
        {
            body.CurrentCombatLucidity=0;
            body.UpdateActorLucidityState();
            return;
        }
        if(scene==6){body.health=0;body.SetStateLabel("Death");return;}
        if(scene==9){body.CalculateAndTriggerActorPain(body.CombatMaximumHealth,0,false);return;}
        // La escena comienza con el oponente ya identificado.
        CaelumVisualPerception.Evidence(body).Damaged(body,user);
        body.target=user;
        body.CaelumRecognitionTarget=user;
        if(scene==2){body.CaelumRecognitionTarget=null;body.SetStateLabel("See");}
        if(scene==3)body.SetStateLabel("Melee");
        if(scene==4)body.SetStateLabel("Missile");
        if(scene==8)CaelumDemonService.UpdateBreath(body);
    }

    void Sample(CaelumPlayer user, int index)
    {
        if(body==null || mode!=1)Place(user,1);
        pick=(index+TOTAL)%TOTAL;
        body.A_StartSound(Cue(pick),CHAN_VOICE);
        nextPlay=level.maptime+int(Ceil(Duration(pick)*TICRATE))+TICRATE/2;
        if(longTest)Console.Printf("CA1117 %s clip=%d",body.IsActorPlayingSound(CHAN_VOICE,Cue(pick))?"SERIES":"FAIL",pick+1);
        if(testing)Console.Printf("CA1117 %s clip=%d",body.IsActorPlayingSound(CHAN_VOICE,Cue(pick))?"PASS":"FAIL",pick+1);
    }

    void Check(bool ok, String label){Console.Printf("CA1117 %s %s",ok?"PASS":"FAIL",label);}

    void Verify(CaelumPlayer user)
    {
        testing=true;
        for(int i=0;i<TOTAL;i++)Sample(user,i);
        testing=false;
        Place(user,1);
        body.target=user;
        body.UpdateCaelumRecognitionSound();
        Check(body.IsActorPlayingSound(CHAN_VOICE),"recognition");
        Place(user,1);
        body.SetStateLabel("IdleBreathing");
        Check(body.IsActorPlayingSound(CHAN_VOICE),"rest");
        Place(user,1);
        body.SetStateLabel("Melee");
        Check(!body.IsActorPlayingSound(CHAN_VOICE),"no target no windup");
        Place(user,3);
        Check(body.IsActorPlayingSound(CHAN_VOICE),"windup");
        body.A_StopSound(CHAN_VOICE);
        body.SetStateLabel("AbsentMeleeRelease");
        Check(body.IsActorPlayingSound(CHAN_VOICE),"machete");
        Place(user,4);
        body.SetStateLabel("AbsentMagicRelease");
        Check(body.IsActorPlayingSound(CHAN_WEAPON),"projectile");
        Place(user,5);
        Check(body.IsActorPlayingSound(CHAN_VOICE),"stun");
        Place(user,6);
        Check(body.IsActorPlayingSound(CHAN_VOICE),"death");
        Place(user,7);
        Check(body.IsActorPlayingSound(CHAN_VOICE,"caelum/enemies/zupay_alert"),"zupay reference");
        Place(user,8);
        Check(body.DemonBreath!=null && body.DemonBreath.IsActorPlayingSound(CHAN_WEAPON),"flame");
        CaelumDemonService.StopBreath(body);
        Check(body.DemonBreath==null,"flame stopped");
        Place(user,9);
        Check(body.LastCombatPainTriggered && body.IsActorPlayingSound(CHAN_VOICE),"pain");
        Place(user,1);
        pick=0;
        Console.Printf("CA1117 DONE");
    }

    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='ma_close')
            while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='ma_setup')
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=true;
            user.CurrentSleep=user.CurrentLucidity=100;
            user.CurrentHunger=user.CurrentThirst=100;
            user.PersistCharacterState();
            Place(user,1);
            Console.Printf("CA1117 READY");
        }
        if(e.Name=='ma_test')Verify(user);
        if(e.Name=='ma_controls')
        {
            Console.Printf("CA1117 series mode=%d run=%d pick=%d now=%d next=%d",mode,run,pick,level.maptime,nextPlay);
            Check(mode==1 && run && pick>0,"series advanced");
            run=false;
            Sample(user,0);
            Sample(user,-1);
            Check(pick==TOTAL-1 && body.IsActorPlayingSound(CHAN_VOICE,Cue(pick)),"previous wraps");
            Sample(user,pick+1);
            Check(pick==0 && body.IsActorPlayingSound(CHAN_VOICE,Cue(pick)),"next wraps");
            Place(user,1);
            Console.Printf("CA1117 CONTROLS");
        }
        if(e.Name=='ma_mode'){Place(user,e.Args[0]);if(e.Args[0]==1)pick=0;}
        if(e.Name=='ma_play')
        {
            run=false;
            Sample(user,pick+e.Args[0]);
        }
        if(e.Name=='ma_long'){longTest=true;Sample(user,0);run=true;}
        if(e.Name=='ma_end')
        {
            if(!run && pick==TOTAL-1)Console.Printf("CA1117 SERIES COMPLETE");
            else Console.Printf("CA1117 FAIL unfinished series");
            longTest=false;
        }
        if(e.Name=='ma_series')
        {
            if(run){run=false;body.A_StopSound(CHAN_VOICE);}
            else {Sample(user,0);run=true;}
        }
    }

    override void WorldTick()
    {
        if(!run || body==null || level.maptime<nextPlay)return;
        if(pick+1>=TOTAL){run=false;return;}
        Sample(CaelumPlayer(players[0].mo),pick+1);
    }

    override void RenderOverlay(RenderEvent ev)
    {
        if(body==null)return;
        String text=String.Format("%02d/52  %s",pick+1,Label(pick));
        if(mode==2)text="Combate libre";
        if(mode==3)text="Machete";
        if(mode==4)text="Proyectil";
        if(mode==5)text="Aturdimiento";
        if(mode==6)text="Muerte";
        if(mode==7)text="Zupay | alerta actual";
        if(mode==8)text="Aliento";
        if(mode==9)text="Dolor";
        Screen.Dim(0x100F0C,0.75,0,Screen.GetHeight()*2/5,Screen.GetWidth()*33/100,Screen.GetHeight()*28/100);
        Row(150,text,Font.CR_GOLD);
        Row(163,"<- / ->  Elegir    Espacio  Repetir");
        Row(176,run?"T  Detener    1  Reiniciar":"T  Serie    1  Reiniciar");
        Row(189,"2  Combate    3  Tajo    4  Fuego");
        Row(202,"5  Aturdir    6  Muerte    7  Zupay");
        Row(215,"8  Aliento    9  Dolor");
    }

    ui void Row(int y,String text,int ink=Font.CR_WHITE)
    {
        Screen.DrawText(SmallFont,ink,10,y,text,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
