// Los doce atributos primarios de cada personaje y sus cálculos se agrupan aquí para
// mantenerlos separados de las demás responsabilidades de CaelumPlayer.
class CaelumAttributes : Object
{
    // Capa física.
    double Strength;
    double Toughness;
    double Constitution;

    // Capa técnica.
    double Agility;
    double Dexterity;
    double Resilience;

    // Capa social.
    double Charisma;
    double Empathy;
    double Eloquence;

    // Capa mental.
    double Intelligence;
    double Patience;
    double Insight;

    // Atajo de desarrollo que omite los límites de creación sin modificar la
    // distribución guardada que se restaurará después.
    void SetAllForDebug(int level)
    {
        Strength = level;
        Toughness = level;
        Constitution = level;
        Agility = level;
        Dexterity = level;
        Resilience = level;
        Charisma = level;
        Empathy = level;
        Eloquence = level;
        Intelligence = level;
        Patience = level;
        Insight = level;
    }

    // Aplica las cuatro capas del perfil. Los tres atributos de cada capa parten del
    // mismo valor base.
    void InitializeFromCreation(
        CaelumCharacterProfile profile,
        CaelumCharacterAllocation allocation
    )
    {
        int physical = allocation.GetFinalLayerBase(profile, CaelumConstants.LAYER_PHYSICAL);
        int technical = allocation.GetFinalLayerBase(profile, CaelumConstants.LAYER_TECHNICAL);
        int social = allocation.GetFinalLayerBase(profile, CaelumConstants.LAYER_SOCIAL);
        int mental = allocation.GetFinalLayerBase(profile, CaelumConstants.LAYER_MENTAL);

        Strength = physical + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_STRENGTH];
        Toughness = physical + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_TOUGHNESS];
        Constitution = physical + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_CONSTITUTION];

        Agility = technical + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_AGILITY];
        Dexterity = technical + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_DEXTERITY];
        Resilience = technical + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_RESILIENCE];

        Charisma = social + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_CHARISMA];
        Empathy = social + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_EMPATHY];
        Eloquence = social + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_ELOQUENCE];

        Intelligence = mental + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_INTELLIGENCE];
        Patience = mental + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_PATIENCE];
        Insight = mental + allocation.AttributeBonus[CaelumConstants.ATTRIBUTE_INSIGHT];
        if(profile.Standalone!=null)profile.Standalone.Apply(self);
    }

    // Las pasivas menores suman base antes del porcentaje de colección.
    play void ApplyTarotMinorBonuses(CaelumPersistentCharacterState record)
    {
        if (record == null) return;
        Strength += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_STRENGTH);
        Toughness += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_TOUGHNESS);
        Constitution += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_CONSTITUTION);
        Agility += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_AGILITY);
        Dexterity += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_DEXTERITY);
        Resilience += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_RESILIENCE);
        Charisma += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_CHARISMA);
        Empathy += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_EMPATHY);
        Eloquence += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_ELOQUENCE);
        Intelligence += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_INTELLIGENCE);
        Patience += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_PATIENCE);
        Insight += record.GetTarotMinorBaseBonus(CaelumConstants.ATTRIBUTE_INSIGHT);
    }

    // Recalcular siempre desde creación/equipo antes de aplicar el factor.
    // Nunca multiplicar la asignación guardada ni truncar fracciones de nivel.
    void ApplyTarotBonus(int percent)
    {
        double factor = 1.0 + Max(0, percent) / 100.0;
        Strength *= factor;
        Toughness *= factor;
        Constitution *= factor;
        Agility *= factor;
        Dexterity *= factor;
        Resilience *= factor;
        Charisma *= factor;
        Empathy *= factor;
        Eloquence *= factor;
        Intelligence *= factor;
        Patience *= factor;
        Insight *= factor;
    }

    // Suma los doce atributos primarios. Con el valor neutro de prueba de 3, el
    // resultado esperado es 36.
    double GetTotalPrimaryLevels()
    {
        return Strength + Toughness + Constitution
            + Agility + Dexterity + Resilience
            + Charisma + Empathy + Eloquence
            + Intelligence + Patience + Insight;
    }
}
