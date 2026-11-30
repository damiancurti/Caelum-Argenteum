// Dos clientes envían eventos reales desde sus interfaces.
class CaelumCardsPeerCheck : EventHandler
{
    CaelumPortableSmallTable Table;
    int Trial, Phase, Moves, InitialRevision;
    ui int LastSent;
    override void WorldTick()
    {
        if(Phase==9 || level.maptime<120 || !playeringame[0] || !playeringame[1]) return;
        let a=CaelumPlayer(players[0].mo); let b=CaelumPlayer(players[1].mo);
        if(!CaelumWorldClockTicker.Ready(a) || !CaelumWorldClockTicker.Ready(b)) return;
        if(Table==null)
        {
            Table=CaelumPortableSmallTable(Actor.Spawn('CaelumPortableSmallTable',(0,512,0),NO_REPLACE));Table.ConfigureParts();
            for(int i=0;i<2;i++)
            {
                let u=CaelumPlayer(players[i].mo);let chair=Table.Chairs[i];
                u.SetOrigin(chair.Pos+(0,i==0?-48:48,0),false);u.Vel=(0,0,0);
                u.CurrentHunger=100;u.CurrentThirst=100;u.CurrentSleep=100;
                if(!CaelumRestState.Begin(u,CaelumRestRules.MODE_WAIT,60,chair)) Console.Printf("CARDS PEER FAIL seat");
            }
            CaelumTarotDeckRules.Grant(a);
        }
        if(Phase==0)
        {
            CaelumCardSeat.Interact(a);CaelumCardSeat.Interact(b);Phase=1;
        }
        let d=CaelumCardSeat.Session(a);
        if(Phase==1 && d!=null && d.Started && d.Classic!=null)
        {
            InitialRevision=d.Serial;Phase=2;
            Console.Printf("CARDS PEER started game=%d revision=%d seats=%d",d.Classic.Game,d.Serial,d.Count());
        }
        if(Phase==2 && d!=null && d.Serial>=InitialRevision+4) Phase=3;
        if(Phase==3 && d!=null && d.Finished())Phase=4;
        if(Phase==4 && d==null)
        {
            Console.Printf("CARDS PEER PASS game=%d both acted, conceded and released",Trial);
            Trial++;Phase=Trial==3?9:0;
        }
    }
    override void UiTick()
    {
        if(Phase<=0 || Phase>=9 || consoleplayer<0) return;
        let u=CaelumPlayer(players[consoleplayer].mo);let link=CaelumCardSeat.Read(u);
        if(link==null || !link.Open || LastSent==link.LastSerial+1) return;
        let d=link.Duel;String eventName="ca_card_table";int op=-1,arg=0;
        if(d==null && Phase==1 && consoleplayer==0) {op=CaelumCardDuel.CONSENT;arg=1;}
        if(d!=null && !d.Started)
        {
            if(d.Game!=CaelumCardDuel.GAME_ESCOBA+Trial && consoleplayer==0) op=d.SELECT_GAME;
            else if(d.Game==CaelumCardDuel.GAME_ESCOBA+Trial && !(d.Accepted&(1<<consoleplayer))) op=d.CONSENT;
        }
        if(d!=null && d.Classic!=null)
        {
            let g=d.Classic;eventName="ca_classic";
            if(Phase==2 && g.Turn==consoleplayer)
            {
                if(g.Phase==g.ST_DRAW_CARD) op=g.OP_TAKE_STOCK;
                else if(g.Phase==g.ST_DISCARD) op=g.OP_THROW_CARD;
                else if(g.Phase==g.ST_PLAY) op=g.OP_PLACE;
            }
            if(Phase==3 && consoleplayer==0)op=g.OP_LEAVE;
            if(Phase==4)op=g.OP_LEAVE;
        }
        if(op>=0)
        {
            LastSent=link.LastSerial+1; SendNetworkEvent(eventName,op,arg,link.LastSerial);
            Console.Printf("CARDS NET send seat=%d rev=%d op=%d",consoleplayer,link.LastSerial,op);
        }
    }
}
