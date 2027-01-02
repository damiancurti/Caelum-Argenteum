// Sólo se consultan hechos del personaje local. Las partidas anteriores no reciben recuerdos inventados.
class CaelumFormerAppearance : Object play
{
    int Race,Sex,BeastForm,SkinTone,Face,HairStyle,HairColor,FaceDetail,Day;
    static void Keep(CaelumPlayer user,CaelumCharacterProfile profile)
    {
        let r=CaelumChartRoute.Record(user);if(r==null)return;
        let clock=CaelumWorldClock(user.FindInventory("CaelumWorldClock"));
        CaelumFormerAppearance old=new("CaelumFormerAppearance");
        old.Race=profile.Race;old.Sex=profile.Sex;old.BeastForm=profile.BeastForm;
        old.SkinTone=profile.SkinTone;old.Face=profile.Face;
        old.HairStyle=profile.HairStyle;old.HairColor=profile.HairColor;old.FaceDetail=profile.FaceDetail;
        old.Day=clock!=null?clock.CompletedDays:-1;
        r.FormerLooks.Push(old);
        if(r.ChronicleRevision<1)r.ChronicleRevision=1;
    }
}

class CaelumLifeMenu : CaelumFolio
{
    CaelumCharacterPreview Portrait;
    Array<String> Notes;
    int Chapter,StartLine,Pressed;
    CaelumCharacterPreview Earlier;
    const CHAPTERS=8;
    const PAGE=9;
    static String L(String key){return StringTable.Localize("CA_LIFE_"..key,false);}
    static String T(String key){return StringTable.Localize(key,false);}
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);Pressed=-1;
        Portrait=new("CaelumCharacterPreview");
        if(Reader==null)return;
        let profile=Reader.CharacterProfile;
        if(profile!=null)
        {
            Portrait.Race=profile.Race;Portrait.Sex=profile.Sex;Portrait.BeastForm=profile.BeastForm;
            Portrait.SkinTone=profile.SkinTone;Portrait.Face=profile.Face;
            Portrait.HairStyle=profile.HairStyle;Portrait.HairColor=profile.HairColor;Portrait.FaceDetail=profile.FaceDetail;
            Portrait.Gloved=Reader.AppearanceHasGloves;Portrait.ActorHeight=Reader.Height;
        }
        ReadChapter(0);
    }
    void AddNote(String msg)
    {
        if(msg=="")return;
        let lines=Font.GetFont("CaelumSmall").BreakLines(msg,281);
        for(int i=0;i<lines.Count();i++)Notes.Push(lines.StringAt(i));
    }
    void ReadChapter(int next)
    {
        Chapter=(next+CHAPTERS)%CHAPTERS;Notes.Clear();StartLine=0;Pressed=-1;
        let r=CaelumChartRoute.Record(Reader);if(r==null)return;
        let journal=CaelumLiveMenu.Journal();
        if(Chapter==0)
        {
            let clock=CaelumWorldClock(Reader.FindInventory('CaelumWorldClock'));
            if(clock!=null)AddNote(L("TODAY").."   ·   "..clock.CompletedDays);
            int discovered=0;
            for(int i=0;i<CaelumAtlasData.COUNT;i++)if(r.ChartVisits[i])discovered++;
            AddNote(L("REGISTER").."   ·   "..discovered);
            AddNote(L("OWN").."   ·   "..Reader.health);
            AddNote(T("CA_HUD_HUNGER")..String.Format("   ·   %.1f",Reader.CurrentHunger));
            AddNote(T("CA_HUD_THIRST")..String.Format("   ·   %.1f",Reader.CurrentThirst));
            AddNote(T("CA_HUD_SLEEP")..String.Format("   ·   %.1f",Reader.CurrentSleep));
            AddNote(L("TITLE2").."   ·   "..Reader.TarotOwnedCountSnapshot);
            if(Reader.CharacterProfile!=null)AddNote(L("CHANGES").."   ·   "..Reader.CharacterProfile.AppearanceEditSerial);
        }
        if(Chapter==1)
        {
            for(int i=1;i<=CaelumAtlasData.COUNT;i++)
                if(r.ChartVisits[i-1])AddNote(CaelumChartData.Region(i).."   ·   "..CaelumChartData.Title(i));
            for(int k=0;k<r.KnownPois.Size();k++)
                if(r.KnownPois[k]!=null)AddNote(T(r.KnownPois[k].NameKey));
        }
        if(Chapter==2)
        {
            if(r.MainM00Flag[CaelumConstants.MAIN_M00_FLAG_PALOMO_MET])AddNote(T("CA_PALOMO_NAME"));
            if(r.MainM00ResidentMet[CaelumConstants.MAIN_M00_RESIDENT_RULO])AddNote(T("CA_RULO_NAME"));
            if(r.MainM00ResidentMet[CaelumConstants.MAIN_M00_RESIDENT_RONNIE])AddNote(T("CA_RONNIE_NAME"));
            if(r.MainM00ResidentMet[CaelumConstants.MAIN_M00_RESIDENT_CAELLA])AddNote(T("CA_CAELLA_NAME"));
            Array<String> known;
            for(int k=0;k<r.SeenDialogueKeys.Size();k++)
            {
                String history=r.SeenDialogueKeys[k];int bar=history.IndexOf("|");
                if(bar<=0)continue;
                Class<Actor> who=history.Left(bar);
                if(who==null)continue;
                String speaker=GetDefaultByType(who).GetTag("");
                if(speaker!="" && known.Find(speaker)==known.Size() && Notes.Find(speaker)==Notes.Size())
                {AddNote(speaker);known.Push(speaker);}
            }
        }
        if(Chapter==3)
        {
            for(int q=0;q<CaelumConstants.QUEST_DEFINED_COUNT;q++)
            {
                if(r.QuestState[q]==CaelumConstants.QUEST_STATE_UNDISCOVERED)continue;
                AddNote(T(CaelumQuestCatalogue.TitleKey(q)).."   ·   "..T(journal.GetQuestStateKey(r.QuestState[q])));
                if(r.QuestRewardClaimed[q])AddNote(L("REWARD"));
            }
        }
        if(Chapter==4)
        {
            let battle=CaelumBattleConsequences.View(Reader);
            if(battle!=null && battle.Observed && CaelumChartRoute.Known(Reader,CaelumChartRoute.Here("CABARRAS")))
                AddNote(L("SIEGE").."   ·   "..L(battle.Recovered?"FREE":battle.Won?"WIN":battle.Defeated?"LOSE":"RUN"));
            if(r.ChronicleDeaths.Size()>0)AddNote(L("LOSS"));
            for(int h=0;h<r.ChronicleDeaths.Size() && h<r.ChronicleCounts.Size();h++)
            {
                let who=r.ChronicleDeaths[h];if(who==null)continue;
                AddNote(GetDefaultByType(who).GetTag(L("UNNAMED")).."   ×   "..r.ChronicleCounts[h]);
            }
        }
        if(Chapter==5)
        {
            for(int f=0;f<CaelumConstants.FACTION_COUNT;f++)
            {
                if(!r.FactionMember[f] && r.FactionReputation[f]==0)continue;
                AddNote(T(journal.GetFactionNameKey(f)).."   ·   "..r.FactionReputation[f]..(r.FactionMember[f]?"   ·   "..L("MEMBER"):""));
            }
            if(r.TrucazoReputation!=0)AddNote("Trucazo   ·   "..r.TrucazoReputation);
        }
        if(Chapter==6)
        {
            for(int k=int(r.SeenDialogueKeys.Size())-1;k>=0;k--)
            {
                String history=r.SeenDialogueKeys[k];
                int bar=history.IndexOf("|");if(bar<0)continue;
                for(int n=0;n<CaelumDialogueHistoryData.COUNT;n++)
                {
                    if(history.Mid(bar+1)!=CaelumDialogueHistoryData.Key(n))continue;
                    AddNote(">  "..StringTable.Localize(CaelumDialogueHistoryData.Reply(n)));
                    String words=StringTable.Localize(CaelumDialogueHistoryData.Answer(n));
                    words.Replace("%DEFENSE%",T(CaelumJournalOverlay.GetRuloDefenseKey(Reader)));
                    AddNote(words);break;
                }
            }
        }
        if(Chapter==7)
        {
            for(int k=int(r.FormerLooks.Size())-1;k>=0;k--)
            {
                let old=r.FormerLooks[k];
                Notes.Push(L("FILE").." "..(k+1)..(old.Day<0?"":"   ·   "..L("TODAY").."  "..old.Day));
            }
        }
        if(Notes.Size()==0)Notes.Push(L("NONE"));
    }
    override bool MenuEvent(int key,bool controller)
    {
        if(key==MKEY_Back){Close();return true;}
        if(key==MKEY_Left || key==MKEY_Right || key==MKEY_Enter)ReadChapter(Chapter+(key==MKEY_Left?-1:1));
        int step=key==MKEY_Up?-1:key==MKEY_Down?1:key==MKEY_PageUp?-PAGE:key==MKEY_PageDown?PAGE:0;
        StartLine=Clamp(StartLine+step,0,Max(0,int(Notes.Size())-(Chapter==7?1:PAGE)));return true;
    }
    override bool OnUIEvent(UIEvent e)
    {
        if(e.Type==UIEvent.Type_WheelUp || e.Type==UIEvent.Type_WheelDown)
            return MenuEvent(e.Type==UIEvent.Type_WheelUp?MKEY_Up:MKEY_Down,false);
        return Super.OnUIEvent(e);
    }
    override bool MouseEvent(int type,int x,int y)
    {
        if(Zoom<=0)return true;
        double u=(x-MarginX)/Zoom,v=(y-MarginY)/Zoom;
        int hit=v>591 && v<659 && u>70 && u<1210?(u<307?-2:u>961?2:0):0;
        if(type==MOUSE_Click)Pressed=hit;
        if(type==MOUSE_Release && hit!=0 && Pressed==hit){ReadChapter(Chapter+hit/2);Pressed=0;}
        return true;
    }
    override void Drawer()
    {
        if(Reader==null || Portrait==null)return;
        Paper(L("TITLE"),L("FILE").."    "..(Chapter+1).." / "..CHAPTERS);
        Box(80,151,458,401,0x36271b);Box(85,156,448,391,0x221a14);
        double p=600./Screen.GetHeight();
        let shown=Portrait;
        let r=CaelumChartRoute.Record(Reader);
        if(Chapter==7 && r!=null && r.FormerLooks.Size()>StartLine)
        {
            let old=r.FormerLooks[int(r.FormerLooks.Size())-1-StartLine];
            if(Earlier==null)Earlier=new("CaelumCharacterPreview");
            Earlier.Race=old.Race;Earlier.Sex=old.Sex;Earlier.BeastForm=old.BeastForm;
            Earlier.SkinTone=old.SkinTone;Earlier.Face=old.Face;
            Earlier.HairStyle=old.HairStyle;Earlier.HairColor=old.HairColor;Earlier.FaceDetail=old.FaceDetail;
            shown=Earlier;
        }
        shown.Draw((MarginX+92*Zoom)*p,434*Zoom*p,(MarginY+505*Zoom)*p,3.7*Zoom*p);
        Ink(588,157,534,L("CH"..Chapter),Font.CR_GOLD,2.65);
        Ink(1125,165,88,(Notes.Size()>PAGE || Chapter==7?(StartLine+1).."/"..Notes.Size():""),Font.CR_TAN,1.45);
        Box(590,209,595,1,0x8b683f);
        for(int j=StartLine;j<Notes.Size() && j<StartLine+(Chapter==7?1:PAGE);j++)
            Ink(590,229+(j-StartLine)*37,588,Notes[j],j%2==0?Font.CR_WHITE:Font.CR_TAN,2);
        Ink(91,611,204,"<  "..L("CH"..((Chapter+CHAPTERS-1)%CHAPTERS)),Font.CR_GOLD);
        Ink(356,611,570,L("MARGIN"),Font.CR_TAN);
        Ink(965,611,230,L("CH"..((Chapter+1)%CHAPTERS)).."  >",Font.CR_GOLD);
    }
}
