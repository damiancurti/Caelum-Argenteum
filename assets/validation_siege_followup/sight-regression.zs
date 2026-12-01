class SightFollowup : StaticEventHandler
{
    int Passed,Failed;
    void Check(bool okay,String label)
    {
        if(okay)Passed++;else Failed++;
        Console.Printf("SIGHT1012 %s %s",okay?"PASS":"FAIL",label);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="ca1012_sight")return;
        let observer=CaelumCombatActor(Actor.Spawn("CaelumMandinga",(-50,80,0),NO_REPLACE));
        let subject=CaelumCombatActor(Actor.Spawn("CaelumPortDefender",(50,80,0),NO_REPLACE));
        if(observer==null || subject==null){Check(false,"fixture actors");return;}
        observer.Angle=0;observer.bDormant=false;subject.bDormant=false;
        subject.bInvisible=false;subject.bMInvisible=false;subject.A_SetRenderStyle(1,STYLE_Normal);
        observer.CombatEffectiveInsight=0;subject.CombatAgility=0;
        let wall=level.lines[6];int original=wall.flags;
        Check(CaelumVisualPerception.CanSee(observer,subject),"unobstructed sight");
        let evidence=CaelumVisualPerception.Evidence(observer);
        CaelumVisualPerception.Acquire(observer,subject);
        wall.flags|=Line.ML_BLOCKSIGHT;
        Check(!observer.CheckSight(subject) && !CaelumVisualPerception.CanSee(observer,subject),"same-tic closed gate");
        CaelumVisualPerception.Acquire(observer,subject);
        Check(!evidence.VisibleNow,"identification resamples after geometry changes");
        wall.flags=original;
        Check(CaelumVisualPerception.CanSee(observer,subject),"same-tic re-opening");
        observer.Angle=180;Check(!CaelumVisualPerception.CanSee(observer,subject),"turn without moving");
        subject.SetOrigin(observer.Pos+(1,0,0),false);
        Check(CaelumVisualPerception.Touching(observer,subject) && CaelumVisualPerception.CanSee(observer,subject),"contact behind the field of view");
        subject.SetOrigin((50,80,0),false);observer.Angle=0;
        double upper=CaelumPhysicsUnits.MapUnits(CaelumPerceptionData.VISUAL_BASE_METERS)*CaelumVisualPerception.InsightFactor(observer);
        double range=CaelumVisualPerception.Range(observer,subject);
        subject.SetOrigin(observer.Pos+(range,0,0),false);
        Check(!CaelumVisualPerception.OutsideGroupReach(observer,subject,upper),"visible-range edge kept");
        subject.SetOrigin((50,80,0),false);
        subject.bMInvisible=true;
        String trace="";
        for(int i=0;i<128;i++)
        {
            CaelumVisualPerception.Acquire(observer,subject);
            trace=trace..(evidence.VisibleNow?"1":"0")..(observer.CheckSight(subject)?"1":"0");
        }
        Console.Printf("SIGHT1012 RANDOM %s",trace);
        Console.Printf("SIGHT1012 RESULT passes=%d failures=%d",Passed,Failed);
    }
}
