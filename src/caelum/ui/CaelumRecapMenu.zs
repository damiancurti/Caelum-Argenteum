class CaelumRecapMenu : CaelumFolio
{
    int Leaf,First;
    Array<String> Lines;
    static String L(String key){return StringTable.Localize("CA_RECAP_"..key,false);}
    static String Location(){return L("TITLE").."   ·   "..level.LevelName;}
    static String Reserves(CaelumPlayer user)
    {return String.Format(L("RES"),user.health,user.CurrentHunger,user.CurrentThirst,user.CurrentSleep);}
    static String Objective(CaelumPlayer user)
    {
        let record=CaelumChartRoute.Record(user);
        if(record!=null)
        {
            for(int pass=0;pass<2;pass++)
                for(int q=0;q<CaelumConstants.QUEST_DEFINED_COUNT;q++)
                {
                    if(record.QuestState[q]!=CaelumConstants.QUEST_STATE_ACTIVE || (pass==0 && !record.QuestTracked[q]))continue;
                    String tip=CaelumQuestTrackingView.Objective(user,q);
                    return StringTable.Localize(CaelumQuestCatalogue.TitleKey(q),false)..(tip==""?"":"   ·   "..tip);
                }
        }
        return L("REST");
    }
    void WriteLine(String message)
    {
        let parts=Font.GetFont("CaelumSmall").BreakLines(message,276);
        for(int i=0;i<parts.Count();i++)Lines.Push(parts.StringAt(i));
        parts.Destroy();
    }
    void RefreshPage()
    {
        Lines.Clear();First=0;
        if(Leaf==0)
        {
            WriteLine(level.LevelName);
            WriteLine(Objective(Reader));WriteLine(Reserves(Reader));WriteLine(L("GUIDE"));
        }
        if(Leaf==1)
        {
            WriteLine(StringTable.Localize("CA_INTRO_AWAKENING",false));
            WriteLine(StringTable.Localize("CA_INTRO_SURVIVAL",false));
        }
        if(Leaf==2)
        {
            WriteLine(String.Format(StringTable.Localize("CA_INTRO_MOVEMENT",false),
                CaelumInputHints.Keys("+forward"),CaelumInputHints.Keys("+back"),CaelumInputHints.Keys("+moveleft"),
                CaelumInputHints.Keys("+moveright"),CaelumInputHints.Keys("+jump"),CaelumInputHints.Keys("+speed"),CaelumInputHints.Keys("+use")));
            WriteLine(String.Format(StringTable.Localize("CA_INTRO_TOOLS",false),
                CaelumInputHints.Keys("+attack"),CaelumInputHints.Keys("+altattack"),CaelumInputHints.Keys("+reload"),
                CaelumInputHints.Keys("+zoom"),CaelumInputHints.Keys("ca_journal_toggle"),CaelumInputHints.Keys("ca_time_skip")));
        }
    }
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);if(Reader!=null)RefreshPage();
    }
    override bool MenuEvent(int key,bool controller)
    {
        if(key==MKEY_Back){Close();return true;}
        if(key==MKEY_Enter || key==MKEY_Left || key==MKEY_Right)
        {Leaf=(Leaf+(key==MKEY_Left?2:1))%3;RefreshPage();return true;}
        if(key==MKEY_Up || key==MKEY_Down)First=Clamp(First+(key==MKEY_Up?-1:1),0,Max(0,int(Lines.Size())-11));
        return true;
    }
    override void Drawer()
    {
        Paper(L(Leaf==0?"TITLE":"TIPS"),(Leaf+1).." / 3");
        let tex=TexMan.CheckForTexture(CaelumNarrativeArtwork.IMAGE);
        if(tex.IsValid())
        {
            let dims=TexMan.GetScaledSize(tex);double s=Min(487./dims.X,381./dims.Y);
            Art(326-dims.X*s/2,352-dims.Y*s/2,dims.X*s,dims.Y*s,CaelumNarrativeArtwork.IMAGE);
        }
        for(int k=First;k<Lines.Size() && k<First+11;k++)
            Ink(606,157+(k-First)*37,570,Lines[k],k==0?Font.CR_GOLD:Font.CR_WHITE);
        Ink(89,609,820,L("MORE"),Font.CR_TAN);
        if(Lines.Size()>11)Ink(1075,609,114,(First+1).." / "..Lines.Size());
    }
}
