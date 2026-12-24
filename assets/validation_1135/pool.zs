version "4.14.2"

// Sólo en la piscina de diagnóstico. Sin preparar muelle, partes ni colisiones de viaje.
class CA1135Hull : CaelumMerchantShip
{
    double TotalKg,Surface,Rho;
    Default { -NOGRAVITY }
    override void FallAndSink(double grav,double oldfloorz)
    {
        if(TotalKg<=0)return;
        double draft=Surface-Pos.Z-CaelumHullData.KEEL_Z;
        double displaced=CaelumHullData.Displacement(draft);
        double area=draft>0 ? displaced/CaelumPhysicsUnits.Meters(draft) : 0;
        Vel.Z=CaelumBuoyancy.Step(Vel.Z,grav,TotalKg,displaced,Rho,area);
        // El origen del modelo queda un metro sobre la quilla. El motor
        // sólo aplica la fricción nativa cuando el origen también se moja.
        if(draft>0 && WaterLevel==0)Vel.Z*=ORIG_FRICTION;
    }
}

class CA1135Pool : EventHandler
{
    const PLANK_M=0.050;
    const DECK_M=0.035;
    const FRAMES_RIG_BALLAST_KG=3000.;
    Actor subjects[8];
    CA1135Hull ships[4];
    int age;
    vector3 home;

    void Setup(CaelumPlayer user)
    {
        // Cerrar la Voz inicial antes del traslado de prueba. Reanudar el
        // diálogo al cargar detendría al jugador como en cualquier conversación.
        let prologue=CaelumUnknownVoiceSpeaker(user.player.ConversationNPC);
        if(prologue!=null)
        {
            prologue.bInConversation=false;
            user.player.ConversationNPC=null;
            user.player.ConversationPC=null;
        }
        home=user.Pos;
        user.CharacterCreationComplete=true;user.CreationWizardOpen=false;
        user.bNotarget=true;
        user.SetOrigin((3160,-540,-96),false);
        user.Angle=0;user.Pitch=0;
        subjects[0]=user;
        for(int j=1;j<8;j++)
        {
            Name kind=j==2 ? 'CaelumIronIngot' : j==4 || j==5 ? 'CaelumGiantRat'
                : j==7 ? 'CaelumMerchantShip' : 'CaelumMaterialPickup';
            let a=Actor.Spawn(kind,(3160,-540+j*146,j==3?-256:-96),NO_REPLACE);
            subjects[j]=a;
            if(j==1 || j==3 || j==6)
            {
                a.args[0]=CaelumConstants.MATERIAL_WOOD;
                a.args[1]=1;
                a.bDROPPED=j==1;
                if(j==6)a.bNOGRAVITY=true;
            }
        }
        for(int k=0;k<8;k++)
        {
            let s=subjects[k];
            s.FindFloorCeiling();s.UpdateWaterLevel(false);s.Vel=(0,0,0);
        }
        double depth,rho;
        [depth,rho]=CaelumBuoyancy.Immersion(user);
        double light=CaelumPhysicalSurfaceData.MaterialDensity(CaelumConstants.MATERIAL_WOOD,1)
            *(CaelumHullData.SHELL_M2*PLANK_M+CaelumHullData.DECK_M2*DECK_M)+FRAMES_RIG_BALLAST_KG;
        Console.Printf("HYDRO POOL depth=%.3f rho=%.3f empty=%.3f",depth,rho,light);
        for(int i=0;i<4;i++)
        {
            let hull=CA1135Hull(Actor.Spawn("CA1135Hull",(2750,-510+i*330,i==0?4:12),NO_REPLACE));
            hull.FindFloorCeiling();
            hull.TotalKg=light+(i==0 ? 0 : i==1 ? 5000 : i==2 ? 20000 : 40000);
            hull.Surface=user.Pos.Z+user.WaterDepth;
            hull.Rho=rho;
            ships[i]=hull;
        }
        // Comparar impulsos con idéntica profundidad, sin modificar la partida.
        double initial=user.DerivedStats.TotalMass,air=user.CurrentAir;
        for(int t=0;t<3;t++)
        {
            user.DerivedStats.TotalMass=user.DerivedStats.BaseMass+(t==1 ? 20 : 0);
            user.CurrentAir=t==2 ? 0 : user.DerivedStats.MaximumAir;
            user.Vel.Z=0;
            user.FallAndSink(user.GetGravity(),user.FloorZ);
            Console.Printf("HYDRO IMPULSE %d kg=%.3f vz=%.8f",t,user.DerivedStats.TotalMass,user.Vel.Z);
        }
        user.DerivedStats.TotalMass=initial;user.CurrentAir=air;user.Vel.Z=0;
    }

    override void WorldTick()
    {
        age++;
        let user=CaelumPlayer(players[0].mo);
        if(user==null || age<90)return;
        if(age==90)Setup(user);
        int elapsed=age-90;
        // Esperar a PostBeginPlay: allí se crea la reserva inicial del animal.
        if(elapsed==2)
        {
            for(int j=4;j<=5;j++)
            {
                let rat=CaelumGiantRat(subjects[j]);
                rat.CurrentCombatAir=j==4 ? rat.MaximumCombatAir : 0;
                rat.DamageMobj(null,null,10000,'None',DMG_FORCED);
                rat.Vel=(0,0,0);
            }
        }
        if(elapsed%TICRATE==0 && elapsed<=TICRATE*30)
        {
            for(int i=0;i<4;i++)
            {
                let ship=ships[i];
                double draft=ship.Surface-ship.Pos.Z-CaelumHullData.KEEL_Z;
                Console.Printf("HYDRO HULL %d %d kg=%.2f draft=%.6f water=%.4f vz=%.6f",elapsed,i,
                    ship.TotalKg,CaelumPhysicsUnits.Meters(draft),CaelumHullData.Displacement(draft),ship.Vel.Z);
            }
            for(int j=0;j<8;j++)
            {
                let s=subjects[j];
                if(s==null)continue;
                Console.Printf("HYDRO BODY %d %d z=%.5f vz=%.6f wet=%d corpse=%d",elapsed,j,s.Pos.Z,s.Vel.Z,s.WaterLevel,s.bCorpse);
            }
            Console.Printf("HYDRO CORPSES %d full=%.4f empty=%.4f",elapsed,
                CaelumGiantRat(subjects[4]).CurrentCombatAir,CaelumGiantRat(subjects[5]).CurrentCombatAir);
            Console.Printf("HYDRO AIR %d air=%.4f load=%.4f",elapsed,user.CurrentAir,user.DerivedStats.TotalMass-user.DerivedStats.BaseMass);
        }
        if(elapsed==TICRATE*5)
        {
            user.SetOrigin(home,false);user.Vel=(0,0,0);user.UpdateWaterLevel(false);
        }
    }
}
