class LifeQA : EventHandler
{
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_life")return;
        let book=CaelumLifeMenu(Menu.GetCurrentMenu());
        if(book==null)return;
        book.ReadChapter(e.Args[0]);
        Console.Printf("ChartQA chapter %d rows %d",book.Chapter,book.Notes.Size());
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_person")return;
        let u=CaelumPlayer(players[e.Player].mo);
        let r=CaelumChartRoute.Record(u);
        if(r==null)return;
        r.MainM00ResidentMet[CaelumConstants.MAIN_M00_RESIDENT_RULO]=true;
        r.SeenDialogueKeys.Push("CaelumRulo|"..CaelumDialogueHistoryData.Key(0));
        r.RecordChronicleDeath(u);
        CaelumFormerAppearance.Keep(u,u.CharacterProfile);
    }
}
