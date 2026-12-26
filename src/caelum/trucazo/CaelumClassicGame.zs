class CaelumClassicSide : Object
{
    Array<int> Hand, Pile;
    int Score, RoundPoints, Sweeps;
    int Awards;
}

class CaelumClassicGame : Object
{
    enum Kind { ESCOBA, CHINCHON, CASITA, GAME_COUNT };
    enum Stage { ST_CHOOSE, ST_PLAY, ST_DRAW_CARD, ST_DISCARD, ST_ROUND_END, ST_COMPLETE };
    enum Command { OP_START, OP_MARK, OP_PLACE, OP_TAKE_STOCK, OP_TAKE_DISCARD, OP_THROW_CARD, OP_CUT, OP_NEXT_ROUND, OP_LEAVE, OP_NEW_GAME, OP_HOUSE };
    const TARGET = 15;
    const CUT_LIMIT = 5;
    const ELIMINATION = 100;
    const JOKER_PENALTY = 50;
    const CLEAN_BONUS = -10;
    const WILD_RUN_BONUS = -50;

    CaelumClassicSide Sides[2];
    Array<int> Stock, Board;
    bool Selected[50];
    int Game, Phase, Turn, Mano, RoundNumber, LastCapture, Forbidden;
    int LastCard, LastSide, LastCount, Winner, Revision;
    bool HouseSelected, LastStole, LastSweep, SocialDeck;

    static int Penalty(int card) { return card>=48 ? JOKER_PENALTY : Min(10,card%12+1); }
    static int EscobaValue(int card) { int rank=card%12+1; return rank>=10 ? rank-2 : rank; }
    static int PrimeValue(int card)
    {
        static const int weights[]={16,12,13,14,15,18,21,0,0,10,10,10};
        return weights[card%12];
    }
    static CaelumClassicGame Create()
    {
        let g = new("CaelumClassicGame");
        for (int side=0; side<2; side++) g.Sides[side]=new("CaelumClassicSide");
        g.Winner=-1; g.LastCard=-1;
        return g;
    }
    static void Shuffle(out Array<int> cards, bool social=false)
    {
        for (int i=int(cards.Size())-1; i>0; i--)
        {
            int j=social?Random[CASocialDeck](0,i):Random[CaelumClassicCards](0,i);
            int old=cards[j];
            cards[j]=cards[i]; cards[i]=old;
        }
    }
    static int PopCard(out Array<int> cards)
    {
        int last=int(cards.Size())-1, id=cards[last];
        cards.Delete(last);
        return id;
    }
    void ClearSelection()
    {
        for (int i=0; i<50; i++) Selected[i]=false;
        HouseSelected=false;
    }
    void Begin(int kind)
    {
        Game=kind; RoundNumber=0; Winner=-1;
        Mano=SocialDeck?Random[CASocialDeck](0,1):Random[CaelumClassicCards](0,1);
        for (int s=0; s<2; s++) Sides[s].Score=0;
        Deal();
    }
    void DealHands(int number)
    {
        for (int i=0; i<number; i++)
            for (int seat=0; seat<2; seat++) Sides[(seat+Mano)%2].Hand.Push(PopCard(Stock));
    }
    void Deal()
    {
        Stock.Clear(); Board.Clear(); ClearSelection();
        LastCard=-1; LastSide=-1; LastCount=0; LastStole=false; LastSweep=false; Forbidden=-1;
        LastCapture=1-Mano; Turn=Mano; RoundNumber++;
        for (int s=0; s<2; s++)
        {
            Sides[s].Hand.Clear(); Sides[s].Pile.Clear();
            Sides[s].RoundPoints=0; Sides[s].Sweeps=0; Sides[s].Awards=0;
        }
        for (int id=0; id<(Game==CHINCHON ? 50 : 48); id++)
            if (Game==CHINCHON || (id%12!=7 && id%12!=8)) Stock.Push(id);
        Shuffle(Stock,SocialDeck);
        DealHands(Game==CHINCHON ? 7 : 3);
        Phase=Game==CHINCHON ? ST_DRAW_CARD : ST_PLAY;
        int total=0;
        for (int i=0; i<(Game==CHINCHON ? 1 : 4); i++)
        {
            int id=PopCard(Stock); Board.Push(id); total+=EscobaValue(id);
        }
        if (Game==ESCOBA && (total==15 || total==30))
        {
            Sides[1-Mano].Sweeps=total/15;
            Sides[1-Mano].Pile.Copy(Board); Board.Clear();
        }
    }
    // Al guardar la primera ruta a cada suma no se puede usar dos veces la misma carta.
    bool Suggest(int played, out Array<int> indices) const
    {
        indices.Clear();
        int target=15-EscobaValue(played);
        int previous[16]; bool reachable[16]; reachable[0]=true;
        for (int i=0; i<int(Board.Size()); i++)
        {
            int value=EscobaValue(Board[i]);
            for (int sum=target; sum>=value; sum--)
                if (!reachable[sum] && reachable[sum-value])
                { reachable[sum]=true; previous[sum]=i; }
        }
        if (!reachable[target]) return false;
        for (int sum=target; sum>0; )
        {
            int index=previous[sum]; indices.Push(index); sum-=EscobaValue(Board[index]);
        }
        return true;
    }
    static int Top(CaelumClassicSide side)
    {
        return side.Pile.Size() ? side.Pile[side.Pile.Size()-1] : -1;
    }
    static int Setenta(CaelumClassicSide side)
    {
        int best[4];
        for (int i=0; i<int(side.Pile.Size()); i++)
        {
            int card=side.Pile[i], suit=card/12;
            best[suit]=Max(best[suit],PrimeValue(card));
        }
        for (int suit=0;suit<4;suit++) if (!best[suit]) return 0;
        return best[0]+best[1]+best[2]+best[3];
    }
    void Award(int a, int b, int flag)
    {
        if (a==b) return;
        let winnerSide=Sides[a>b?0:1];
        winnerSide.RoundPoints++; winnerSide.Awards|=flag;
    }
    void ScoreTable()
    {
        if (Game==CASITA)
        {
            for (int s=0;s<2;s++) Sides[s].Score=Sides[s].RoundPoints=Sides[s].Pile.Size();
            Winner=Sides[0].Score==Sides[1].Score?-1:Sides[0].Score>Sides[1].Score?0:1;
            Phase=ST_COMPLETE; return;
        }
        while (Board.Size()) Sides[LastCapture].Pile.Push(PopCard(Board));
        int coins[2];
        for (int s=0; s<2; s++)
        {
            let side=Sides[s]; side.RoundPoints=side.Sweeps;
            for (int i=0;i<int(side.Pile.Size());i++)
            {
                int id=side.Pile[i];
                if (id/12==CaelumConstants.TAROT_SUIT_COINS) coins[s]++;
                if (id==CaelumConstants.TAROT_SUIT_COINS*12+6)
                { side.RoundPoints++; side.Awards|=4; }
            }
        }
        Award(Sides[0].Pile.Size(),Sides[1].Pile.Size(),1);
        Award(coins[0],coins[1],2);
        Award(Setenta(Sides[0]),Setenta(Sides[1]),8);
        for (int s=0;s<2;s++) Sides[s].Score+=Sides[s].RoundPoints;
        Phase=ST_ROUND_END;
        if (Max(Sides[0].Score,Sides[1].Score)>=TARGET && Sides[0].Score!=Sides[1].Score)
        { Winner=Sides[0].Score>Sides[1].Score?0:1; Phase=ST_COMPLETE; }
    }
    void FinishPlay(int card, int count)
    {
        LastSide=Turn; LastCard=card; LastCount=count;
        if (count>0) LastCapture=Turn;
        ClearSelection(); Turn=1-Turn;
        if (Sides[0].Hand.Size() || Sides[1].Hand.Size()) return;
        if (Stock.Size()) DealHands(3); else ScoreTable();
    }
    bool Place(int index)
    {
        let own=Sides[Turn]; let other=Sides[1-Turn];
        if (index<0 || index>=int(own.Hand.Size())) return false;
        int card=own.Hand[index];
        Array<int> targets;
        int sum=EscobaValue(card);
        for (int i=int(Board.Size())-1; i>=0; i--)
            if (Selected[Board[i]]) { targets.Push(i); sum+=EscobaValue(Board[i]); }
        bool steal=false, stack=false;
        if (Game==ESCOBA)
        {
            if (targets.Size() && sum!=15) return false;
            if (!targets.Size()) Suggest(card,targets);
        }
        else
        {
            bool rival=Top(other)>=0 && Top(other)%12==card%12;
            bool ownMatch=Top(own)>=0 && Top(own)%12==card%12;
            if (HouseSelected && !rival && !ownMatch) return false;
            if (targets.Size()>1 || (targets.Size() && Board[targets[0]]%12!=card%12)) return false;
            if (!targets.Size())
            {
                steal=rival; stack=!steal && ownMatch;
                if (!steal && !stack)
                    for (int i=0; i<int(Board.Size()); i++)
                        if (Board[i]%12==card%12) { targets.Push(i); break; }
            }
        }
        LastStole=steal; LastSweep=false;
        int taken=targets.Size();
        if (steal)
        {
            taken=other.Pile.Size();
            for (int i=0; i<taken; i++) own.Pile.Push(other.Pile[i]);
            other.Pile.Clear();
        }
        // Suggest devuelve índices descendentes al reconstruir la ruta.
        for (int i=0; i<int(targets.Size()); i++)
        {
            int at=targets[i]; own.Pile.Push(Board[at]); Board.Delete(at);
        }
        if (taken || stack)
        {
            own.Pile.Push(card);
            if (Game==ESCOBA && !Board.Size()) { own.Sweeps++; LastSweep=true; }
        }
        else Board.Push(card);
        own.Hand.Delete(index); FinishPlay(card,taken); return true;
    }
    bool Draw(bool fromDiscard)
    {
        if (fromDiscard && !Board.Size()) return false;
        if (!fromDiscard && !Stock.Size())
        {
            if (Board.Size()<2) return false;
            int topCard=PopCard(Board); Stock.Copy(Board); Shuffle(Stock,SocialDeck);
            Board.Clear(); Board.Push(topCard);
        }
        int id=fromDiscard?PopCard(Board):PopCard(Stock);
        Forbidden=fromDiscard?id:-1; Sides[Turn].Hand.Push(id); Phase=ST_DISCARD; return true;
    }
    bool ThrowCard(int index, bool cut)
    {
        let own=Sides[Turn];
        if (index<0 || index>=int(own.Hand.Size()) || own.Hand[index]==Forbidden) return false;
        let handCheck=new("CaelumChinchonHand");
        if (cut)
        {
            handCheck.Prepare(own);
            if (!handCheck.CanCut(handCheck.Full^(1<<index))) return false;
        }
        LastSide=Turn; LastCard=own.Hand[index]; Board.Push(LastCard); own.Hand.Delete(index); Forbidden=-1;
        if (!cut) { Turn=1-Turn; Phase=ST_DRAW_CARD; return true; }
        let closer=new("CaelumChinchonHand"); closer.Prepare(own);
        let guest=new("CaelumChinchonHand"); guest.Prepare(Sides[1-Turn]);
        int loose=closer.ClosingDead(closer.Full);
        if (loose!=closer.Dead[closer.Full])
        {
            int groups=closer.Full^loose;
            closer.Dead[closer.Full]=loose;
            closer.FirstGroup[closer.Full]=closer.FirstGroup[groups];
            closer.SecondGroup[closer.Full]=closer.SecondGroup[groups];
        }
        int delta=closer.Points[loose];
        bool natural=false;
        if (closer.Meld[closer.Full])
        {
            natural=true;
            for (int i=0;i<7;i++) if (own.Hand[i]>=48) natural=false;
            delta=natural?0:WILD_RUN_BONUS;
        }
        else if (!loose) delta=CLEAN_BONUS;
        own.RoundPoints=delta;
        Sides[1-Turn].RoundPoints=guest.AfterLayoff(closer);
        for (int s=0;s<2;s++) Sides[s].Score+=Sides[s].RoundPoints;
        Phase=ST_ROUND_END;
        if (natural) { Winner=Turn; Phase=ST_COMPLETE; }
        else if (Max(Sides[0].Score,Sides[1].Score)>=ELIMINATION && Sides[0].Score!=Sides[1].Score)
        { Winner=Sides[0].Score<Sides[1].Score?0:1; Phase=ST_COMPLETE; }
        return true;
    }
    bool Act(int side, int op, int argument)
    {
        if (side<0 || side>1) return false;
        if (op==OP_NEXT_ROUND && Phase==ST_ROUND_END)
        { Mano=1-Mano; Deal(); return true; }
        if (side!=Turn) return false;
        if (op==OP_MARK && Phase==ST_PLAY && argument>=0 && argument<int(Board.Size()))
        {
            int id=Board[argument]; bool mark=!Selected[id];
            if (Game==CASITA) ClearSelection();
            Selected[id]=mark; return true;
        }
        if (op==OP_HOUSE && Phase==ST_PLAY && Game==CASITA)
        { bool mark=!HouseSelected; ClearSelection(); HouseSelected=mark; return true; }
        if (op==OP_PLACE && Phase==ST_PLAY) return Place(argument);
        if ((op==OP_TAKE_STOCK || op==OP_TAKE_DISCARD) && Phase==ST_DRAW_CARD) return Draw(op==OP_TAKE_DISCARD);
        if ((op==OP_THROW_CARD || op==OP_CUT) && Phase==ST_DISCARD) return ThrowCard(argument,op==OP_CUT);
        return false;
    }
    bool AutoMove()
    {
        let own=Sides[Turn];
        if (Phase==ST_DRAW_CARD)
        {
            if (Board.Size())
            {
                int topCard=Board[Board.Size()-1];
                let before=new("CaelumChinchonHand"); before.Prepare(own);
                let after=new("CaelumChinchonHand"); after.Prepare(own,topCard);
                int left=after.Full^(1<<after.BestDiscard(topCard));
                if (after.CanCut(left) || after.Points[after.Dead[left]]<before.Points[before.Dead[before.Full]])
                    return Draw(true);
            }
            return Draw(false);
        }
        if (Phase==ST_DISCARD)
        {
            let handCheck=new("CaelumChinchonHand"); handCheck.Prepare(own);
            int index=handCheck.BestDiscard(Forbidden);
            return ThrowCard(index,handCheck.CanCut(handCheck.Full^(1<<index)));
        }
        if (Phase!=ST_PLAY) return false;
        int best=0, high=-1;
        for (int i=0; i<int(own.Hand.Size()); i++)
        {
            int card=own.Hand[i], value=0;
            Array<int> captures;
            if (Game==ESCOBA && Suggest(card,captures))
            {
                value=1+captures.Size();
                if (captures.Size()==Board.Size()) value+=40;
                for (int j=0;j<int(captures.Size());j++)
                    if (Board[captures[j]]==CaelumConstants.TAROT_SUIT_COINS*12+6) value+=20;
            }
            if (Game==CASITA)
            {
                int rival=Top(Sides[1-Turn]);
                if (rival>=0 && rival%12==card%12) value=4+Sides[1-Turn].Pile.Size();
                else if (Top(own)>=0 && Top(own)%12==card%12) value=1;
                for (int j=0;j<int(Board.Size());j++) if (Board[j]%12==card%12) value=Max(value,2);
            }
            if (value>high) { high=value; best=i; }
        }
        return Place(best);
    }
}
