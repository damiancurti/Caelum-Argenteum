// Planificación sin actores, inventarios ni reloj mutados. La confirmación
// vuelve a calcular el mismo modelo y aplica una sola transacción de viaje.
class CaelumJourneyRules : Object play
{
    const MAP_UNITS_PER_METER = CaelumPhysicsUnits.MAP_UNITS_PER_METER;
    const WALK_HOURS = 16;
    const SLEEP_HOURS = 8;
    // Valores nominales de marcha; viento favorable y tripulación de relevo.
    const CART_KMH = 3.0;
    const SHIP_KNOTS = 5.0;
    const KM_PER_NAUTICAL_MILE = 1.852;
    // Límite técnico explícito del planificador; nunca trunca una ruta.
    const MAX_WALK_HOURS = 24 * 30;

    static clearscope double DistanceKm(int id)
    {
        if (id == 8 || id == 9 || id == CaelumWorldCatalogue.CONNECTION_MAZE_TO_PORT) return 10.0;
        if (id == 10 || id == 11) return 500.0;
        return 0.0;
    }

    static clearscope int SleepCount(int walkTics)
    { return walkTics > 0 ? (walkTics - 1) / (WALK_HOURS * CaelumWorldClock.TicsPerHour()) : 0; }

    static clearscope int MovingTics(int elapsed,int mode)
    {
        if(mode==CaelumJourneyState.MODE_SHIP)return elapsed;
        int hour=CaelumWorldClock.TicsPerHour();
        return elapsed/(24*hour)*WALK_HOURS*hour+Min(elapsed%(24*hour),WALK_HOURS*hour);
    }

    static clearscope bool ValidMode(int id, int mode)
    {
        return mode == CaelumJourneyState.MODE_FOOT || mode == CaelumJourneyState.MODE_CARAVAN
            || ((id == 10 || id == 11) && (mode == CaelumJourneyState.MODE_CART || mode == CaelumJourneyState.MODE_SHIP));
    }

    static clearscope String ModeKey(int mode)
    {
        if(mode == CaelumJourneyState.MODE_CART)return "CA_JOURNEY_CART";
        if(mode == CaelumJourneyState.MODE_SHIP)return "CA_JOURNEY_SHIP";
        return mode == CaelumJourneyState.MODE_CARAVAN ? "CA_JOURNEY_CARAVAN" : "CA_JOURNEY_FOOT";
    }

    static clearscope int ShipSleepTics(int sailingTics)
    {
        int hour = CaelumWorldClock.TicsPerHour();
        return (sailingTics / (24 * hour)) * 8 * hour + Max(0, sailingTics % (24 * hour) - 16 * hour);
    }

    static double SpeedForMode(CaelumPlayer user,int mode)
    {
        if(mode == CaelumJourneyState.MODE_CART)return CART_KMH;
        if(mode == CaelumJourneyState.MODE_SHIP)return SHIP_KNOTS * KM_PER_NAUTICAL_MILE;
        return WalkingKmh(user);
    }

    static clearscope String Duration(int tics)
    {
        int minutes = int(Ceil(double(tics) * 60 / CaelumWorldClock.TicsPerHour()));
        return String.Format("%d d %02d h %02d min", minutes / 1440, (minutes / 60) % 24, minutes % 60);
    }

    // El menú usa la marcha nominal. La votación muestra el coste simulado del grupo.
    static clearscope double ChartPace(CaelumPlayer user)
    {
        if(user==null)return 0;
        return gameinfo.normforwardmove[0]*CaelumConstants.GZDOOM_BASE_MOVEMENT
            * Max(0.,user.EffectiveMovementPercent/100.)*user.Speed*Actor.ORIG_FRICTION_FACTOR
            / (1.-Actor.ORIG_FRICTION)*TICRATE*3.6/MAP_UNITS_PER_METER;
    }

    static double WalkingMUPerTic(CaelumPlayer user)
    {
        if (user == null || user.DerivedStats == null || user.IsPhysicallyImmobilized()) return 0;
        // Marcha sostenida en suelo normal, de pie, sin correr ni diagonales.
        // TweakSpeeds: entrada normal * ForwardMove1 * Speed / 256.
        // El desplazamiento incluye el impulso anterior a la fricción nativa.
        // No usar Vel ni la aceleración inicial: parado no significa incapaz.
        double factor = CaelumConstants.GZDOOM_BASE_MOVEMENT * CaelumThermalEffects.Speed(user)
            * Max(0.0, user.EffectiveMovementPercent / 100.0);
        if (user.ElementalStatus != null) factor *= user.ElementalStatus.GetMovementMultiplier();
        if (!user.Alternative)
            for (Inventory item = user.Inv; item != null; item = item.Inv)
                factor *= item.GetSpeedFactor();
        return gameinfo.normforwardmove[0] * factor * user.Speed
            * Actor.ORIG_FRICTION_FACTOR / (1.0 - Actor.ORIG_FRICTION);
    }

    static double WalkingKmh(CaelumPlayer user)
    { return WalkingMUPerTic(user) * TICRATE * 3.6 / MAP_UNITS_PER_METER; }

    static String BlockReason(CaelumPlayer user)
    {
        if (user.DerivedStats == null || user.Attributes == null || user.IsPhysicallyImmobilized()
            || user.CombatTimeRemaining > 0 || user.WaterLevel != 0 || !user.player.onground
            || user.StaffCastPending || user.WeaponChargeActive || user.WeaponChargedStateActive
            || user.RangedReloadActive || user.CombatBlockModeActive
            || user.UnderwaterAirRecoveryDebt > 0 || user.UnderwaterAirRecoveryTicsRemaining > 0)
            return "CA_JOURNEY_BUSY";
        let s = user.ElementalStatus;
        if (s != null && (s.HasBurnHeat() || s.BurnRemaining > 0 || s.CutRemaining > 0 || s.PoisonRemaining > 0 || s.DiseaseRemaining > 0
            || s.FreezeRemaining > 0 || s.DazzleRemaining > 0 || s.EarthPenaltyRemaining > 0
            || s.LightningStunRemaining > 0)) return "CA_JOURNEY_BUSY";
        let thermal=CaelumThermalBody.Get(user);
        if(thermal!=null && thermal.DrinkRemaining>0)return "CA_JOURNEY_EFFECT";
        // No extender, borrar ni simular arbitrariamente efectos externos.
        if (CaelumClassCastView.Active(user) || user.RacialAbility != null || CaelumBattleCry.Active(user)
            || CaelumSurvivalInstinct.Active(user) || CaelumMiracle.Affected(user)
            || CaelumRally.Affected(user)) return "CA_JOURNEY_EFFECT";
        let record = user.GetPersistentCharacterState(false);
        if (record != null && CaelumTarotService.EffectTics(record) > 0) return "CA_JOURNEY_EFFECT";
        for (Inventory item = user.Inv; item != null; item = item.Inv)
            if (Powerup(item) != null) return "CA_JOURNEY_EFFECT";
        return "";
    }
}

// Copia de valores exclusivamente numérica. Ambas previsiones recorren las
// mismas tasas y pulsos de un tic; una usa provisiones ilimitadas para calcular
// lo necesario y la otra sólo lo que el personaje lleva fuera de la Caja.
class CaelumJourneyModel : Object play
{
    double Hunger, Thirst, Sleep, Air, Anima, Lucidity, Adrenaline;
    double HealingFraction, DamageFraction, Stun;
    int Health, MaxHealth, ElapsedTics, WalkTics, SleepTics;
    int FoodSpent, WaterSpent, FoodStock, WaterStock;
    double ContainerStock, ContainerSpent;
    int FoodEffectTics, FoodPulseTics, WaterEffectTics, WaterPulseTics;
    double FoodPulse, WaterPulse, Mass;
    double HungerLoss, ThirstLoss, SleepLoss, Consumption;
    double HealthRate, AirRate, AnimaRate, MaxAir, MaxAnima, MaxAdrenaline, HealthPenalty;
    bool Unlimited, Bag;
    double ThermalExposure,ThermalToughness;
    CaelumAltitudeState Altitude;
    double AltitudeSecondsPerTic;
    CaelumFoodIllness FoodIllness;
    CaelumJourneyFood FoodInventory;
    double FoodToughness;
    CaelumContaminationExposure Contamination;
    CaelumLoversJourney Lovers;
    int LoversIndex;

    void Capture(CaelumPlayer user, bool useUnlimitedSupplies, bool captureEnvironment = true)
    {
        Unlimited = useUnlimitedSupplies;
        let foodRecord=user.GetPersistentCharacterState(false);
        FoodIllness=foodRecord!=null && foodRecord.FoodIllness!=null
            ? foodRecord.FoodIllness.Copy() : new('CaelumFoodIllness');
        FoodIllness.Ensure();FoodToughness=user.Attributes.Toughness;
        if(captureEnvironment){FoodInventory=new('CaelumJourneyFood');FoodInventory.Capture(user);}
        let contactThermal=CaelumThermalService.CaptureForecast(user);
        if(captureEnvironment && contactThermal!=null)
        {Contamination=new('CaelumContaminationExposure');Contamination.Capture(user,contactThermal);Contamination.BindFood(FoodInventory);}
        let observedAltitude=CaelumAltitudeService.Update(user);
        Altitude=observedAltitude!=null ? observedAltitude.Copy() : null;
        AltitudeSecondsPerTic=3600.0/CaelumWorldClock.TicsPerHour();
        let thermal=CaelumThermalBody.Get(user);
        ThermalExposure=thermal!=null ? thermal.Exposure : 0;ThermalToughness=thermal!=null ? thermal.Toughness : 0;
        let d = user.DerivedStats;
        Mass = Max(1, d.BaseMass); FoodPulse = 80.0 / Mass;
        Hunger = user.CurrentHunger; Thirst = user.CurrentThirst; Sleep = user.CurrentSleep;
        Air = user.CurrentAir; Anima = user.CurrentAnima; Lucidity = user.CurrentLucidity;
        Adrenaline = user.CurrentAdrenaline; Stun = user.LucidityPhysicalStunRemaining;
        Health = user.health; MaxHealth = user.CaelumMaximumHealth;
        HealingFraction = user.NaturalHealthRegenerationAccumulator;
        DamageFraction = user.SurvivalDamageAccumulator;
        Consumption = d.GetHungerThirstConsumptionMultiplier(user.Attributes);
        double passive = d.BaseMassMultiplier * Consumption;
        HungerLoss = 100.0 * passive / (CaelumConstants.HUNGER_EMPTY_GAME_HOURS * CaelumWorldClock.TicsPerHour());
        ThirstLoss = 100.0 * passive / (CaelumConstants.THIRST_EMPTY_GAME_HOURS * CaelumWorldClock.TicsPerHour());
        SleepLoss = 100.0 * Consumption
            / (CaelumConstants.SLEEP_EMPTY_GAME_HOURS * CaelumWorldClock.TicsPerHour());
        HealthRate = d.HealthRegenerationPerSecond / TICRATE;
        AirRate = d.AirRegenerationPerSecond / TICRATE;
        AnimaRate = d.AnimaRegenerationPerSecond / TICRATE;
        MaxAir = d.MaximumAir; MaxAnima = d.MaximumAnima; MaxAdrenaline = d.MaximumAdrenaline;
        HealthPenalty = d.HealthPenaltyMultiplier;
        for (Inventory item = user.Inv; item != null; item = item.Inv)
        {
            let ration = CaelumConsumableItem(item);
            if (ration != null && !ration.InMagicBox && ration.Amount > 0)
            {
                let container = CaelumWaterContainer(ration);
                if (container != null) { if (container.IsDrinkable()) ContainerStock += Max(0.0, container.WaterLiters); }
                else if (CaelumFoodData.Prepared(CaelumFoodInventory.Kind(ration)))
                    FoodStock += Min(ration.Amount, 1000000000 - FoodStock);
                else if (ration.GetConsumableType() == CaelumConstants.CONSUMABLE_WATER_RATION)
                    WaterStock += Min(ration.Amount, 1000000000 - WaterStock);
            }
            let ownedBag = CaelumSleepingBag(item);
            if (ownedBag != null && !ownedBag.InMagicBox && ownedBag.Amount > 0) Bag = true;
        }
    }

    virtual void BeginServings()
    {
        // No desperdiciar una porción por encima del máximo. Se come durante
        // la marcha y antes/después de acampar; no se empieza a comer dormido.
        if (FoodEffectTics == 0 && (Unlimited || FoodSpent < FoodStock))
        {
            int kind=FoodInventory!=null?FoodInventory.NextKind():-1;
            double portion=CaelumFoodRules.ServingHunger(kind>=0?kind:CaelumFoodData.RATION,Mass);
            if(Hunger<=100.0-Min(100.0,portion))
            {
                if(FoodInventory!=null && FoodIllness!=null && kind>=0)
                    FoodIllness.Contamination=Min(100.0,FoodIllness.Contamination+CaelumFoodRules.Intake(
                        FoodInventory.Consume(),CaelumFoodData.ServingGrams(kind),Mass));
                FoodPulse=portion/CaelumConstants.CONSUMABLE_REGENERATION_SECONDS;
                FoodSpent++; FoodEffectTics = 10 * TICRATE; FoodPulseTics = 0;
            }
        }
        if (WaterEffectTics != 0) return;
        // La dosis histórica de agua no depende del plato servido en el viaje.
        double dose = CaelumFoodRules.ServingHunger(CaelumFoodData.RATION,Mass);
        bool ration = Unlimited || WaterSpent < WaterStock;
        double liters = ration ? 0 : Min(Mass / 500.0, ContainerStock - ContainerSpent);
        if (!ration) dose = liters * 5000.0 / Mass;
        if (dose <= 0.000001 || Thirst > 100.0 - Min(100.0, dose)) return;
        if (ration) WaterSpent++;
        else ContainerSpent += liters;
        WaterPulse = dose / 10; WaterEffectTics = 10 * TICRATE; WaterPulseTics = 0;
    }

    virtual void Pulses()
    {
        if (FoodEffectTics > 0)
        {
            FoodPulseTics++;
            if (FoodPulseTics >= TICRATE)
            {
                FoodPulseTics = 0;
                double gained = Min(FoodPulse, 100.0 - Hunger);
                Hunger += gained; Sleep = Max(0.0, Sleep - gained / 4.0);
                if(FoodIllness!=null)FoodIllness.Satiation(gained);
            }
            FoodEffectTics--;
        }
        if (WaterEffectTics > 0)
        {
            WaterPulseTics++;
            if (WaterPulseTics >= TICRATE)
            {
                WaterPulseTics = 0; double before=Thirst;Thirst = Min(100.0, Thirst + WaterPulse);
                if(FoodIllness!=null)FoodIllness.Satiation(Thirst-before);
            }
            WaterEffectTics--;
        }
    }

    virtual double Comfort(bool sleeping)
    { return sleeping && Bag && Hunger > 10 && Thirst > 10 ? 3.0 : 1.0; }

    virtual double SleepRecoveryScale() { return 1.0; }
    virtual double AnimaComfort(bool sleeping) { return 1.0; }
    virtual int AirHealth() { return Health; }
    virtual double AirAdrenaline() { return Adrenaline; }
    virtual void ThirstStep(double comfort)
    {Thirst=Max(0.0,Thirst-ThirstLoss/comfort);}

    void ReceiveJourneyDamage(int amount)
    {if(Lovers!=null)Lovers.Damage(LoversIndex,amount);else Health=Max(0,Health-amount);}

    virtual void Step(bool sleeping)
    {
        if(Altitude!=null && Health>0){Altitude.Advance(AltitudeSecondsPerTic);Altitude.RefreshFactors();}
        if (!sleeping) BeginServings();
        Pulses();
        // Los factores de comodidad coinciden con la bolsa real. No se crean
        // camas ni suministros: sin bolsa se duerme en el suelo (factor 1).
        double comfort = Comfort(sleeping);
        Hunger = Max(0.0, Hunger - HungerLoss / comfort);
        ThirstStep(comfort);
        Sleep = sleeping ? CaelumRestRules.RecoverSleep(Sleep, SleepRecoveryScale())
            : Max(0.0, Sleep - SleepLoss);
        Stun = Max(0.0, Stun - 1.0 / TICRATE);
        double oldLucidity = Lucidity;
        Lucidity = sleeping ? Max(0.0, Lucidity - CaelumSleepRules.LUCIDITY_PER_SECOND / TICRATE)
            : Min(100.0, Lucidity + 100.0 / CaelumConstants.LUCIDITY_FULL_RECOVERY_SECONDS / TICRATE);
        if (oldLucidity > 10 && Lucidity <= 10)
            Stun = CaelumConstants.LUCIDITY_PHYSICAL_STUN_SECONDS
                * (1.0 + ((Sleep <= 10 ? 4.0 : Sleep <= 50 ? 2.0 : 1.0) - 1.0) * HealthPenalty);
        Adrenaline = Max(0.0, Adrenaline - CaelumConstants.ADRENALINE_DECAY_PER_SECOND / TICRATE);
        double animaRest=AnimaComfort(sleeping),animaCosts=Consumption/(animaRest*animaRest);
        double recoveredAnima=CaelumRecoveryRules.Affordable(Min(MaxAnima-Anima,AnimaRate*animaRest),MaxAnima,Hunger,Thirst,animaCosts);
        Anima+=recoveredAnima;
        Hunger=Max(0.0,Hunger-recoveredAnima*CaelumRecoveryRules.HungerCost(MaxAnima,animaCosts));
        Thirst=Max(0.0,Thirst-recoveredAnima*CaelumRecoveryRules.ThirstCost(MaxAnima,animaCosts));
        int critical = int(Hunger <= 10) + int(Thirst <= 10) + int(Sleep <= 10 && !sleeping);
        if (critical == 0) DamageFraction = 0;
        else
        {
            DamageFraction += double(MaxHealth) / CaelumConstants.HEALTH_BASE_RECOVERY_REAL_SECONDS / TICRATE * critical;
            int damage = int(DamageFraction); DamageFraction -= damage; ReceiveJourneyDamage(damage);
        }
        if(Health>0 && FoodIllness!=null)
            ReceiveJourneyDamage(FoodIllness.Damage(1.0/TICRATE,MaxHealth,FoodToughness));
        if (Health <= 0) { ElapsedTics++; return; }
        double costs = Consumption / (comfort * comfort);
        double contamination=FoodIllness!=null ? FoodIllness.Contamination : 0;
        if ((Health >= MaxHealth && contamination<=0) || Hunger <= 10 || Thirst <= 10 || Sleep <= 10) HealingFraction = 0;
        else
        {
            double foodCost = CaelumConstants.HEALTH_FULL_RECOVERY_HUNGER_COST * costs / MaxHealth, waterCost = CaelumConstants.HEALTH_FULL_RECOVERY_THIRST_COST * costs / MaxHealth;
            double affordable = Min(Hunger / foodCost, Thirst / waterCost);
            HealingFraction += Min(HealthRate * comfort, affordable);
            int needed=Max(MaxHealth-Health,int(Ceil(contamination*MaxHealth)));
            int healing = Min(int(HealingFraction), Min(needed, int(Floor(affordable))));
            HealingFraction -= healing; Health += Min(healing,Max(0,MaxHealth-Health));
            if(FoodIllness!=null)FoodIllness.Depurate(healing,MaxHealth);
            Hunger = Max(0.0, Hunger - healing * foodCost); Thirst = Max(0.0, Thirst - healing * waterCost);
        }
        if (Air < MaxAir && MaxAir > 0)
        {
            double raw = double(AirHealth()) / MaxHealth <= CaelumConstants.HEALTH_BADLY_WOUNDED_THRESHOLD
                ? CaelumConstants.HEALTH_BADLY_WOUNDED_PERFORMANCE_MULTIPLIER
                : double(AirHealth()) / MaxHealth <= CaelumConstants.HEALTH_WOUNDED_THRESHOLD
                ? CaelumConstants.HEALTH_WOUNDED_PERFORMANCE_MULTIPLIER : 1.0;
            double performance = 1.0 - (1.0 - raw) * HealthPenalty;
            performance += (1.0 - performance) * (MaxAdrenaline > 0 ? AirAdrenaline() / MaxAdrenaline : 0.0);
            double gained = CaelumRecoveryRules.Affordable(Min(AirRate * performance * comfort * (Altitude!=null ? Altitude.RecoveryFactor : 1.0) * CaelumBreathing.Factor(Air/MaxAir,ThermalExposure,ThermalToughness), MaxAir - Air),MaxAir,Hunger,Thirst,costs);
            Air += gained;
            Hunger=Max(0.0,Hunger-gained*CaelumRecoveryRules.HungerCost(MaxAir,costs));
            Thirst=Max(0.0,Thirst-gained*CaelumRecoveryRules.ThirstCost(MaxAir,costs));
        }
        ElapsedTics++;
    }

    void Simulate(int remainingWalkTics, int mode = CaelumJourneyState.MODE_FOOT)
    {
        int day = CaelumJourneyRules.WALK_HOURS * CaelumWorldClock.TicsPerHour();
        int night = CaelumJourneyRules.SLEEP_HOURS * CaelumWorldClock.TicsPerHour();
        if(mode == CaelumJourneyState.MODE_SHIP)
        {
            // Dormir ocupa parte de la navegación, no se suma a su duración.
            // El pasajero conserva su ciclo 16/8 mientras la guardia navega.
            while(remainingWalkTics > 0 && Health > 0)
            {
                bool sleeping = ElapsedTics % (day + night) >= day;
                Step(sleeping);WalkTics++;if(sleeping)SleepTics++;
                remainingWalkTics--;
            }
            return;
        }
        while (remainingWalkTics > 0 && Health > 0)
        {
            int leg = Min(day, remainingWalkTics);
            for (int t = 0; t < leg && Health > 0; t++) { Step(false); WalkTics++; }
            remainingWalkTics -= leg;
            if (remainingWalkTics <= 0 || Health <= 0) break;
            for (int t = 0; t < night && Health > 0; t++) { Step(true); SleepTics++; }
        }
    }
}

class CaelumJourneyPlan : Inventory
{
    bool Open;
    int ConnectionId, TravelMode, PlannedWalkTics, PlannedSleepTics;
    double SpeedKmh;
    int ChartSheet;
    int ForecastRegion()
    {
        if(ChartSheet>0)return CaelumChartData.Climate(ChartSheet);
        return CaelumWeatherRules.RegionForLocation(CaelumWorldCatalogue.ConnectionDestination(ConnectionId));
    }
    String OriginMap;
    vector3 OriginPosition;
    CaelumJourneyModel Needed, Available;
    CaelumThermalJourney ThermalForecast;
    CaelumTravelVehicle SourceVehicle;

    clearscope int TotalTics()
    {return PlannedWalkTics + (TravelMode == CaelumJourneyState.MODE_SHIP ? 0 : PlannedSleepTics);}

    bool VehicleAvailable(CaelumPlayer user)
    {
        if(TravelMode != CaelumJourneyState.MODE_CART && TravelMode != CaelumJourneyState.MODE_SHIP)return true;
        return SourceVehicle != null && SourceVehicle.TravelMode() == TravelMode
            && SourceVehicle.Connection() == ConnectionId && SourceVehicle.CanBoard(user);
    }

    static CaelumJourneyPlan Get(CaelumPlayer user, bool create = false)
    {
        if (user == null) return null;
        let plan = CaelumJourneyPlan(user.FindInventory("CaelumJourneyPlan"));
        if (plan == null && create) plan = CaelumJourneyPlan(user.GiveInventoryType("CaelumJourneyPlan"));
        return plan;
    }

    bool Parameters(CaelumPlayer user, int id, int mode, double sharedSpeed = 0, int sheet = 0, double km = 0)
    {
        if(sheet==0 && !CaelumJourneyRules.ValidMode(id,mode))return false;
        ChartSheet=sheet;
        double speed = sharedSpeed > 0 ? sharedSpeed : CaelumJourneyRules.SpeedForMode(user,mode);
        double hours = speed > 0 ? (sheet>0?km:CaelumJourneyRules.DistanceKm(id)) / speed : 0;
        if (speed <= 0 || hours <= 0 || hours > CaelumJourneyRules.MAX_WALK_HOURS)
        { CaelumNotifications.Notify(user,StringTable.Localize("CA_JOURNEY_PACE", false)); return false; }
        ConnectionId = id; TravelMode = mode; SpeedKmh = speed; OriginMap = level.MapName;
        OriginPosition = user.Pos;
        PlannedWalkTics = Max(1, int(Ceil(hours * CaelumWorldClock.TicsPerHour() - 0.0000001)));
        PlannedSleepTics = mode == CaelumJourneyState.MODE_SHIP ? CaelumJourneyRules.ShipSleepTics(PlannedWalkTics)
            : CaelumJourneyRules.SleepCount(PlannedWalkTics) * 8 * CaelumWorldClock.TicsPerHour();
        return true;
    }
    bool Calculate(CaelumPlayer user, int id, int mode, double sharedSpeed = 0, int limitTics = 0, int sheet = 0, double km = 0)
    {
        if(!Parameters(user,id,mode,sharedSpeed,sheet,km))return false;
        if(CaelumLoversJourney.Equipped(user))
        {
            let needed=new('CaelumLoversJourney');needed.Add(user,self);
            if(!needed.Run(true,limitTics))return false;
            let available=new('CaelumLoversJourney');available.Add(user,self);
            return available.Run(false,limitTics);
        }
        ThermalForecast=new("CaelumThermalJourney");
        double speed=SpeedKmh;
        int destinationRegion=ForecastRegion();
        Needed = new("CaelumJourneyModel"); Needed.Capture(user, true);
        let neededThermal=new("CaelumThermalJourney");
        if(!neededThermal.Forecast(user,mode,TotalTics(),speed,destinationRegion,Needed,limitTics,sheet>0))
        {CaelumNotifications.Notify(user,StringTable.Localize(neededThermal.Failure,false));return false;}
        Available = new("CaelumJourneyModel"); Available.Capture(user, false);
        if(!ThermalForecast.Forecast(user,mode,TotalTics(),speed,destinationRegion,Available,limitTics,sheet>0))
        {CaelumNotifications.Notify(user,StringTable.Localize(ThermalForecast.Failure,false));return false;}
        return true;
    }

    static bool Preview(CaelumPlayer user, int id, int mode)
    {
        String reason = CaelumJourneyRules.BlockReason(user);
        if (reason.Length() != 0) { CaelumNotifications.Notify(user,StringTable.Localize(reason, false)); return false; }
        let plan = Get(user, true);
        if (plan == null || !plan.Calculate(user, id, mode)) return false;
        plan.SourceVehicle = null; plan.Open = true;
        user.Vel = (0,0,0);
        return true;
    }

    static void Cancel(CaelumPlayer user)
    { let plan = Get(user); if (plan != null) { plan.Open = false; plan.SourceVehicle = null; plan.Needed = null; plan.Available = null; } }

    static bool Confirm(CaelumPlayer user)
    {
        let plan = Get(user);
        if (plan == null || !plan.Open || plan.Available == null || plan.OriginMap != level.MapName
            || (user.Pos - plan.OriginPosition).Length() > 64
            || !plan.VehicleAvailable(user)
            || !CaelumTravelService.CanDepart(user, plan.ConnectionId)) { Cancel(user); return false; }
        String reason = CaelumJourneyRules.BlockReason(user);
        if (reason.Length() != 0) { CaelumNotifications.Notify(user,StringTable.Localize(reason, false)); Cancel(user); return false; }
        // Ni un guardado ni el tiempo dedicado a leer permiten confirmar una
        // previsión obsoleta. Cambios materiales exigen ver los nuevos valores.
        let fresh = CaelumJourneyPlan(Actor.Spawn("CaelumJourneyPlan", user.Pos, NO_REPLACE));
        if (fresh == null) return false;
        if (!fresh.Calculate(user, plan.ConnectionId, plan.TravelMode)) { fresh.Destroy(); Cancel(user); return false; }
        bool changed = !CaelumLoversJourney.SameParticipants(fresh.Available.Lovers,plan.Available.Lovers)
            || fresh.PlannedWalkTics != plan.PlannedWalkTics
            || fresh.Available.FoodSpent != plan.Available.FoodSpent
            || fresh.Available.WaterSpent != plan.Available.WaterSpent
            || Abs(fresh.Available.ContainerSpent - plan.Available.ContainerSpent) > 0.000001
            || (fresh.Available.Health <= 0) != (plan.Available.Health <= 0)
            || fresh.Available.FoodStock != plan.Available.FoodStock
            || fresh.Available.WaterStock != plan.Available.WaterStock
            || Abs(fresh.Available.ContainerStock - plan.Available.ContainerStock) > 0.000001;
        plan.SpeedKmh = fresh.SpeedKmh; plan.PlannedWalkTics = fresh.PlannedWalkTics; plan.PlannedSleepTics = fresh.PlannedSleepTics;
        plan.Needed = fresh.Needed; plan.Available = fresh.Available; plan.ThermalForecast=fresh.ThermalForecast; fresh.Destroy();
        if (changed) { CaelumNotifications.Notify(user,StringTable.Localize("CA_JOURNEY_REVISED", false)); return false; }
        return CaelumTravelService.Commit(user, plan.ConnectionId, plan.TravelMode, plan);
    }

    void Apply(CaelumPlayer user, bool advanceWorld = true)
    {
        Open = false; SourceVehicle = null;
        let model = Available;
        if(model.Lovers!=null){model.Lovers.Commit();Needed=null;}
        int food = model.FoodSpent, water = model.WaterSpent;
        double liters = model.ContainerSpent;
        Inventory item = user.Inv;
        while (item != null)
        {
            Inventory next = item.Inv;
            let ration = CaelumConsumableItem(item);
            if (ration != null && !ration.InMagicBox)
            {
                let container = CaelumWaterContainer(ration);
                if (container != null)
                {
                    double amount = container.IsDrinkable() ? Min(liters, container.WaterLiters) : 0;
                    container.WaterLiters -= amount; liters -= amount;
                }
                else
                {
                    int kind = ration.GetConsumableType();
                    int count = kind == CaelumConstants.CONSUMABLE_FOOD_RATION ? (model.FoodInventory==null?Min(food, ration.Amount):0)
                        : kind == CaelumConstants.CONSUMABLE_WATER_RATION ? Min(water, ration.Amount) : 0;
                    if (kind == CaelumConstants.CONSUMABLE_FOOD_RATION) food -= count;
                    if (kind == CaelumConstants.CONSUMABLE_WATER_RATION) water -= count;
                    if (count > 0) { ration.Amount -= count; if (ration.Amount == 0) ration.Destroy(); }
                }
            }
            item = next;
        }
        user.CurrentHunger = model.Hunger; user.CurrentThirst = model.Thirst; user.CurrentSleep = model.Sleep;
        user.CurrentAir = model.Air; user.CurrentAnima = model.Anima; user.CurrentLucidity = model.Lucidity;
        user.CurrentAdrenaline = model.Adrenaline;
        user.health = CaelumTutorialSafety.HealthAfter(user,model.Health); user.player.health = user.health;
        user.NaturalHealthRegenerationAccumulator = model.HealingFraction;
        user.SurvivalDamageAccumulator = model.DamageFraction;
        // No prestar al personaje el objeto de una previsión que puede seguir
        // referenciado por la interfaz o por un guardado de ese menú.
        let foodRecord=user.GetPersistentCharacterState(false);
        if(foodRecord!=null && model.FoodIllness!=null)foodRecord.FoodIllness=model.FoodIllness.Copy();
        if(model.Contamination!=null)model.Contamination.Commit(user);
        user.ContaminationExposure=null;
        if(ThermalForecast!=null)CaelumThermalService.CommitForecast(user,ThermalForecast.Result);
        double seconds = double(model.ElapsedTics) / TICRATE;
        user.IlluminationRemaining = Max(0.0, user.IlluminationRemaining - seconds);
        user.StaffCastCooldownRemaining = Max(0.0, user.StaffCastCooldownRemaining - seconds);
        user.EquippedWeaponCooldownRemaining = Max(0.0, user.EquippedWeaponCooldownRemaining - seconds);
        user.ClassSleepCooldownRemaining = Max(0.0, user.ClassSleepCooldownRemaining - seconds);
        user.CombatChannelCooldownRemaining = Max(0.0, user.CombatChannelCooldownRemaining - seconds);
        CaelumTarotService.Advance(user, model.ElapsedTics);
        CaelumSummoning.AdvanceJourney(user,model.ElapsedTics);
        CaelumRedemption.AdvanceJourney(user,model.ElapsedTics);
        CaelumArcaneCloud.AdvanceJourney(user,model.ElapsedTics);
        user.HUDAbilitySuccessRemaining = Max(0.0, user.HUDAbilitySuccessRemaining - seconds);
        CaelumRestSafety.EnsureDamageState(user);
        user.PainImmobilizationRemaining = Max(0.0, user.PainImmobilizationRemaining - seconds);
        user.RestPeriodicPainRemaining=Max(0.0,user.RestPeriodicPainRemaining-seconds);
        user.RestNonPeriodicPainRemaining=Max(0.0,user.RestNonPeriodicPainRemaining-seconds);
        user.UpdateSurvivalStates(); user.UpdateHealthStateEffects(); user.UpdateLucidityState();
        user.LucidityPhysicalStunRemaining = model.Stun;
        // Una porción comenzada casi al llegar conserva sus pulsos pendientes.
        if (model.Health > 0 && model.FoodEffectTics > 0)
        {
            let power = CaelumRegenerationPower(user.GiveInventoryType("CaelumHungerRegeneration"));
            if (power != null) { power.EffectTics = model.FoodEffectTics; power.PulseTics = model.FoodPulseTics; power.FoodRecoveryPerPulse = model.FoodPulse; }
        }
        if (model.Health > 0 && model.WaterEffectTics > 0)
        {
            let power = CaelumRegenerationPower(user.GiveInventoryType("CaelumThirstRegeneration"));
            if (power != null) { power.EffectTics = model.WaterEffectTics; power.PulseTics = model.WaterPulseTics; power.WaterRecoveryPerPulse = model.WaterPulse; }
        }
        user.OnNativeInventoryChanged();
        if(advanceWorld)CaelumWorldClock.Get(user, true).AdvanceTics(model.ElapsedTics);
        if(model.FoodInventory!=null){model.FoodInventory.Commit(user);user.OnNativeInventoryChanged();}
        CaelumAltitudeService.CommitForecast(user,model.Altitude);
        CaelumWeatherState.Sync(user, CaelumWorldClock.Get(user), CaelumCalendarState.Get(user));
        model.Lovers=null;
    }

    Default
    {
        Inventory.MaxAmount 1; Inventory.InterHubAmount 1;
        +INVENTORY.UNDROPPABLE +INVENTORY.UNCLEARABLE -INVENTORY.INVBAR
    }
    States { Spawn: TNT1 A -1; Stop; }
}
