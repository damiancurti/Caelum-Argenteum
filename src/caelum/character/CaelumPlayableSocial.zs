// #1195. El cuerpo social toma prestada la presentación, nunca el inventario.
// Los índices de postura y el reloj pertenecen al banco de gestos compartido.
class CaelumPlayableSocial : Object play
{
    const DOMINGO = 14;

    static int Identity(CaelumPlayer u)
    {
        let chapter=CaelumChapter.Read(u);
        if(chapter!=null && level.MapName=="CAPRE" && chapter.Step==CaelumChapterData.PRACTICE)
            return DOMINGO;
        let p=u.CharacterProfile;
        return CaelumAppearance.Identity(p.Race,p.Sex,p.BeastForm);
    }

    static bool Available(CaelumPlayer u)
    {
        if(u==null || u.player==null || u.player.mo!=u || u.health<=0 || u.CharacterProfile==null
            || !u.CharacterCreationComplete || u.CreationWizardOpen || u.WaterLevel>=3
            || u.VisualActionBank || u.ForcedSleepTics>0 || CaelumRestState.IsSleeping(u))return false;
        let c=CaelumChapter.Read(u);
        if(c!=null && c.Dialog())return false;
        return !(u.player.cmd.buttons&(BT_ATTACK|BT_ALTATTACK|BT_JUMP|BT_CROUCH));
    }

    static bool AtTable(CaelumPlayer u)
    {
        if(!CaelumRestState.IsSeated(u))return false;
        let nearby=BlockThingsIterator.Create(u,u.UseRange*CaelumDailyRules.RangeFactor);
        while(nearby.Next())
        {
            let table=CaelumDiningTable(nearby.thing);
            if(table!=null && table.CanDine(u))return true;
        }
        return false;
    }

    static void Request(CaelumPlayer u,int cue)
    {
        if(cue<0 || cue>=CaelumGestures.Count || u==null)return;
        if(cue==CaelumGestures.G_REST)
        {
            if(u.SocialVisual!=null)
            {
                if(u.SocialVisual.Cue==CaelumGestures.G_SMOKE)u.VisualPipeUntil=0;
                u.SocialVisual.Destroy();
            }
            return;
        }
        if(!Available(u))return;
        if(cue==CaelumGestures.G_SMOKE)
        {
            let pipe=CaelumSmokingPipe(u.FindInventory("CaelumSmokingPipe"));
            if(pipe==null || !pipe.Smoke(u))
            {
                CaelumNotifications.Notify(u,StringTable.Localize("CA_PS_NEED_PIPE",false));
                return;
            }
        }
        if(cue==CaelumGestures.G_SLAM && !AtTable(u))
        {
            CaelumNotifications.Notify(u,StringTable.Localize("CA_PS_TABLE",false));
            return;
        }
        Start(u,cue,true);
    }

    static void Start(CaelumPlayer u,int cue,bool preview=false)
    {
        if(!Available(u) || cue<=0 || cue>=CaelumGestures.Count)return;
        if(cue!=CaelumGestures.G_SMOKE && u.VisualPipeUntil>level.time)return;
        let v=u.SocialVisual;
        if(v==null)
        {
            v=CaelumSocialBody(Actor.Spawn("CaelumSocialBody",u.Pos,NO_REPLACE));
            if(v==null)return;
            u.SocialVisual=v;
            v.Master=u;v.HiddenVisual=u;
            v.PlayerLook=Identity(u);
            v.bMasterNoSee=true;
            if(v.PlayerLook==DOMINGO)
            {
                let scene=CaelumMainM00QuestController(EventHandler.Find("CaelumMainM00QuestController"));
                if(scene==null || scene.ChapterSet==null || scene.ChapterSet.TrainingBody==null)
                {v.Destroy();return;}
                v.HiddenVisual=scene.ChapterSet.TrainingBody;
            }
            v.RestoreModel=(v.HiddenVisual.RenderHidden&2)==0;
            v.HiddenVisual.RenderHidden|=2;
        }
        v.Seated=CaelumRestState.IsSeated(u);
        v.Act(cue);
        if(preview && v.Portrait==null && u.player.camera==u)
        {
            v.Portrait=CaelumSocialCamera(Actor.Spawn("CaelumSocialCamera",u.Pos,NO_REPLACE));
            if(v.Portrait!=null)
            {
                v.Portrait.Subject=u;
                v.Portrait.UpdateView();
                u.player.camera=v.Portrait;
            }
        }
        v.Present();
    }

    static void Dress(CaelumSocialBody v,CaelumPlayer u)
    {
        int id=v.PlayerLook;
        int hand=id==DOMINGO?0:id;
        int tone=id==DOMINGO?0:Clamp(u.CharacterProfile.SkinTone,0,CaelumAppearance.TONE_COUNT-1);
        int skin=hand>=6?6+((hand-6)/2)*3+tone:hand>=2 && hand<=3?3+tone:tone;
        String skinFolder=skin<3?"models/caelum/portraits/players":"models/caelum/players";
        String folder="models/caelum/social/cast";
        let look=u.CharacterProfile;
        int detail=id==DOMINGO?0:look.FaceDetail;
        // Con un detalle elegido usamos la cabeza del perfil en el mismo esqueleto social.
        String model=detail>0?"shell%d.iqm":"p%d.iqm";
        v.A_ChangeModel('None',0,folder,Name(String.Format(model,id)),0,folder,Name(String.Format("p%d.png",id)));
        for(int slot=1;slot<=7;slot++)
            v.A_ChangeModel('None',slot,"models/caelum/social/players",'b0_shirt.iqm',slot,
                "models/caelum/portraits/players",'hskin0.png',CMDL_HIDEMODEL);
        v.A_ChangeModel('None',4,"models/caelum/social/players",Name(String.Format("b%d_hands.iqm",hand)),4,
            skinFolder,Name(String.Format("hskin%d.png",skin)));
        if(detail>0)
            CaelumFamilyModels.BindHead(v,id,look.Face,tone,look.HairStyle,look.HairColor,false,false,true,false);
        v.WearDetail(hand,look.Face,detail);
        v.Stool(false);v.Cards(false);
        v.LastFrame=-1;v.Dealing=false;v.Smoking=false;v.Ready=true;
    }

    static bool Frame(CaelumSocialBody v,CaelumPlayer u)
    {
        int age=level.time-v.Started;
        if(!Available(u) || u.SocialVisual!=v || v.HiddenVisual==null || v.HiddenVisual.bDestroyed
            || Identity(u)!=v.PlayerLook || age<0 || age>CaelumGestures.Length(v.Cue)
            || (v.Cue==CaelumGestures.G_SMOKE && u.VisualPipeUntil<=level.time)
            || (v.Cue==CaelumGestures.G_SLAM && !CaelumRestState.IsSeated(u)))return false;
        if(!v.Ready)Dress(v,u);
        v.Seated=CaelumRestState.IsSeated(u);
        v.Scale=v.PlayerLook==DOMINGO?v.HiddenVisual.Scale:u.Scale;
        v.Angle=u.Angle;v.WorldOffset=u.WorldOffset;v.FloorClip=u.FloorClip;
        v.bInvisible=v.HiddenVisual.bInvisible;
        v.SetOrigin(u.Pos,true);v.Prev=u.Prev;
        v.A_SetRenderStyle(u.Alpha,u.GetRenderStyle());
        return true;
    }
}

// Sólo los gestos pedidos expresamente toman la cámara y sólo si está libre.
class CaelumSocialCamera : SpectatorCamera
{
    CaelumPlayer Subject;

    void UpdateView()
    {
        tracer=Subject;
        SetOrigin(Subject.Pos,true);
        CameraFOV=Subject.player.FOV;
        // El radio deja espacio para las manos al adelantar los brazos.
        Init(Max(Subject.UseRange,Subject.Height+Subject.Radius),Subject.Angle+180,18,VPSF_ABSOLUTEOFFSET);
    }
    override void Tick()
    {
        if(Subject==null || Subject.player==null || Subject.player.camera!=self
            || Subject.SocialVisual==null || Subject.SocialVisual.Portrait!=self)
        {Destroy();return;}
        UpdateView();
    }
    override void OnDestroy()
    {
        if(Subject!=null && Subject.player!=null && Subject.player.camera==self)
            Subject.player.camera=Subject;
        Super.OnDestroy();
    }
}
