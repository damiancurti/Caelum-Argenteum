// El menú sólo elige el gesto. Las condiciones se comprueban en el jugador.
class CaelumSocialMenu : ListMenu
{
    int Focus;
    static String L(String key){return StringTable.Localize(key,false);}
    static CaelumPlayer User()
    {
        if(gamestate!=GS_LEVEL || consoleplayer<0)return null;
        return CaelumPlayer(players[consoleplayer].mo);
    }
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);DontDim=true;DontBlur=true;
        Focus=CaelumGestures.G_WAVE;
    }
    override bool MenuEvent(int key,bool fromcontroller)
    {
        if(key==MKEY_Back){Close();return true;}
        int count=CaelumGestures.Count;
        if(key==MKEY_Up)Focus=(Focus+count-1)%count;
        if(key==MKEY_Down)Focus=(Focus+1)%count;
        if(key==MKEY_Left || key==MKEY_Right)Focus=(Focus+count/2)%count;
        if(key==MKEY_Enter && User()!=null && !demoplayback)
        {
            EventHandler.SendNetworkEvent("ca_pose",Focus);
            mParentMenu=null;Close();
        }
        return true;
    }
    override void Drawer()
    {
        Screen.Dim(0x080E12,0.92,0,0,Screen.GetWidth(),Screen.GetHeight());
        CaelumTrucoMenu.Text(42,32,L("CA_PS_TITLE"),Font.CR_GOLD);
        if(User()==null){CaelumTrucoMenu.Text(42,87,L("CA_PS_LOAD"));return;}
        int rows=CaelumGestures.Count/2;
        for(int i=0;i<CaelumGestures.Count;i++)
        {
            double x=i<rows?42:414;
            double y=83+(i%rows)*31;
            String caption=L(String.Format("CA_PS_%d",i));
            CaelumTrucoMenu.Text(x,y,(i==Focus?"> ":"  ")..caption,i==Focus?Font.CR_GOLD:Font.CR_WHITE);
        }
        if(Focus==CaelumGestures.G_SLAM || Focus==CaelumGestures.G_SMOKE)
            CaelumTrucoMenu.Text(42,505,L(Focus==CaelumGestures.G_SLAM?"CA_PS_TABLE":"CA_PS_NEED_PIPE"),Font.CR_TAN);
        CaelumTrucoMenu.Wrap(42,550,716,L("CA_PS_HELP"));
    }
}
