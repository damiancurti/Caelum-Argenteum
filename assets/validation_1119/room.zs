// Sala privada. No hay cambios de campaña, objetos guardados ni voces externas.
class CA1119Room : EventHandler
{
    CaelumCombatActor body;
    int pick, family, nextPlay;
    bool running, test, longTest;
    const COUNT=@COUNT@;
    const TOTAL=@TOTAL@;

    static Class<Actor> Subject(int n)
    {
        switch(n)
        {
@ACTORS@
        }
        return null;
    }
    static ui String Title(int n)
    {
        switch(n)
        {
@TITLES@
        }
        return "";
    }
    static String Expected(int n)
    {
        switch(n)
        {
@PREFIX@
        }
        return "";
    }
    static int First(int n)
    {
        switch(n)
        {
@FIRST@
        }
        return TOTAL;
    }
    static Sound Cue(int n)
    {
        switch(n)
        {
@CUES@
        }
        return 0;
    }
    static double Duration(int n)
    {
        switch(n)
        {
@LENGTHS@
        }
        return 0;
    }
    static ui String Label(int n)
    {
        switch(n)
        {
@LABELS@
        }
        return "";
    }
    void Check(bool ok, String label)
    {
        Console.Printf("CA1119 %s %d %s",ok?"PASS":"FAIL",family+1,label);
    }

    void Place(CaelumPlayer user, int n)
    {
        if(body!=null)
        {
            body.A_StopSound(CHAN_VOICE);
            body.A_StopSound(CHAN_WEAPON);
            body.Destroy();
        }
        family=(n+COUNT)%COUNT;
        pick=First(family);
        double dist=family==0 ? 68 : family==8 ? 300 : 180;
        user.SetOrigin((0,0,0),false);
        user.angle=0;
        user.pitch=family==0 ? 27 : 0;
        body=CaelumCombatActor(Actor.Spawn(Subject(family),(dist,0,0),NO_REPLACE));
        if(body==null){Check(false,"spawn");return;}
        body.angle=180;
        if(!body.CombatProfileInitialized)body.PostBeginPlay();
        body.tics=-1;
    }

    void Sample(CaelumPlayer user,int n)
    {
        n=(n+TOTAL)%TOTAL;
        if(body==null || body.health<=0 || n<First(family) || n>=First(family+1))
        {
            int f=0;
            while(f+1<COUNT && n>=First(f+1))f++;
            Place(user,f);
        }
        pick=n;
        if(body==null)return;
        body.A_StartSound(Cue(n),CHAN_VOICE);
        nextPlay=level.maptime+int(Ceil(Duration(n)*TICRATE))+TICRATE/2;
        if(longTest)Console.Printf("CA1119 %s clip=%d",body.IsActorPlayingSound(CHAN_VOICE,Cue(n))?"SERIES":"FAIL",n+1);
        if(test)Check(body.IsActorPlayingSound(CHAN_VOICE,Cue(n)),String.Format("clip=%d",n+1));
    }

    void Verify(CaelumPlayer user)
    {
        test=true;
        for(int i=0;i<TOTAL;i++)Sample(user,i);
        test=false;
        for(int f=0;f<COUNT;f++)
        {
            Place(user,f);
            if(body==null)continue;
            String path=Expected(f);
            Check(CaelumRegionalVoice.Prefix(body)==path,"class");
            Check(body.ActiveSound==CaelumRegionalVoice.Cue(body,"rest"),"active");
            body.target=user;
            body.UpdateCaelumRecognitionSound();
            Check(body.IsActorPlayingSound(CHAN_VOICE,CaelumRegionalVoice.Cue(body,"alert")),"alert");
            body.A_StopSound(CHAN_VOICE);
            body.UpdateCaelumRecognitionSound();
            Check(!body.IsActorPlayingSound(CHAN_VOICE),"same target");
            // Acciones reales hasta la liberación. El jugador de prueba es invulnerable.
            bool wasFriendly=user.bFriendly;
            user.bFriendly=false;
            body.bFriendly=false;
            CaelumVisualPerception.Evidence(body).Damaged(body,user);
            body.SetOrigin((body.Radius+user.Radius+2,0,0),false);
            if(body is "CaelumTravelCarbineBandit")
            {
                let shooter=CaelumPortDefender(body);
                body.SetOrigin((352,0,0),false);
                shooter.Carbine.Attack(shooter,user);
            }
            else if(body is "CaelumGiantRat")body.A_CaelumMeleeAttack(60,"caelum/enemies/rat_bite");
            else if(body is "CaelumBull")body.SetStateLabel("BullChargeFinish");
            else body.SetStateLabel("AbsentMeleeRelease");
            user.bFriendly=wasFriendly;
            Check(body.IsActorPlayingSound(CHAN_VOICE),"attack");
            if(body is "CaelumTravelCarbineBandit")
                Check(body.IsActorPlayingSound(CHAN_WEAPON,"caelum/weapons/carabine_fire"),"live round");
            body.A_StopSound(CHAN_VOICE);
            body.CalculateAndTriggerActorPain(body.CombatMaximumHealth,0,false);
            Check(body.LastCombatPainTriggered && body.IsActorPlayingSound(CHAN_VOICE),"pain");
            body.A_StopSound(CHAN_VOICE);
            body.CurrentCombatLucidity=0;
            body.UpdateActorLucidityState();
            Check(body.IsActorPlayingSound(CHAN_VOICE,CaelumRegionalVoice.Cue(body,"stun")),"stun");
            body.A_StopSound(CHAN_VOICE);
            body.health=0;
            body.SetStateLabel("Death");
            Check(body.IsActorPlayingSound(CHAN_VOICE,CaelumRegionalVoice.Cue(body,"death")),"death");
        }
        Place(user,0);
        Console.Printf("CA1119 DONE");
    }

    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='ba_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='ba_setup')
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=true;
            user.CurrentSleep=user.CurrentLucidity=100;
            user.CurrentHunger=user.CurrentThirst=100;
            user.PersistCharacterState();
            Place(user,0);
            Console.Printf("CA1119 READY");
        }
        if(e.Name=='ba_test')Verify(user);
        if(e.Name=='ba_long'){longTest=true;running=true;Sample(user,0);}
        if(e.Name=='ba_end')Console.Printf("CA1119 SERIES %s",!running && pick==TOTAL-1?"COMPLETE":"INCOMPLETE");
        if(e.Name=='ba_sample'){running=false;Sample(user,pick+e.Args[0]);}
        if(e.Name=='ba_actor'){running=false;Place(user,family+e.Args[0]);Sample(user,pick);}
        if(e.Name=='ba_series'){running=!running;if(running)Sample(user,pick);}
        if(e.Name=='ba_controls')
        {
            Check(running && pick>0,"series");
            running=false;
            Sample(user,-1);
            Check(pick==TOTAL-1 && family==COUNT-1,"previous");
            Sample(user,TOTAL);
            Check(pick==0 && family==0,"next");
            Console.Printf("CA1119 CONTROLS");
        }
    }
    override void WorldTick()
    {
        if(body==null)return;
        if(running && level.maptime>=nextPlay)
        {
            if(pick+1==TOTAL){running=false;return;}
            Sample(CaelumPlayer(players[0].mo),pick+1);
        }
    }
    override void RenderOverlay(RenderEvent ev)
    {
        if(body==null)return;
        Screen.Dim(0x100F0C,0.76,0,Screen.GetHeight()/4,Screen.GetWidth()*32/100,Screen.GetHeight()*30/100);
        Row(103,String.Format("%02d/%02d   %s",family+1,COUNT,Title(family)),Font.CR_GOLD);
        Row(122,String.Format("%03d/%03d   %s",pick+1,TOTAL,Label(pick)));
        Row(141,"Arriba / abajo   Personaje");
        Row(154,"Izq. / der.      Efecto");
        Row(167,"Espacio          Repetir");
        Row(180,running?"T                Detener":"T                Serie completa");
    }
    ui void Row(int y,String line,int ink=Font.CR_WHITE)
    {
        Screen.DrawText(SmallFont,ink,9,y,line,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
