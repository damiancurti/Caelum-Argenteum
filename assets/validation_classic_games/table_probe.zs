// Fixture local. La terminal sólo prepara a Argento y el mazo.
class CaelumCardsReview : StaticEventHandler
{
    int Failures;
    CaelumClassicGame Run;
    int Trial, Steps;
    void Check(bool ok, String label)
    { if (!ok) Failures++; Console.Printf("CARDS %s %s",ok?"PASS":"FAIL",label); }

    void OpenReview()
    {
        let u=CaelumPlayer(players[0].mo); if(u==null) return;
        let record=u.GetPersistentCharacterState(true);
        record.DemoNarrativeDelivered=2047; record.DemoNarrativePending=0;
        CaelumTarotDeckRules.Grant(u);
        let it=ThinkerIterator.Create("CaelumArgento");
        let npc=CaelumArgento(it.Next());
        if(npc==null) { Check(false,"MAP01 Argento"); return; }
        u.player.ConversationNPC=npc;
        Check(CaelumClassicAccess.OpenSolo(u,true),"open normal Argento table");
        u.player.ConversationNPC=null; u.bInvulnerable=true;
        EventHandler.SendInterfaceEvent(0,"cards_focus");
    }
    override void InterfaceProcess(ConsoleEvent e)
    {
        if(e.Name=="cards_focus") Menu.SetMenu("CaelumClassicMenu");
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name!="cards_ui") return;
        let m=CaelumClassicMenu(Menu.GetCurrentMenu());
        if(m==null){Console.Printf("CARDS UI missing");return;}
        if(e.Args[0]==0)
        {
            let g=m.Match();
            Console.Printf("CARDS UI phase=%d game=%d round=%d turn=%d revision=%d hand=%d board=%d stock=%d score=%d/%d",
                g.Phase,g.Game,g.RoundNumber,g.Turn,g.Revision,g.Sides[0].Hand.Size(),g.Board.Size(),g.Stock.Size(),g.Sides[0].Score,g.Sides[1].Score);
        }
        if(e.Args[0]==1) {m.Focus=e.Args[1];m.MenuEvent(Menu.MKEY_Enter,false);}
        if(e.Args[0]==2)
        {
            let g=m.Match(); int row=e.Args[1];
            int x=int(CaelumTrucoMenu.UILeft()+(m.ButtonX(g)+20)*CaelumTrucoMenu.UIScale());
            int y=int(CaelumTrucoMenu.UITop()+(m.ButtonY(g)+row*30+3)*CaelumTrucoMenu.UIScale());
            m.MouseEvent(Menu.MOUSE_Click,x,y);m.MouseEvent(Menu.MOUSE_Release,x,y);
        }
    }
    static CaelumChinchonHand Evaluate(int a,int b,int c,int d,int e,int f,int g)
    {
        let s=new("CaelumClassicSide"); s.Hand.Push(a);s.Hand.Push(b);s.Hand.Push(c);s.Hand.Push(d);s.Hand.Push(e);s.Hand.Push(f);s.Hand.Push(g);
        let sample=new("CaelumChinchonHand");sample.Prepare(s);return sample;
    }
    static bool Unique(CaelumClassicGame g)
    {
        bool seen[50]; int total=0;
        for(int area=0;area<6;area++)
        {
            Array<int> cards;
            if(area==0)cards.Copy(g.Stock);else if(area==1)cards.Copy(g.Board);
            else if(area<4)cards.Copy(g.Sides[area-2].Hand);else cards.Copy(g.Sides[area-4].Pile);
            for(int i=0;i<int(cards.Size());i++)
            {
                int id=cards[i];if(id<0 || id>=50 || seen[id])return false;
                seen[id]=true;total++;
            }
        }
        return total==(g.Game==g.CHINCHON?50:40);
    }
    void Regression()
    {
        let g=CaelumClassicGame.Create();g.Begin(g.ESCOBA);g.Turn=0;
        g.Sides[0].Hand.Clear();g.Sides[0].Hand.Push(5);
        g.Board.Clear();g.Board.Push(1);g.Board.Push(6);g.Board.Push(3);g.Board.Push(4);
        Check(!g.Act(1,g.OP_PLACE,0),"turn ownership");
        g.Act(0,g.OP_MARK,2);Check(!g.Act(0,g.OP_PLACE,0),"wrong fifteen rejected without consuming hand");
        g.Act(0,g.OP_MARK,3);Check(g.Act(0,g.OP_PLACE,0) && g.Board.Size()==2 && g.Board[0]==1 && g.Board[1]==6,"choose between two exact fifteens");
        g.Begin(g.CASITA);g.Turn=0;g.Board.Clear();g.Sides[0].Hand.Clear();g.Sides[0].Hand.Push(13);
        g.Sides[1].Pile.Push(25);g.Sides[1].Pile.Push(1);
        Check(g.Act(0,g.OP_PLACE,0) && g.Top(g.Sides[0])==13 && g.Sides[0].Pile.Size()==3 && !g.Sides[1].Pile.Size(),"steal whole house");
        let straight=Evaluate(0,1,2,3,4,5,6);
        Check(straight.Meld[127] && straight.CanCut(127),"seven-card natural run");
        let wild=Evaluate(0,1,48,3,4,5,6);Check(wild.Meld[127],"joker fills internal gap");
        let wrap=Evaluate(10,11,0,18,32,46,48);Check(!wrap.Meld[7],"ace cannot wrap after king");
        let cut=Evaluate(0,1,2,24,36,12,4);
        Check(cut.CanCut(127) && cut.Points[cut.Dead[127]]==5,"legal five-point close");
        let loose=Evaluate(3,5,6,22,29,33,47);
        Check(loose.AfterLayoff(cut)<loose.Points[loose.Dead[127]],"lay off onto closing run");
        g.Begin(g.CHINCHON);int top=g.Board[0];int who=g.Turn;
        Check(g.Act(who,g.OP_TAKE_DISCARD,0) && g.Sides[who].Hand[7]==top && !g.Act(who,g.OP_THROW_CARD,7),"cannot return lifted discard");
        g.Begin(g.ESCOBA);g.Sides[0].Pile.Clear();g.Sides[1].Pile.Clear();g.Board.Clear();g.LastCapture=1;
        g.Sides[0].Sweeps=2;g.Sides[1].Sweeps=0;
        for(int suit=0;suit<4;suit++){g.Sides[0].Pile.Push(suit*12+6);g.Sides[1].Pile.Push(suit*12+5);}
        g.Sides[0].Pile.Push(36);g.Sides[0].Pile.Push(37);g.Board.Push(1);
        g.ScoreTable();Check(g.Sides[0].Score==6 && g.Sides[1].Score==0 && g.Sides[1].Pile.Size()==5,"sweeps plus four scoring categories; last capture takes leftovers");
        g.Begin(g.CASITA);g.Sides[0].Pile.Push(0);g.Sides[1].Pile.Push(4);g.ScoreTable();
        Check(g.Winner==-1 && g.Phase==g.ST_COMPLETE,"equal houses draw and table leftovers do not score");
        for(int variant=0;variant<3;variant++)
        {
            g.Begin(g.CHINCHON);g.Phase=g.ST_DISCARD;g.Turn=0;let own=g.Sides[0];own.Hand.Clear();
            for(int i=0;i<7;i++) own.Hand.Push(i);
            if(variant==1)own.Hand[3]=48;
            if(variant==2){own.Hand[3]=12;own.Hand[4]=13;own.Hand[5]=14;own.Hand[6]=15;}
            own.Hand.Push(22);g.Forbidden=-1;
            Check(g.Act(0,g.OP_CUT,7) && (variant==0?(g.Winner==0 && g.Phase==g.ST_COMPLETE):own.RoundPoints==(variant==1?-50:-10)),"natural run, wild run or clean close bonus");
        }
        let seat=CaelumCardSeat.Read(CaelumPlayer(players[0].mo));
        if(seat!=null && seat.Solo!=null)
            Check(!CaelumClassicAccess.Request(CaelumPlayer(players[0].mo),g.OP_START,0,seat.Solo.Revision-1),"stale request rejected");
        Run=CaelumClassicGame.Create(); Trial=0; Steps=0; Run.Begin(0);
    }
    void Batch()
    {
        if(Run==null)return;
        for(int step=0;step<36;step++)
        {
            if(!Unique(Run)){Check(false,"card conservation");Run=null;return;}
            if(Run.Phase==Run.ST_COMPLETE)
            {
                Check(true,String.Format("complete game=%d hands=%d moves=%d score=%d/%d",Run.Game,Run.RoundNumber,Steps,Run.Sides[0].Score,Run.Sides[1].Score));
                Trial++; Steps=0;
                if(Trial>=12){Console.Printf("CARDS REGRESSION COMPLETE failures=%d",Failures);Run=null;return;}
                Run.Begin(Trial%3);continue;
            }
            if(++Steps>3000){Check(false,"match terminates");Run=null;return;}
            bool ok=Run.Phase==Run.ST_ROUND_END?Run.Act(0,Run.OP_NEXT_ROUND,0):Run.AutoMove();
            if(!ok){Check(false,"legal automated move");Run=null;return;}
        }
    }
    override void WorldTick() { if(Run!=null) Batch(); }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=="cards_review") OpenReview();
        if(e.Name=="cards_test") Regression();
        if(e.Name=="cards_batch") Batch();
    }
}
