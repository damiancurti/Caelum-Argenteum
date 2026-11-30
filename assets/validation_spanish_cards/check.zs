class SpanishDeckCheck : StaticEventHandler
{
    override void WorldLoaded(WorldEvent e)
    {
        int failures;
        for (int id = 22; id < 78; id++)
        {
            String path = CaelumPlayingCards.FrontPath(id);
            if (!TexMan.CheckForTexture(path, TexMan.Type_Any).IsValid()) failures++;
            for (int other = 22; other < id; other++)
                if (path == CaelumPlayingCards.FrontPath(other)) failures++;
        }
        if (!TexMan.CheckForTexture(CaelumPlayingCards.BackPath(), TexMan.Type_Any).IsValid()) failures++;
        if (!TexMan.CheckForTexture(CaelumPlayingCards.DIRECTORY .. "joker.png", TexMan.Type_Any).IsValid()) failures++;
        Console.Printf("SPANISH DECK: 56 distinct faces + back and joker; failures=%d", failures);
    }
}
