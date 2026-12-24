// Clase base para objetos de escenario que pueden desplazarse por fuerza física.
// Las subclases aportan sprite, dimensiones, masa y cualquier sonido propio.
class CaelumMovableProp : Actor
{
    mixin CaelumWaterMotion;

    CaelumTelekinesisEffect TelekinesisBinding;
    CaelumTarotLift TarotLift;

    override void Tick()
    {
        if(WaterLevel>0)FloatFromBottom();
        CaelumTelekinesisRules.Physics(self);
        Super.Tick();
    }

    // args[0] expresa el requisito como PhysicalPushMultiplier × 100.
    // Ejemplo de formato técnico: 150 representa un multiplicador 1.50.
    // Un valor <= 0 se considera sin configurar y bloquea el movimiento.
    virtual double GetRequiredPhysicalPower()
    {
        if (args[0] <= 0) { return -1.0; }
        return args[0] / 100.0;
    }

    virtual bool CanBePushedWith(double physicalPower)
    {
        double requiredPower = GetRequiredPhysicalPower();
        return requiredPower > 0.0
            && Max(0.0, physicalPower) >= requiredPower;
    }

    // Aplica un único impulso reutilizando la potencia física calculada por el
    // jugador. No modifica la fórmula ni crea una segunda estadística de fuerza.
    virtual bool TryPushFrom(
        Actor pusher,
        double physicalPower,
        double pushForce
    )
    {
        if (pusher == null || !CanBePushedWith(physicalPower))
        {
            return false;
        }

        double pushAngle = VectorAngle(
            Pos.X - pusher.Pos.X,
            Pos.Y - pusher.Pos.Y
        );
        Thrust(Max(0.0, pushForce), pushAngle);
        return true;
    }

    override int TakeSpecialDamage(Actor inflictor,Actor source,int damage,Name mod)
    {return Max(0,int(Super.TakeSpecialDamage(inflictor,source,damage,mod)
        *CaelumRally.DamageFactor(self,source)+0.5));}

    override int DamageMobj(Actor inflictor,Actor source,int damage,Name mod,int flags,double angle)
    {
        if(flags & DMG_FORCED)damage=Max(0,int(damage*CaelumRally.DamageFactor(self,source)+0.5));
        return Super.DamageMobj(inflictor,source,damage,mod,flags,angle);
    }

    Default
    {
        +SOLID
        +SHOOTABLE
        +INVULNERABLE
        -PUSHABLE
        Gravity 1.0;
    }
}
