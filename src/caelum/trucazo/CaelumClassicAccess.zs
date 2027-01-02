// Las partidas individuales se guardan con el jugador, las de la mesa con el duelo.
class CaelumClassicAccess : Object
{
    const BOT_MOVE = 80;

    static play bool OpenSolo(CaelumPlayer user, bool conversation)
    {
        if (!CaelumPlayerAuthority.CanMutate(user) || multiplayer || user.health<=0) return false;
        if (conversation)
        {
            let npc=CaelumArgento(user.player.ConversationNPC);
            if (npc==null || !npc.StoryAnchored || level.MapName!="MAP01") return false;
        }
        else if (CaelumCardSeat.Table(user)==null) return false;
        if (!CaelumTarotService.HasPhysicalDeck(user))
        { CaelumTarotService.Feedback(user,"CA_TC_NEED_DECK"); return false; }
        let seat=CaelumCardSeat.Get(user);
        if (seat.Solo==null) seat.Solo=CaelumClassicGame.Create();
        seat.SoloOpen=true; seat.Solo.Revision++;
        return true;
    }

    static clearscope CaelumClassicGame View(CaelumPlayer user)
    {
        let seat=CaelumCardSeat.Read(user);
        if (seat==null) return null;
        if (seat.Duel!=null) return seat.Open ? seat.Duel.Classic : null;
        return seat.SoloOpen ? seat.Solo : null;
    }

    // Sólo las acciones aceptadas con cartas producen un movimiento visible.
    static play void ShowPlay(CaelumPlayer user,int op)
    {
        if(op==CaelumClassicGame.OP_PLACE || op==CaelumClassicGame.OP_THROW_CARD ||
            op==CaelumClassicGame.OP_TAKE_STOCK || op==CaelumClassicGame.OP_TAKE_DISCARD)
            CaelumPlayableSocial.Start(user,CaelumGestures.G_CARDS);
    }

    static play bool Request(CaelumPlayer user, int op, int argument, int revision)
    {
        if (user==null) return false;
        let game=View(user); let seat=CaelumCardSeat.Read(user);
        if (game==null || revision!=game.Revision) return false;
        let duel=seat.Duel;
        if (duel!=null)
        {
            int side=duel.Side(user);
            if (!duel.Started || side<0) return false;
            if (op==CaelumClassicGame.OP_LEAVE && (duel.Suspended || game.Phase==game.ST_COMPLETE))
            {
                seat.Open=false; duel.AdvanceSerial();
                if (duel.AllClosed() && !duel.Suspended) duel.Release();
                return true;
            }
            if (!duel.Connected() || !duel.AllSeated() || duel.Suspended) return false;
            if (op==game.OP_LEAVE) { game.Winner=1-side; game.Phase=game.ST_COMPLETE; }
            else if (!game.Act(side,op,argument)) return false;
            ShowPlay(user,op);
            duel.AdvanceSerial(); return true;
        }
        if (multiplayer || user.health<=0) return false;
        if (op==game.OP_LEAVE) seat.SoloOpen=false;
        else if (op==game.OP_NEW_GAME) game.Phase=game.ST_CHOOSE;
        else if (op==game.OP_START && game.Phase==game.ST_CHOOSE && argument>=0 && argument<game.GAME_COUNT)
            game.Begin(argument);
        else if (op==BOT_MOVE && game.Turn==1)
        { if (!game.AutoMove()) return false; }
        else if (!game.Act(0,op,argument)) return false;
        ShowPlay(user,op);
        game.Revision++; return true;
    }
}

class CaelumClassicChallengeAction : CaelumPalomoDialogueAction
{
    override bool Use(bool pickup) { return CaelumClassicAccess.OpenSolo(CaelumPlayer(Owner),true); }
}
