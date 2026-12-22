// Los favoritos guardan referencias a objetos concretos. No se comparten por clase ni entre jugadores.
class CaelumLedgerItem : Object play
{
    Inventory Entry;
    Name ArtClass;
    int Kind,SubType,Slot,Tier,SizeCode,Essence,Category,Number,Units;
    double Weight,Current,Maximum;
    bool Equipped;
    static clearscope bool IsMarked(CaelumPlayer user,Inventory item)
    {
        if(user==null || item==null || item.Owner!=user)return false;
        return user.FavoriteItems.Find(item)<user.FavoriteItems.Size();
    }
    static void Migrate(CaelumPlayer user)
    {
        if(user.FavoriteRevision<1)user.FavoriteRevision=1;
        for(int n=int(user.FavoriteItems.Size())-1;n>=0;n--)
            if(user.FavoriteItems[n]==null || user.FavoriteItems[n].Owner!=user)user.FavoriteItems.Delete(n);
    }
    static void ReadBag(CaelumPlayer user)
    {
        if(!CaelumPlayerAuthority.CanMutate(user))return;
        Migrate(user);user.LedgerRows.Clear();user.LedgerSerial++;
        for(Inventory it=user.Inv;it!=null;it=it.Inv)
        {
            int kind=user.GetFormalInventoryEntryKind(it);
            if(kind<0 || it.Amount<=0)continue;
            CaelumInventoryService.FillFormalInventoryRow(user,0,it,true);
            CaelumLedgerItem row=new("CaelumLedgerItem");
            row.Entry=it;row.ArtClass=user.FormalInventoryRowArtClass[0];
            row.Kind=kind;row.Category=user.GetFormalInventoryFilterCategory(kind);
            row.SubType=user.FormalInventoryRowType[0];row.Slot=user.FormalInventoryRowArmorSlot[0];
            row.Tier=user.FormalInventoryRowTier[0];row.SizeCode=user.FormalInventoryRowSize[0];
            row.Essence=user.FormalInventoryRowEssenceType[0];row.Number=user.FormalInventoryRowItemId[0];
            row.Units=user.FormalInventoryRowAmount[0];row.Weight=user.FormalInventoryRowWeight[0];
            row.Current=user.FormalInventoryRowDurability[0];row.Maximum=user.FormalInventoryRowMaximumDurability[0];
            row.Equipped=user.FormalInventoryRowEquipped[0];user.LedgerRows.Push(row);
        }
        user.RefreshFormalInventorySnapshot();
    }
    static void Pick(CaelumPlayer user,int serial,int index,int mode)
    {
        if(!CaelumPlayerAuthority.CanMutate(user) || user.LedgerSerial!=serial
           || index<0 || index>=user.LedgerRows.Size())return;
        let item=user.LedgerRows[index].Entry;
        if(item==null || item.Owner!=user || item.Amount<=0)return;
        if(mode==1)
        {
            Migrate(user);int pos=user.FavoriteItems.Find(item);
            if(pos<user.FavoriteItems.Size())user.FavoriteItems.Delete(pos);
            else user.FavoriteItems.Push(item);
            user.LedgerSerial++;
        }
        if(mode==2)
        {
            user.FormalInventoryFilter=0;
            int n=0;
            for(Inventory it=user.Inv;it!=null;it=it.Inv)
            {
                if(!user.FormalInventoryEntryMatchesFilter(it))continue;
                if(it==item){user.FormalInventorySelectionIndex=n;break;}
                n++;
            }
            user.RefreshFormalInventorySnapshot();
        }
    }
}

class CaelumLedgerMenu : CaelumFolio
{
    TextEnterMenu Entry;
    Array<int> Matches;
    String Query;
    int Picked,Filter,Choice,Seen,Pressed;
    const ROWS=9;
    static String L(String key){return StringTable.Localize("CA_LEDGER_"..key,false);}
    override void Init(Menu parent,ListMenuDescriptor desc)
    {
        Super.Init(parent,desc);Pressed=-1;
        if(Reader!=null)Seen=Reader.LedgerSerial;
        EventHandler.SendNetworkEvent("ca_ledger_read");
        menuactive=Menu.OnNoPause;
    }
    String Label(CaelumLedgerItem row)
    {
        String label=CaelumLiveMenu.Journal().FormatInventoryEntryName(row.Kind,row.SubType,row.Slot,row.Tier,row.SizeCode,row.Essence);
        if(row.Number>0)label=label.." #"..row.Number;
        if(row.Units>1)label=label.." ×"..row.Units;
        return label;
    }
    void RefreshRows()
    {
        Matches.Clear();Seen=Reader.LedgerSerial;
        for(int n=0;n<Reader.LedgerRows.Size();n++)
        {
            let row=Reader.LedgerRows[n];
            if(row.Entry==null || row.Entry.Owner!=Reader)continue;
            if(Filter==1 && !CaelumLedgerItem.IsMarked(Reader,row.Entry))continue;
            if(Filter>1 && row.Category!=Filter-1)continue;
            if(Query!="" && Label(row).MakeLower().IndexOf(Query.MakeLower())<0)continue;
            Matches.Push(n);
        }
        Picked=Clamp(Picked,0,Max(0,int(Matches.Size())-1));Pressed=-1;
    }
    override void Ticker()
    {
        Super.Ticker();
        if(Reader!=null && Seen!=Reader.LedgerSerial)RefreshRows();
    }
    void Act(bool controller)
    {
        if(Choice==0)
        {
            Entry=TextEnterMenu.OpenTextEnter(self,Font.GetFont("CaelumText"),Query,-1,controller,false);
            Entry.ActivateMenu();return;
        }
        if(Choice==1)
        {Filter=(Filter+1)%(CaelumPlayer.FORMAL_INVENTORY_FILTER_COUNT+1);Picked=0;RefreshRows();return;}
        if(Picked>=Matches.Size() || Seen!=Reader.LedgerSerial)return;
        EventHandler.SendNetworkEvent("ca_ledger_pick",Seen,Matches[Picked],Choice-1);
        if(Choice==3)CaelumExplorationNavigation.OpenPage(0);
    }
    override bool MenuEvent(int key,bool controller)
    {
        if(key==MKEY_Input && Entry!=null){Query=Entry.GetText();Entry=null;Picked=0;RefreshRows();return true;}
        if(key==MKEY_Abort){Entry=null;return true;}
        if(key==MKEY_Back){Close();return true;}
        if(key==MKEY_Enter){Act(controller);return true;}
        if(key==MKEY_Left || key==MKEY_Right)Choice=(Choice+(key==MKEY_Right?1:3))%4;
        int step=key==MKEY_Up?-1:key==MKEY_Down?1:key==MKEY_PageUp?-ROWS:key==MKEY_PageDown?ROWS:0;
        Picked=Clamp(Picked+step,0,Max(0,int(Matches.Size())-1));return true;
    }
    override bool MouseEvent(int type,int x,int y)
    {
        if(Zoom<=0)return true;
        double a=(x-MarginX)/Zoom,b=(y-MarginY)/Zoom;
        int hit=-1;
        if(b>=600 && b<655 && a>=70 && a<1210)hit=int((a-70)/285);
        if(b>=180 && b<180+ROWS*43 && a>=70 && a<672)hit=4+Picked/ROWS*ROWS+int((b-180)/43);
        if(type==MOUSE_Click)Pressed=hit;
        if(type==MOUSE_Release && hit>=0 && hit==Pressed)
        {
            Pressed=-1;
            if(hit<4){Choice=hit;Act(false);}
            else if(hit-4<Matches.Size())Picked=hit-4;
        }
        return true;
    }
    void Detail(CaelumLedgerItem row,int y)
    {
        if(row==null){Ink(717,y+40,460,L("EMPTY"),Font.CR_TAN);return;}
        String icon=CaelumIconResolver.InventoryPath(row.Kind,row.SubType,row.Slot,row.Tier,row.ArtClass);
        if(icon!="")Art(711,y,108,108,icon);
        Ink(845,y+8,335,Label(row),Font.CR_GOLD);
        Ink(845,y+48,328,String.Format("%.2f kg",row.Weight));
        if(row.Maximum>0)Ink(845,y+80,328,String.Format("%.0f / %.0f",row.Current,row.Maximum),Font.CR_TAN);
    }
    override void Drawer()
    {
        if(Reader==null)return;
        Paper(L("TITLE"),Query==""?L("NOTE"):Query);
        String category=Filter==0?L("PACK"):Filter==1?L("FAV"):
            StringTable.Localize(CaelumLiveMenu.Journal().GetInventoryFilterKey(Filter-1),false);
        Ink(80,142,580,category.."   ·   "..(Matches.Size()>0?Picked+1:0).." / "..Matches.Size(),Font.CR_TAN);
        Box(680,145,2,410,0x795b32);
        bool starred=false;
        if(Matches.Size()==0)Ink(87,228,500,L("NONE"));
        for(int i=Picked/ROWS*ROWS;i<Matches.Size() && i<Picked/ROWS*ROWS+ROWS;i++)
        {
            if(Matches[i]>=Reader.LedgerRows.Size())continue;
            let row=Reader.LedgerRows[Matches[i]];
            bool marked=CaelumLedgerItem.IsMarked(Reader,row.Entry);
            int y=180+i%ROWS*43;
            if(i==Picked)
            {
                starred=marked;Box(75,y,589,39,0x553a1d);
                Ink(716,151,410,L("OFF"),Font.CR_TAN);Detail(row,196);
                Ink(716,353,410,L("ON"),Font.CR_TAN);
                CaelumLedgerItem other=null;
                for(int k=0;k<Reader.LedgerRows.Size();k++)
                {
                    let r=Reader.LedgerRows[k];
                    if(r.Equipped && r.Kind==row.Kind && r.Slot==row.Slot && r.Entry!=null && r.Entry.Owner==Reader)
                    {other=r;if(r!=row)break;}
                }
                Detail(other,398);
            }
            Ink(88,y+6,555,(marked?"*  ":"")..Label(row),marked?Font.CR_GOLD:Font.CR_WHITE);
        }
        for(int k=0;k<4;k++)
        {
            String caption=k==0?L("FIND"):k==1?category:k==2?L(starred?"UNFLAG":"FLAG"):L("OPEN");
            Box(72+k*285,600,274,51,Choice==k?0x684425:0x392c1e);
            Ink(88+k*285,612,240,caption,Choice==k?Font.CR_GOLD:Font.CR_WHITE);
        }
    }
}
