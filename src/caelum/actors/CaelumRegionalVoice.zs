// Una sola familia por clase concreta. Los acompañantes, los actores de
// diagnóstico y el resto del bestiario conservan sus sonidos anteriores.
class CaelumRegionalVoice : Object play
{
    static String Prefix(Actor body)
    {
        switch(body.GetClassName())
        {
            case 'CaelumGiantRat': return "caelum/regional/rat/";
            case 'CaelumBestiary032': return "caelum/regional/llorona/";
            case 'CaelumBestiary003': return "caelum/regional/lobizon/";
            case 'CaelumBestiary044': return "caelum/regional/basilisco/";
            case 'CaelumBestiary031': return "caelum/regional/viuda/";
            case 'CaelumBestiary027': return "caelum/regional/light/";
            case 'CaelumBestiary001': return "caelum/regional/witch/";
            case 'CaelumRegionalWarlock': return "caelum/regional/warlock/";
            case 'CaelumBull': return "caelum/regional/bull/";
            case 'CaelumTravelBandit': return "caelum/regional/outlaw/";
            case 'CaelumTravelCarbineBandit': return "caelum/regional/rifleman/";
            case 'CaelumPortDefender': return "caelum/regional/guard/";
            case 'CaelumBestiary017': return "caelum/regional/solapa/";
            case 'CaelumBestiary030': return "caelum/regional/tinboar/";
            case 'CaelumBestiary037': return "caelum/regional/pampayoj/";
        }
        return "";
    }

    static Sound Cue(Actor body, String eventName, Sound original=0)
    {
        String path=Prefix(body);
        if(path=="")return original;
        return path .. eventName;
    }

    static String Bind(Actor body)
    {
        String path=Prefix(body);
        if(path=="")return "";
        body.ActiveSound=path .. "rest";
        body.DeathSound=path .. "death";
        if(body is "CaelumGiantRat")body.PainSound=path .. "pain";
        return path;
    }

    static void Attack(Actor body)
    {
        Sound voice=Cue(body,"attack");
        if(voice!=0)body.A_StartSound(voice,CHAN_VOICE);
    }
}

// El catálogo comparte CA-FOLK-001. Esta variante explícita hereda su
// representación y reglas, sin alternar voces ni crear encuentros nuevos.
class CaelumRegionalWarlock : CaelumBestiary001 {}
