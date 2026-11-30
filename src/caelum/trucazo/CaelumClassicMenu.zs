class CaelumClassicMenu : ListMenu
{
    enum LocalAction { HELP=-1, CONFIRM=-2, BACK=-3, RESET_MATCH=-4, SAVE_MATCH=-5 };
    int Focus, CardIndex, BoardIndex, Panel, BadAt, BotTime;
    int LastRevision, LastError;
    CaelumMenuPointer Pointer;
    Array<int> Actions, Args;
    Array<String> Labels;

    static String L(String key) { return StringTable.Localize(key,false); }
    static String Title(int game) { return L(String.Format("CA_CL_GAME_%d",game)); }
    static CaelumPlayer User() { return CaelumCardTableMenu.User(); }
    static CaelumClassicGame Match() { return CaelumClassicAccess.View(User()); }
    static int Side()
    { let duel=CaelumCardSeat.Session(User()); return duel==null?0:duel.Side(User()); }
    static String NameCard(int id)
    {
        if (id<0) return "-";
        if (id>=48) return L("CA_CL_JOKER");
        return String.Format("%d %s",1+id%12,L(String.Format("CA_TC_SUIT_%d",id/12)));
    }
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc); mParentMenu=null; DontDim=true; DontBlur=true; menuactive=Menu.On;
        Pointer=new("CaelumMenuPointer"); LastRevision=-1;
        let events=CaelumCardTableEvents(StaticEventHandler.Find("CaelumCardTableEvents"));
        if (events!=null) LastError=events.InvalidMove;
    }
    void Add(int op,String text,int argument=0)
    { Actions.Push(op); Labels.Push(text); Args.Push(argument); }
    void Choices(CaelumClassicGame game)
    {
        Actions.Clear(); Args.Clear(); Labels.Clear();
        let duel=CaelumCardSeat.Session(User());
        if (Panel==1) Add(BACK,L("CA_TC_RETURN"));
        else if (Panel==2)
        { Add(BACK,L("CA_CL_KEEP")); Add(duel==null?game.OP_NEW_GAME:game.OP_LEAVE,L("CA_CL_CONFIRM")); }
        else if (duel!=null && duel.Suspended) Add(game.OP_LEAVE,L("CA_CARD_CLOSE"));
        else if (game.Phase==game.ST_CHOOSE)
        {
            for (int g=0;g<game.GAME_COUNT;g++) Add(game.OP_START,Title(g),g);
            Add(game.OP_LEAVE,L("CA_CARD_CLOSE"));
        }
        else
        {
            if (game.Phase==game.ST_ROUND_END) Add(game.OP_NEXT_ROUND,L("CA_CL_NEXT"));
            else if (game.Phase==game.ST_COMPLETE)
            { if (duel==null) Add(game.OP_NEW_GAME,L("CA_CL_CHOOSE")); }
            else if (game.Turn==Side())
            {
                if (game.Phase==game.ST_PLAY)
                {
                    Add(game.OP_PLACE,L("CA_CL_PLAY"),CardIndex);
                    if (game.Board.Size()) Add(game.OP_MARK,L("CA_CL_MARK"),BoardIndex);
                    if (game.Game==game.CASITA) Add(game.OP_HOUSE,L("CA_CL_HOUSE"));
                }
                if (game.Phase==game.ST_DRAW_CARD)
                { Add(game.OP_TAKE_STOCK,L("CA_CL_STOCK")); Add(game.OP_TAKE_DISCARD,L("CA_CL_PILE")); }
                if (game.Phase==game.ST_DISCARD)
                { Add(game.OP_THROW_CARD,L("CA_CL_THROW"),CardIndex); Add(game.OP_CUT,L("CA_CL_CUT"),CardIndex); }
            }
            Add(HELP,L("CA_CL_RULES"));
            if (duel==null)
            {
                Add(SAVE_MATCH,L("CA_CL_SAVE"));
                if (game.Phase!=game.ST_COMPLETE) Add(RESET_MATCH,L("CA_CL_CHANGE_GAME"));
                Add(game.OP_LEAVE,L("CA_CARD_CLOSE"));
            }
            else Add(game.Phase==game.ST_COMPLETE?game.OP_LEAVE:CONFIRM,L(game.Phase==game.ST_COMPLETE?"CA_CARD_CLOSE":"CA_CL_FORFEIT"));
        }
        Focus=Clamp(Focus,0,int(Actions.Size())-1);
    }
    void Send(int op,int arg)
    {
        let game=Match(); if (game==null) return;
        EventHandler.SendNetworkEvent("ca_classic",op,arg,game.Revision);
    }
    void Choose()
    {
        let game=Match(); if (game==null) return;
        Choices(game);
        if (!Actions.Size()) return;
        int op=Actions[Focus];
        if (op==HELP) Panel=1;
        else if (op==RESET_MATCH || op==CONFIRM) Panel=2;
        else if (op==BACK) Panel=0;
        else if (op==SAVE_MATCH) { Menu.SetMenu("SaveGameMenu"); return; }
        else { Send(op,Args[Focus]); Panel=0; }
        Focus=0;
    }
    override void Ticker()
    {
        let game=Match(); if (game==null) { Close(); return; }
        menuactive=Menu.On;
        CardIndex=Clamp(CardIndex,0,Max(0,int(game.Sides[Side()].Hand.Size())-1));
        BoardIndex=Clamp(BoardIndex,0,Max(0,int(game.Board.Size())-1));
        if (LastRevision!=game.Revision) { LastRevision=game.Revision; BotTime=0; BadAt=0; }
        let events=CaelumCardTableEvents(StaticEventHandler.Find("CaelumCardTableEvents"));
        if (events!=null && events.InvalidMove!=LastError)
        { LastError=events.InvalidMove; BadAt=100; }
        if (BadAt>0) BadAt--;
        if (Panel==0 && CaelumCardSeat.Session(User())==null && game.Turn==1 &&
            (game.Phase==game.ST_PLAY || game.Phase==game.ST_DRAW_CARD || game.Phase==game.ST_DISCARD))
        {
            if (++BotTime>=18) { Send(CaelumClassicAccess.BOT_MOVE,0); BotTime=0; }
        }
    }
    void CycleBoard(int delta)
    {
        let g=Match(); if (g==null || !g.Board.Size()) return;
        int count=g.Board.Size(); BoardIndex=(BoardIndex+delta+count)%count;
    }
    override bool OnUIEvent(UIEvent e)
    {
        if (e.Type==UIEvent.Type_KeyDown && Panel==0)
        {
            let g=Match(); if (g==null) return true;
            int c=e.KeyChar;
            if (c>=49 && c<=56 && c-49<int(g.Sides[Side()].Hand.Size())) { CardIndex=c-49; return true; }
            if (c==97 || c==65) { CycleBoard(-1); return true; }
            if (c==100 || c==68) { CycleBoard(1); return true; }
            if (c==109 || c==77) { if(g.Phase==g.ST_PLAY && g.Turn==Side()) Send(g.OP_MARK,BoardIndex); return true; }
        }
        return Super.OnUIEvent(e);
    }
    override bool MenuEvent(int key,bool fromController)
    {
        let g=Match(); if(g==null) return true;
        Choices(g); Pointer.Reset();
        int n=Actions.Size(), cards=g.Sides[Side()].Hand.Size();
        if (key==MKEY_Up && n) Focus=(Focus+n-1)%n;
        else if (key==MKEY_Down && n) Focus=(Focus+1)%n;
        else if ((key==MKEY_Left || key==MKEY_Right) && n && Actions[Focus]==g.OP_MARK) CycleBoard(key==MKEY_Left?-1:1);
        else if (key==MKEY_Left && cards) CardIndex=(CardIndex+cards-1)%cards;
        else if (key==MKEY_Right && cards) CardIndex=(CardIndex+1)%cards;
        else if (key==MKEY_Enter) Choose();
        else if (key==MKEY_Back)
        {
            if (Panel) { Panel=0; Focus=0; }
            else if (CaelumCardSeat.Session(User())!=null && g.Phase!=g.ST_COMPLETE && !CaelumCardSeat.Session(User()).Suspended)
            { Panel=2; Focus=0; }
            else Send(g.OP_LEAVE,0);
        }
        return true;
    }
    static void Box(double x,double y,double width,double height,int color,double alpha)
    {
        double scale=CaelumTrucoMenu.UIScale();
        Screen.Dim(color,alpha,int(CaelumTrucoMenu.UILeft()+x*scale),int(CaelumTrucoMenu.UITop()+y*scale),int(width*scale),int(height*scale));
    }
    static void Card(int id,double x,double y,double height,bool cursor=false,bool marked=false)
    {
        String path=id<0?CaelumPlayingCards.BackPath():id>=48?CaelumPlayingCards.DIRECTORY.."joker.png":CaelumPlayingCards.Face(id/12,1+id%12);
        let tex=TexMan.CheckForTexture(path,TexMan.Type_Any);
        if (!tex.IsValid()) return;
        double scale=CaelumTrucoMenu.UIScale(), width=height*208/319;
        if(cursor || marked) Box(x-3,y-3,width+6,height+6,marked?0x4BDB99:0xF4C568,1);
        Screen.DrawTexture(tex,true,CaelumTrucoMenu.UILeft()+x*scale,CaelumTrucoMenu.UITop()+y*scale,
            DTA_DESTWIDTHF,width*scale,DTA_DESTHEIGHTF,height*scale);
    }
    static void T(int x,int y,String s,int color=Font.CR_WHITE) { CaelumTrucoMenu.Text(x,y,s,color); }
    static void W(int x,int y,int width,String s,int color=Font.CR_WHITE) { CaelumTrucoMenu.Wrap(x,y,width,s,color); }
    int ButtonY(CaelumClassicGame g) {return g.Phase==g.ST_CHOOSE?190:94;}
    int ButtonX(CaelumClassicGame g) {return g.Phase==g.ST_CHOOSE?76:566;}
    override bool MouseEvent(int type,int x,int y)
    {
        let g=Match(); if (g==null) return true;
        Choices(g); Pointer.Clear();
        Pointer.Move(((x-CaelumTrucoMenu.UILeft())/CaelumTrucoMenu.UIScale(),(y-CaelumTrucoMenu.UITop())/CaelumTrucoMenu.UIScale()));
        for (int i=0;i<int(Actions.Size());i++) Pointer.Add(100+i,ButtonX(g)-4,ButtonY(g)+i*30-4,214,26);
        if (Panel==0 && g.Phase!=g.ST_CHOOSE)
        {
            for (int i=0;i<int(g.Sides[Side()].Hand.Size());i++) Pointer.Add(200+i,26+i*94,387,78,118);
            if(g.Game!=g.CHINCHON)
            {
                int first=(BoardIndex/8)*8;
                for (int i=first;i<Min(first+8,int(g.Board.Size()));i++)
                    Pointer.Add(300+i,26+((i-first)%4)*110,142+((i-first)/4)*98,54,82);
                if (first>0) Pointer.Add(450,380,337,40,25);
                if (first+8<int(g.Board.Size())) Pointer.Add(451,430,337,40,25);
            }
        }
        int hit=Pointer.Hit();
        if (hit>=100 && hit<200) Focus=hit-100;
        if (type==MOUSE_Click) Pointer.Press(g.Revision);
        if (type==MOUSE_Release)
        {
            int choice=Pointer.Release(g.Revision);
            if (choice>=100 && choice<200) { Focus=choice-100; Choose(); }
            else if (choice>=200 && choice<250) CardIndex=choice-200;
            else if (choice>=300 && choice<350) { BoardIndex=choice-300; if(g.Turn==Side() && g.Phase==g.ST_PLAY)Send(g.OP_MARK,BoardIndex); }
            else if (choice==450 || choice==451) BoardIndex=Clamp((BoardIndex/8+(choice==450?-1:1))*8,0,int(g.Board.Size())-1);
        }
        return true;
    }
    override void Drawer()
    {
        let g=Match(); if (g==null) return;
        int side=Side(); let own=g.Sides[side]; let other=g.Sides[1-side];
        let duel=CaelumCardSeat.Session(User());
        String rival=L(duel==null?"CA_ARGENTO_NAME":"CA_CARD_OPPONENT");
        Screen.Dim(0x102822,1,0,0,Screen.GetWidth(),Screen.GetHeight());
        Box(12,12,776,574,0x193D31,1); Box(12,12,776,48,0x152A24,1);
        T(26,28,g.Phase==g.ST_CHOOSE?L("CA_CL_TITLE"):Title(g.Game),Font.CR_GOLD);
        Choices(g);
        if (g.Phase==g.ST_CHOOSE)
        {
            W(76,105,630,L("CA_CL_PICK"));
            for(int i=0;i<3;i++) Card(10+i*12,404+i*99,187,130);
        }
        else
        {
            T(282,28,String.Format(L("CA_CL_SCORE"),own.Score,rival,other.Score));
            if (Panel==1) W(26,108,494,L(String.Format("CA_CL_RULE_%d",g.Game)));
            else if (Panel==2) W(26,108,494,L("CA_CL_REPLACE"));
            else if (duel!=null && duel.Suspended) W(26,108,494,L("CA_CARD_RECOVERY"));
            else
            {
                String status=g.Phase==g.ST_COMPLETE?L(g.Winner<0?"CA_CL_TIE":g.Winner==side?"CA_TC_WIN":"CA_CL_LOSS"):
                    g.Phase==g.ST_ROUND_END?L("CA_CL_ROUND_DONE"):L(g.Turn==side?"CA_CL_YOUR_TURN":"CA_CL_THEIR_TURN");
                T(26,75,String.Format(L("CA_CL_ROUND"),g.RoundNumber,status),Font.CR_GOLD);
                if (g.Phase==g.ST_ROUND_END || g.Phase==g.ST_COMPLETE)
                {
                    T(26,117,String.Format(L("CA_CL_POINTS"),own.RoundPoints,other.RoundPoints));
                    if (g.Game==g.ESCOBA)
                    {
                        for (int s=0;s<2;s++)
                        {
                            let result=g.Sides[s==0?side:1-side]; String awards="";
                            for(int j=0;j<4;j++) if(result.Awards&(1<<j)) awards=awards.."  "..L(String.Format("CA_CL_AWARD_%d",j));
                            W(26,150+s*52,485,String.Format(L("CA_CL_AWARDS"),s==0?L("CA_TC_YOU"):rival,result.Sweeps)..awards);
                        }
                    }
                    if (g.Game==g.CHINCHON)
                    {
                        T(26,158,rival,Font.CR_GRAY);
                        for(int i=0;i<int(other.Hand.Size());i++) Card(other.Hand[i],26+i*67,186,89);
                    }
                }
                else if (g.Game==g.CHINCHON)
                {
                    T(26,113,L("CA_CL_STOCK")); T(172,113,L("CA_CL_PILE"));
                    Card(-1,28,146,134);
                    if(g.Board.Size()) Card(g.Board[g.Board.Size()-1],174,146,134);
                    T(28,299,String.Format(L("CA_CL_REMAIN"),g.Stock.Size()),Font.CR_GRAY);
                    if(g.Board.Size()) T(172,299,NameCard(g.Board[g.Board.Size()-1]));
                    T(26,332,String.Format(L("CA_CL_OTHER_COUNT"),rival,other.Hand.Size()),Font.CR_GRAY);
                }
                else
                {
                    T(26,112,L("CA_CL_TABLE"),Font.CR_GRAY);
                    int first=(BoardIndex/8)*8;
                    for(int i=first;i<Min(first+8,int(g.Board.Size()));i++)
                    {
                        int x=26+(i%4)*110, y=142+((i-first)/4)*98;
                        Card(g.Board[i],x,y,80,i==BoardIndex,g.Selected[g.Board[i]]);
                        T(x,y+82,NameCard(g.Board[i]),g.Selected[g.Board[i]]?Font.CR_GREEN:Font.CR_GRAY);
                    }
                    if(g.Board.Size()>8) T(382,338,"<      >",Font.CR_GOLD);
                    if(g.Game==g.CASITA)
                    {
                        T(458,113,L("CA_CL_HOUSES"),g.HouseSelected?Font.CR_GREEN:Font.CR_GRAY);
                        if(g.Top(other)>=0) Card(g.Top(other),464,138,78);
                        if(g.Top(own)>=0) Card(g.Top(own),464,246,78);
                        T(458,221,String.Format(L("CA_CL_THEIR_HOUSE"),other.Pile.Size()));
                        T(458,328,String.Format(L("CA_CL_OWN_HOUSE"),own.Pile.Size()));
                    }
                    else T(26,336,String.Format(L("CA_CL_BROOMS"),own.Sweeps,other.Sweeps),Font.CR_GRAY);
                }
                T(26,361,L("CA_TC_YOUR_HAND"),Font.CR_GOLD);
                for(int i=0;i<int(own.Hand.Size());i++) Card(own.Hand[i],26+i*94,387,118,i==CardIndex);
                if(own.Hand.Size() && CardIndex<int(own.Hand.Size())) T(26,516,NameCard(own.Hand[CardIndex]),Font.CR_GOLD);
                if(g.LastCard>=0) T(26,540,String.Format(L("CA_CL_LAST"),g.LastSide==side?L("CA_TC_YOU"):rival,NameCard(g.LastCard))..
                    (g.LastStole?"  "..L("CA_CL_STOLEN"):g.LastSweep?"  "..L("CA_CL_SWEEP"):""),Font.CR_GRAY);
            }
        }
        for(int i=0;i<int(Actions.Size());i++) T(ButtonX(g),ButtonY(g)+i*30,(Focus==i?"> ":"  ")..Labels[i],Focus==i?Font.CR_GOLD:Font.CR_WHITE);
        if(BadAt>0) W(26,562,735,L("CA_CL_INVALID"),Font.CR_RED);
        else T(26,562,L(g.Phase==g.ST_CHOOSE?"CA_CL_NAV":"CA_CL_KEYS"),Font.CR_GRAY);
    }
}
