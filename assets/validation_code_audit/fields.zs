class Audit1036 : StaticEventHandler
{
    int Age;
    override void WorldTick()
    {
        if (++Age != 40) return;
        let u=CaelumPlayer(players[0].mo);
        let barrel=new("CaelumFermentationBatch");
        int recipe=CaelumChemistryData.FIRST_RECIPE;
        int outputId=CaelumChemistryData.OutputMaterial(recipe);
        int amount=CaelumChemistryData.OutputUnits(recipe);
        double duration=CaelumChemistryData.Seconds(recipe);
        bool result=barrel.Begin(recipe,outputId,1,amount,1,duration,0);
        Console.Printf("AUDIT batch=%d recipe=%d",result,barrel.Recipe);
        int actual=barrel.Recipe;
        barrel.Recipe=0;
        bool legacyZero=barrel.PracticeRecipe()==recipe && barrel.Recipe==0;
        barrel.Recipe=-1;
        bool legacyCleared=barrel.PracticeRecipe()==recipe && barrel.Recipe==-1;
        barrel.Recipe=actual;
        bool finished=barrel.Withdraw(amount,duration);
        bool reopened=barrel.Begin(recipe,outputId,1,amount,1,duration,duration);
        Console.Printf("AUDIT legacy=%d cleared=%d reused=%d",legacyZero,legacyCleared,
            finished && reopened && barrel.PracticeRecipe()==recipe);
        let body=CaelumCombatActor(Actor.Spawn("CaelumCombatActor",u.Pos,NO_REPLACE));
        let escort=new("CaelumPrisonerEscort");
        escort.Observe(body,u);
        Console.Printf("AUDIT leader=%d trail=%d",escort.Leader==u,escort.TrailSize());
        escort.Acceleration=1;
        escort.Observe(body,u);
        Console.Printf("AUDIT same=%d",escort.Acceleration==1);
        escort.Observe(body,null);
        Console.Printf("AUDIT cleared=%d trail=%d",escort.Leader==null,escort.TrailSize());
        body.Destroy();
        let rest=new("CaelumPowerupRestModel");
        rest.Prepare(u,true);
        Console.Printf("AUDIT sleep=%d chair=%d",rest.Sleeping,rest.HasChair);
        rest.Sleeping=true;
        rest.Step(false);
        Console.Printf("AUDIT awake=%d",!rest.Sleeping);
        let record=u.GetPersistentCharacterState(true);
        record.SewerZupayDefeated=true;
        record.TarotOwned[CaelumSewerMaze.CUPS_ACE]=true;
        let vote=CaelumCooperativeTravel(Actor.Spawn("CaelumCooperativeTravel",u.Pos,NO_REPLACE));
        vote.Members[0]=u;
        vote.Mask=1;
        vote.AliveMask=1;
        vote.Kind=CaelumCooperativeTravel.JOURNEY;
        vote.Mode=CaelumJourneyState.MODE_FOOT;
        int i=CaelumWorldCatalogue.CONNECTION_MAZE_TO_PORT;
        if(CaelumTravelService.CanDepart(u,i))
        {
            vote.Connection=i;
            bool ready,changed;
            [ready,changed]=vote.PreparePlans(false);
            Console.Printf("AUDIT route=%d ready=%d elapsed=%d available=%d",i,ready,vote.Elapsed,ready?vote.Plans[0].Available.ElapsedTics:-1);
            Console.Printf("AUDIT duration=%d",ready && vote.Elapsed>0 && vote.Elapsed==vote.Plans[0].Available.ElapsedTics);
        }
        Console.Printf("AUDIT end");
    }
}
