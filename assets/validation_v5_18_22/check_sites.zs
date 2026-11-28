// Interacción aislada: posicionar al observador delante de cada objeto, usar el
// actor real y contrastar estado, sellos y fuentes de captura de este jugador.
class Atlas937Sites : EventHandler
{
    int Failed;
    void Check(bool value,String label)
    {
        if(!value){Failed++;Console.Printf("ATLAS937 INTERACTION FAIL %s %s",level.MapName,label);}
    }
    static bool Use(CaelumPlayer user,Actor object)
    {
        if(object==null)return false;
        user.SetOrigin((object.Pos.X,object.Pos.Y-40,object.FloorZ),false);
        user.FindFloorCeiling();user.Vel=(0,0,0);user.Angle=90;user.Pitch=0;
        return object.Used(user);
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="atlas_sites" && e.Name!="atlas_saved" && e.Name!="atlas_next" && e.Name!="atlas_back")return;
        let user=CaelumPlayer(players[e.Player].mo);
        let j=CaelumAtlasSite.Journal();if(j==null || user==null){Check(false,"missing");return;}
        int n=j.args[0];user.bInvulnerable=true;
        if(e.Name=="atlas_saved")
        {
            Check(j.Resolved && (j.Seen&7)==7,"hub journal");
            int card=CaelumAtlasData.Card(n);
            let record=user.GetPersistentCharacterState(false);
            Check(record!=null && record.ArcanaAvailable[card],"personal source");
            let sectors=level.CreateSectorTagIterator(9370);int index,count=0;
            while((index=sectors.Next())>=0){Check(level.sectors[index].floorplane.ZatPoint((0,0))<1,"physical return gate");count++;}
            Check(count>0,"registered gate floor");
            Console.Printf("ATLAS937 RETAIN %s failures=%d",level.MapName,Failed);return;
        }
        if(e.Name=="atlas_next" || e.Name=="atlas_back")
        {
            int id=e.Name=="atlas_next"?32501:32500;
            let portal=ActorIterator.Create(id,"CaelumAtlasPassage").Next();
            Check(Use(user,portal),"travel use");
            Console.Printf("ATLAS937 USE %s failures=%d",level.MapName,Failed);return;
        }
        CaelumAtlasSite mainPuzzle,enemySpot;
        int notes=0,panels=0,districts=0;
        for(int i=0;i<48;i++)
        {
            let site=CaelumAtlasSite(ActorIterator.Create(32000+i,"CaelumAtlasSite").Next());
            if(site==null)continue;
            if(site.args[1]==CaelumAtlasSite.PUZZLE && site.args[3]==0)mainPuzzle=site;
            if(site.args[1]==CaelumAtlasSite.ENCOUNTER && site.args[3]==0)enemySpot=site;
            Check(Use(user,site),"site use");notes++;
        }
        if(n==79)
        {
            let record=user.GetPersistentCharacterState(false);Check(record!=null,"record");
            if(record!=null)
            {
                Check(!record.ArcanaAvailable[21],"premature World");
                for(int i=0;i<78;i++)if(i!=21)record.TarotOwned[i]=true;
                if(mainPuzzle!=null)Use(user,mainPuzzle);
                Check(record.ArcanaAvailable[21] && !record.TarotOwned[21],"77 enables a personal capture");
            }
        }
        if(n==80)Check(CaelumCampaignEligibility.EligibleParticipantMask()==0,"ineligible audience");
        // Se comprueba que el combate bloquea la recompensa; la muerte de la
        // sonda se fuerza sólo después y no mide la dificultad del combate.
        if(n==8 || n==12 || n==17 || n==21 || n==51)
        {
            Check(j.Opponent!=null && j.Opponent.health>0,"native encounter");
            if(j.Opponent!=null)
            {
                Check(!mainPuzzle.Resolve(j,user),"living opponent blocks reward");
                j.Opponent.health=0;j.Opponent.Die(user,user);
            }
        }
        for(int i=0;i<48;i++)
        {
            let site=CaelumAtlasSite(ActorIterator.Create(32000+i,"CaelumAtlasSite").Next());
            if(site==null || site.args[1]!=CaelumAtlasSite.PUZZLE)continue;
            let first=CaelumAtlasSeal(ActorIterator.Create(33000+i*3,"CaelumAtlasSeal").Next());
            if(first==null)continue;
            if(n==5 || n==38)Check(first.sprite==Actor.GetSpriteIndex("ATWG"),"physical weight markings");
            if(n==36)Check(first.sprite==Actor.GetSpriteIndex("ATRL"),"rail siding markings");
            if(n==9 || (n==15 && first.args[3]==10))Check(first.sprite==Actor.GetSpriteIndex("ATWL"),"flood level markings");
            int answer=(first.args[4]+first.args[3])%3;
            let wrong=ActorIterator.Create(33000+i*3+(answer+1)%3,"CaelumAtlasSeal").Next();
            let right=ActorIterator.Create(33000+i*3+answer,"CaelumAtlasSeal").Next();
            if(first.args[3]==0)
            {
                Check(Use(user,wrong) && !j.Resolved,"wrong seal");
                Check(Use(user,right) && j.Resolved,"correct seal");
            }
            else
            {
                int bit=1<<(first.args[3]-(n==4?5:10));
                Check(Use(user,wrong) && (j.DistrictSolved&bit)==0,"wrong district");
                Check(Use(user,right) && (j.DistrictSolved&bit)!=0,"correct district");districts++;
            }
            panels++;
        }
        if(n>=4 && n<78)
        {
            int card=CaelumAtlasData.Card(n);let record=user.GetPersistentCharacterState(false);
            Check(record!=null && record.ArcanaAvailable[card] && !record.TarotOwned[card],"offer and personal capture");
        }
        if(n==5 || n==12 || n==36 || n==15 || n==78)
        {
            int tag=n==15?33410:33400;
            let rig=CaelumAtlasApparatus(ActorIterator.Create(tag,"CaelumAtlasApparatus").Next());
            Check(rig!=null && rig.Operated,"working scale, wheel, turntable or lunar vessel");
        }
        Console.Printf("ATLAS937 INTERACT %s notes=%d puzzles=%d districts=%d failures=%d",level.MapName,notes,panels,districts,Failed);
    }
}
