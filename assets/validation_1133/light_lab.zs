class CAProbeEye : CaelumCombatActor
{
    Default { Radius 4; Height 56; Health 100; +SHOOTABLE +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
class CAProbeTarget : Actor
{
    Default { Radius 4; Height 56; Health 100; +SHOOTABLE +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}
class CaLightLab:EventHandler
{
    Actor wisp,body,shot,beast;
    CaelumCampFire fire;
    CaelumTorch torch;

    void CheckWall()
    {
        for(int i=0;i<level.lines.Size();i++)
        {
            let lineRef=level.lines[i];
            if(lineRef.backsector!=null || lineRef.frontsector==null)continue;
            vector2 dir=lineRef.v2.p-lineRef.v1.p;
            if(dir.Length()<64)continue;
            vector2 mid=lineRef.v1.p+dir/2;
            vector2 off=(dir.y,-dir.x)*24/dir.Length();
            double floorZ=lineRef.frontsector.floorplane.ZatPoint(mid);
            let point=Actor.Spawn("CAProbeTarget",(mid.x+off.x,mid.y+off.y,floorZ),NO_REPLACE);
            let source=CaelumTorch(Actor.Spawn("CaelumTorch",(mid.x-off.x,mid.y-off.y,floorZ+28),NO_REPLACE));
            if(source!=null && point!=null && !point.CheckSight(source,SF_IGNOREVISIBILITY))
            {
                source.Lamp=CaelumLightField.Track(source,source.Lamp,CaelumElementalVFXData.LightRadius(0),0,0);
                double shield=CaelumLighting.Incident(point);
                source.SetOrigin(point.Pos+(0,0,28),false);
                source.Lamp=CaelumLightField.Track(source,source.Lamp,CaelumElementalVFXData.LightRadius(0),0,0);
                Console.Printf("WALL ambient=%d blocked=%.2f open=%.2f",point.CurSector.lightlevel,shield,CaelumLighting.Incident(point));
                Console.Printf("WALL count=%d",CaelumLightField.Get().Count);point.Destroy();source.Destroy();Console.Printf("WALL end=%d",CaelumLightField.Get().Count);
                return;
            }
            if(point!=null)point.Destroy();
            if(source!=null)source.Destroy();
        }
        Console.Printf("WALL no fixture");
    }

    void ClockAt(CaelumPlayer user,int minute,bool wet)
    {
        let clock=CaelumWorldClock.Get(user,true);
        let calendar=CaelumCalendarState.Get(user,true);
        calendar.AnchorClockDays=clock.CompletedDays;
        calendar.AnchorClockTics=clock.DayTics;
        calendar.AnchorCivilTics=minute*(CaelumWorldClock.TicsPerHour()/60);
        let weather=CaelumWeatherState.Get(user);
        int sheet=CaelumChartRoute.Here(level.MapName);
        int region=weather.Region>0?weather.Region:CaelumChartData.Climate(sheet);
        if(region<=0)return;
        let sample=new("CaelumWeatherSample");
        for(int seed=1;seed<=1024;seed++)
        {
            sample.EvaluateRegion(region,calendar.DateSerial(clock),calendar.AnchorCivilTics,seed);
            if(!sample.Available || (wet?sample.PrecipitationMmPerHour<0.1:sample.CloudFraction>0.5 || sample.PrecipitationMmPerHour>0))continue;
            weather.Seed=seed;weather.Revision=0;
            Console.Printf("SUN seed=%d hour=%d dawn=%.3f dusk=%.3f rain=%.2f cloud=%.2f",seed,minute,sample.DawnHour,sample.DuskHour,sample.PrecipitationMmPerHour,sample.CloudFraction);
            break;
        }
    }
    override void WorldTick()
    {
        if(wisp!=null)
        {
            wisp.SetOrigin(body.Pos+(-20,37,0),false);
            wisp.Angle=44;
        }
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='gal_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null)return;
        if(e.Name=='gal_setup')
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
            user.SetOrigin((-14210,-8591,0),false);
            user.Angle=224;user.Pitch=-6;user.Vel=(0,0,0);
            user.FindFloorCeiling();user.ClearInterpolation();
        }
        if(e.Name=='lab_subject')
        {
            user.Pitch=0;
            body=Actor.Spawn("CaelumAutomatonModelBody",user.Pos+(512*cos(224.),512*sin(224.),0),NO_REPLACE);
            if(body!=null){body.Angle=18;body.SetStateLabel("Idle");}
        }
        if(e.Name=='lab_wisp')
        {
            wisp=Actor.Spawn("CaelumBestiary027",body.Pos+(-20,37,0),NO_REPLACE);
            if(wisp!=null)wisp.bFriendly=true;
        }
        if(e.Name=='lab_clock')ClockAt(user,e.Args[0],e.Args[1]!=0);
        if(e.Name=='lab_wall'){Console.Printf("WALL pre=%d",CaelumLightField.Get().Count);CheckWall();}
        if(e.Name=='lab_fogata')
        {
            if(fire==null)
            {
                fire=CaelumCampFire(Actor.Spawn("CaelumCampFire",body.Pos+(-23,33,0),NO_REPLACE));
                fire.Prepare();
            }
            fire.Fuel.FuelGrams=CaelumCampData.FIRE_CAPACITY_G;
            fire.Fuel.Lit=e.Args[0]>0;fire.RefreshVisual();
        }
        if(e.Name=='lab_torch')
        {
            if(torch!=null){torch.Destroy();torch=null;}
            else torch=CaelumTorch(Actor.Spawn("CaelumTorch",body.Pos+(-23,33,28),NO_REPLACE));
        }
        if(e.Name=='lab_reset')
        {
            user.Vision=new("CaelumVision");user.player.extralight=0;user.IlluminationRemaining=0;user.SyncLamp();
        }
        if(e.Name=='lab_adapt')
        {
            let vision=new('CaelumVision');
            for(int n=0;n<30*TICRATE;n++)vision.Step(user);
            user.Vision=vision;
        }
        if(e.Name=='lab_hour')
        {
            let clock=CaelumWorldClock.Get(user,true);
            let calendar=CaelumCalendarState.Get(user,true);
            calendar.AnchorClockDays=clock.CompletedDays;
            calendar.AnchorClockTics=clock.DayTics;
            calendar.AnchorCivilTics=e.Args[0]*CaelumWorldClock.TicsPerHour();
        }
        if(e.Name=='lab_sector')
        {
            for(int i=0;i<level.Sectors.Size();i++)level.Sectors[i].SetLightLevel(e.Args[0]);
        }
        if(e.Name=='lab_spell')user.IlluminationRemaining=30;
        if(e.Name=='lab_dazzle')
        {
            if(user.ElementalStatus==null)user.ElementalStatus=new("CaelumElementalStatus");
            user.ElementalStatus.ApplyControlEffect(CaelumConstants.ELEMENTAL_EFFECT_DAZZLE,10,50,user);
            CaelumPlayerResources.UpdateLucidityAccuracyEffects(user);
        }
        if(e.Name=='lab_beast')
        {
            if(beast!=null){beast.Destroy();beast=null;}
            else
            {
                beast=Actor.Spawn("CaelumBestiary029",body.Pos+(-36,52,0),NO_REPLACE);
                beast.bFriendly=true;
            }
        }
        if(e.Name=='lab_endmagic' && shot!=null){shot.Destroy();shot=null;}
        if(e.Name=='lab_magic')
        {
            shot=Actor.Spawn("CaelumPlayerMagicProjectile",body.Pos+(-40,64,48),NO_REPLACE);
            CaelumActorProjectile(shot).StoreCaelumElementalPayload(CaelumConstants.ESSENCE_FIRE,true,100,100);
            shot.Vel=(0,0,0);
        }
        if(e.Name=='lab_log')
        {
            let weather=CaelumWeatherState.Get(user);
            let eye=CAProbeEye(Actor.Spawn("CAProbeEye",user.Pos+(0,0,2),NO_REPLACE));
            vector3 testpos=user.Pos+(512*cos(224.),512*sin(224.),2.);
            let t=Actor.Spawn("CAProbeTarget",testpos,NO_REPLACE);
            eye.Angle=224;eye.CombatEffectiveInsight=0;
            int lo=255,hi=0;
            for(int i=0;i<level.Sectors.Size();i++){lo=Min(lo,level.Sectors[i].lightlevel);hi=Max(hi,level.Sectors[i].lightlevel);}
            Console.Printf("QA minute=%d region=%d sky=%s,%s light=%d..%d target=%d rangeM=%.3f sight16=%d path=%d player=%.3f/%.3f timer=%.1f",weather.SampleMinute,weather.Region,TexMan.GetName(level.skytexture1),TexMan.GetName(level.skytexture2),lo,hi,t.CurSector.lightlevel,CaelumPhysicsUnits.Meters(CaelumVisualPerception.Range(eye,t)),CaelumVisualPerception.CanSee(eye,t),eye.CheckSight(t),user.EffectivePhysicalAccuracyPercent,user.EffectiveMagicalAccuracyPercent,user.IlluminationRemaining);
            if(user.Vision==null)user.Vision=new('CaelumVision');
            double raw=CaelumLighting.Accuracy(eye,t);
            eye.Vision=user.Vision;
            let field=CaelumLightField.Get();
            Console.Printf("CHECK n=%d me=%.1f light=%.1f fresh=%.5f user=%.5f npc=%.5f adapt=%d boost=%d glare=%d range=%.3f",field.Count,CaelumLighting.Incident(user),CaelumLighting.Incident(t),raw,CaelumLighting.Accuracy(user,t),CaelumLighting.Accuracy(eye,t),user.Vision.DarkTics,user.player.extralight,user.Vision.GlareLeft,CaelumPhysicsUnits.Meters(CaelumVisualPerception.Range(eye,t)));
            eye.Target=t;
            eye.PrepareActorOutgoingDamage(10,false,true);
            double physical=eye.LastCombatAttackAccuracyChancePercent;
            eye.PrepareActorOutgoingDamage(10,true,true);
            let info=user.TargetInfo;
            user.TargetInfo=new("CaelumTargetInfo");user.TargetInfo.Subject=t;
            Console.Printf("ATTACK aim=%.5f physical=%.4f expected=%.4f magic=%.4f expected=%.4f",CaelumLighting.Aim(user),
                physical,Min(100.,eye.CombatPhysicalAccuracyPercent*CaelumLighting.Accuracy(eye,t)),
                eye.LastCombatAttackAccuracyChancePercent,Min(100.,eye.CombatMagicalAccuracyPercent*CaelumLighting.Accuracy(eye,t)));
            user.TargetInfo=info;
            eye.Destroy();t.Destroy();
        }
    }
}
