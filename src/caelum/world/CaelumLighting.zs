// #1133. Las fuentes se inscriben en su propio ciclo de vida. El índice es
// transitorio y no depende de la cámara, la calidad gráfica ni el LOD de partículas.
class CaelumLightSource : Object play
{
    Actor Body;
    CaelumLightField Field;
    CaelumLightSource Prev,Next;
    int X,Y,Bucket,Reach;
    double Z;

    void Detach()
    {
        if(Field==null)return;
        if(Prev!=null)Prev.Next=Next;
        else Field.Heads[Bucket]=Next;
        if(Next!=null)Next.Prev=Prev;
        Field.Count--;
        Field=null;Next=null;Prev=null;
    }
}

class CaelumLightField : Object play
{
    // El hash sólo organiza memoria. Las coordenadas y la distancia se comprueban aparte.
    const BUCKETS=256;
    CaelumLightSource Heads[BUCKETS];
    int Count,Width;

    static CaelumLightField Get()
    {
        let ticker=CaelumWorldClockTicker(StaticEventHandler.Find('CaelumWorldClockTicker'));
        return ticker==null?null:ticker.Lights;
    }

    void Begin()
    {
        int size=Max(CaelumLightData.WISP_SIZE,CaelumLightData.EMBER_SIZE);
        for(int kind=0;kind<CaelumConstants.ESSENCE_TYPE_COUNT*2;kind++)
            size=Max(size,CaelumElementalVFXData.LightRadius(kind));
        Width=size*CaelumLightData.RADIUS_SCALE;
    }

    static int Hash(int x,int y){return ((x*31)^y)&(BUCKETS-1);}

    static CaelumLightSource Track(Actor body,CaelumLightSource node,int size,double z,int attach=-1)
    {
        if(body.bDestroyed || size<=0)
        {
            if(node!=null)node.Detach();
            if(attach>=0 && !body.bDestroyed)body.A_RemoveLight('CaelumLamp');
            return null;
        }
        let field=Get();
        if(field==null)return null;
        if(node==null || node.Field!=field)
        {
            if(node!=null)node.Detach();
            node=new("CaelumLightSource");
            node.Body=body;
            if(attach>=0)body.A_AttachLight('CaelumLamp',DynamicLight.PointLight,
                CaelumElementalVFXData.Tint(attach),size,0,DynamicLight.LF_ATTENUATE,(0,0,z));
        }
        node.Z=z;
        node.Reach=size*CaelumLightData.RADIUS_SCALE;
        int x=int(Floor(body.Pos.X/field.Width)),y=int(Floor(body.Pos.Y/field.Width));
        if(node.Field==field && node.X==x && node.Y==y)return node;
        node.Detach();
        node.Field=field;node.X=x;node.Y=y;node.Bucket=Hash(x,y);
        node.Next=field.Heads[node.Bucket];
        if(node.Next!=null)node.Next.Prev=node;
        field.Heads[node.Bucket]=node;
        field.Count++;
        return node;
    }

    double Sample(Actor subject,double ambient)
    {
        int cx=int(Floor(subject.Pos.X/Width)),cy=int(Floor(subject.Pos.Y/Width));
        vector3 point=subject.Pos+(0,0,subject.Height/2);
        double best=0;
        for(int y=cy-1;y<=cy+1;y++)for(int x=cx-1;x<=cx+1;x++)
        {
            for(let node=Heads[Hash(x,y)];node!=null;node=node.Next)
            {
                if(node.X!=x || node.Y!=y)continue;
                let source=node.Body;
                if(source==null || source.bDestroyed)continue;
                if(source==subject)return CaelumPerceptionData.NATIVE_FULL_LIGHT;
                double d2=(point-source.Pos-(0,0,node.Z)).LengthSquared();
                if(d2>=node.Reach*node.Reach)continue;
                double weight=1.-Sqrt(d2)/node.Reach;
                if(weight>best && subject.CheckSight(source,SF_IGNOREVISIBILITY))best=weight;
            }
        }
        return ambient+best*(CaelumPerceptionData.NATIVE_FULL_LIGHT-ambient);
    }
}

// Preparada para colocación explícita. No añade inventario, recetas ni puntos de aparición.
class CaelumTorch : Actor
{
    transient CaelumLightSource Lamp;
    Default { +NOGRAVITY +NOBLOCKMAP +NOINTERACTION }
    override void OnDestroy()
    {
        if(Lamp!=null)Lamp.Detach();
        Super.OnDestroy();
    }
    override void Tick()
    {
        Super.Tick();
        Lamp=CaelumLightField.Track(self,Lamp,CaelumElementalVFXData.LightRadius(CaelumLightData.FIRE),
            0,CaelumLightData.FIRE);
    }
    States { Spawn: VFFR ABCD CaelumElementalVFXData.FRAME_TICS Bright; Loop; }
}

// La adaptación depende de la luz recibida por el observador. Mirar a dos
// candidatos seguidos no consume tiempo ni cambia su estado.
class CaelumVision : Object play
{
    int Revision,DarkTics,Extra,GlareLeft;
    double LastDeficit,Glare;

    double Recovery()
    {
        return CaelumLightData.RECOVERY*DarkTics/(TICRATE*CaelumLightData.DARK_SECONDS);
    }

    void Step(Actor body,CaelumPlayer user=null)
    {
        double deficit=Max(0.,CaelumLightData.CLEAR_AIM-CaelumLighting.Incident(body));
        if(Revision==0){Revision=1;LastDeficit=deficit;}
        int darkTime=TICRATE*CaelumLightData.DARK_SECONDS;
        int lightTime=TICRATE*CaelumLightData.LIGHT_SECONDS;
        if(user!=null && user.player!=null)
        {
            if(GlareLeft>0)GlareLeft--;
            double rise=(LastDeficit-deficit)*Recovery()/CaelumLightData.CLEAR_AIM;
            if(rise>Glare*GlareLeft/lightTime)
            {
                Glare=rise;
                GlareLeft=lightTime;
            }
        }
        LastDeficit=deficit;
        DarkTics=deficit>0 ? Min(darkTime,DarkTics+1) : Max(0,DarkTics-darkTime/lightTime);
        if(user!=null && user.player!=null)
        {
            int boost=int(Floor(.5+deficit*Recovery()/CaelumLightData.EXTRA_LIGHT_UNIT));
            // No reemplazar el destello de un arma ni el de otra cámara.
            if(user.player.extralight==Extra || user.player.extralight==0)
            {
                user.player.extralight=boost;
                Extra=boost;
            }
        }
    }
}

class CaelumLighting : Object play
{
    static double Incident(Actor body)
    {
        if(body==null || body.CurSector==null)return 0;
        double ambient=Clamp(double(body.CurSector.lightlevel),0.,CaelumPerceptionData.NATIVE_FULL_LIGHT);
        if(ambient>=CaelumPerceptionData.NATIVE_FULL_LIGHT)return ambient;
        let field=CaelumLightField.Get();
        return field==null || field.Count==0 ? ambient : field.Sample(body,ambient);
    }

    static double Effective(Actor observer,Actor subject)
    {
        double light=Incident(subject);
        if(light>=CaelumLightData.CLEAR_AIM || observer==null)return light;
        let user=CaelumPlayer(observer);
        let npc=CaelumCombatActor(observer);
        let vision=user!=null?user.Vision:npc!=null?npc.Vision:null;
        return vision==null?light:light+(CaelumLightData.CLEAR_AIM-light)*vision.Recovery();
    }

    static double Accuracy(Actor observer,Actor subject)
    {
        if(observer==null)return 1.;
        double light=Effective(observer,subject!=null?subject:observer);
        return 1.-CaelumLightData.MAX_LOSS*Max(0.,1.-light/CaelumLightData.CLEAR_AIM);
    }

    static double Aim(CaelumPlayer user)
    {
        // Reutiliza la traza de la mira del jugador. Sin blanco se usa la luz local.
        return Accuracy(user,user.TargetInfo==null?null:user.TargetInfo.Subject);
    }
}
