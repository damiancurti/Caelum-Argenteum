#include "caelum/world/CaelumAttackGate.zs"

// #1157. Revisión 1. Las partidas anteriores entran sin esquiva ni botones retenidos.
// El límite es exclusivo. Una nueva esquiva reinicia el gesto sin sumar duraciones.
class CaelumEvasion : Object play
{
    const DURATION=14;
    const INPUT=BT_ATTACK|BT_ALTATTACK;
    int UntilTic;
    vector3 RestOffset,PoseOffset;
    double RestRoll;

    static bool Active(Actor body)
    {
        if(body==null || body.health<=0)return false;
        let user=CaelumPlayer(body);
        if(user!=null)return level.time<user.EvasionUntil;
        let npc=CaelumCombatActor(body);
        return npc!=null && npc.Evasion!=null && level.time<npc.Evasion.UntilTic;
    }

    static void PlayerDodge(CaelumPlayer user)
    {
        user.EvasionUntil=level.time+DURATION;
        user.EvasionHeldButtons=user.player.cmd.buttons&INPUT;
        CaelumAttackGate.Interrupt(user,true);
        CaelumPlayerActionMotion.Begin(user,CaelumPlayerActionMotion.EVADE);
    }

    static void FilterInput(CaelumPlayer user)
    {
        if(user.player==null)return;
        bool blocked=level.time<user.EvasionUntil;
        if(!blocked && user.EvasionHeldButtons==0)return;
        // Cada botón se rearma por separado y sólo al soltarlo de verdad.
        int buttons=user.player.cmd.buttons;
        int held=buttons & (blocked?INPUT:user.EvasionHeldButtons);
        if(!(user.player.cheats&CF_PREDICTING))user.EvasionHeldButtons=held;
        user.player.cmd.buttons=buttons & ~held;
    }

    static void ActorDodge(CaelumCombatActor npc)
    {
        if(npc.Evasion==null)
        {
            npc.Evasion=new("CaelumEvasion");
            npc.Evasion.RestRoll=npc.Roll;
            npc.Evasion.RestOffset=npc.WorldOffset;
            npc.Evasion.PoseOffset=npc.WorldOffset;
            npc.SetModelFlag(MDL_USEACTORROLL);
        }
        npc.Evasion.UntilTic=level.time+DURATION;
        CaelumAttackGate.Interrupt(npc,true);
        if(npc.Evasion!=null)npc.Evasion.Step(npc);
    }

    void Finish(CaelumCombatActor npc)
    {
        if(npc.WorldOffset==PoseOffset)npc.WorldOffset=RestOffset;
        npc.Roll=RestRoll;
        npc.ClearModelFlag(MDL_USEACTORROLL);
        npc.Evasion=null;
    }

    void Step(CaelumCombatActor npc)
    {
        if(npc.health<=0 || level.time>=UntilTic){Finish(npc);return;}
        if(npc.WorldOffset!=PoseOffset)RestOffset=npc.WorldOffset;
        // Curva lateral del gesto EVADE del jugador, adaptada al pivote de los
        // pies. El modelo conserva su marcha, sin mover la posición ni la mira.
        double phase=double(DURATION-(UntilTic-level.time))/DURATION;
        double bank=CaelumPlayerActionMotion.EvasionBank(phase);
        double reach=npc.Radius*Sin(bank);
        double rise=npc.bNoGravity ? -Abs(reach) : Abs(reach)*0.5;
        vector2 lateral=(Sin(npc.Angle)*reach,-Cos(npc.Angle)*reach);
        PoseOffset=RestOffset+(lateral.X,lateral.Y,rise);
        npc.WorldOffset=PoseOffset;
        npc.Roll=RestRoll+bank*0.5;
    }
}
