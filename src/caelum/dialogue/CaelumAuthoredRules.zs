class CaelumAuthoredAttempt : Object
{
    String Key;
    int Chance,Roll;
}

// Las ramas escritas desde el editor sólo leen los valores de quien conversa.
// La página nativa ya fijó el multiplicador de Socialización para este jugador.
class CaelumAuthoredRules : Object
{
    static clearscope double Speech(CaelumPlayer u)
    { return CaelumSocialization.Dialogue(u); }

    static clearscope double Persuade(CaelumPlayer u)
    { return CaelumSocialization.Persuasion(u,CaelumGrowthRules.Percent(u.Attributes.Charisma,2)); }

    static clearscope double Emotion(CaelumPlayer u)
    { return CaelumGrowthRules.Percent(u.Attributes.Empathy,2); }

    static clearscope double Insight(CaelumPlayer u) { return u.Attributes.Insight; }
    static clearscope double Eloquence(CaelumPlayer u) { return u.Attributes.Eloquence; }
    static clearscope double Charisma(CaelumPlayer u) { return u.Attributes.Charisma; }
    static clearscope double Empathy(CaelumPlayer u) { return u.Attributes.Empathy; }

    const REVISION=1;
    static clearscope int Odds(double capacity,double difficulty)
    { return Clamp(int(Floor(capacity*100.0/difficulty+0.5)),0,100); }

    static clearscope CaelumAuthoredAttempt Find(CaelumPlayer u,int choice)
    {
        String stamp=CaelumAuthoredData.Stamp(choice);
        if(u==null || stamp=="")return null;
        let record=CaelumPersistentCharacterState(u.FindInventory("CaelumPersistentCharacterState"));
        if(record==null || record.AuthoredRevision<REVISION)return null;
        for(int i=0;i<record.AuthoredAttempts.Size();i++)
        {
            let item=record.AuthoredAttempts[i];
            if(item!=null && item.Key==stamp)return item;
        }
        return null;
    }

    static play void Attempt(CaelumPlayer user,int choice,int node,int offset)
    {
        // Sólo play tira los dados. El menú nunca aporta una dificultad ni un resultado.
        if(!CaelumSpirit.CanConverse(user) || !CaelumSocialization.Ready(user,node,offset)
            || !CaelumAuthoredData.Visible(choice,user) || Find(user,choice)!=null)return;
        int chance=CaelumAuthoredData.Chance(choice,user);
        if(chance<0)return;
        let record=user.GetPersistentCharacterState(true);
        if(record==null)return;
        // Las partidas anteriores tienen revisión 0 y ninguna tirada guardada.
        if(record.AuthoredRevision<REVISION)record.AuthoredRevision=REVISION;
        let item=new("CaelumAuthoredAttempt");
        item.Key=CaelumAuthoredData.Stamp(choice);
        item.Chance=chance;
        item.Roll=chance>=100?0:chance<=0?101:Random[CaelumAuthoredCheck](1,100);
        record.AuthoredAttempts.Push(item);
    }

    static clearscope String Caption(int choice,CaelumPlayer user,String text)
    {
        String skill=CaelumAuthoredData.Skill(choice);
        if(skill=="")return text;
        String tag=StringTable.Localize(skill,false);
        let result=Find(user,choice);
        int chance=result==null?CaelumAuthoredData.Chance(choice,user):result.Chance;
        if(chance>=0)tag.AppendFormat(" %d%%",chance);
        return "["..tag.."] "..text;
    }
}
