// Hoja de consulta común, con medidas independientes de la resolución.
class CaelumFolio : ListMenu
{
    CaelumPlayer Reader;
    String OriginMap;
    double Zoom,MarginX,MarginY;
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);DontDim=true;DontBlur=true;
        Reader=CaelumExplorationNavigation.Subject();OriginMap=level.MapName;
    }
    override void Ticker()
    {
        if(gamestate!=GS_LEVEL || level.MapName!=OriginMap || Reader==null || Reader.health<=0
           || CaelumExplorationNavigation.Subject()!=Reader){Close();return;}
    }
    void Box(double x,double y,double w,double h,int tint,double opacity=1)
    {
        Screen.Dim(tint,opacity,int(MarginX+x*Zoom),int(MarginY+y*Zoom),int(w*Zoom),int(h*Zoom));
    }
    void Ink(double x,double y,double w,String words,int shade=Font.CR_WHITE,double size=2)
    {
        let face=Font.GetFont("CaelumSmall");
        double scale=Zoom*Min(size,w/Max(1,face.StringWidth(words)));
        Screen.DrawText(face,shade,MarginX+x*Zoom,MarginY+y*Zoom,words,DTA_SCALEX,scale,DTA_SCALEY,scale);
    }
    void Art(double x,double y,double w,double h,String path)
    {
        let tex=TexMan.CheckForTexture(path,TexMan.Type_Any);
        if(tex.IsValid())Screen.DrawTexture(tex,true,MarginX+x*Zoom,MarginY+y*Zoom,DTA_DESTWIDTHF,w*Zoom,DTA_DESTHEIGHTF,h*Zoom);
    }
    void Paper(String heading,String note)
    {
        Zoom=Min(Screen.GetWidth()/1280.,Screen.GetHeight()/720.);
        MarginX=(Screen.GetWidth()-1280*Zoom)*.5;MarginY=(Screen.GetHeight()-720*Zoom)*.5;
        Screen.Dim(0x100c08,.93,0,0,Screen.GetWidth(),Screen.GetHeight());
        Box(35,34,1210,652,0xb38c56);Box(37,36,1206,648,0x231c15);
        Box(47,46,1186,628,0x66492d);Box(48,47,1184,626,0x191612);
        Box(70,124,1140,2,0x966f45);Box(70,582,1140,2,0x966f45);
        Ink(77,68,715,heading,Font.CR_GOLD,3.5);Ink(805,81,390,note,Font.CR_TAN);
    }
}
