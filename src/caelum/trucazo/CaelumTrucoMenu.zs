// El menú pausa el mundo, pero GZDoom procesa los mensajes validados en play.
// El controlador estático también existe al cargar saves anteriores al #81.
class CaelumTrucoEvents : StaticEventHandler
{
    ui bool RestorePending;
    override void WorldLoaded(WorldEvent e)
    {
        if(e.IsSaveGame)EventHandler.SendInterfaceEvent(consoleplayer,"ca_truco_restore");
    }
    override void InterfaceProcess(ConsoleEvent e)
    {
        if(e.Name=="ca_truco_restore")RestorePending=true;
    }
    override void UiTick()
    {
        if(consoleplayer<0 || gamestate!=GS_LEVEL)return;
        let user=CaelumPlayer(players[consoleplayer].mo);
        let match=CaelumTrucoMatch.View(user);
        // Un menú anterior no forma parte del save y puede sobrevivir a load.
        // Reponer la vista una vez también recupera la pausa nativa correcta.
        if(match!=null && match.Visible && (RestorePending || menuactive==0))Menu.SetMenu("CaelumTrucoMenu");
        RestorePending=false;
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="ca_truco")return;
        let user=CaelumPlayerAuthority.FromNetworkPlayer(e.Player);
        if(user==null)return;
        let duel=CaelumCardSeat.Session(user);
        if(duel!=null){duel.Dispatch(user,CaelumCardDuel.GAME_TRUCO,e.Args[0],e.Args[1],e.Args[2]);return;}
        let match=CaelumTrucoMatch.Get(user);
        if(match!=null)match.Dispatch(e.Args[0],e.Args[1],e.Args[2]);
    }
}

class CaelumTrucoMenu : ListMenu
{
    CaelumMenuPointer Pointer;
    int CardCursor;
    int Focus;
    int Details;
    bool ConfirmForfeit;
    int SentSerial;
    Array<int> Operations;
    Array<String> Labels;

    static CaelumTrucoMatch Match()
    {
        if(consoleplayer<0 || gamestate!=GS_LEVEL)return null;
        let user=CaelumPlayer(players[consoleplayer].mo);
        return CaelumTrucoMatch.View(user);
    }
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);DontDim=true;DontBlur=true;SentSerial=-1;
        Pointer=new("CaelumMenuPointer");
        // La conversación ha terminado: cerrar Trucazo vuelve al mundo.
        mParentMenu=null;menuactive=Menu.On;
    }
    static String L(String key) { return StringTable.Localize(key,false); }
    static int OwnSide()
    {
        let match=Match();
        return match==null || match.Duel==null?0:match.Duel.Side(CaelumPlayer(players[consoleplayer].mo));
    }
    static String Person(int side)
    {
        let match=Match();
        return L(side==OwnSide()?"CA_TC_YOU":match!=null && match.Duel!=null?"CA_CARD_OPPONENT":"CA_ARGENTO_NAME");
    }
    void Send(int operation,int index=0)
    {
        let match=Match();
        if(match==null || SentSerial==match.Serial)return;
        SentSerial=match.Serial;
        EventHandler.SendNetworkEvent("ca_truco",operation,index,match.Serial);
    }
    void Add(int operation,String label)
    {
        let match=Match();
        if(operation>=0 && !match.CanAct(OwnSide(),operation,CardCursor)
            && !(match.Duel!=null && match.Duel.Suspended && operation==CaelumTrucoRules.CLOSE))return;
        Operations.Push(operation);Labels.Push(label);
    }
    void Choices()
    {
        Operations.Clear();Labels.Clear();
        let match=Match();if(match==null)return;
        if(match.Duel!=null && match.Duel.Suspended){Add(CaelumTrucoRules.CLOSE,L(match.Duel!=null?"CA_CARD_CLOSE":"CA_TC_CLOSE"));return;}
        if(ConfirmForfeit)
        {Add(CaelumTrucoRules.FORFEIT,L("CA_TC_CONFIRM"));Add(-4,L("CA_TC_RETURN"));return;}
        if(Details>0){Add(-1,L("CA_TC_RETURN"));return;}
        Add(CaelumTrucoRules.TOGGLE_FLOR,L(match.WithFlor?"CA_TT_FLOR_ON":"CA_TT_FLOR_OFF"));
        Add(CaelumTrucoRules.BEGIN,L("CA_TC_BEGIN"));
        Add(CaelumTrucoRules.ACCEPT,L("CA_TC_ACCEPT"));
        Add(CaelumTrucoRules.REFUSE,L(match.Pending==CaelumTrucoRules.FLOR_CALL && CaelumTrucoRules.FlorValue(match.Sides[OwnSide()])==0?"CA_TT_NO_FLOR":"CA_TC_REFUSE"));
        Add(CaelumTrucoRules.PLAY_CARD,L("CA_TC_PLAY"));
        int bid=match.Pending==CaelumTrucoRules.TRUCO_CALL?match.Bid:match.TrucoValue;
        Add(CaelumTrucoRules.TRUCO,L(bid<2?"CA_TC_TRUCO":bid==2?"CA_TC_RETRUCO":"CA_TC_VALE4"));
        Add(CaelumTrucoRules.ENVIDO,L("CA_TC_ENVIDO"));
        Add(CaelumTrucoRules.REAL_ENVIDO,L("CA_TC_REAL"));
        Add(CaelumTrucoRules.FALTA_ENVIDO,L("CA_TT_FALTA"));
        Add(CaelumTrucoRules.FLOR,L("CA_TT_FLOR"));
        Add(CaelumTrucoRules.CONTRA_FLOR,L("CA_TT_CONTRA"));
        Add(CaelumTrucoRules.FLOR_REST,L("CA_TT_REST"));
        Add(CaelumTrucoRules.FOLD,L("CA_TT_FOLD"));
        Add(CaelumTrucoRules.ADVANCE,L("CA_TC_NEXT"));
        Add(-1,L("CA_TC_RULES"));
        if(match.Duel==null){Add(-5,L("CA_TC_SAVE"));Add(-6,L("CA_TC_LOAD"));}
        if(match.Active())Add(-3,L("CA_TC_FORFEIT"));
        else Add(CaelumTrucoRules.CLOSE,L(match.Duel!=null?"CA_CARD_CLOSE":"CA_TC_CLOSE"));
        Focus=Clamp(Focus,0,Max(0,int(Operations.Size())-1));
    }
    override void Ticker()
    {
        let match=Match();
        if(match==null || !match.Visible){Close();return;}
        menuactive=Menu.On;
        if(match.HandNumber>0)
        {
            CardCursor=Clamp(CardCursor,0,Max(0,int(match.Sides[OwnSide()].Hand.Size())-1));
            if(match.Sides[OwnSide()].Used[CardCursor])MoveCard(1);
        }
        Choices();
        // Sólo un paso pendiente por revisión evita dobles jugadas por FPS.
        if(match.Duel==null && match.Phase==CaelumTrucoRules.PLAYING
            && (match.Pending!=0?match.Caller==0:match.Turn==1))Send(CaelumTrucoRules.NPC_STEP);
    }
    void MoveCard(int direction)
    {
        let match=Match();if(match==null || match.HandNumber==0)return;
        int count=match.Sides[OwnSide()].Hand.Size();
        for(int step=0;step<count;step++)
        {
            CardCursor=(CardCursor+direction+count)%count;
            if(!match.Sides[OwnSide()].Used[CardCursor])break;
        }
    }
    void Choose()
    {
        Pointer.Reset();
        Choices();if(Operations.Size()==0)return;
        int operation=Operations[Focus];
        if(operation==-1){Details=Details>0?0:1;Focus=0;}
        else if(operation==-2){Details=2;Focus=0;}
        else if(operation==-3){ConfirmForfeit=true;Focus=0;}
        else if(operation==-4){ConfirmForfeit=false;Focus=0;}
        else if(operation==-5)Menu.SetMenu("SaveGameMenu");
        else if(operation==-6)Menu.SetMenu("LoadGameMenu");
        else {ConfirmForfeit=false;Send(operation,CardCursor);Focus=0;}
    }
    override bool MenuEvent(int mkey,bool fromcontroller)
    {
        Pointer.Reset();
        Choices();
        if(mkey==MKEY_Left)MoveCard(-1);
        else if(mkey==MKEY_Right)MoveCard(1);
        else if(mkey==MKEY_Up)Focus=(Focus-1+Operations.Size())%Max(1,int(Operations.Size()));
        else if(mkey==MKEY_Down)Focus=(Focus+1)%Max(1,int(Operations.Size()));
        else if(mkey==MKEY_Enter)Choose();
        else if(mkey==MKEY_Back)
        {
            if(Details>0){Details=0;Focus=0;}
            else if(ConfirmForfeit){ConfirmForfeit=false;Focus=0;}
            else if(Match()!=null && Match().Active()){ConfirmForfeit=true;Focus=0;}
            else Send(CaelumTrucoRules.CLOSE);
        }
        return true;
    }
    override bool OnUIEvent(UIEvent e)
    {
        if(e.Type==UIEvent.Type_KeyDown)
        {
            Pointer.Reset();
            if(e.KeyChar==113 || e.KeyChar==81)return MenuEvent(MKEY_Back,false);
            if(e.KeyChar>=49 && e.KeyChar<=53)
            {
                let match=Match();int index=e.KeyChar-49;
                if(match!=null && match.HandNumber>0 && index<int(match.Sides[OwnSide()].Hand.Size())
                    && !match.Sides[OwnSide()].Used[index])CardCursor=index;
                return true;
            }
        }
        return Super.OnUIEvent(e);
    }
    override bool MouseEvent(int type,int x,int y)
    {
        let match=Match();if(match==null)return true;
        Choices();Pointer.Clear();
        Pointer.Move(((x-UILeft())/UIScale(),(y-UITop())/UIScale()));
        for(int i=0;i<int(Operations.Size());i++)
            Pointer.Add(100+Operations[i],562,110+i*24,220,24);
        if(Details==0 && !ConfirmForfeit && match.HandNumber>0 && match.Phase!=CaelumTrucoRules.INTRO)
            for(int i=0;i<int(match.Sides[OwnSide()].Hand.Size());i++)
            {
                if(match.Sides[OwnSide()].Used[i])continue;
                let texture=TexMan.CheckForTexture(CaelumPlayingCards.FrontPath(match.Sides[OwnSide()].Hand[i]),TexMan.Type_Any);
                if(!texture.IsValid())continue;
                let size=TexMan.GetScaledSize(texture);double scale=Min(92/size.X,120/size.Y);
                Pointer.Add(i+1,22+i*105+(92-size.X*scale)/2,390,size.X*scale,size.Y*scale);
            }
        int hit=Pointer.Hit();
        if(hit>0 && hit<100-6)CardCursor=hit-1;
        else for(int i=0;i<int(Operations.Size());i++)if(hit==100+Operations[i])Focus=i;
        if(type==MOUSE_Click)Pointer.Press(match.Serial);
        else if(type==MOUSE_Release)
        {
            int control=Pointer.Release(match.Serial);
            if(control>=100-6)
                for(int i=0;i<int(Operations.Size());i++)if(control==100+Operations[i]){Focus=i;Choose();break;}
        }
        return true;
    }
    // Dibujo en coordenadas virtuales: las cartas nunca se deforman para llenar
    // una relación de pantalla distinta. El puntero invierte esta misma proyección.
    static double UIScale() {return Min(double(CaelumPresentation.UIScale()),CaelumPresentation.Fit(800,600));}
    static double UILeft() {return (Screen.GetWidth()-800*UIScale())/2;}
    static double UITop() {return (Screen.GetHeight()-600*UIScale())/2;}
    static void Text(double x,double y,String value,int color=Font.CR_WHITE)
    {
        double fit=x>=566?Min(1.0,216.0/Max(1,Font.GetFont("CaelumSmall").StringWidth(value))):1.0;
        Screen.DrawText(Font.GetFont("CaelumSmall"),color,UILeft()+x*UIScale(),UITop()+y*UIScale(),value,
            DTA_SCALEX,UIScale()*fit,DTA_SCALEY,UIScale()*fit,DTA_SHADOW,true);
    }
    static void Wrap(double x,double y,double width,String value,int color=Font.CR_WHITE)
    {
        let lines=Font.GetFont("CaelumSmall").BreakLines(value,int(width));
        for(int line=0;line<lines.Count();line++)Text(x,y+line*16,lines.StringAt(line),color);
        lines.Destroy();
    }
    static void Card(int card,double x,double y,double width,double height,double alpha=1)
    {
        let texture=TexMan.CheckForTexture(card<0?CaelumPlayingCards.BackPath():CaelumPlayingCards.FrontPath(card),TexMan.Type_Any);
        if(!texture.IsValid())return;
        let size=TexMan.GetScaledSize(texture);
        double scale=Min(width/size.X,height/size.Y);
        Screen.DrawTexture(texture,true,UILeft()+(x+(width-size.X*scale)/2)*UIScale(),UITop()+y*UIScale(),
            DTA_DESTWIDTHF,size.X*scale*UIScale(),DTA_DESTHEIGHTF,size.Y*scale*UIScale(),DTA_ALPHA,alpha);
    }
    String Status(CaelumTrucoMatch match)
    {
        if(match.Duel!=null && match.Duel.Suspended)return L("CA_CARD_RECOVERY");
        if(match.Phase==CaelumTrucoRules.INTRO)return L("CA_TT_INTRO");
        if(match.Phase==CaelumTrucoRules.MATCH_RESULT)return L(match.Winner==OwnSide()?"CA_TC_WIN":match.Abandoned?"CA_TC_ABANDONED":"CA_TC_LOSS");
        if(match.Phase==CaelumTrucoRules.HAND_RESULT)return String.Format(L("CA_TC_HAND_WIN"),Person(match.Winner));
        if(match.Phase==CaelumTrucoRules.TRICK_RESULT)return match.TrickVictors[match.Trick]<0?L("CA_TT_PARDA"):String.Format(L("CA_TC_TRICK_WIN"),Person(match.TrickVictors[match.Trick]));
        if(match.Pending==CaelumTrucoRules.FLOR_CALL)return String.Format(L("CA_TT_FLOR_PENDING"),Person(match.Caller),
            L(match.LastCall==CaelumTrucoRules.FLOR?"CA_TT_FLOR":match.LastCall==CaelumTrucoRules.CONTRA_FLOR?"CA_TT_CONTRA":"CA_TT_REST"));
        if(match.Pending!=0)return String.Format(L("CA_TC_PENDING"),Person(match.Caller),
            L(match.Pending==CaelumTrucoRules.ENVIDO_CALL?(match.FaltaCalled?"CA_TT_FALTA":match.RealCalled?"CA_TC_REAL":"CA_TC_ENVIDO"):match.Bid==2?"CA_TC_TRUCO":match.Bid==3?"CA_TC_RETRUCO":"CA_TC_VALE4"),match.Bid,match.RefusalPoints);
        return String.Format(L("CA_TC_TURN"),Person(match.Turn));
    }
    override void Drawer()
    {
        let match=Match();if(match==null)return;
        Screen.Dim(0x080E12,1,0,0,Screen.GetWidth(),Screen.GetHeight());
        Text(22,18,L(match.Duel!=null?"CA_CARD_TRUCO":"CA_TT_TITLE"),Font.CR_GOLD);
        Text(22,40,L(match.Duel!=null?(match.WithFlor?"CA_CARD_WITH_FLOR":"CA_CARD_WITHOUT_FLOR"):(match.WithFlor?"CA_TT_WITH_FLOR":"CA_TT_WITHOUT_FLOR")),Font.CR_GRAY);
        Wrap(22,62,750,Status(match),Font.CR_YELLOW);
        Choices();
        if(ConfirmForfeit)Wrap(22,130,510,L("CA_TC_FORFEIT_HELP"));
        else if(Details==1 || match.Phase==CaelumTrucoRules.INTRO)
        {
            Wrap(22,112,440,L("CA_TT_RULES_TEXT"));
            Wrap(22,374,440,L("CA_TT_RANKING"),Font.CR_GRAY);
        }
        else
        {
            let own=match.Sides[OwnSide()];let other=match.Sides[1-OwnSide()];
            Text(22,96,String.Format(L("CA_TT_SCORE"),Person(OwnSide()),match.Score[OwnSide()],L(match.Score[OwnSide()]<CaelumTrucoRules.MALAS?"CA_TT_MALAS":"CA_TT_BUENAS")),Font.CR_GREEN);
            Text(294,96,String.Format(L("CA_TT_SCORE"),Person(1-OwnSide()),match.Score[1-OwnSide()],L(match.Score[1-OwnSide()]<CaelumTrucoRules.MALAS?"CA_TT_MALAS":"CA_TT_BUENAS")),Font.CR_ORANGE);
            Text(22,118,String.Format(L("CA_TC_HAND_INFO"),match.HandNumber,match.Trick+1,Person(match.Mano),int(match.Deck.Size())-match.Drawn),Font.CR_GRAY);
            // Sólo el número de cartas rivales se usa; ni índice ni frente.
            for(int i=0;i<other.Remaining();i++)Card(-1,22+i*68,145,60,86);
            Text(370,153,String.Format(L(match.Duel!=null?"CA_CARD_TRICKS":"CA_TC_TRICKS"),own.Tricks,other.Tricks));
            Text(370,175,String.Format(L("CA_TC_STAKES"),match.TrucoValue));
            if(match.EnvidoSettled && match.EnvidoWinner>=0)
            {
                Text(370,197,String.Format(L(match.SideGame==CaelumTrucoRules.FLOR_CALL?"CA_TT_FLOR_AWARD":"CA_TC_ENVIDO_AWARD"),Person(match.EnvidoWinner),match.EnvidoAward));
                if(match.EnvidoRevealed)Text(370,219,String.Format(L(match.SideGame==CaelumTrucoRules.FLOR_CALL?(match.Duel!=null?"CA_CARD_FLOR_VALUES":"CA_TT_FLOR_VALUES"):(match.Duel!=null?"CA_CARD_ENVIDO_VALUES":"CA_TC_ENVIDO_VALUES")),
                    match.SideGame==CaelumTrucoRules.FLOR_CALL?CaelumTrucoRules.FlorValue(own):own.EnvidoValue(),
                    match.SideGame==CaelumTrucoRules.FLOR_CALL?CaelumTrucoRules.FlorValue(other):other.EnvidoValue()));
            }
            Text(22,234,L("CA_TC_TABLE"),Font.CR_GRAY);
            for(int side=0;side<2;side++)
            {
                Text(80+side*212,248,Person(side),Font.CR_GRAY);
                if(match.Played[side]>=0)
                {
                    Card(match.Played[side],72+side*212,267,66,84);
                    Wrap(146+side*212,286,128,CaelumTrucoRules.CardName(match.Played[side]));
                }
            }
            Text(22,368,L("CA_TC_YOUR_HAND"),Font.CR_GOLD);
            for(int i=0;i<int(own.Hand.Size());i++)
            {
                double x=22+i*105;
                Card(own.Hand[i],x,390,92,120,own.Used[i]?0.24:1);
                Text(x+37,513,String.Format("(%d)",i+1),i==CardCursor?Font.CR_GOLD:Font.CR_GRAY);
                if(i==CardCursor && !own.Used[i])Text(x+12,377,L("CA_TC_SELECTED"),Font.CR_GOLD);
            }
            Wrap(22,537,525,CaelumTrucoRules.CardName(own.Hand[CardCursor]),Font.CR_GOLD);
            if(match.Phase==CaelumTrucoRules.HAND_RESULT || match.Phase==CaelumTrucoRules.MATCH_RESULT)
                Wrap(22,560,525,String.Format(L(match.Duel!=null?"CA_CARD_HAND_POINTS":"CA_TT_HAND_POINTS"),own.Points,other.Points));
        }
        for(int i=0;i<int(Operations.Size());i++)
            Text(566,114+i*24,(Focus==i?"> ":"  ")..CaelumInputHints.Fixed(Labels[i],InputEvent.Key_Enter),Focus==i?Font.CR_GOLD:Font.CR_WHITE);
        if(Details==0 && !ConfirmForfeit && match.HandNumber>0)
        {
            int first=Max(0,match.EventCount-2);
            for(int i=first;i<match.EventCount;i++)
                Wrap(566,477+(i-first)*42,212,EventText(match,i),Font.CR_GRAY);
        }
        Text(22,585,L("CA_TT_CONTROLS"),Font.CR_GRAY);
    }
    static String EventText(CaelumTrucoMatch match,int index)
    {
        int kind=match.EventKind[index],who=match.EventSide[index],value=match.EventValue[index];
        if(kind==CaelumTrucoRules.TRICK_EVENT && who<0)return L("CA_TT_PARDA");
        if(kind>=CaelumTrucoRules.FALTA_EVENT)return String.Format(L(String.Format("CA_TT_EVENT_%d",kind)),Person(who),value);
        if(kind==CaelumTrucoRules.CARD_EVENT)return String.Format(L("CA_TC_EVENT_CARD"),Person(who),CaelumTrucoRules.CardName(value));
        return String.Format(L(String.Format("CA_TC_EVENT_%d",kind)),Person(who),value);
    }
}
