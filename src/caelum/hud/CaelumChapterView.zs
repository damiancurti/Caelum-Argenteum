// La interfaz consulta los controles activos. Nunca guarda teclas físicas en la partida.
class CaelumChapterView : Object ui
{
    static String Key(String caption,String binding)
    {
        Array<int> keys;Bindings.GetAllKeysForCommand(keys,binding);
        return CaelumInputHints.Label(Text(caption),keys.Size()>0?CaelumInputHints.KeyName(keys[0]):Text("CA_INTRO_UNBOUND"));
    }

    static String LineKey(CaelumChapter c)
    {
        if(c.Step==CaelumChapterData.PRACTICE)return String.Format("CA_CH_LESSON_%d",c.Page);
        if(c.Step==CaelumChapterData.QUIZ)
            return String.Format("CA_CH_CONTROL_%d",c.Page);
        return String.Format("CA_CH_%d_%d",c.Step,c.Page);
    }

    static String Text(String key){return StringTable.Localize(key,false);}

    static String Objective(CaelumPlayer user)
    {
        let c=CaelumChapter.Read(user);
        if(c==null)return "";
        if(c.Step==CaelumChapterData.GUIDES && c.Page==0 && user.FindInventory("CaelumSilverKey")!=null)
            return Text("CA_CH_KEY");
        if(c.Step==CaelumChapterData.CITY && c.Returned)return Text("CA_CH_LANUS");
        if(c.Step==CaelumChapterData.MAZE && c.MinotaurKilled)return Text("CA_CH_MAZE_AFTER");
        return Text(LineKey(c));
    }

    static void Draw()
    {
        if(gamestate!=GS_LEVEL || Menu.GetCurrentMenu()!=null || consoleplayer<0 || automapactive)return;
        let user=CaelumExplorationNavigation.Subject();
        let view=CaelumLiveMenu.Journal();
        if(user==null || view==null || user.health<=0 || user.CreationWizardOpen)return;
        let c=CaelumChapter.Read(user);
        if(c==null || c.Completed || (c.Step==CaelumChapterData.OFFER && level.MapName!="CAPRE"))return;
        if(user.player!=null && user.player.ConversationNPC!=null && user.player.ConversationNPC.bInConversation)return;
        if(c.Step==CaelumChapterData.CITY && !c.Returned && level.MapName!="MAP03")return;
        // El objetivo sigue en el Diario. La cartela deja libre la vista al pelear.
        if(!c.Dialog() && !c.Returned && c.Step>=CaelumChapterData.GUIDES && c.Step<=CaelumChapterData.SIEGE
            && level.time>=c.HintUntil)return;
        if(user.SocialVisual!=null && user.SocialVisual.Portrait!=null)return;
        String title=Text(String.Format("CA_CH_HEAD_%d",c.Step));
        String hint="";
        if(c.Step==CaelumChapterData.QUIZ || c.Step==CaelumChapterData.PRACTICE)
        {
            title=title..String.Format("   %d / %d",c.Page+1,CaelumChapterData.QUESTIONS);
            if(c.Step==CaelumChapterData.PRACTICE)
            {
                hint=CaelumInputHints.Keys(CaelumChapterData.CommandFor(c.Page));
                if(hint==Text("CA_INTRO_UNBOUND"))hint=Text("CA_CH_UNBOUND");
            }
            else hint=Text("CA_CH_QUIZ");
        }
        else if(c.Dialog())
        {
            hint=Key("CA_CH_CONTINUE","+use");
            if(c.Step==CaelumChapterData.OFFER)
                hint=Key("CA_CH_SKIP","+use").."     "..Key("CA_CH_TRAIN","+attack");
            if(c.Step==CaelumChapterData.GUIDES && c.Page<=CaelumChapterData.DELEGATES)
                hint=hint.."    "..Key("CA_CH_MORE","+attack");
            if(c.Step==CaelumChapterData.VICTORY)
                hint=Key("CA_CH_GO","+use").."     "..Key("CA_CH_LATER","+attack");
        }
        else if(c.Step==CaelumChapterData.CITY && c.Returned)hint=Key("CA_CH_GO","+use");
        else if(c.Step==CaelumChapterData.RUINS)hint=CaelumInputHints.Keys("+use");
        let lines=view.SmallFont.BreakLines(Objective(user),434);
        int stride=max(12,view.SmallFont.GetHeight()+2);
        int height=26+stride*(lines.Count()+(hint!=""?1:0));
        int start=260-height;
        view.DrawPanel(88,start,464,height);
        view.DrawTextLine(view.SmallFont,Font.CR_GOLD,101,start+6,title);
        for(int i=0;i<lines.Count();i++)
            view.DrawTextLine(view.SmallFont,Font.CR_WHITE,101,start+9+stride*(1+i),lines.StringAt(i));
        if(hint!="")view.DrawTextLine(view.SmallFont,Font.CR_TAN,101,start+9+stride*(lines.Count()+1),hint);
    }

    static bool Input(InputEvent e)
    {
        if(menuactive!=0 || gamestate!=GS_LEVEL || automapactive || consoleplayer<0
            || e.Type!=InputEvent.Type_KeyDown || e.KeyScan==InputEvent.Key_Escape)return false;
        let user=CaelumPlayer(players[consoleplayer].mo);
        let c=CaelumChapter.Read(user);
        if(c==null || user.health<=0 || user.CreationWizardOpen)return false;
        String command=Bindings.GetBinding(e.KeyScan);
        bool exercise=c.Step==CaelumChapterData.QUIZ || c.Step==CaelumChapterData.PRACTICE;
        if(exercise)
        {
            String commandName=CaelumChapterData.CommandFor(c.Page);
            Array<int> bound;Bindings.GetAllKeysForCommand(bound,commandName);
            bool hit=command~==commandName;
            if(!hit && c.Step==CaelumChapterData.PRACTICE && bound.Size()>0)return false;
            if(command=="" && e.KeyScan!=InputEvent.Key_Enter)return false;
            if(bound.Size()==0 && e.KeyScan==InputEvent.Key_Enter && c.Step==CaelumChapterData.PRACTICE)hit=true;
            EventHandler.SendNetworkEvent("ca_chapter",c.Step,c.Page,hit?1:0);
            return c.Step==CaelumChapterData.QUIZ;
        }
        if(!c.Dialog())return false;
        bool primary=command~=="+use" || e.KeyScan==InputEvent.Key_Enter;
        bool other=command~=="+attack" && (c.Step==CaelumChapterData.OFFER || c.Step==CaelumChapterData.GUIDES
            || c.Step==CaelumChapterData.VICTORY);
        if(primary || other)EventHandler.SendNetworkEvent("ca_chapter",c.Step,c.Page,primary?1:2);
        return primary || other;
    }
}
