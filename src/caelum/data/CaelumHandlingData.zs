// Sólo desplazamientos de las capas ya compuestas. Se conserva el reloj del arma.
class CaelumHandlingData : Object
{
    const CONTACT_VOLUME=0.45;
    static Vector3 Kick(int kind,double fraction)
    {
        double pulse=Sin(180*Sqrt(Clamp(fraction,0.,1.)))*(1.-fraction);
        return kind==CaelumConstants.WEAPON_TYPE_SHOTGUN?(0.,11.*pulse,-6.*pulse):(0.,8.*pulse,-4.*pulse);
    }
    static Vector3 Reload(double fraction)
    {
        double lift=Sin(180*fraction);
        return (-7*lift,9*lift,-6*lift);
    }
    static double Deflection(CaelumPlayer user)
    {
        if(user.ParryMap!=level.MapName || user.ParryStart<=0)return 0;
        int age=level.time+1-user.ParryStart;
        if(age<0 || age>=CaelumDamageFeedback.FLASH_TICS)return 0;
        return 10*user.ParryForce*Sin(180.*age/CaelumDamageFeedback.FLASH_TICS);
    }
}