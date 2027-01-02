#include "caelum/dialogue/CaelumAuthoredRules.zs"
#include "caelum/dialogue/CaelumAuthoredData.zs"

// El servidor conserva claves estables; repetir sólo lee texto, sin responder
// de nuevo al nodo USDF ni ejecutar sus acciones, pagos o recompensas.
class CaelumDialogueHistory : StaticEventHandler
{
    ui bool SocialStopHeld;
    override bool InputProcess(InputEvent e)
    {return SocialKey(e.Type,e.KeyScan);}

    ui bool SocialKey(int eventType,int scan)
    {
        if(eventType==InputEvent.Type_KeyUp && CaelumInputHints.Matches(scan,"+user1"))
            SocialStopHeld=false;
        if(demoplayback || !(Menu.GetCurrentMenu() is "CaelumHistoryConversationMenu")
            || !CaelumInputHints.Matches(scan,"+user1"))return false;
        if(eventType==InputEvent.Type_KeyDown)
        {
            if(!SocialStopHeld)EventHandler.SendNetworkEvent("ca_social_stop");
            SocialStopHeld=true;return true;
        }
        return eventType==InputEvent.Type_KeyUp;
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=="ca_authored_check")
        {
            CaelumAuthoredRules.Attempt(CaelumPlayerAuthority.FromNetworkPlayer(e.Player,true),e.Args[0],e.Args[1],e.Args[2]);
            return;
        }
        if(e.Name=="ca_social_page" || e.Name=="ca_social_stop")
        {
            // El espíritu conserva Vida 0, pero puede confirmar páginas del Limbo.
            // La excepción no habilita conversaciones del cadáver en campaña.
            let user=CaelumPlayerAuthority.FromNetworkPlayer(e.Player,true);
            if(!CaelumSpirit.CanConverse(user))return;
            if(e.Name=="ca_social_page")CaelumSocialization.Capture(user,e.Args[0],e.Args[1]);
            else CaelumSocialization.StopInConversation(user);
            return;
        }
        if(e.Name!="ca_dialogue_seen" || e.Player<0 || e.Player>=MAXPLAYERS
            || !playeringame[e.Player] || e.Args[0]<0 || e.Args[0]>=CaelumDialogueHistoryData.COUNT)return;
        let user=CaelumPlayer(players[e.Player].mo);
        if(user==null || user.player.ConversationNPC==null || !user.HasActiveConversation())return;
        let r=user.GetPersistentCharacterState(true);
        String key=String.Format("%s",user.player.ConversationNPC.GetClassName()).."|"..CaelumDialogueHistoryData.Key(e.Args[0]);
        if(r.SeenDialogueKeys.Find(key)==r.SeenDialogueKeys.Size())r.SeenDialogueKeys.Push(key);
        r.DialogueHistoryRevision=CaelumDialogueHistoryData.REVISION;
    }
}

class CaelumHistoryConversationMenu : ConversationMenu
{
    bool SocialPageReady, SocialPageRequested;
    void SendSocialPageRequest(CaelumPlayer user)
    {
        // Al cargar, el menú puede restaurarse antes de validar la identidad.
        // Esperar esa admisión; cada página envía una sola solicitud válida.
        if(!CaelumPlayerAuthority.CanMutate(user)){SocialPageRequested=false;return;}
        if(!SocialPageReady && !SocialPageRequested && mCurNode!=null && CaelumSpirit.CanConverse(user))
        {
            SocialPageRequested=true;
            EventHandler.SendNetworkEvent("ca_social_page",mCurNode.ThisNodeNum,PageOffset);
        }
    }
    void RequestSocialPage()
    {
        let user=mPlayer==null?null:CaelumPlayer(mPlayer.mo);
        SocialPageReady=Replaying || (mCurNode!=null && CaelumSocialization.Ready(user,mCurNode.ThisNodeNum,PageOffset));
        SocialPageRequested=false;SendSocialPageRequest(user);
    }
    void SocialGesture(String key)
    {
        if(demoplayback || key=="")return;
        if(key.Left(1)=="$")key=key.Mid(1);
        int cue=CaelumAuthoredData.Gesture(AuthoredPage>0?-AuthoredPage:mCurNode.ThisNodeNum);
        if(cue<0)cue=CaelumDailyRules.Infer(StringTable.Localize(key,false));
        EventHandler.SendNetworkEvent("ca_gesture",cue,mCurNode.ThisNodeNum);
    }
    override int Init(StrifeDialogueNode node,PlayerInfo player,int activereply)
    {
        AuthoredWaiting=0;AuthoredPage=0;AuthoredReading="";Replaying=false;PageOffset=0;
        int result=Super.Init(node,player,activereply);
        RequestSocialPage();if(mCurNode!=null)SocialGesture(mCurNode.Dialogue);return result;
    }
    void UpdateSocialPage()
    {
        let user=mPlayer==null?null:CaelumPlayer(mPlayer.mo);
        if(!SocialPageReady && mCurNode!=null && CaelumSocialization.Ready(user,mCurNode.ThisNodeNum,PageOffset))
        {SocialPageReady=true;RestorePage();}
        else if(!SocialPageReady)SendSocialPageRequest(user);
        if(AuthoredWaiting>0 && CaelumAuthoredRules.Find(user,AuthoredWaiting-1)!=null)
        {
            int pending=AuthoredWaiting-1;AuthoredWaiting=0;FollowBranch(pending);
        }
    }
    override void Ticker(){UpdateSocialPage();Super.Ticker();}
    override bool DrawBackdrop()
    {
        bool dim=Super.DrawBackdrop();
        let setting=CVar.GetCVar("ca_conversation_contrast",players[consoleplayer]);
        if(setting!=null && setting.GetBool())Screen.Dim(0x080706,.93,0,0,Screen.GetWidth(),Screen.GetHeight());
        return dim;
    }
    override void Drawer(){if(SocialPageReady)Super.Drawer();}
    override void FormatSpeakerMessage()
    {
        String text=CaelumInputHints.Resolve(StringTable.Localize(mCurNode.Dialogue));
        if(text=="")text=".";
        mDialogueLines=displayFont.BreakLines(text,SpeechWidth);
    }
    bool ReplyHeld;
    int ArmedReply, ArmedPage, ReplyRevision;
    override bool MouseEvent(int type,int x,int y)
    {
        if(demoplayback)return false;
        Super.MouseEvent(MOUSE_Move,x,y);
        if(type==MOUSE_Click && !ReplyHeld)
        {ReplyHeld=true;ArmedReply=SelectedNativeReply();ArmedPage=ReplyRevision;}
        else if(type==MOUSE_Release)
        {
            bool activate=ReplyHeld && ArmedReply!=-1 && ArmedReply==SelectedNativeReply() && ArmedPage==ReplyRevision;
            ReplyHeld=false;
            if(activate)return MenuEvent(MKEY_Enter,true);
        }
        return true;
    }
    override void OnReturn(){ReplyHeld=false;}
    Array<int> ReplyMap;
    bool Replaying;
    int PageOffset, NextOffset;
    // Números negativos reservados al menú; nunca llegan a SendConversationReply.
    const REPEAT = -10;
    const MORE = -11;
    const HISTORY_BACK = -12;
    const ARCHIVE_ITEM = 10000;
    const CONTENT_LINES = 5;

    CaelumPersistentCharacterState History()
    {
        let user=mPlayer==null?null:mPlayer.mo;
        return user==null?null:CaelumPersistentCharacterState(user.FindInventory("CaelumPersistentCharacterState"));
    }

    String SpeakerKey()
    { return mPlayer==null || mPlayer.ConversationNPC==null?"":String.Format("%s",mPlayer.ConversationNPC.GetClassName()); }

    bool Seen(int id)
    {
        let r=History();
        return id>=0 && r!=null && r.SeenDialogueKeys.Find(SpeakerKey().."|"..CaelumDialogueHistoryData.Key(id))<r.SeenDialogueKeys.Size();
    }

    bool HasHistory()
    {
        for(int i=0;i<CaelumDialogueHistoryData.COUNT;i++)if(Seen(i))return true;
        return false;
    }

    int SelectedNativeReply()
    { return mSelection<0 || mSelection>=ReplyMap.Size()?-1:ReplyMap[mSelection]; }

    String ReplyLabel(String text)
    {return CaelumInputHints.Label(CaelumInputHints.Resolve(text),mResponses.Size()<10?String.Format("%d",(mResponses.Size()+1)%10):CaelumInputHints.KeyName(InputEvent.Key_Enter));}

    void AppendReply(String text,int nativeIndex)
    {
        let lines=displayFont.BreakLines(ReplyLabel(text),ReplyWidth);
        mResponses.Push(mResponseLines.Size());ReplyMap.Push(nativeIndex);
        for(int i=0;i<lines.Count();i++)mResponseLines.Push(lines.StringAt(i));
        lines.Destroy();
    }

    // Índices propios negativos. Nunca se envían al motor como elecciones USDF.
    const AUTHORED = -20;
    int AuthoredPage,AuthoredWaiting,AuthoredOffset;
    String AuthoredReading;

    CaelumPlayer Reader()
    { return mPlayer==null?null:CaelumPlayer(mPlayer.mo); }

    void ReturnFromBranch()
    {
        AuthoredPage=0;AuthoredReading="";Replaying=false;PageOffset=0;
        RestorePage();SocialGesture(mCurNode.Dialogue);
    }

    void DrawBranch()
    {
        ReplyHeld=false;ReplyRevision++;
        mResponses.Clear();mResponseLines.Clear();ReplyMap.Clear();
        mShowGold=false;mSelection=0;NextOffset=0;
        String text=StringTable.Localize(CaelumAuthoredData.Line(AuthoredPage),false);
        if(AuthoredReading!="")text=StringTable.Localize(AuthoredReading,false).."\n\n"..text;
        mDialogueLines=displayFont.BreakLines(text,SpeechWidth);
        int start=CaelumAuthoredData.First(AuthoredPage),eligible=0;
        int limit=start+CaelumAuthoredData.Count(AuthoredPage);
        for(int i=start;i<limit;i++)
        {
            if(!CaelumAuthoredData.Visible(i,Reader()))continue;
            if(eligible++<PageOffset)continue;
            String label=CaelumAuthoredRules.Caption(i,Reader(),StringTable.Localize(CaelumAuthoredData.Label(i),false));
            let lines=displayFont.BreakLines(ReplyLabel(label),ReplyWidth);
            int count=lines.Count();lines.Destroy();
            if(mResponses.Size()>0 && mResponseLines.Size()+count>CONTENT_LINES)
            {NextOffset=eligible-1;break;}
            AppendReply(label,AUTHORED-i);
        }
        if(NextOffset>0 || PageOffset>0)AppendReply(StringTable.Localize("CA_DIALOGUE_MORE",false),MORE);
        AppendReply(StringTable.Localize("CA_DIALOGUE_RETURN",false),HISTORY_BACK);
        mYpos=Min(140,192-int(mResponseLines.Size())*ReplyLineHeight);
    }

    void FollowBranch(int option)
    {
        let user=Reader();
        if(!CaelumAuthoredData.Visible(option,user))
        {
            PageOffset=0;
            if(AuthoredPage>0)DrawBranch();else RestorePage();
            return;
        }
        if(AuthoredPage==0)AuthoredOffset=PageOffset;
        let attempt=CaelumAuthoredRules.Find(user,option);
        if(attempt==null && CaelumAuthoredData.Stamp(option)!="")
        {
            AuthoredWaiting=option+1;
            EventHandler.SendNetworkEvent("ca_authored_check",option,mCurNode.ThisNodeNum,AuthoredOffset);
            return;
        }
        bool passed=attempt!=null?attempt.Roll<=attempt.Chance:CaelumAuthoredData.Passes(option,user);
        int target=passed?CaelumAuthoredData.Success(option):CaelumAuthoredData.Failure(option);
        if(target<0){SendConversationReply(-1,0);Close();return;}
        if(target==0){ReturnFromBranch();return;}
        AuthoredReading=CaelumAuthoredData.Truth(option);
        if(!passed && AuthoredReading!="")AuthoredReading="CA_TC2_UNCLEAR";
        // La conversación nativa conserva el nodo, el estado de misión y la despedida.
        Replaying=true;AuthoredPage=target;PageOffset=0;
        SocialGesture(CaelumAuthoredData.Line(target));
        DrawBranch();
    }

    override int FormatReplies(int activereply)
    {
        ReplyHeld=false;ReplyRevision++;
        mResponses.Clear();mResponseLines.Clear();ReplyMap.Clear();
        mShowGold=false;mSelection=0;NextOffset=0;
        int eligible=0,index=0;
        for(let reply=mCurNode.Children;reply!=null;reply=reply.Next)
        {
            int original=index++;
            int extraReply=CaelumAuthoredData.Root(reply.Reply);
            if(Replaying || (extraReply>=0 && !CaelumAuthoredData.Visible(extraReply,Reader())) || reply.ShouldSkipReply(mPlayer)
                || Seen(CaelumDialogueHistoryData.Find(mCurNode.Dialogue,reply.Reply)))continue;
            if(eligible++<PageOffset)continue;
            String text=StringTable.Localize(reply.Reply);
            if(extraReply>=0)text=CaelumAuthoredRules.Caption(extraReply,Reader(),text);
            if(reply.NeedsGold)
            {
                mShowGold=true;text.AppendFormat(" %s",StringTable.Localize("$TXT_TRADE"));
                text.Replace("%u",String.Format("%u",reply.PrintAmount));
            }
            let lines=displayFont.BreakLines(ReplyLabel(text),ReplyWidth);
            int count=lines.Count();lines.Destroy();
            if(mResponses.Size()>0 && mResponseLines.Size()+count>CONTENT_LINES)
            {NextOffset=eligible-1;break;}
            AppendReply(text,extraReply>=0?AUTHORED-extraReply:original);
            if(original==activereply)mSelection=mResponses.Size()-1;
        }
        if(Replaying)
        {
            for(int id=0;id<CaelumDialogueHistoryData.COUNT;id++)
            {
                if(!Seen(id))continue;
                if(eligible++<PageOffset)continue;
                String text=StringTable.Localize(CaelumDialogueHistoryData.Reply(id));
                let lines=displayFont.BreakLines(ReplyLabel(text),ReplyWidth);
                int count=lines.Count();lines.Destroy();
                if(mResponses.Size()>0 && mResponseLines.Size()+count>CONTENT_LINES)
                {NextOffset=eligible-1;break;}
                AppendReply(text,ARCHIVE_ITEM+id);
            }
        }
        if(NextOffset>0 || PageOffset>0)AppendReply(StringTable.Localize("CA_DIALOGUE_MORE",false),MORE);
        if(Replaying)AppendReply(StringTable.Localize("CA_DIALOGUE_RETURN",false),HISTORY_BACK);
        else
        {
            // El índice de despedida nativo es el total de hijos, no el total visible.
            index=0;for(let r=mCurNode.Children;r!=null;r=r.Next)index++;
            String bye=StringTable.Localize(mCurNode.Goodbye);
            if(bye.Length()==0)bye=StringTable.Localize("CA_DLG_M01_SOCIAL_LEAVE",false);
            AppendReply(bye,index);
            if(HasHistory())AppendReply(StringTable.Localize("CA_DIALOGUE_REPEAT",false),REPEAT);
        }
        mYpos=Min(140,192-int(mResponseLines.Size())*ReplyLineHeight);
        return mYpos;
    }

    void RestorePage()
    {
        RequestSocialPage();
        FormatSpeakerMessage();FormatReplies(-1);
    }

    override bool MenuEvent(int key,bool fromcontroller)
    {
        ReplyHeld=false;
        if(key==MKEY_Enter && (!SocialPageReady || AuthoredWaiting>0))return true;
        if(key==MKEY_Back)AuthoredWaiting=0;
        if(demoplayback)return Super.MenuEvent(key,fromcontroller);
        if(key==MKEY_Back && AuthoredPage>0){ReturnFromBranch();return true;}
        if(key==MKEY_Back && Replaying)
        {Replaying=false;PageOffset=0;RestorePage();return true;}
        if(key==MKEY_Back)
        {SendConversationReply(-1,0);Close();return true;}
        if(key!=MKEY_Enter)return Super.MenuEvent(key,fromcontroller);
        int selected=SelectedNativeReply();
        if(selected==-1)return true;
        if(selected<=AUTHORED)
        {
            EventHandler.SendNetworkEvent("ca_reply_pose",CaelumGestures.G_TALK);
            FollowBranch(AUTHORED-selected);return true;
        }
        if(AuthoredPage>0)
        {
            if(selected==MORE){PageOffset=NextOffset;DrawBranch();}
            else if(selected==HISTORY_BACK)ReturnFromBranch();
            return true;
        }
        if(selected==REPEAT){Replaying=true;PageOffset=0;RestorePage();return true;}
        if(selected==HISTORY_BACK){Replaying=false;PageOffset=0;RestorePage();return true;}
        if(selected==MORE){PageOffset=NextOffset;RestorePage();return true;}
        if(selected>=ARCHIVE_ITEM)
        {
            String text=StringTable.Localize(CaelumDialogueHistoryData.Answer(selected-ARCHIVE_ITEM));
            let user=mPlayer==null?null:CaelumPlayer(mPlayer.mo);
            if(user!=null)text.Replace("%DEFENSE%",StringTable.Localize(CaelumJournalOverlay.GetRuloDefenseKey(user),false));
            mDialogueLines=displayFont.BreakLines(CaelumInputHints.Resolve(text),SpeechWidth);
            return true;
        }
        let reply=mCurNode.Children;
        for(int i=0;i<selected && reply!=null;i++)reply=reply.Next;
        if(reply!=null)
        {
            String words=reply.Reply;
            if(words.Left(1)=="$")words=StringTable.Localize(words.Mid(1),false);
            EventHandler.SendNetworkEvent("ca_reply_pose",CaelumDailyRules.Infer(words));
            int id=CaelumDialogueHistoryData.Find(mCurNode.Dialogue,reply.Reply);
            if(id>=0)EventHandler.SendNetworkEvent("ca_dialogue_seen",id);
        }
        SendConversationReply(mCurNode.ThisNodeNum,selected);Close();return true;
    }
}

#include "caelum/dialogue/CaelumSocialLife.zs"
