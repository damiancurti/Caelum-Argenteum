version "4.14.2"

class CA985View : Actor
{
    Default {+NOINTERACTION +NOGRAVITY}
    States {Spawn: TNT1 A -1; Stop;}
}

class CA985TroopProbe : EventHandler
{
    CaelumPortDefender body;
    Actor eye;
    int subject, pose, view;
    override void RenderOverlay(RenderEvent event)
    {
        int code=1+(subject*14+pose)*2+view;
        Screen.Dim(0xFF00FF,1,0,0,8,12);
        for(int i=0;i<8;i++)Screen.Dim((code & (1<<i))?0xFFFFFF:0,1,8+i*8,0,8,12);
    }


    override void NetworkProcess(ConsoleEvent event)
    {
        if(event.Name=="ca985camera")
        {
            view=event.Args[0]; double angle=view==0?0:82;
            double h=body.GetPhysiologicalHeight();
            if(!eye)eye=Actor.Spawn('CA985View',(0,0,0),NO_REPLACE);
            eye.SetOrigin((h*2.15*Cos(angle),h*2.15*Sin(angle),h*.46),false);
            eye.Angle=angle+180;eye.Pitch=0;players[0].camera=eye;
            return;
        }
        if(event.Name=="ca985spawn")
        {
            if(body)body.Destroy();
            subject=event.Args[0];
            static const name types[]={'CaelumPortDefender','CaelumPortDefender','CaelumPortDefender','CaelumPortDefender',
                                       'CaelumCompanionSubcaptain','CaelumTravelBandit','CaelumTravelCarbineBandit'};
            body=CaelumPortDefender(Actor.Spawn(types[subject],(0,0,0),NO_REPLACE));
            if(subject<4){body.HomeRevision=1;body.HomeIdentity=subject;}
            return;
        }
        if(event.Name!="ca985pose" || !body)return;
        pose=event.Args[1];
        body.ChangeStatNum(Thinker.STAT_STATIC);
        body.SetOrigin((0,0,0),false);body.Angle=0;
        body.RestoreWardrobeState(); CaelumCarbineWorld.Restore(body);
        if(body.Carbine){body.Carbine.SetCrouched(body,false);body.Carbine.Select(false);}
        Console.Printf("CA985_SIZE %d %d %d %f %f %f",subject,pose,body.DefenderBirthInitialized,body.Height,body.GetPhysiologicalHeight(),body.Scale.X);
        State poseState=body.SpawnState;
        if(pose==1)poseState=body.SeeState;
        if(pose==2)poseState=body.FindState("AbsentMeleePrepare");
        if(pose==3)poseState=body.FindState("Pain");
        if(pose>=9 && pose<=12)
        {
            poseState=body.FindState("Death");
            int index=pose==9?0:pose==10?2:pose==11?4:7;
            for(int i=0;i<index;i++)poseState=poseState.NextState;
        }
        body.SetState(poseState,true);
        if((pose>=4 && pose<=8) || pose==13 || (subject==6 && pose<=1))
        {
            if(!body.Carbine){body.Carbine=new('CaelumCityCarbine');body.Carbine.Initialize(body);}
            body.Carbine.Select(true);
            body.Carbine.SetCrouched(body,pose==7 || pose==8 || pose==13);
            CaelumCarbineWorld.Apply(body,true,pose==1,pose==5 || pose==7,pose==13?.2:(pose==6 || pose==8?.7:0),1.);
        }
        body.ApplyWardrobe();
        int slot=body.frame;
        name sprite=body.sprite==body.GetSpriteIndex("CAGN")?'CAGN':body.sprite==body.GetSpriteIndex("CAGC")?'CAGC':
            body.sprite==body.GetSpriteIndex("DOMI")?'DOMI':body.sprite==body.GetSpriteIndex("DOID")?'DOID':
            body.sprite==body.GetSpriteIndex("DOWK")?'DOWK':'None';
        if(subject<4 && body.sprite==CaelumPortWardrobeData.SpriteFor(body,subject))sprite='Uniform';
        Console.Printf("CA985_FRAME %d %d %s %s %d %d",subject,pose,body.GetClassName(),sprite,slot,body.WardrobeFace);
    }
}
