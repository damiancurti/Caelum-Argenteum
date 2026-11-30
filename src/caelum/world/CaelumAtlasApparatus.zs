// La geometría del paso y el estado del mecanismo pertenecen al mismo hub.
class CaelumAtlasApparatus : Actor
{
    bool Operated;
    override void PostBeginPlay()
    {
        Super.PostBeginPlay();
        switch(args[0])
        {
        case 0:SetStateLabel("ScaleWrong");break;
        case 1:SetStateLabel("WheelStill");break;
        case 2:SetStateLabel("Gauge");break;
        case 3:SetStateLabel("Train");break;
        case 4:SetStateLabel("Ferry");break;
        }
    }
    void Operate()
    {
        if(Operated)return;
        Operated=true;
        if(args[0]==0)SetStateLabel("ScaleLevel");
        if(args[0]==1)SetStateLabel("WheelTurning");
        if(args[0]==3)SetStateLabel("Turntable");
    }
    static void ActivateAt(int page)
    {
        let rig=CaelumAtlasApparatus(ActorIterator.Create(33400+page,"CaelumAtlasApparatus").Next());
        if(rig!=null)rig.Operate();
    }
    Default { Radius 18; Height 56; +NOGRAVITY +CANNOTPUSH +DONTTHRUST }
    States
    {
    Spawn: TNT1 A -1; Stop;
    ScaleWrong: ATWM A -1; Stop;
    ScaleLevel: ATWM B -1; Stop;
    WheelStill: ATWM C -1; Stop;
    WheelTurning: ATWM CDEF 4; Loop;
    Gauge: ATWM G -1; Stop;
    Train: ATWM H -1; Stop;
    Turntable:
        ATWM H 1 { if(Abs(DeltaAngle(Angle,args[1]))<1){Angle=args[1];SetStateLabel("Train");}else Angle+=Clamp(DeltaAngle(Angle,args[1]),-1.,1.); }
        Loop;
    Ferry: ATWM I -1; Stop;
    }
}
