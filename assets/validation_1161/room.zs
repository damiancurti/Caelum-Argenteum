#include "sky.zs"

class CA1161LightRoom : EventHandler
{
    const MAXIMUM=CaelumPerceptionData.NATIVE_FULL_LIGHT;
    const FULL_TIME=CaelumLightData.DARK_SECONDS*TICRATE;
    int stepIndex,insight,baseLight,darkTicks,written;
    bool ready,running,compare,hidden;
    double adapted,perceived;
    int glareLeft;
    double glare;
    CaelumVision adaptation;
    int mode,meters,depth,subject,day,minute,focus;
    bool blind,fighting,skyTime,advance,large,guide;
    CaelumCombatActor enemy;
    Actor sun,moon,corona;
    double solarAlt,lunarAlt,solarAz,lunarAz,fraction,umbra;
    CaelumScenery backdrop;
    int shots,worldLevel;

    static int Preset(int index)
    {
        static const int values[]={0,8,16,24,32,64,112,144,192,208,255};
        return values[index];
    }

    static double Recover(double ambient,double fraction)
    {return Max(ambient,Min(CaelumLightData.CLEAR_AIM,ambient*(1.+fraction)));}

    static double Perceive(double adjusted,int stat)
    {return adjusted+(MAXIMUM-adjusted)*Clamp(stat,0,100)/100.;}

    static void Disc(Actor body,double az,double alt,double radius,int shape,double banking,bool magnify)
    {
        body.bInvisible=alt<=0;
        double dist=900.;
        vector3 pos=(8400+dist*Cos(alt)*Sin(az),dist*Cos(alt)*Cos(az),dist*Sin(alt));
        body.SetOrigin(pos,false);body.ClearInterpolation();
        body.SetState(body.FindStateByString(String.Format("Body%d",shape)));
        double factor=dist*Tan(radius)/72.*(magnify?8.:1.);
        body.Scale=(factor,factor);
        body.Roll=banking;
    }

    void Look()
    {
        let user=CaelumPlayer(players[0].mo);
        user.Angle=focus==1?90-solarAz:focus==2?90-lunarAz:0;
        user.Pitch=focus==1?-Clamp(solarAlt,4.,89.):focus==2?-Clamp(lunarAlt,4.,89.):0;
        user.ClearInterpolation();
    }

    clearscope double Ambient()
    {
        if(mode==2)return worldLevel*(100-depth)/100.;
        return worldLevel;
    }

    void Sample()
    {
        adaptation.DarkTics=darkTicks;
        double a=adaptation.Recovery();
        int p=compare?0:insight;
        adapted=Recover(Ambient(),a);
        perceived=Perceive(adapted,p);
        int rounded=int(Floor(perceived+.5));
        if(rounded==written && mode!=1)return;
        written=rounded;
        if(mode==1)
        {
            for(int i=0;i<=20;i++)
            {
                double v=Recover(worldLevel*(20-i)/20.,a);
                int target=int(Floor(.5+Perceive(v,p)));
                if(level.Sectors[i+1].lightlevel!=target)level.Sectors[i+1].SetLightLevel(target);
            }
        }
        else if(mode==2)
        {
            // El agua dispersa una parte de la luz disponible, también en el sector de control.
            int tint=(int(12*perceived/255)<<16)|(int(88*perceived/255)<<8)|Max(1,int(126*perceived/255));
            for(int j=22;j<=23;j++)
            {
                level.Sectors[j].SetLightLevel(rounded);
                level.Sectors[j].SetFade(tint);
                level.Sectors[j].SetFogDensity(55);
            }
        }
        else level.Sectors[mode==0?0:24].SetLightLevel(rounded);
    }

    void Sky()
    {
        double previous=Ambient();
        solarAz=CALuxSky.Value(day,minute,0);
        solarAlt=CALuxSky.Value(day,minute,1);
        lunarAz=CALuxSky.Value(day,minute,2);
        lunarAlt=CALuxSky.Value(day,minute,3);
        fraction=CALuxSky.Value(day,minute,4);
        umbra=CALuxSky.Value(day,minute,7);
        int texture=umbra>0?66+int(.5+16*umbra):1+int(.5+64*fraction);
        Disc(sun,solarAz,solarAlt,CALuxSky.Value(day,minute,8),0,0,large);
        corona.bInvisible=sun.bInvisible;
        corona.SetOrigin(sun.Pos,false);corona.ClearInterpolation();
        double radius=900.*Tan(CALuxSky.Value(day,minute,8))*(large?62.:34.)/256.;
        corona.Scale=(radius,radius);
        Disc(moon,lunarAz,lunarAlt,CALuxSky.Value(day,minute,9),texture,CALuxSky.Value(day,minute,5),large);
        moon.bInvisible=lunarAlt<=0 || fraction<.5/64;
        bool night=solarAlt< -6.;
        bool dusk=solarAlt<4. && !night;
        backdrop.SetLayers(night?"N":dusk?"T":"D",night?"NIGHT":dusk?"DUSK":"CLEAR",false);
        worldLevel=skyTime?int(.5+Max(CALuxSky.Value(day,minute,6),CALuxSky.Value(day,minute,10))):baseLight;
        if(running && previous<Ambient())
        {
            double gain=Recover(previous,adaptation.Recovery())-previous;
            glare=Min(gain,Ambient()-previous)/CaelumLightData.CLEAR_AIM;
            glareLeft=CaelumLightData.LIGHT_SECONDS*TICRATE;
        }
        if(focus!=0)Look();
        written=-1;
        Sample();
    }

    void Place()
    {
        let user=CaelumPlayer(players[0].mo);
        fighting=false;user.bNotarget=true;
        if(enemy!=null)enemy.Destroy();
        double water=mode==2?-CaelumPhysicsUnits.MapUnits(depth)-user.ViewHeight:0;
        user.SetOrigin((0,2200*mode,water),false);
        user.bNoGravity=mode==2;
        user.Vel=(0,0,0);user.FindFloorCeiling();
        Look();
        static const Name kinds[]={"CaelumTravelBandit","CaelumGiantRat","CaelumMandinga",
            "CaelumBestiary027","CaelumBestiary029","CaelumBestiary051"};
        enemy=CaelumCombatActor(Actor.Spawn(kinds[subject],user.Pos+(CaelumPhysicsUnits.MapUnits(meters),0,0),NO_REPLACE));
        if(enemy==null)return;
        enemy.Angle=180;enemy.bDormant=true;enemy.bNoGravity=true;
        enemy.tics=-1;enemy.Vel=(0,0,0);
    }

    void Fight()
    {
        if(fighting){Place();return;}
        if(enemy==null)return;
        let user=CaelumPlayer(players[0].mo);
        fighting=true;focus=0;Look();
        user.bNotarget=false;
        enemy.bDormant=false;enemy.bFriendly=false;enemy.target=user;
        enemy.SetState(enemy.MissileState!=null && enemy.WithinAttackRange(true)?enemy.MissileState:enemy.SeeState);
    }

    void Fire(bool secondary)
    {
        if(enemy==null)return;
        vector3 origin=enemy.Pos+(0,0,enemy.Height*.65);
        let u=CaelumPlayer(players[0].mo);
        vector3 endPoint=u.Pos+(0,0,u.ViewHeight);
        vector3 dir=endPoint-origin;
        if(dir.Length()<1)return;
        let ball=CaelumActorSimpleElementalProjectile(Actor.Spawn("CaelumActorSimpleElementalProjectile",origin,NO_REPLACE));
        if(ball==null)return;
        ball.target=enemy;ball.Angle=enemy.AngleTo(u);ball.Vel=dir*ball.Speed/dir.Length();
        ball.StoreCaelumAttackResult(1,true,false,true,0);
        ball.StoreCaelumElementalPayload(CaelumConstants.ESSENCE_FIRE,secondary,100.,100.);
        ball.ConfigureCaelumTravelDistance(dir.Length()+u.Radius);
        ball.PrepareElementSprite();
        shots++;
    }

    override void WorldTick()
    {
        if(!ready)return;
        let u=CaelumPlayer(players[0].mo);
        if(u==null)return;
        if(mode==2)
        {
            double desired=-CaelumPhysicsUnits.MapUnits(depth)-u.ViewHeight;
            u.Vel=(0,0,0);
            if(Abs(u.Pos.Z-desired)>.01)u.SetOrigin((0,4400,desired),false);
            u.CurrentAir=u.DerivedStats.MaximumAir;
            if(!fighting && enemy!=null)
            {
                enemy.Vel=(0,0,0);
                if(Abs(enemy.Pos.Z-desired)>.01)enemy.SetOrigin((CaelumPhysicsUnits.MapUnits(meters),4400,desired),false);
            }
        }
        if(advance && level.time%5==0)
        {
            if(minute<1439){minute++;Sky();}
            else advance=false;
        }
        if(glareLeft>0)glareLeft--;
        if(!running)return;
        int elapsed=darkTicks;
        if(Ambient()<CaelumLightData.CLEAR_AIM)darkTicks=Min(FULL_TIME,darkTicks+1);
        else darkTicks=Max(0,darkTicks-CaelumLightData.DARK_SECONDS/CaelumLightData.LIGHT_SECONDS);
        if(elapsed!=darkTicks)Sample();
    }

    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name=='lux_close')while(Menu.GetCurrentMenu()!=null)Menu.GetCurrentMenu().Close();
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        let user=CaelumPlayer(players[0].mo);
        if(user==null || multiplayer)return;
        if(e.Name=='lux_start' && !ready)
        {
            user.CharacterCreationComplete=true;
            user.CreationWizardOpen=false;
            user.bInvulnerable=user.bNotarget=true;
            user.CurrentHunger=user.CurrentThirst=user.CurrentSleep=user.CurrentLucidity=100;
            user.PersistCharacterState();
            let hud=CaelumHUDOverlay(EventHandler.Find("CaelumHUDOverlay"));
            if(hud!=null)hud.HUDFont=null;
            user.player.cheats|=CF_TOTALLYFROZEN;
            user.player.extralight=0;
            user.Vision=new("CaelumVision");
            adaptation=new("CaelumVision");
            backdrop=new("CaelumScenery");backdrop.View=1;
            let eye=Actor.Spawn("SkyViewpoint",(8400,0,0),NO_REPLACE);
            sun=Actor.Spawn("CALuxDisc",(8400,0,0),NO_REPLACE);
            corona=Actor.Spawn("CALuxGlare",(8400,0,0),NO_REPLACE);
            moon=Actor.Spawn("CALuxDisc",(8400,0,0),NO_REPLACE);
            ready=true;
            Console.Printf("LUX READY sectors=%d",level.Sectors.Size());
        }
        if(!ready)return;
        if(e.Name=='lux_start' || e.Name=='lux_home')
        {
            compare=running=hidden=blind=advance=guide=skyTime=large=false;
            mode=subject=focus=glareLeft=darkTicks=0;stepIndex=4;insight=50;
            day=1;minute=0;meters=15;depth=5;baseLight=Preset(stepIndex);
            Place();
        }
        else if(e.Name=='lux_stat'){compare=false;insight=Clamp(e.Args[0],0,100);}
        else if(e.Name=='lux_adjust'){compare=false;insight=Clamp(insight+e.Args[0],0,100);}
        else if(e.Name=='lux_scene'){skyTime=false;stepIndex=(stepIndex+e.Args[0]+11)%11;baseLight=Preset(stepIndex);}
        else if(e.Name=='lux_light'){skyTime=false;baseLight=Clamp(worldLevel+e.Args[0],0,255);}
        else if(e.Name=='lux_compare')compare=!compare;
        else if(e.Name=='lux_hide')hidden=!hidden;
        else if(e.Name=='lux_guide'){guide=!guide;hidden=false;}
        else if(e.Name=='lux_adapt')
        {
            running=e.Args[0]==2;
            glareLeft=0;
            darkTicks=e.Args[0]==1?FULL_TIME:0;
        }
        else if(e.Name=='lux_next'){mode=(mode+1)%4;focus=0;skyTime=mode==3;Place();}
        else if(e.Name=='lux_range'){meters=Clamp(meters+e.Args[0],5,100);Place();}
        else if(e.Name=='lux_water')
        {
            compare=running=skyTime=advance=false;glareLeft=insight=focus=darkTicks=0;
            stepIndex=10;baseLight=Preset(stepIndex);mode=2;depth=0;Place();
        }
        else if(e.Name=='lux_depth'){depth=Clamp(depth+e.Args[0],0,100);mode=2;focus=0;Place();}
        else if(e.Name=='lux_kind'){blind=false;subject=(subject+e.Args[0]+6)%6;Place();}
        else if(e.Name=='lux_blind'){blind=true;subject=Random[LuxUnknown](0,5);Place();}
        else if(e.Name=='lux_show')blind=false;
        else if(e.Name=='lux_attack')Fight();
        else if(e.Name=='lux_fire')Fire(e.Args[0]!=0);
        else if(e.Name=='lux_time'){skyTime=true;minute=(minute+e.Args[0]+1440)%1440;}
        else if(e.Name=='lux_day'){skyTime=true;day=(day+e.Args[0]+CALuxSky.DAYS)%CALuxSky.DAYS;}
        else if(e.Name=='lux_auto'){skyTime=true;advance=!advance;}
        else if(e.Name=='lux_focus'){skyTime=true;mode=3;focus=e.Args[0];Place();}
        else if(e.Name=='lux_zoom')large=!large;
        else if(e.Name=='lux_noon'){mode=3;day=0;minute=773;skyTime=true;large=advance=false;focus=1;Place();}
        else if(e.Name=='lux_eclipse'){mode=3;day=CALuxSky.DAYS-1;minute=1279;skyTime=large=true;advance=false;focus=2;Place();}
        else if(e.Name=='lux_case')
        {
            running=compare=skyTime=false;glareLeft=0;
            darkTicks=e.Args[2]*FULL_TIME;
            insight=e.Args[1];baseLight=e.Args[0];
        }
        else if(e.Name=='lux_probe')
        {
            skyTime=true;mode=3;day=e.Args[0];minute=e.Args[1];focus=e.Args[2];large=true;Place();
        }
        else if(e.Name=='lux_log')
        {
            Console.Printf("LUX BASE=%d P=%d ADAPT=%d A=%.4f V=%.4f N=%d REAL=%d",baseLight,
                compare?0:insight,darkTicks,adapted,perceived,written,user.CurSector.lightlevel);
            return;
        }
        else if(e.Name=='lux_read')
        {
            Console.Printf("TEST room=%d meters=%d depth=%d water=%d actor=%d target=%.3f field=%.3f real=%d time=%d sun=%.2f moon=%.2f shadow=%.3f shots=%d",
                mode,meters,depth,user.WaterLevel,subject,CaelumPhysicsUnits.Meters(enemy.Distance2D(user)),
                CaelumLighting.Incident(enemy),user.CurSector.lightlevel,minute,solarAlt,lunarAlt,umbra,shots);
            return;
        }
        else return;
        Sky();
    }
    ui void Row(double y,String text,int ink,double sc)
    {
        double k=Screen.GetHeight()/720.;
        double w=SmallFont.StringWidth(text);
        double a=Min(k*sc,(Screen.GetWidth()-24)/Max(1,w));
        Screen.DrawText(SmallFont,ink,Screen.GetWidth()*.5-w*a*.5,y*k,text,
            DTA_ScaleX,a,DTA_ScaleY,a,DTA_Shadow,true,DTA_Localize,false);
    }

    override void RenderOverlay(RenderEvent e)
    {
        if(!ready)return;
        if(glareLeft>0)
        {
            double f=double(glareLeft)/(TICRATE*CaelumLightData.LIGHT_SECONDS);
            Screen.Dim(0xffffff,glare*f*f,0,0,Screen.GetWidth(),Screen.GetHeight());
        }
        if(hidden)return;
        int w=Screen.GetWidth(),h=Screen.GetHeight();
        double k=h/720.;
        static const String rooms[]={"GALERÍA","CUEVA","AGUA","EXTERIOR"};
        static const String names[]={"Bandido","Rata gigante","Mandinga","Luz Mala","Almamula","Mboi Tatá"};
        Screen.Dim(0x0a101a,.94,0,0,w,int(98*k));
        Screen.Dim(0xc5a664,1,0,int(98*k),w,1);
        Screen.Dim(0x0a101a,.94,0,int(625*k),w,h);
        Screen.Dim(0xc5a664,1,0,int(625*k),w,1);
        String who=blind?"Sin revelar":names[subject];
        double range=fighting && enemy!=null?CaelumPhysicsUnits.Meters(enemy.Distance2D(players[0].mo)):double(meters);
        Row(9,String.Format("%s      /      %s      /      %.1f m      /      Perspicacia  %d%s",rooms[mode],who,range,
            compare?0:insight,compare?" (comparación)":""),Font.CR_GOLD,2.);
        Row(40,String.Format("Base  %.1f      Adaptada  %.2f      Percibida  %.2f      Motor  %d / 255      Adaptación  %.1f s",
            Ambient(),adapted,perceived,written,double(darkTicks)/TICRATE),Font.CR_WHITE,1.69);
        String note=String.Format("%s    %02d:%02d    Sol  %.1f°    Luna  %.1f°    Fase  %.1f %%",CALuxSky.Date(day),
            minute/60,minute%60,solarAlt,lunarAlt,fraction*100.);
        if(umbra>0)note=note.."    Eclipse";
        if(mode==1)note=String.Format("Entrada  %d     Fondo  0     Luz base en el objetivo  %.1f",worldLevel,worldLevel*Max(0.,100.-range)/100.);
        if(mode==2)note=String.Format("Profundidad  %d m     Superficie  %d     U / J   Bajar o subir     6   Reiniciar a pleno día",depth,worldLevel);
        Row(69,note,Font.CR_GOLD,1.7);
        Row(637,"W / S  Distancia      Arriba / abajo  Luz      Izq. / der.  Perspicacia      1 a 5  Porcentajes",Font.CR_WHITE,1.76);
        Row(664,"C  Sala      Q / E  Enemigo      B  A ciegas      R  Revelar      F  Combate      K / L  Proyectiles",Font.CR_GOLD,1.75);
        Row(691,"I  Todos los controles      Espacio  Comparar      H  Ocultar      Inicio  Restablecer",Font.CR_WHITE,1.76);
        if(guide)
        {
            Screen.Dim(0x09101b,.98,0,int(99*k),w,int(525*k));
            Row(122,"LUZ Y DISTANCIA",Font.CR_GOLD,2.1);
            Row(162,"W / S   Alejar o acercar 5 m       Re Pág / Av Pág   Luz de uno en uno",Font.CR_WHITE,1.85);
            Row(195,"1 a 5   Perspicacia de 0 a 100 por cuartos      Espacio   Alternar con 0",Font.CR_WHITE,1.85);
            Row(228,"Z   Sin adaptación        A   Completa        T   Adaptación en tiempo real",Font.CR_WHITE,1.85);
            Row(261,"F   Iniciar o detener combate       K   Fuego       L   Luz       X   Luces dinámicas",Font.CR_WHITE,1.8);
            Row(294,"C   Cambiar sala       6   Inmersión de día       U / J   Bajar o subir 5 m",Font.CR_WHITE,1.8);
            Row(348,"CIELO DE BUENOS AIRES",Font.CR_GOLD,2.1);
            Row(394,"D   Fecha siguiente        O / P   Media hora antes o después       G   Avance del reloj",Font.CR_WHITE,1.8);
            Row(433,"V   Horizonte       N   Seguir al Sol       M   Seguir a la Luna       Y   Disco real o x8",Font.CR_WHITE,1.8);
            Row(472,"7   Sol de mediodía       0   Eclipse lunar       Los astros se ocultan bajo el horizonte",Font.CR_WHITE,1.8);
            Row(521,"Cambiar la luz a mano detiene el control solar. D, O o P lo reactivan.",Font.CR_WHITE,1.75);
            Row(575,"I   Cerrar ayuda",Font.CR_GOLD,2.);
        }
    }
}
