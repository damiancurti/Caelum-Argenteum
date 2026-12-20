version "4.14.2"
// Sonda para la sesión de prueba local. Nunca se incluye en el juego.
class TownCheck : EventHandler
{
    CaelumTarotClone echo;
    CaelumTarotExampleSpirit spirit;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='town_setup')
        {
            let user=CaelumPlayer(players[0].mo);
            user.CharacterCreationComplete=true;user.CreationWizardOpen=false;
            user.SetOrigin((0,-80,0),false);user.Angle=90;
            let binding=CaelumMoonState(user.GiveInventoryType('CaelumMoonState'));
            echo=CaelumTarotClone(Actor.Spawn('CaelumTarotClone',(0,0,0),NO_REPLACE));
            echo.Initialize(user,binding,2100);binding.Bodies[0]=echo;echo.Angle=270;
            spirit=CaelumTarotExampleSpirit(Actor.Spawn('CaelumTarotExampleSpirit',(-42,0,0),NO_REPLACE));
            spirit.Angle=270;
            let guide=Actor.Spawn('CaelumHuntInformativeSpirit',(42,0,0),NO_REPLACE);guide.Angle=270;
        }
        if(e.Name=='town_pain')
        {
            echo.SetStateLabel("Pain");spirit.SetStateLabel("Pain");
        }
        if(e.Name=='town_die')
        {
            echo.Die(null,null,0,'None');
            spirit.health=0;spirit.SetStateLabel("Death");
        }
        if(e.Name=='town_log')
        {
            Console.Printf("CHECKPOINT %s",level.MapName);
            let it=ThinkerIterator.Create('CaelumTownFigure');
            CaelumTownFigure f;
            while((f=CaelumTownFigure(it.Next()))!=null)
            {
                let a=f.Master;
                if(!a){Console.Printf("ORPHAN");continue;}
                let vendor=CaelumCityMerchant(a);
                Console.Printf("FIG %s %s %d %d %d %d %d %d %d %d %d",level.MapName,a.GetClassName(),
                   f.IdentitySeed,f.Wardrobe,f.Style,f.BodyIndex,f.sprite,f.frame,int(a.RenderHidden),int(f.Dressed),vendor?vendor.Category:-1);
            }
        }
    }
}
