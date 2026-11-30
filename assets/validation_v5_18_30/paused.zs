class Caelum953PauseProbe : StaticEventHandler
{
    int Age;
    ui int PreviousTic, Stage;
    ui double ChangeTime, BeginTime;
    override void WorldLoaded(WorldEvent e) { Age=0; }
    override void WorldTick() { Age++; }
    override void RenderOverlay(RenderEvent e)
    {
        if (Age<90) return;
        double stamp=MSTimeF();
        if (PreviousTic!=level.time) { PreviousTic=level.time; ChangeTime=stamp; return; }
        if (Stage==0 && stamp-ChangeTime>1200)
        {
            Stage=1; BeginTime=stamp;
            Console.Printf("CA953_PAUSE BEGIN tic=%d age=%d things=%d walls=%d flats=%d",level.time,Age,CVar.GetCVar("gl_render_things").GetBool(),CVar.GetCVar("gl_render_walls").GetBool(),CVar.GetCVar("gl_render_flats").GetBool());
        }
        if (Stage==1 && stamp-BeginTime>=10000)
        {
            Stage=2;
            Console.Printf("CA953_PAUSE END tic=%d age=%d things=%d walls=%d flats=%d",level.time,Age,CVar.GetCVar("gl_render_things").GetBool(),CVar.GetCVar("gl_render_walls").GetBool(),CVar.GetCVar("gl_render_flats").GetBool());
        }
    }
}
