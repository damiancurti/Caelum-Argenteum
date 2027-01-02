// La prueba viaja a las ruinas con el estado del capítulo original.
// La cámara se libera antes de activar la conversación con la tecla de uso.
class CaelumPalomoProof : EventHandler
{
    Actor lens;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="tailor" || level.MapName!="CALANUS")return;
        let user=CaelumPlayer(players[0].mo);
        let c=CaelumChapter.Read(user);
        let world=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
        if(c==null || world==null || world.ChapterSet==null)return;
        let host=world.ChapterSet.Host;
        Console.Printf("PALOMO model=%d step=%d",host is "CaelumScenePalomo",c.Step);
        if(e.Args[0]==0)
        {
            user.player.camera=user;
            if(lens!=null)lens.Destroy();
            return;
        }
        if(host==null)return;
        if(lens==null)
        {
            lens=Actor.Spawn("MapSpot",host.Pos,NO_REPLACE);
            lens.bNoGravity=true;
            user.player.camera=lens;
        }
        double a=host.Angle+e.Args[1];
        lens.Angle=a+180;
        // Encuadrar el cuerpo por encima del aviso de la misión.
        lens.Pitch=12;
        lens.SetOrigin(host.Pos+(e.Args[2]*cos(a),e.Args[2]*sin(a),host.Height/2),false);
    }
}
