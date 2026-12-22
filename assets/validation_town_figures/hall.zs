// Sala aislada de revisión. Los 42 cuerpos permanecen en su escalón al cambiar de cámara.
class ExhibitionShadow : Actor
{
    Default
    {
        +NOGRAVITY +NOINTERACTION +FLATSPRITE
        RenderStyle "Translucent";
        Alpha 1.0;
    }
    States { Spawn: HQLY A -1; Stop; }
}

class HallPalomo : Actor
{
    Default { +NOGRAVITY +NOINTERACTION Scale 0.3125; }
    States { Spawn: PAID CDEFGHIJKLMNOPQR 4; PAID ABABABAB 16; Loop; }
}

class ExhibitionHall : EventHandler
{
    Actor eye;
    Actor stands[42];
    Actor birds[3];
    int fitting;
    int closeLevel;
    const FITCOUNT=@TOTAL@;

    int LookIndex()
    {
        static const int fittings[]={@FITS@};
        return fitting?fittings[fitting-1]:0;
    }

    void Fit(int number)
    {
        fitting=number;
        closeLevel=0;
        turn=0;
        spin=false;
        DressAll();
        Focus(number?0:-1);
        if(number)Console.Printf("HALL fitting=%d end",LookIndex());
    }
    CaelumTownFigure castList[42];
    int group, pick, turn, faceSet, placard;
    bool spin, hideHelp;

    static vector3 Seat(int k)
    {
        static const int xx[]={@X@};
        static const int yy[]={@Y@};
        static const int zz[]={@Z@};
        return (xx[k],yy[k],zz[k]);
    }

    void DressAll()
    {
        for(int i=0;i<42;i++)
        {
            int role=i/3, cut=i%3;
            if(!stands[i])
            {
                vector3 pt=Seat(i);
                stands[i]=Actor.Spawn('TownStand',pt,NO_REPLACE);
                Actor.Spawn('ExhibitionShadow',pt+(0,0,0.25),NO_REPLACE);
                stands[i].Angle=270;
                castList[i]=CaelumTownFigure.Attach(stands[i],CaelumTownWardrobe.WITNESS,cut);
            }
            if(i<3)
            {
                bool bird=fitting && LookIndex()<0;
                if(bird && !birds[i])birds[i]=Actor.Spawn('HallPalomo',Seat(i),NO_REPLACE);
                if(birds[i])birds[i].bInvisible=!bird;
                stands[i].bInvisible=bird;
                if(fitting && !bird){role=LookIndex()/3;cut=LookIndex()%3;}
            }
            let fig=castList[i];
            fig.Wardrobe=role;
            if(role==CaelumTownWardrobe.MOON)
                fig.Dress(cut,faceSet%2,1,faceSet,2,1,false,-1);
            else fig.WardrobeFor(cut,(role>=CaelumTownWardrobe.RENTAL?0:role*2)+faceSet);
            fig.Present();
            fig.ClearInterpolation();
        }
        Console.Printf("HALL figures=42 faces=%d",faceSet);
    }

    void Signs(int style)
    {
        placard=style;
        int count=0;
        for(int i=0;i<42;i++)
        {
            let it=level.CreateLineIdIterator(@BASE@+i);
            int index=it.Next();
            if(index<0)continue;
            // Al acercarse, el marco exterior queda limpio de letras cortadas de la vitrina vecina.
            int center=group*3+(pick?pick-1:1);
            bool edge=group>=0 && Abs(i-center)==(pick?1:2);
            int design=style==3?i%3:style;
            int id=fitting && i<3?(LookIndex()<0?42:LookIndex()):i;
            String label=(style<0 || edge)?"HPANEL":String.Format("HB%d%02d",design,id);
            let pic=TexMan.CheckForTexture(label,TexMan.Type_Wall);
            if(!pic.IsValid())continue;
            level.lines[index].sidedef[0].SetTexture(Side.bottom,pic);
            count++;
        }
        Console.Printf("HALL signs=%d style=%d",count,style+1);
    }

    void Focus(int row, int cut=0)
    {
        group=row;
        pick=cut;
        eye.Angle=90;
        eye.CameraFOV=55;
        if(group<0)
        {
            eye.SetOrigin((0,-578,178),false);
            eye.Pitch=5;
        }
        else
        {
            vector3 center=Seat(group*3+(pick?pick-1:1));
            if(fitting && pick && closeLevel==2)eye.SetOrigin(center+(-8.3,-14,21.2),false);
            else if(fitting && pick && closeLevel==1)eye.SetOrigin(center+(0,-49,25),false);
            else if(fitting && pick && LookIndex()<0)eye.SetOrigin(center+(0,-32,40),false);
            else if(fitting && pick)eye.SetOrigin(center+(0,-62,34),false);
            else eye.SetOrigin(center+(0,pick?-73:-135,pick?54:35),false);
            eye.Pitch=0;
        }
        eye.ClearInterpolation();
        Signs(placard);
        TurnAll(0);
        Console.Printf("HALL group=%d cut=%d",group+1,pick);
    }

    void TurnAll(int amount)
    {
        turn=(turn+amount)%360;
        for(int i=0;i<42;i++)
        {
            bool featured=group>=0 && !pick && i/3==group;
            stands[i].Angle=(featured?stands[i].AngleTo(eye):270)+turn;
            if(fitting && i<3)
            {
                // El morral de Palomo cae del otro lado.
                stands[i].Angle+=(LookIndex()<0?-90:90)*i;
                if(birds[i])birds[i].Angle=stands[i].Angle;
            }
        }
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(!eye || level.MapName!="CAOFICIO")return;
        if(e.Name=='hall_fit')Fit(1);
        else if(e.Name=='hall_palomo')Fit(@BIRD@);
        else if(e.Name=='hall_hands' && fitting)
        {
            closeLevel=(closeLevel+1)%(LookIndex()<0?3:2);
            Focus(0,pick?pick:1);
        }
        else if(e.Name=='hall_all')Fit(0);
        else if(e.Name=='hall_next' && fitting)Fit(fitting%FITCOUNT+1);
        else if(e.Name=='hall_prev' && fitting)Fit(fitting==1?FITCOUNT:fitting-1);
        else if(e.Name=='hall_next')Focus((group+1)%14);
        else if(e.Name=='hall_prev')Focus(group<=0?13:group-1);
        else if(e.Name=='hall_close')Focus(Max(group,0),(pick+1)%4);
        else if(e.Name=='hall_face'){faceSet=(faceSet+1)%8;DressAll();}
        else if(e.Name=='hall_spin')spin=!spin;
        else if(e.Name=='hall_turn')TurnAll(45);
        else if(e.Name=='hall_help')hideHelp=!hideHelp;
        else if(e.Name=='hall_style')Signs(Clamp(e.Args[0],0,4)-1);
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(hideHelp || !eye || level.MapName!="CAOFICIO")return;
        static const String titles[]={@GROUPS@};
        static const String styles[]={"Sin carteles",@STYLES@,"Tres estilos"};
        String title=group<0?"42 FIGURAS":String.Format("%02d / 14   %s",group+1,titles[group]);
        String caption=String.Format("%s  |  %s  |  Flechas  grupo   Z  zoom   G  sala   1-3  cartel   M  comparar   H  ayuda",title,styles[placard+1]);
        if(fitting)caption=String.Format("%02d / %d  |  Frente     Perfil     Espalda  |  Flechas  modelo   Z  detalle   T  manos   G  sala   H  ayuda",fitting,FITCOUNT);
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(caption)/2,344,caption,
            DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }

    override void WorldTick()
    {
        if(level.MapName!="CAOFICIO")return;
        let p=CaelumPlayer(players[0].mo);
        if(!p)return;
        p.CharacterCreationComplete=true;
        p.CreationWizardOpen=false;
        let hud=CaelumHUDOverlay(EventHandler.Find('CaelumHUDOverlay'));
        if(hud)hud.HUDFont=null;
        p.bInvisible=true;
        if(!eye)
        {
            eye=Actor.Spawn('TownStand',(0,-578,178),NO_REPLACE);
            DressAll();
            Focus(-1);
        }
        players[0].Camera=eye;
        if(spin)TurnAll(1);
    }
}
