version "4.14.2"
class TownStand : Actor
{
    Default { +NOGRAVITY +NOINTERACTION CameraHeight 0; Height 57.6; }
    States { Spawn: TNT1 A -1; Stop; }
}

class TownScreening : EventHandler
{
    Actor eye;
    Actor mannequins[3];
    CaelumTownFigure figures[3];
    int group, direction, pick, setIndex;
    bool spin, labels;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='town_show')
        {
            group=Clamp(e.Args[0],0,13);direction=e.Args[1];pick=Clamp(e.Args[2],0,3);setIndex=0;
            Show();
        }
        else if(e.Name=='town_next'){group=(group+1)%14;Show();}
        else if(e.Name=='town_back'){group=(group+13)%14;Show();}
        else if(e.Name=='town_spin')spin=!spin;
        else if(e.Name=='town_labels')labels=!labels;
        else if(e.Name=='town_close'){pick=(pick+1)%4;Show();}
        else if(e.Name=='town_face'){setIndex=(setIndex+1)%8;Show();}
        else if(e.Name=='town_turn'){direction=(direction+45)%360;Show();}
    }
    void Show()
    {
        if(!eye)eye=Actor.Spawn('TownStand',(0,-53,30),NO_REPLACE);
        eye.SetOrigin((0,pick?-54:-63,25),false);
        eye.Angle=90;
        eye.ClearInterpolation();
        for(int i=0;i<3;i++)
        {
            int x=pick?0:(i-1)*42;
            if(!mannequins[i])mannequins[i]=Actor.Spawn('TownStand',(x,0,0),NO_REPLACE);
            let subject=mannequins[i];
            subject.SetOrigin((x,0,0),false);
            subject.ClearInterpolation();
            subject.bInvisible=pick!=0 && pick!=i+1;
            subject.Angle=subject.AngleTo(eye)+direction;
            if(!figures[i])figures[i]=CaelumTownFigure.Attach(subject,CaelumTownWardrobe.WITNESS,i);
            let fig=figures[i];
            fig.Wardrobe=group;
            if(group==CaelumTownWardrobe.MOON)
                fig.Dress(i,setIndex%2,1,setIndex,2,1,false,-1);
            else fig.WardrobeFor(i,(group>=CaelumTownWardrobe.RENTAL?0:group*2)+setIndex);
            fig.Present();
            fig.ClearInterpolation();
            Console.Printf("TOWN group=%d cut=%d model=%d body=%d frame=%d",group,i,fig.Style,fig.BodyIndex,fig.frame);
        }
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(!labels || level.MapName!="VESTIDOR")return;
        static const String titles[]={"Alimentos","Armas blancas","Armas de fuego","Joyería","Armaduras",
            "Armas mágicas","Biblioteca","Sastrería","Testigos","Alquileres","Arena","Espíritu","Guía espiritual","La Luna"};
        static const String letters[]={"A    /    B    /    C","A","B","C"};
        String caption=String.Format("%d / 14   %s    -    %s",group+1,titles[group],letters[pick]);
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(caption)/2,4,caption,
            DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
    override void WorldTick()
    {
        let p=CaelumPlayer(players[0].mo);
        if(!p)return;
        p.CharacterCreationComplete=true;p.CreationWizardOpen=false;
        let hud=CaelumHUDOverlay(EventHandler.Find('CaelumHUDOverlay'));
        if(hud)hud.HUDFont=null;
        p.bInvisible=true;
        if(!eye)Show();
        players[0].Camera=eye;
        if(spin)
        {
            direction=(direction+1)%360;
            for(int i=0;i<3;i++)
                mannequins[i].Angle=mannequins[i].AngleTo(eye)+direction;
        }
    }
}
