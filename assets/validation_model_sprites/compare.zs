version "4.10"

class AtelierVisitor : DoomPlayer { override void GiveDefaultInventory() {} }

class AtelierFigure : Actor
{
    Default { +NOBLOCKMAP +NOINTERACTION +NOGRAVITY }
    States { Spawn: TNT1 A -1; Stop; }
}

class AtelierReview : EventHandler
{
    Actor modelFigure, spriteFigure, headFigure;
    int selection, sample, ticks, rotation;
    bool paused;
    const TOTAL=@COUNT@;

    static clearscope String Title(int i) { static const String labels[]={@LABELS@}; return labels[i]; }
    static String ModelClass(int i){static const String labels[]={@CLASSES@};return labels[i];}
    static int First(int i){static const int data[]={@STARTS@};return data[i];}
    static int Count(int i){static const int data[]={@COUNTS@};return data[i];}
    static double SizeFor(int i){static const double data[]={@SCALES@};return data[i];}
    static String NativeKey(int i){static const String data[]={@NATIVE@};return data[i];}
    static String SpriteKey(int i){static const String data[]={@SPRITES@};return data[i];}
    void Change(int choice)
    {
        if(modelFigure)modelFigure.Destroy();
        if(spriteFigure)spriteFigure.Destroy();
        if(headFigure)headFigure.Destroy();
        selection=(choice+TOTAL)%TOTAL;sample=0;ticks=0;
        modelFigure=Actor.Spawn(ModelClass(selection),(-54,0,0),NO_REPLACE);
        spriteFigure=Actor.Spawn("AtelierFigure",(54,0,0),NO_REPLACE);
        headFigure=Actor.Spawn("AtelierFigure",(54,0,0),NO_REPLACE);
        if(!modelFigure || !spriteFigure || !headFigure)return;
        double scale=SizeFor(selection);
        modelFigure.Scale=(scale,scale);
        spriteFigure.Scale=modelFigure.Scale;headFigure.Scale=modelFigure.Scale;
        Pose();
        Console.Printf("ATELIER %d %s",selection,Title(selection));
    }
    void Pose()
    {
        if(!modelFigure || !spriteFigure || !headFigure)return;
        int idx=First(selection)+sample;
        String left=NativeKey(idx),right=SpriteKey(idx);
        modelFigure.sprite=modelFigure.GetSpriteIndex(left.Left(4));
        modelFigure.frame=left.CharCodeAt(4)-65;
        spriteFigure.sprite=spriteFigure.GetSpriteIndex(right.Left(4));
        spriteFigure.frame=right.CharCodeAt(4)-65;
        modelFigure.Angle=270+rotation*45;spriteFigure.Angle=modelFigure.Angle;
        headFigure.bInvisible=selection>=6;
        if(!headFigure.bInvisible)
        {
            int group;Vector3 center;
            [group,center]=CaelumPaintedPlayer.HeadPose(selection,sample);
            int race=selection<2?CaelumConstants.RACE_HUMAN:selection<4?CaelumConstants.RACE_CAELITH:CaelumConstants.RACE_GOBLIN;
            headFigure.sprite=CaelumAppearance.HeadSprite(race,selection%2,0,0,0,1);
            headFigure.frame=group;headFigure.Angle=spriteFigure.Angle;
            Vector2 f=headFigure.AngleToVector(headFigure.Angle),s=headFigure.AngleToVector(headFigure.Angle+90);
            Vector2 xy=(f*center.X+s*center.Y)*headFigure.Scale.X;
            headFigure.SetOrigin(spriteFigure.Pos+(xy.X,xy.Y,center.Z*headFigure.Scale.Y/1.2),false);
        }
    }
    override void WorldTick()
    {
        if(level.MapName!="ATELIER" || !players[0].mo)return;
        if(!modelFigure)
        {
            let viewer=players[0].mo;
            if(viewer){viewer.SetOrigin((0,-158,0),false);viewer.Angle=90;viewer.Pitch=0;viewer.bNOTARGET=true;}
            Change(0);
        }
        if(!paused && ++ticks>=7){ticks=0;sample=(sample+1)%Count(selection);Pose();}
    }
    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="ATELIER" || !modelFigure)return;
        if(e.Name=='atelier_next')Change(selection+e.Args[0]);
        else if(e.Name=='atelier_go')Change(Clamp(e.Args[0],0,TOTAL-1));
        else if(e.Name=='atelier_turn'){rotation=(rotation+e.Args[0]+8)%8;Pose();}
        else if(e.Name=='atelier_pause')paused=!paused;
        else if(e.Name=='atelier_pose'){paused=true;sample=(sample+Count(selection)+e.Args[0])%Count(selection);Pose();}
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(level.MapName!="ATELIER")return;
        String title=String.Format("%d / %d   %s",selection+1,TOTAL,Title(selection));
        Screen.DrawText(SmallFont,Font.CR_GOLD,320-SmallFont.StringWidth(title)/2,12,title,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        Screen.DrawText(SmallFont,Font.CR_WHITE,169,39,"MODELO 3D",DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        Screen.DrawText(SmallFont,Font.CR_WHITE,398,39,"SPRITE",DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        String help="AvPag/RePag: figura    R: girar    Espacio: pausa    Flechas: cuadro";
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(help)/2,338,help,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
