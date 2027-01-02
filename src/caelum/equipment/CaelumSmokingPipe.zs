// La pipa se recoge como objeto físico. El gesto sólo controla la presentación.
class CaelumSmokingPipe : CaelumSpecialInventoryItem
{
    Default
    {
        Tag "$CA_PIPE_NAME";
        Inventory.Icon "graphics/caelum/icons/pipe.png";
    }
    override int GetSpecialCategory() { return CaelumConstants.EQUIPMENT_KIND_KEY_ITEM; }
    override int GetSpecialType() { return CaelumConstants.KEY_ITEM_PIPE; }
    override double GetUnitWeight() { return CaelumConstants.PIPE_WEIGHT; }
    States
    {
    Spawn:
        QPIP A -1;
        Stop;
    Bank0: QP0A A -1; Stop;
    Bank1: QP0B A -1; Stop;
    Bank2: QP0C A -1; Stop;
    Bank3: QP0D A -1; Stop;
    Bank4: QP0E A -1; Stop;
    }
    static CaelumSmokingPipe OnTable(CaelumDiningTable table)
    {
        if(table==null || table.PipePlacementRevision>=1)return null;
        // Cerca del borde, fuera de las hileras de platos. Se siembra una sola vez.
        double end=table.LengthMU()/2-GetDefaultByType("CaelumSmokingPipe").Radius;
        let p=Actor.Spawn("CaelumSmokingPipe",table.LocalPoint(end,-table.WidthMU()/2,table.SurfaceHeight()),NO_REPLACE);
        if(p==null)return null;
        p.bNoGravity=true;
        p.Angle=table.Angle;
        table.PipePlacementRevision=1;
        return CaelumSmokingPipe(p);
    }
    override bool TryPickup(in out Actor toucher)
    {
        bool gravity=bNoGravity;
        bNoGravity=false;
        if(Super.TryPickup(toucher))return true;
        bNoGravity=gravity;
        return false;
    }
    bool Smoke(CaelumPlayer user)
    {
        if(Owner!=user || InMagicBox || user==null || user.health<=0 || !CaelumPlayerAuthority.CanMutate(user))return false;
        if(user.EquipmentMenuOpen)user.ToggleEquipmentMenu();
        user.VisualPipeUntil=level.time+CaelumGestures.Length(CaelumGestures.G_SMOKE);
        CaelumPlayableSocial.Start(user,CaelumGestures.G_SMOKE);
        return true;
    }
    static int Pose(CaelumPlayer user)
    {
        int duration=CaelumGestures.Length(CaelumGestures.G_SMOKE);
        int age=duration+level.time-user.VisualPipeUntil;
        if(age<0 || age>=duration || user.health<=0)return -1;
        int sample=age/CaelumGestures.Stride;
        return sample+(CaelumRestState.IsSeated(user)?duration/CaelumGestures.Stride+1:0);
    }
    static void Present(CaelumPlayer user,int sample)
    {
        let base=GetDefaultByType("CaelumSmokingPipe");
        user.sprite=base.FindStateByString(String.Format("Bank%d",sample/26)).sprite;
        user.frame=sample%26;
    }
    static ui void FirstPerson(CaelumPlayer user)
    {
        if(user.VisualPipeUntil<=level.time || user.player.camera!=user || (user.player.cheats&CF_CHASECAM))return;
        double t=1.-double(user.VisualPipeUntil-level.time)/CaelumGestures.Length(CaelumGestures.G_SMOKE);
        if(t<0)return;
        double lift=Clamp(Min(t/.39,(1.-t)/.4),0.,1.);
        lift=lift*lift*(3-2*lift);
        double size=Screen.GetHeight()*.31;
        let image=TexMan.CheckForTexture("graphics/caelum/icons/pipe_view.png");
        Screen.DrawTexture(image,false,Screen.GetWidth()*.5,Screen.GetHeight()-size*.88*lift,
            DTA_DestWidthF,size,DTA_DestHeightF,size);
    }
}
