class SoundQA : EventHandler
{
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_audio")return;
        let u=CaelumPlayer(players[e.Player].mo);let s=u.Soundscape;
        if(s==null)return;
        Console.Printf("ChartQA any=%d market=%d want=%.3f",u.IsActorPlayingSound(CHAN_7),s.Place=="caelum/ambience/crowd_murmur",s.Wanted[0]);
        Console.Printf("ChartQA mix shelter=%d gains=%.2f,%.2f audible=%d,%d",s.LastShelter,s.Gain[0],s.Gain[1],
                      u.IsActorPlayingSound(CHAN_7,s.Place),u.IsActorPlayingSound(CHAN_6,s.Accent));
    }
}