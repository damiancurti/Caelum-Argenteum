// Una sola partida por pareja. El primer civil conserva el estado de la mesa.
// Nunca se abre una sesión, un asiento o un inventario de jugador.
class CaelumSocialCards : Object play
{
    CaelumTrucoMatch Truco;
    CaelumClassicGame Classic;
    int Game, NextMove;

    static int PickGame()
    {
        int choice=Random[CASocialDeck](0,CaelumClassicGame.GAME_COUNT);
        return choice==CaelumClassicGame.GAME_COUNT?CaelumCardDuel.GAME_TRUCO:CaelumCardDuel.GAME_ESCOBA+choice;
    }
    static CaelumSocialCards Start(CaelumCivilian host,int kind)
    {
        if(host==null || host.Partner==null || !host.AtTable() || !host.Partner.AtTable() ||
            host.Partner.Table!=host.Table || host.Game!=null || host.Partner.Game!=null)return null;
        let g=new("CaelumSocialCards");
        g.Game=kind;
        if(kind==CaelumCardDuel.GAME_TRUCO)
        {
            let t=CaelumTrucoMatch(Actor.Spawn("CaelumTrucoMatch",host.Pos,NO_REPLACE));
            if(t==null)return null;
            t.AttachToOwner(host);
            t.Revision=CaelumTrucoRules.REVISION;
            t.Start();
            g.Truco=t;
        }
        else
        {
            int mode=kind-CaelumCardDuel.GAME_ESCOBA;
            if(mode<0 || mode>=CaelumClassicGame.GAME_COUNT)return null;
            g.Classic=CaelumClassicGame.Create();
            g.Classic.SocialDeck=true;
            g.Classic.Begin(mode);
        }
        host.Game=g;
        g.NextMove=level.time+CaelumGestures.Length(CaelumGestures.G_CARDS);
        return g;
    }
    void Close()
    {
        if(Truco!=null)Truco.Destroy();
        Truco=null;Classic=null;
    }
    bool Complete()
    {
        return Truco!=null?!Truco.Active():Classic!=null && Classic.Phase==CaelumClassicGame.ST_COMPLETE;
    }
    int Winner(){return Truco!=null?Truco.Winner:Classic.Winner;}
    int Score(int side){return Truco!=null?Truco.Score[side]:Classic.Sides[side].Score;}
    int ActorSide()
    {
        if(Truco!=null)return Truco.Pending!=CaelumTrucoRules.NO_CALL?1-Truco.Caller:Truco.Turn;
        return Classic.Turn;
    }
    bool Step()
    {
        if(Complete())return false;
        if(Truco!=null)
        {
            // Act comprueba que el menú esté habilitado. Sólo se habilita durante
            // esta llamada síncrona, sin interfaz ni conexión con el jugador.
            Truco.Visible=true;
            bool ok=Truco.Phase==CaelumTrucoRules.PLAYING?Truco.NPCAction(ActorSide()):
                Truco.Act(0,CaelumTrucoRules.ADVANCE);
            Truco.Visible=false;
            return ok;
        }
        if(Classic==null)return false;
        if(Classic.Phase==CaelumClassicGame.ST_ROUND_END)
            return Classic.Act(Classic.Turn,CaelumClassicGame.OP_NEXT_ROUND,0);
        return Classic.AutoMove();
    }
    int Topic()
    {
        if(Game==CaelumCardDuel.GAME_TRUCO)return CaelumAuthoredData.TOPIC_TRUCO;
        if(Game==CaelumCardDuel.GAME_CHINCHON)return CaelumAuthoredData.TOPIC_CHINCHON;
        if(Game==CaelumCardDuel.GAME_ESCOBA)return CaelumAuthoredData.TOPIC_ESCOBA;
        return CaelumAuthoredData.TOPIC_CASITA;
    }
    int EventTopic()
    {
        if(Complete())return Winner()<0?CaelumAuthoredData.TOPIC_DRAW:CaelumAuthoredData.TOPIC_WON;
        if(Truco!=null)
        {
            if(Truco.Pending==CaelumTrucoRules.TRUCO_CALL && Truco.TrucoValue==1 && Truco.SuspendedCaller<0)
                return CaelumAuthoredData.TOPIC_CALLING;
            if(Truco.Pending==CaelumTrucoRules.ENVIDO_CALL && Truco.LastCall==CaelumTrucoRules.ENVIDO)
                return CaelumAuthoredData.TOPIC_ENVIDO;
        }
        else if(Classic.Game==CaelumClassicGame.CHINCHON && Classic.Phase==CaelumClassicGame.ST_ROUND_END)
            return CaelumAuthoredData.TOPIC_CUT;
        else if(Classic.LastSweep)return CaelumAuthoredData.TOPIC_SWEEP;
        else if(Classic.LastStole)return CaelumAuthoredData.TOPIC_STOLEN;
        return -1;
    }
    int Lead()
    {
        if(Complete())return Max(Winner(),0);
        if(EventTopic()<0)return ActorSide();
        return Truco!=null?Truco.Caller:Classic.LastSide;
    }
}
