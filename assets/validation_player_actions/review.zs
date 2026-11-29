version "4.14.2"
class ActionReviewEye : Actor
{
    Default { +NOGRAVITY +NOINTERACTION }
    States { Spawn: TNT1 A -1; Stop; }
}

class ActionReview : StaticEventHandler
{
    Actor eye;
    int clip, form, since, turn;
    bool firstPerson, running, hold, report;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="GESTOS")return;
        if(e.Name=='gesture_rules')
        {
            let p=CaelumPlayer(players[e.Player].mo);
            if(!p || !p.CharacterProfile)return;
            p.VisualGestureDuration=0;
            p.LucidityPhysicalStunRemaining=1;
            int stun=CaelumPlayerActionMotion.Sample(p)/5;
            p.LucidityPhysicalStunRemaining=0;
            p.CombatChannelModeActive=true;
            int seal=CaelumPlayerActionMotion.Sample(p)/5;
            p.CombatChannelModeActive=false;
            p.RangedReloadActive=true;p.RangedReloadRemainingSeconds=1;p.RangedReloadTotalSeconds=2;
            int reload=CaelumPlayerActionMotion.Sample(p)/5;
            p.CancelRangedReload();
            p.ClassCastProfession=CaelumConstants.PROFESSION_WARRIOR;
            CaelumClassCastView.Begin(p);
            int attackClass=CaelumPlayerActionMotion.Sample(p)/5;
            p.ClassCastProfession=CaelumConstants.PROFESSION_PRIEST;
            int supportClass=CaelumPlayerActionMotion.Sample(p)/5;
            CaelumClassAbilityRules.Cancel(p);
            p.WeaponModel.Equipped=false;
            CaelumPlayerActionMotion.ObserveWeapon(p);
            p.WeaponModel.Equipped=true;
            CaelumPlayerActionMotion.ObserveWeapon(p);
            int draw=CaelumPlayerActionMotion.Sample(p)/5;
            p.VisualGestureDuration=0;
            double old=p.CurrentAnima;
            p.CurrentAnima=0;
            bool rejected=!CaelumRacialAbilityRules.Begin(p);
            int idle=CaelumPlayerActionMotion.Sample(p);
            p.CurrentAnima=100;
            bool race=CaelumRacialAbilityRules.Begin(p);
            if(race)CaelumRacialAbilityRules.Advance(p);
            int racial=CaelumPlayerActionMotion.Sample(p)/5;
            CaelumRacialAbilityRules.Deactivate(p);
            let record=p.GetPersistentCharacterState(true);
            if(record!=null)CaelumTarotSequence.Pay(p,record,false);
            int card=CaelumPlayerActionMotion.Sample(p)/5;
            p.CurrentAnima=old;
            Console.Printf("GESTURE rules stun=%d seal=%d reload=%d class=%d,%d draw=%d rejected=%d idle=%d race=%d:%d card=%d",stun,seal,reload,attackClass,supportClass,draw,rejected,idle,race,racial,card);
            return;
        }
        if(e.Name=='gesture_select'){clip=Clamp(e.Args[0],0,11);since=level.time;running=true;report=true;}
        else if(e.Name=='gesture_next'){clip=(clip+e.Args[0]+12)%12;since=level.time;running=true;report=true;}
        else if(e.Name=='gesture_form'){form=(form+e.Args[0]+14)%14;report=true;}
        else if(e.Name=='gesture_turn')turn+=e.Args[0];
        else if(e.Name=='gesture_view')firstPerson=!firstPerson;
        else if(e.Name=='gesture_hold')hold=!hold;
        else if(e.Name=='gesture_idle'){running=false;report=true;}
        else return;
    }

    override void WorldTick()
    {
        if(level.MapName!="GESTOS")return;
        let p=CaelumPlayer(players[0].mo);
        if(!p || !p.CharacterProfile || !p.WeaponModel || !p.ArmorModel)return;
        if(!eye)
        {
            eye=Actor.Spawn('ActionReviewEye',p.Pos,NO_REPLACE);
            if(!eye)return;
            p.SetOrigin((0,0,0),false);
            running=true;since=level.time;
        }
        p.CharacterCreationComplete=true;p.CreationWizardOpen=false;
        p.CharacterProfile.Race=form<2?CaelumConstants.RACE_HUMAN:form<4?CaelumConstants.RACE_CAELITH:form<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN;
        p.CharacterProfile.Sex=form%2;p.CharacterProfile.BeastForm=form<6?0:(form-6)/2;
        p.WeaponModel.Equipped=clip==10 || clip==11 || clip==8 || clip==9;
        p.WeaponModel.WeaponType=clip==11?CaelumConstants.WEAPON_TYPE_CARBINE:CaelumConstants.WEAPON_TYPE_SWORD;
        p.Angle=270;p.Vel=(0,0,0);
        // Se inyecta únicamente la pista visual en la sala, sin gastar recursos
        // ni adjudicar artificialmente un impacto o una habilidad en campaña.
        CaelumPlayerActionMotion.ObserveWeapon(p);
        p.VisualGesture=clip;
        int cycle=70;
        p.VisualGestureStart=hold?level.time-31:level.time-(level.time-since)%cycle;
        p.VisualGestureDuration=running?55:0;
        p.UpdateWorldCarbineVisual();
        double height=CaelumAppearanceRegistry.StandingHeight(form,false)*p.Scale.Y;
        double angle=290+turn*25;
        eye.SetOrigin(p.Pos+(cos(angle)*height*1.28,sin(angle)*height*1.28,height*0.47),false);
        eye.Angle=angle+180;
        if(firstPerson)players[0].Camera=p;else players[0].Camera=eye;
        if(report)
        {
            Console.Printf("GESTURE clip=%d form=%d sample=%d bank=%d sprite=%d",clip,form,CaelumPlayerActionMotion.Sample(p),p.VisualActionBank,p.sprite);
            report=false;
        }
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(level.MapName!="GESTOS")return;
        static const String names[]={"Instinto animal","Alcance caelith","Resolución humana","Ardid duende","Invocación de clase","Descarga de clase","Trazado del sello","Presentar el tarot","Aturdimiento","Esquiva","Cambio de arma","Recarga"};
        String title=names[clip];
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(title)/2,8,title,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
