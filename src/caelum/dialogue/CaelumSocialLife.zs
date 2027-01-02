#include "caelum/data/CaelumSocialMesh.zs"
#include "caelum/data/CaelumDailyRules.zs"
#include "caelum/dialogue/CaelumSocialCards.zs"
#include "caelum/dialogue/CaelumSocialContext.zs"

// Proyección de la actuación. No se toca el estado de misión o de combate del dueño.
class CaelumSocialBody : CaelumSocialMesh
{
    Actor HiddenVisual;
    CaelumSocialCamera Portrait;
    int PlayerLook;
    int Cue, Started, LastFrame, GestureRevision;
    bool Seated, Folded, Dealing, RestoreModel;
    transient bool Ready, Smoking;

    static CaelumTownFigure Town(Actor a)
    {
        if(a is 'CaelumCityMerchant')return CaelumCityMerchant(a).TownFigure;
        if(a is 'CaelumRentalAgent')return CaelumRentalAgent(a).TownFigure;
        if(a is 'CaelumAtlasWitness')return CaelumAtlasWitness(a).TownFigure;
        if(a is 'CaelumArenaOrganizer')return CaelumArenaOrganizer(a).TownFigure;
        if(a is 'CaelumTarotExampleSpirit')return CaelumTarotExampleSpirit(a).TownFigure;
        return null;
    }

    static bool Guard(Actor a)
    {
        return a!=null && (a.GetClassName()=='CaelumPortDefender' || a is 'CaelumCompanionSubcaptain');
    }
    static bool Supported(Actor a)
    {
        return a!=null && (a is 'CaelumCivilian' || Guard(a) || CaelumGestures.Resident(a)>=0 || Town(a)!=null);
    }

    override void Dress(int cut,int id,int tone,int face,int hair,int color,bool gloves,int weapon)
    {
        Super.Dress(cut,id,tone,face,hair,color,gloves,weapon);
        A_ChangeModel('None',0,"models/caelum/social/players",Name(String.Format("b%d_shirt.iqm",id)),0,
            "models/caelum/rig/town",Name(String.Format("sleeve%d.png",Style)));
        A_ChangeModel('None',4,"models/caelum/social/players",Name(String.Format("b%d_hands.iqm",id)),4,
            "models/caelum/portraits/players",Name(String.Format("hskin%d.png",tone)));
    }

    override void WearDetail(int id,int face,int choice)
    {
        CaelumFamilyModels.BindDetail(self,13,id,face,choice,true,false);
    }

    void CivilianLook(int serial)
    {
        int id=serial%2;
        OutfitLook(CaelumGestures.FirstPlayer+id);
        int face=(serial/2)%CaelumAppearance.FACE_COUNT;
        int hair=(serial+face)%CaelumAppearance.HAIR_COUNT;
        int color=(serial/3)%CaelumAppearance.HAIR_COLOR_COUNT;
        int tone=(serial/5)%CaelumAppearance.TONE_COUNT;
        String head=String.Format("head%d_%d",id,face);
        String cut=String.Format("hair%d_%d",id,hair);
        WearDetail(id,face,(serial/2)%CaelumAppearance.DETAIL_COUNT);
        A_ChangeModel('None',4,"models/caelum/social/players",Name(String.Format("b%d_hands.iqm",id)),4,
            "models/caelum/portraits/players",Name(String.Format("hskin%d.png",tone)));
        A_ChangeModel('None',5,"models/caelum/rig/portraits/players",Name(head..".iqm"),5,
            "models/caelum/portraits/players",Name(String.Format("%s_%d.png",head,tone)));
        A_ChangeModel('None',6,"models/caelum/rig/players",Name(cut..".iqm"),6,
            "models/caelum/players",Name(String.Format("%s_%d.png",cut,color)));
    }

    static CaelumSocialBody Make(Actor a)
    {
        if(!Supported(a))return null;
        let c=CaelumCivilian(a);
        if(c!=null && c.Visual!=null)return c.Visual;
        let v=CaelumSocialBody(Actor.Spawn("CaelumSocialBody",a.Pos,NO_REPLACE));
        if(v==null)return null;
        v.GestureRevision=1;
        v.Master=a;
        v.HiddenVisual=Town(a);
        if(v.HiddenVisual==null)v.HiddenVisual=a;
        v.RestoreModel=(v.HiddenVisual.RenderHidden&2)==0;
        v.HiddenVisual.RenderHidden|=2;
        if(c!=null)c.Visual=v;
        v.Present();
        return v;
    }
    override void OnDestroy()
    {
        let owner=CaelumPlayer(Master);
        if(owner!=null && owner.SocialVisual==self)owner.SocialVisual=null;
        if(Portrait!=null)Portrait.Destroy();
        if(RestoreModel && HiddenVisual!=null)HiddenVisual.RenderHidden&=~2;
        Super.OnDestroy();
    }
    void Act(int next)
    {
        if(next<0 || next>=CaelumGestures.Count)next=CaelumGestures.G_TALK;
        if(next==CaelumGestures.G_SLAM && (!Seated || (Master is "CaelumCivilian" && !CaelumCivilian(Master).AtTable())))next=CaelumGestures.G_TALK;
        if(Folded && (next==CaelumGestures.G_YES || next==CaelumGestures.G_NO))
            next=CaelumGestures.Count+next-CaelumGestures.G_YES;
        else Folded=next==CaelumGestures.G_CROSS;
        GestureRevision=1;
        Cue=next;
        Started=level.time;
    }
    override void Present()
    {
        // Antes de la pipa, los dos gestos combinados ocupaban 25 y 26.
        if(GestureRevision<1)
        {
            if(Folded && (Cue==25 || Cue==26))Cue++;
            GestureRevision=1;
        }
        let a=Master;
        if(a==null || a.bDestroyed || HiddenVisual==null){Destroy();return;}
        let c=CaelumCivilian(a);
        let user=CaelumPlayer(a);
        if(user!=null)
        {
            if(!CaelumPlayableSocial.Frame(self,user)){Destroy();return;}
        }
        else if(!Ready)
        {
            WearDetail(0,0,0);
            int look=CaelumGestures.Resident(a);
            if(c!=null)
            {
                Seated=c.Table!=null;
                CivilianLook(c.Costume);
                Scale=c.Scale;
            }
            else if(Guard(a))
            {
                Uniform(Clamp(CaelumPortDefender(a).WardrobeFace,0,CaelumPortWardrobeData.FACE_COUNT-1));
                Scale=a.Scale*CaelumDailyRules.GuardRatio;
            }
            else if(look>=0)
            {
                OutfitLook(look);
                Scale=a.Scale*CaelumGestures.Ratio(look);
            }
            else
            {
                let t=Town(a);
                if(t==null){Destroy();return;}
                Wardrobe=t.Wardrobe;IdentitySeed=t.IdentitySeed;
                WardrobeFor(Outfit(Wardrobe,IdentitySeed),IdentitySeed);
                Scale=t.Scale;
            }
            Stool(Seated);Cards(false);Dealing=false;Smoking=false;
            Ready=true;LastFrame=-1;
        }
        if(Pos!=a.Pos)SetOrigin(a.Pos,true);
        Prev=a.Prev;
        if(user==null)bInvisible=a.bInvisible;
        FloorClip=a.FloorClip;
        if(c!=null)Angle=a.Angle;
        int age=level.time-Started;
        if(age>CaelumGestures.Length(Cue))Cue=Folded?CaelumGestures.G_CROSS:0;
        bool deal=Cue==CaelumGestures.G_CARDS;
        bool smoke=Cue==CaelumGestures.G_SMOKE;
        if(deal!=Dealing || smoke!=Smoking)
        {
            Cards(deal);
            if(smoke)A_ChangeModel('None',9,"models/caelum/social",'pipe.iqm',9,
                "models/caelum/folktales",'workshop.png');
            Smoking=smoke;Dealing=deal;
        }
        int step=CaelumGestures.Sample(Cue,age,Seated);
        if(user!=null && !Seated && user.Vel.XY.Length()>0)
        {
            int phase=CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.WALK)-CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.WALK,0);
            step+=CaelumGestures.Half*(2+Clamp(phase,0,7))+34;
        }
        else if(c!=null && c.Moving)
        {
            int phase=c.WalkTime%8;
            if(c.Fleeing)step=CaelumGestures.Half*2+22+c.WalkTime%12;
            else if(Cue==0)step=CaelumGestures.Half*2+14+phase;
            else step+=CaelumGestures.Half*(2+phase)+34;
        }
        else if(!Seated && Cue==0)step=CaelumGestures.Half*2+(level.time/5)%14;
        if(LastFrame!=step)
        {
            sprite=FindStateByString(String.Format("Bank%d",step/26)).sprite;
            frame=step%26;
            LastFrame=step;
        }
    }
}

class CaelumCivilian : Actor
{
    CaelumSocialBody Visual;
    CaelumCivilian Partner;
    CaelumSocialCards Game;
    CaelumDiningTable Table;
    vector3 Home, Destination, Entrance;
    int Costume, WalkTime, Road, GreetingAfter, PreviousGreeting;
    bool StopToAnswer;
    bool Moving, Fleeing, Outbound, AtDoor, Solo;
    Default
    {
        Radius 12; Height 57.6; Scale 0.409091;
        Tag "$CA_DAILY_CIVILIAN";
        +USESPECIAL +INVULNERABLE +NOTARGET +CANNOTPUSH +DONTTHRUST
    }
    States {Spawn: DOID A -1; Stop;}

    bool AtTable()
    {
        if(Table==null || Table.bDestroyed || Table.LayoutSlot<=0)return false;
        return Abs(Pos.Z-Table.Pos.Z)<=1 && Cos(Angle-AngleTo(Table))>Cos(1)
            && Abs(Distance2D(Table)-Table.WidthMU()/2-CaelumDailyRules.SeatOffset)<1;
    }
    override bool Used(Actor activator)
    {
        let user=CaelumPlayer(activator);
        if(user==null || user.player==null || Fleeing || !CaelumUseGeometry.AimedAt(user,self))return false;
        if((user.player.cmd.buttons&BT_USE)==0 || user.FolkloreInteractionUseLatched)return true;
        user.FolkloreInteractionUseLatched=true;user.FolkloreInteractionReleaseGuardTics=0;
        CaelumSocialWorld.Greet(user,self);
        return true;
    }
    override void OnDestroy()
    {
        if(Game!=null)Game.Close();
        if(Visual!=null)Visual.Destroy();
        Super.OnDestroy();
    }

    // El camino de regreso recorre el tramo ya transitado hasta la entrada real.
    void Stroll(bool siege,bool pause)
    {
        Moving=false;
        if(Table!=null || pause)return;
        if(siege)Fleeing=true;
        vector3 goal=Fleeing?(AtDoor?Entrance:Home):(Outbound?Destination:Home);
        vector2 delta=goal.XY-Pos.XY;
        double speed=Fleeing?CaelumConstants.GZDOOM_BASE_MAX_RUN_SPEED:CaelumConstants.GZDOOM_BASE_MAX_WALK_SPEED;
        double length=delta.Length();
        if(length<=speed)
        {
            if(Fleeing)
            {
                if(AtDoor){Destroy();return;}
                AtDoor=true;
            }
            else Outbound=!Outbound;
        }
        if(length<0.01)return;
        Angle=atan2(delta.Y,delta.X);
        vector2 next=Pos.XY+delta*Min(1.,speed/length);
        if(TryMove(next,false))
        {
            Moving=true;WalkTime++;
        }
        else if(!Fleeing)
        {
            Outbound=!Outbound;
            if(Partner!=null)Partner.Outbound=Outbound;
        }
        else if(AtDoor && DistanceToDoor()<=CaelumCityData.TRANSIT_WAYPOINT_REACH)Destroy();
    }
    double DistanceToDoor(){return (Entrance.XY-Pos.XY).Length();}
}


// Los únicos cuerpos permanentes de este sistema son los civiles cercanos.
// Las escenas de los NPC existentes toman prestada sólo su presentación.
class CaelumSocialWorld : Object play
{
    Array<CaelumCivilian> People;
    CaelumSocialBody Direct[MAXPLAYERS];
    bool NativePage[MAXPLAYERS];
    int DirectEnd[MAXPLAYERS];
    Actor First, Second, Speaker;
    CaelumSocialBody One, Two;
    int NextChat, NextCheck, Turn, TurnEnd, Group, PreviousGroup, Caption, NextHello, Listener;
    bool VisibleTo[MAXPLAYERS], Audience[MAXPLAYERS];
    int Quote[MAXPLAYERS], Points[2];
    CaelumCityMerchant Merchant;
    bool Sheltering;

    static CaelumPlayer User(int i)
    {
        if(i<0 || i>=MAXPLAYERS || !playeringame[i])return null;
        let u=CaelumPlayer(players[i].mo);
        return u!=null && u.CharacterCreationComplete && !u.CreationWizardOpen && u.player!=null?u:null;
    }
    static bool Busy(CaelumPlayer u)
    {
        return u==null || !CaelumSpirit.CanConverse(u) || u.player.damagecount>0 ||
            (u.player.cmd.buttons&(BT_ATTACK|BT_ALTATTACK))!=0;
    }
    static bool Occupied(CaelumPlayer u)
    {
        if(Busy(u) || u.HasActiveConversation() || u.EquipmentMenuOpen || u.CraftingMenuOpen ||
            u.PalomoMerchantMenuOpen || CaelumTimeSkipState.IsOpen(u))return true;
        let seat=CaelumCardSeat.Read(u);
        return seat!=null && (seat.SoloOpen || seat.Open);
    }
    static bool Active(Actor a)
    {
        if(a==null || a.bDestroyed || a.bInvisible || a.health<=0)return false;
        if(a is "CaelumCivilian")return true;
        let body=CaelumCombatActor(a);
        if(body!=null && (body.CombatLucidityPhysicalStunRemaining>0 || body.ForcedSleepTics>0 ||
            (!a.bInConversation && !body.IsCombatIdle())))return false;
        return a.Vel.XY.Length()<0.01 && (a.target==null || (a.bInConversation && a.target.player!=null));
    }
    static bool FreeTable(CaelumDiningTable t)
    {
        if(level.MapName=="CAPRE")return false;
        if(t==null || t.bDestroyed || t.LayoutSlot<=0 || t.SeatCount()<CaelumDailyRules.MinChairs)return false;
        int free=0;
        for(int i=0;i<t.SeatCount();i++)if(t.Chairs[i]!=null && t.Chairs[i].Occupant==null)free++;
        return free>=CaelumDailyRules.MinChairs;
    }
    static bool Around(vector3 p,double radius)
    {
        for(int j=0;j<MAXPLAYERS;j++)
        {
            let u=User(j);
            if(u!=null && (u.Pos-p).Length()<=radius)return true;
        }
        return false;
    }
    static bool Near(CaelumPlayer u,Actor a)
    {
        return a!=null && u!=null && u.Distance3D(a)<=u.UseRange*CaelumDailyRules.RangeFactor && u.CheckSight(a);
    }
    bool Engaged(Actor a)
    {
        if(a==null || a.bInConversation)return true;
        for(int i=0;i<MAXPLAYERS;i++)if(Direct[i]!=null && Direct[i].Master==a)return true;
        return false;
    }
    CaelumCivilian Person(vector3 point,int suit,CaelumDiningTable t=null)
    {
        let c=CaelumCivilian(Actor.Spawn("CaelumCivilian",point,NO_REPLACE));
        if(c==null)return null;
        c.Table=t;
        c.Costume=suit;
        if(t!=null)
        {
            c.bNoGravity=true;
            c.Angle=c.AngleTo(t);
        }
        else if(Abs(c.FloorZ-point.Z)>c.MaxStepHeight || !c.TestMobjLocation())
        {c.Destroy();return null;}
        People.Push(c);
        CaelumSocialBody.Make(c);
        return c;
    }
    void Dine(CaelumDiningTable t)
    {
        if(!FreeTable(t))return;
        for(int i=0;i<People.Size();i++)if(People[i]!=null && People[i].Table==t)return;
        double y=t.WidthMU()/2+CaelumDailyRules.SeatOffset;
        let a=Person(t.LocalPoint(0,y),t.LayoutSlot*2,t);
        let b=Person(t.LocalPoint(0,-y),t.LayoutSlot*2+1,t);
        if(a==null || b==null)
        {
            if(a!=null)a.Destroy();
            if(b!=null)b.Destroy();
            return;
        }
        a.Partner=b;b.Partner=a;
    }
    // Una misma calle ofrece un paseo acompañado y otro individual.
    void Populate(CaelumPlayer u,bool port,int quota)
    {
        int count=port?CaelumCityData.HOUSE_COUNT:CaelumDailyRules.BuenosColumns*CaelumDailyRules.BuenosRows+1;
        int start=Random[CASocial](0,count-1);
        for(int k=0;k<count && quota>0;k++)
        {
            int index=(k+start)%count;
            vector3 door,road;
            bool square=!port && index==count-1;
            if(port)
            {
                door=CaelumBarracasData.PortalPosition(index);
                road=CaelumBarracasData.HouseRoad(index);
            }
            else if(square)
            {
                road=(CaelumDailyRules.SquarePath,CaelumDailyRules.SquareBottom+CaelumDailyRules.SquareInset,0);
                door=road;
            }
            else
            {
                road=(index%CaelumDailyRules.BuenosColumns*CaelumDailyRules.BuenosStep-CaelumDailyRules.BuenosHalfStreet,
                      (index/CaelumDailyRules.BuenosColumns+.5)*CaelumDailyRules.BuenosBlock,0);
                door=road;
            }
            if((u.Pos-road).Length()>CaelumDailyRules.StreetRange)continue;
            bool occupied=false;
            for(int i=0;i<People.Size();i++)
                if(People[i]!=null && People[i].Table==null && People[i].Road==index){occupied=true;break;}
            if(occupied)continue;
            double side=CaelumDailyRules.Separation;
            double span=square?CaelumDailyRules.SquareTop-CaelumDailyRules.SquareBottom-2*CaelumDailyRules.SquareInset:
                CaelumDailyRules.WalkLength;
            int dir=(index%2)?1:-1;
            CaelumCivilian mate=null;
            double fraction=Random[CASocial](0,100)/100.;
            for(int lane=0;lane<3 && quota>0;lane++)
            {
                vector3 origin=road+((lane-1)*side,0,0);
                vector3 end=origin+(0,square?span:lane==2?-dir*span:dir*span,0);
                vector3 startPoint=origin+(end-origin)*fraction;
                let c=Person(startPoint,index*3+lane);
                if(c==null)continue;
                quota--;
                c.Home=origin;c.Entrance=door;c.Destination=end;c.Road=index;c.Outbound=lane!=2;
                c.Solo=true;
                if(lane==0)mate=c;
                if(lane==1 && mate!=null)
                {
                    mate.Partner=c;c.Partner=mate;c.Solo=false;mate.Solo=false;
                }
            }
        }
    }
    void Refresh()
    {
        bool port=level.MapName=="MAP03" && CaelumBarracasData.IsCurrent();
        bool city=port || CaelumBuenosAiresData.IsMap(level.MapName);
        int walkers=0;
        for(int k=int(People.Size())-1;k>=0;k--)
        {
            let c=People[k];
            if(c==null){People.Delete(k);continue;}
            if(Engaged(c) || c==First || c==Second){if(c.Table==null)walkers++;continue;}
            if(c.Table!=null)
            {
                if(!FreeTable(c.Table) || c.Partner==null || !Around(c.Table.Pos,CaelumDailyRules.StreetRange))c.Destroy();
            }
            else if(!city || !Around(c.Home,CaelumDailyRules.StreetRange+CaelumDailyRules.WalkLength))c.Destroy();
            else walkers++;
        }
        int activeUsers=0;
        for(int i=0;i<MAXPLAYERS;i++)if(User(i)!=null)activeUsers++;
        for(int i=0;i<MAXPLAYERS;i++)
        {
            let u=User(i);
            if(u==null)continue;
            let search=BlockThingsIterator.Create(u,u.UseRange*CaelumDailyRules.RangeFactor);
            while(search.Next())
            {
                let t=CaelumDiningTable(search.thing);
                if(t!=null && Near(u,t))Dine(t);
            }
            int quota=(CaelumDailyRules.MaxWalkers-walkers)/activeUsers--;
            if(city && quota>0)
            {
                int before=People.Size();
                Populate(u,port,quota);
                walkers+=People.Size()-before;
            }
        }
    }


    static void Release(CaelumSocialBody v)
    {
        if(v==null)return;
        if(v.Master is 'CaelumCivilian')v.Act(0);
        else v.Destroy();
    }
    void Finish()
    {
        if(First is 'CaelumCivilian')CaelumCivilian(First).StopToAnswer=false;
        bool wasPair=Second!=null;
        Release(One);Release(Two);
        One=null;Two=null;First=null;Second=null;Speaker=null;Merchant=null;
        if(wasPair)NextChat=level.time+CaelumDailyRules.Delay();
    }
    void Drop(int i)
    {
        Release(Direct[i]);Direct[i]=null;NativePage[i]=false;
    }
    void Interact(CaelumPlayer u,Actor a,int cue,bool inMenu)
    {
        if(u==null || !Active(a) || Busy(u) || !u.CheckSight(a) || Sheltering)return;
        int i=u.PlayerNumber();
        if(First!=null && (a==First || a==Second || i==Listener))Finish();
        for(int k=0;k<MAXPLAYERS;k++)if(k!=i && Direct[k]!=null && Direct[k].Master==a)Drop(k);
        if(Direct[i]!=null && Direct[i].Master!=a)Drop(i);
        if(Direct[i]==null)Direct[i]=CaelumSocialBody.Make(a);
        let v=Direct[i];
        if(v==null)return;
        NativePage[i]=inMenu;
        v.Act(cue);
        DirectEnd[i]=level.time+Max(CaelumGestures.Length(v.Cue),TICRATE);
        if(!v.Seated)v.Angle=a.AngleTo(u);
    }
    static void Greet(CaelumPlayer u,Actor a)
    {
        let hub=CaelumHouseHubEvents(EventHandler.Find("CaelumHouseHubEvents"));
        let w=hub==null?null:hub.SocialState();
        if(w==null || w.Sheltering || Busy(u) || !Active(a) || !Near(u,a))return;
        let c=CaelumCivilian(a);
        CaelumPlayableSocial.Start(u,CaelumGestures.G_WAVE);
        if(c==null){w.Interact(u,a,CaelumGestures.G_WAVE,false);return;}
        if(w.First!=null)w.Finish();
        w.Begin(u,c,null,CaelumDailyRules.Greeting,false);
    }
    void Receive(ConsoleEvent e)
    {
        if(e.Name!="ca_gesture" || e.Args[0]<0 || e.Args[0]>=CaelumGestures.Count)return;
        let u=CaelumPlayerAuthority.FromNetworkPlayer(e.Player,true);
        if(!CaelumSocialization.InConversation(u))return;
        Interact(u,u.player.ConversationNPC,e.Args[0],true);
    }
    // Las manos se juegan al ritmo del gesto. Nunca adelantamos una partida
    // mientras sus jugadores están respondiendo o se está leyendo una jugada.
    void PlayCards(CaelumCivilian host)
    {
        let game=host.Game;
        if(game==null || game.Complete() || level.time<game.NextMove)return;
        game.NextMove=level.time+CaelumGestures.Length(CaelumGestures.G_CARDS);
        if(host.Partner==null || host==First || host==Second || host.Partner==First || host.Partner==Second ||
            !FreeTable(host.Table) || !host.AtTable() || !host.Partner.AtTable() ||
            Engaged(host) || Engaged(host.Partner))return;
        for(int i=0;i<MAXPLAYERS;i++)
        {
            let u=User(i);
            if(Occupied(u) || !Near(u,host) || !Near(u,host.Partner))continue;
            let player=game.ActorSide()==0?host:host.Partner;
            if(!game.Step()){game.Close();host.Game=null;return;}
            if(player.Visual!=null)player.Visual.Act(CaelumGestures.G_CARDS);
            return;
        }
    }
    void EndExchange()
    {
        let a=CaelumCivilian(First);
        let b=CaelumCivilian(Second);
        if(a!=null && b!=null && a.AtTable() && b.AtTable() && a.Partner==b)
        {
            let host=a.Game!=null?a:b;
            if(host.Game==null)CaelumSocialCards.Start(a,CaelumSocialCards.PickGame());
            else if(host.Game.Complete()){host.Game.Close();host.Game=null;}
        }
        Finish();
    }
    bool StillCurrent(CaelumPlayer u)
    {
        int topic=CaelumAuthoredData.DailyTopic(Group);
        if(topic==CaelumAuthoredData.TOPIC_ALWAYS)return true;
        let ctx=CaelumSocialContext.Read(u,First,Second);
        return ctx.Allows(topic) && (Merchant==null || Merchant==ctx.Vendor);
    }
    void Listeners()
    {
        int topic=CaelumAuthoredData.DailyTopic(Group);
        bool price=topic==CaelumAuthoredData.TOPIC_FOOD || topic==CaelumAuthoredData.TOPIC_WATER;
        for(int i=0;i<MAXPLAYERS;i++)
        {
            let u=User(i);
            Quote[i]=price?CaelumSocialContext.Quote(u,Merchant,topic):0;
            Audience[i]=u!=null && (!price || Quote[i]>0) &&
                (!CaelumSocialContext.News(topic) || CaelumSocialContext.KnowsPort(u));
        }
    }
    void Say(bool passing=false)
    {
        Listeners();
        Speaker=(Turn%2)?Second:First;
        let body=(Turn%2)?Two:One;
        if(body==null){Finish();return;}
        Caption=CaelumAuthoredData.DailyFirst(Group)+Turn;
        int cue=CaelumAuthoredData.DailyCue(Caption);
        if(cue<0)cue=CaelumGestures.G_TALK;
        if(passing && cue!=CaelumGestures.G_YES)cue=CaelumGestures.G_WAVE;
        body.Act(cue);
        TurnEnd=level.time+CaelumDailyRules.ReadingTime(Caption,cue);
        Turn++;
    }
    void Begin(CaelumPlayer u,Actor a,Actor b,int kind,bool passing=false)
    {
        let c=CaelumCivilian(a);
        int prior=b==null && c!=null?c.PreviousGreeting-1:PreviousGroup-1;
        let ctx=CaelumSocialContext.Read(u,a,b);
        int pick=ctx.Choose(kind,prior);
        if(pick<0 && kind==CaelumDailyRules.Dining)pick=ctx.Choose(CaelumDailyRules.General,prior);
        let other=CaelumCivilian(b);
        let host=c!=null && c.Game!=null?c:other;
        if(b!=null && host!=null && host.Game!=null)
        {
            let game=host.Game;
            if(pick<0 && game.Complete()){game.Close();host.Game=null;}
            else
            {
                int lead=game.Lead();
                a=lead==0?host:host.Partner;
                b=lead==0?host.Partner:host;
                c=CaelumCivilian(a);
                Points[0]=game.Score(lead);Points[1]=game.Score(1-lead);
            }
        }
        if(pick<0)return;
        Group=pick;
        int topic=CaelumAuthoredData.DailyTopic(Group);
        if(topic==CaelumAuthoredData.TOPIC_FOOD || topic==CaelumAuthoredData.TOPIC_WATER)Merchant=ctx.Vendor;
        if(b!=null)PreviousGroup=pick+1;
        else if(c!=null)c.PreviousGreeting=pick+1;
        Listener=u.PlayerNumber();
        First=a;Second=b;Turn=0;
        One=CaelumSocialBody.Make(a);
        if(b!=null)Two=CaelumSocialBody.Make(b);
        if(One==null || (b!=null && Two==null)){Finish();return;}
        if(c==null)One.Angle=a.AngleTo(b);
        if(b!=null && !(b is 'CaelumCivilian'))Two.Angle=b.AngleTo(a);
        if(c!=null && b==null && !passing && c.Table==null)
        {c.StopToAnswer=true;c.Angle=a.AngleTo(u);}
        if(c!=null)c.GreetingAfter=level.time+CaelumDailyRules.Late;
        Say(passing);
    }

    bool Candidate(Actor a,CaelumPlayer u)
    {
        if(!Active(a) || Engaged(a) || !CaelumSocialBody.Supported(a) || !Near(u,a))return false;
        let c=CaelumCivilian(a);
        if(c!=null)return !c.Fleeing && !c.Solo && c.Partner!=null;
        // Sólo vecinos en reposo. Los presos en escolta y los combatientes no improvisan frases.
        if(a is 'CaelumAnchoredResident')return CaelumAnchoredResident(a).IsProtectedStoryResident();
        return CaelumSocialBody.Town(a)!=null || a.GetClassName()=='CaelumPalomo';
    }
    bool PairReady(CaelumPlayer u,Actor a,Actor b)
    {
        if(!Candidate(b,u) || b==a || a.Distance3D(b)>u.UseRange*CaelumDailyRules.PairFactor || !a.CheckSight(b))return false;
        let ca=CaelumCivilian(a);let cb=CaelumCivilian(b);
        if(ca!=null || cb!=null)return ca!=null && cb!=null && ca.Partner==cb && cb.Partner==ca
            && (ca.Table==null || (FreeTable(ca.Table) && ca.AtTable() && cb.AtTable()));
        return true;
    }
    void LookForPair()
    {
        NextChat=level.time+CaelumDailyRules.Delay();
        int start=Random[CASocial](0,MAXPLAYERS-1);
        for(int k=0;k<MAXPLAYERS;k++)
        {
            int i=(k+start)%MAXPLAYERS;
            let u=User(i);
            if(Occupied(u) || Direct[i]!=null)continue;
            let search=BlockThingsIterator.Create(u,u.UseRange*CaelumDailyRules.RangeFactor);
            Array<Actor> nearby;
            while(search.Next())if(Candidate(search.thing,u))nearby.Push(search.thing);
            Actor a=null,b=null;
            int valid=0;
            for(int j=0;j<nearby.Size();j++)
            {
                let c=CaelumCivilian(nearby[j]);
                if(c!=null)
                {
                    if(PairReady(u,c,c.Partner) && Random[CASocial](1,++valid)==1){a=c;b=c.Partner;}
                    continue;
                }
                for(int m=0;m<j;m++)if(PairReady(u,nearby[j],nearby[m]) && Random[CASocial](1,++valid)==1)
                {a=nearby[j];b=nearby[m];}
            }
            if(a==null)continue;
            let c=CaelumCivilian(a);
            Begin(u,a,b,c!=null && c.AtTable()?CaelumDailyRules.Dining:CaelumDailyRules.General);
            return;
        }
    }
    void Passing()
    {
        for(int j=0;j<People.Size();j++)
        {
            let c=People[j];
            if(c==null || !c.Solo || !c.Moving || c.GreetingAfter>level.time)continue;
            for(int i=0;i<MAXPLAYERS;i++)
            {
                let u=User(i);
                if(Occupied(u) || Direct[i]!=null || !Near(u,c))continue;
                bool hello=c.Distance3D(u)<=u.UseRange && Cos(c.Angle-c.AngleTo(u))>0;
                if(!hello)
                {
                    let search=BlockThingsIterator.Create(c,u.UseRange);
                    while(search.Next())
                    {
                        Actor b=search.thing;
                        if(b!=c && CaelumSocialBody.Supported(b) && !Engaged(b) && Active(b)
                           && c.Distance3D(b)<=u.UseRange && Cos(c.Angle-c.AngleTo(b))>0 && c.CheckSight(b))
                        {hello=true;break;}
                    }
                }
                if(!hello)continue;
                Begin(u,c,null,CaelumDailyRules.Passing,true);
                NextHello=level.time+CaelumDailyRules.Soon;
                return;
            }
        }
    }

    void Update()
    {
        let port=level.MapName=="MAP03"?CaelumPortSiege.Get():null;
        Sheltering=port!=null && port.SiegeStarted && !port.BattleResolved();
        if(NextChat==0)NextChat=level.time+CaelumDailyRules.Delay();
        if(Sheltering && People.Size()==0 && First==null)
        {
            for(int i=0;i<MAXPLAYERS;i++)if(Direct[i]!=null)Drop(i);
            return;
        }
        if(!Sheltering && level.time>=NextCheck)
        {NextCheck=level.time+CaelumDailyRules.Discovery;Refresh();}
        for(int i=0;i<MAXPLAYERS;i++)
        {
            let v=Direct[i];if(v==null)continue;
            let u=User(i);
            if(Sheltering || Busy(u) || !Active(v.Master) || !Near(u,v.Master) ||
               (NativePage[i]?(u.player.ConversationNPC!=v.Master || !u.HasActiveConversation()):level.time>=DirectEnd[i]))
            {Drop(i);continue;}
            v.Angle=v.Master.AngleTo(u);
        }
        if(One!=null || Speaker!=null || Two!=null || First!=null || Second!=null)
        {
            let u=User(Listener);
            if(Sheltering || Occupied(u) || Speaker==null || Engaged(First) || !Active(First) || !Near(u,First)
               || (Two!=null && (Second==null || !PairReady(u,First,Second))) ||
               (Second!=null && Two==null) || One==null)Finish();
            else if(level.time>=TurnEnd)
            {
                if(Turn>=CaelumAuthoredData.DailyCount(Group))EndExchange();
                else if(!StillCurrent(u))Finish();
                else Say();
            }
        }
        for(int j=int(People.Size())-1;j>=0;--j)
        {
            let c=People[j];
            if(c==null){People.Delete(j);continue;}
            if(Sheltering && c.Table!=null){c.Destroy();continue;}
            if(c.Table==null && c.Visual!=null && c.Visual.Seated){c.Destroy();continue;}
            if(c.Table==null && c.Partner==null)c.Solo=true;
            if(c.Game!=null)PlayCards(c);
            c.Stroll(Sheltering,!Sheltering && (c.StopToAnswer || (c.Partner!=null && c.Partner.StopToAnswer)));
        }
        if(Sheltering)return;
        if(First==null && level.time>=NextChat)LookForPair();
        else if(First==null && level.time>=NextHello && level.time%CaelumDailyRules.GreetingTick==0 &&
                NextChat-level.time>CaelumDailyRules.Late/3)Passing();
        if(Speaker!=null)for(int i=0;i<MAXPLAYERS;i++)
        {
            let u=User(i);
            VisibleTo[i]=Audience[i] && Near(u,Speaker) && (i==Listener || !Occupied(u));
        }
    }


    ui void Draw(RenderEvent e)
    {
        if(Speaker==null || !VisibleTo[consoleplayer] || e.Camera==null || e.Camera.player==null)return;
        double w=Screen.GetWidth(),h=Screen.GetHeight();
        vector3 d=Speaker.Pos-e.ViewPos;
        double dz=(d.Z+Speaker.Height+8)*level.pixelstretch;
        double along=d.X*Cos(e.ViewAngle)+d.Y*Sin(e.ViewAngle);
        double depth=along*Cos(e.ViewPitch)-dz*Sin(e.ViewPitch);
        if(depth<=1)return;
        double focus=Min(w/2,h*2/3)/Tan(e.Camera.player.FOV/2);
        double x=w/2+(d.X*Sin(e.ViewAngle)-d.Y*Cos(e.ViewAngle))*focus/depth;
        double y=h/2-(dz*Cos(e.ViewPitch)+along*Sin(e.ViewPitch))*focus/depth;
        if(x<0 || x>w || y>h || y<0)return;
        String line=StringTable.Localize(CaelumAuthoredData.DailyLine(Caption),false);
        int side=Speaker==First?0:1;
        line.Replace("[precio]",String.Format("%d",Quote[consoleplayer]));
        line.Replace("[puntos]",String.Format("%d",Points[side]));
        line.Replace("[rival]",String.Format("%d",Points[1-side]));
        double zoom=Max(1.,h/400.);
        let wrap=SmallFont.BreakLines(line,int(Min(w*.7/zoom,CaelumDailyRules.SubtitleWidth*SmallFont.StringWidth("n"))));
        double dy=(SmallFont.GetHeight()+3)*zoom;
        y=Max(dy*wrap.Count()+zoom,y);
        for(int j=0;j<wrap.Count();j++)
        {
            String part=wrap.StringAt(j);
            double size=SmallFont.StringWidth(part)*zoom;
            double left=Clamp(x-size/2,zoom*2,w-size-zoom*2);
            double top=y-dy*(wrap.Count()-j);
            Screen.Dim(0x160f09,.82,int(left-zoom*2),int(top),int(size+zoom*4),int(dy+1));
            Screen.DrawText(SmallFont,Font.CR_CREAM,left,top+zoom,part,
                DTA_ScaleX,zoom,DTA_ScaleY,zoom,DTA_Shadow,true,DTA_Localize,false);
        }
        wrap.Destroy();
    }
}
