// Control de identidad, pilas y persistencia en perfiles desechables.
class LedgerQA : EventHandler
{
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_match")return;
        let book=CaelumLedgerMenu(Menu.GetCurrentMenu());
        if(book==null)return;
        book.Query="pAn";book.RefreshRows();
        Console.Printf("ChartQA matches=%d",book.Matches.Size());
        book.Query="";book.RefreshRows();book.Picked=1;
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_mark" && e.Name!="qa_verify")return;
        let u=CaelumPlayer(players[e.Player].mo);
        CaelumLedgerItem.ReadBag(u);
        if(u.LedgerRows.Size()==0)return;
        let item=u.FindInventory("CaelumBread");
        for(int i=0;i<u.LedgerRows.Size();i++)
        {
            if(u.LedgerRows[i].Entry!=item)continue;
            if(e.Name=="qa_mark")
            {
                int serial=u.LedgerSerial;
                CaelumLedgerItem.Pick(u,serial,i,1);
                CaelumLedgerItem.Pick(u,serial,i,1);
            }
            Console.Printf("ChartQA marked=%d sellable=%d units=%d favorites=%d",
                CaelumLedgerItem.IsMarked(u,item),CaelumCityTradeSession.Sellable(u,item),item.Amount,u.FavoriteItems.Size());
        }
    }
}
