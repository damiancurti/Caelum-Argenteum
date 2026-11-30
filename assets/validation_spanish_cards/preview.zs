class SpanishDeckPreview : EventHandler
{
    override void WorldTick()
    {
        let u=CaelumPlayer(players[0].mo);if (u==null)return;
        let r=u.GetPersistentCharacterState(true);r.DemoNarrativeDelivered=2047;r.DemoNarrativePending=0;
    }
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=="art_show") Menu.SetMenu(e.Args[0]==0?"CaelumTrucoMenu":"CaelumTrucazoMenu");
        if(e.Name=="art_state")
        {
           let m=Menu.GetCurrentMenu();if(m==null)Console.Printf("ART DISPLAY closed");else Console.Printf("ART DISPLAY %s",m.GetClassName());
        }
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="art_open")return;
        let u=CaelumPlayer(players[0].mo);CaelumTarotDeckRules.Grant(u);
        let it=ThinkerIterator.Create("CaelumArgento");let npc=CaelumArgento(it.Next());
        if(u.player.ConversationNPC!=null)u.player.ConversationNPC.bInConversation=false;u.player.ConversationNPC=npc;
        bool ok=e.Args[0]==0?CaelumTrucoMatch.Open(u,npc):CaelumTrucazoMatch.Open(u,npc);
        u.player.ConversationNPC=null;
        if(ok && e.Args[0]==0){let m=CaelumTrucoMatch.Get(u);m.Dispatch(CaelumTrucoRules.BEGIN,0,m.Serial);}
        if(ok && e.Args[0]==1){let m=CaelumTrucazoMatch.Get(u);m.Dispatch(CaelumTrucazoRules.BEGIN,0,m.Serial);}
        Console.Printf("SPANISH ART normal match %d opened=%d",e.Args[0],ok);
        SendInterfaceEvent(0,"show_art",e.Args[0]);
    }
    override void InterfaceProcess(ConsoleEvent e)
    {
        if(e.Name=="show_art") Menu.SetMenu(e.Args[0]==0?"CaelumTrucoMenu":"CaelumTrucazoMenu");
    }
}
