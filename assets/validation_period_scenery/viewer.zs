version "4.14.2"

class PeriodPiece : Actor
{
    Default { +NOINTERACTION +NOGRAVITY +NOBLOCKMAP RenderRadius 1200; }
    States { Spawn: CDLS A -1; Stop; }
}

class PeriodQA : EventHandler
{
    int category, page, selection, rotation, shopIndex, gardenIndex;
    Actor pieces[8];

    void View(Actor user, double distance, double target, double heading)
    {
        user.Vel=(0,0,0);
        double elevation=category==3?(selection<0?700:465):0;
        user.bNoGravity=category==3;
        user.SetOrigin((-distance,0,elevation),false);
        user.Angle=heading;
        user.Pitch=-atan2(target-42-elevation,distance);
        user.ClearInterpolation();
    }

    void Exhibit(Actor user, String label, String folder, String modelPrefix, int count,
                 double spacing, double distance, double target, double heading=0)
    {
        if(category==7 && page==1)
        {
            spacing*=CaelumRamData.LARGE_SCALE;
            target*=CaelumRamData.LARGE_SCALE;
            distance*=CaelumRamData.LARGE_SCALE;
        }
        int first=selection<0?0:selection%count;
        int total=selection<0?count:1;
        for(int i=0;i<total;i++)
        {
            int index=i+first;
            double y=((total-1)*.5-i)*spacing;
            if(category==8)
            {
                let board=CaelumShopSign(Actor.Spawn("CaelumShopSign",(0,y,16),NO_REPLACE));
                board.args[0]=index;
                board.RefreshCategory();
                board.Angle=180;
                pieces[i]=board;
            }
            else
            {
                let obj=Actor.Spawn("PeriodPiece",(0,y,category==6?32.:0.),NO_REPLACE);
                String suffix="";
                if(category<=3 || category==9)suffix=String.Format("%d",index);
                if(category==7)suffix=index==0?"ready":index==1?"strike":"recovery";
                obj.Angle=heading+rotation;
                if(category==3)obj.Scale=(1,1.2);
                if(category==7 && page==1)obj.Scale=(CaelumRamData.LARGE_SCALE,CaelumRamData.LARGE_SCALE);
                obj.A_ChangeModel('None',0,folder,Name(modelPrefix..suffix..".obj"));
                pieces[i]=obj;
            }
        }
        View(user,max(distance,spacing*total*.45),target,0);
        if(selection<0)Console.Printf("%s",label);
        else Console.Printf("%s  %d / %d",label,first+1,count);
    }

    void Shop(Actor user, int which, bool closeup)
    {
        let it=ThinkerIterator.Create("CaelumShopSign");
        Actor sign;
        for(int i=0;i<=which;i++)
        {
            sign=Actor(it.Next());
            if(!sign){shopIndex=0;return;}
        }
        double a=sign.Angle;
        double distance=0;
        for(int j=0;j<5;j++)
        {
            distance=j==0 && !closeup?421:j<2?275:j==2?162:j==3?100:75;
            user.SetOrigin((sign.Pos.X+cos(a)*distance,sign.Pos.Y+sin(a)*distance,0),false);
            user.FindFloorCeiling();
            if(user.FloorZ<=0 && user.TestMobjLocation() && user.CheckSight(sign))break;
        }
        user.Vel=(0,0,0);
        Console.Printf("Vista %.0f fit=%d",distance,user.TestMobjLocation());
        user.Angle=a+180;
        user.Pitch=-atan2(sign.Pos.Z+32-42,distance);
        user.ClearInterpolation();
        Console.Printf("Barracas  %d  [%d]  z=%.1f  a=%.1f",which+1,sign.frame,sign.Pos.Z,a);
    }

    override void WorldTick()
    {
        // The private garden preview starts outdoors, beyond the opening dialogue.
        if(level.MapName=="MAP01" && level.Time==3)
        {
            let user=CaelumPlayer(players[0].mo);
            if(user)user.RecordMainM00UnknownVoiceHeard();
        }
    }

    void Garden(Actor user, int cmd)
    {
        Array<Actor> shrubs;
        Actor bush;
        let plants=ThinkerIterator.Create("CaelumFiberBush");
        while((bush=Actor(plants.Next()))!=null)shrubs.Push(bush);
        int nodes=shrubs.Size();
        let scenery=ThinkerIterator.Create("CaelumMansionSceneryShrub");
        while((bush=Actor(scenery.Next()))!=null)shrubs.Push(bush);
        int total=shrubs.Size();
        if(!total)return;
        int delta=cmd==10?-1:cmd==9?1:0;
        if(cmd==11 && total>nodes)gardenIndex=nodes;
        else gardenIndex=(gardenIndex+total+delta)%total;
        bush=shrubs[gardenIndex];
        Vector3 start=user.Pos;
        for(int i=0;i<12;i++)
        {
            double a=bush.Angle+i*30;
            user.SetOrigin(bush.Pos+(cos(a)*98,sin(a)*98,0),false);
            user.FindFloorCeiling();
            if(user.TestMobjLocation() && user.CheckSight(bush))
            {
                user.Vel=(0,0,0);
                user.Angle=a+180;
                user.Pitch=12;
                user.ClearInterpolation();
                Console.Printf("%s  %d / %d  (%d + %d)",gardenIndex<nodes?"Fibra":"Jardin",gardenIndex+1,total,nodes,total-nodes);
                return;
            }
        }
        user.SetOrigin(start,false);
        Console.Printf("Sin vista libre para este arbusto.");
    }

    void Compare(Actor user,class<Actor> original,class<Actor> updated)
    {
        bool rat=category==11;
        double gap=rat?151:92;
        bool closeup=selection>=0;
        bool grip=!rat && selection%2==1;
        double angle=(rat?119:(grip?226:164))+rotation;
        double distance=rat?(closeup?103:326):(closeup?(grip?86:75):223);
        double bearing=closeup?0.:atan2(gap,distance);
        if(!closeup)
        {
            pieces[0]=Actor.Spawn(original,(0,gap,0),NO_REPLACE);
            pieces[0].Angle=angle+bearing;
        }
        pieces[1]=Actor.Spawn(updated,(0,closeup?0:-gap,0),NO_REPLACE);
        pieces[1].Angle=angle-bearing;
        bool slow=rat && page==0 && closeup && selection%2==1;
        if(slow)pieces[1].SetStateLabel("SlowBite");
        user.Vel=(0,0,0);
        user.bNoGravity=true;
        double height=rat?(closeup?43:61):(closeup?(grip?93:147):91);
        double focus=rat && closeup?103:0;
        user.SetOrigin((-distance+focus*cos(angle),focus*sin(angle),height-42),false);
        user.Angle=0;
        user.Pitch=rat && !closeup?6:0;
        user.ClearInterpolation();
        if(rat && page<=8)
            Console.Printf("Mordida  %s  %s",page==0?(slow?"x 0.25":"x 1"):String.Format("%d / 8",page),
                closeup?"Actual":"Antes / Actual");
        else Console.Printf("%s %d  %s",rat?"Rata":"Guardia",rat?page-8:page+1,closeup?"Actual":"Antes / Actual");
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_show")return;
        let user=players[e.Player].mo;
        if(!user)return;
        int cmd=e.Args[0];
        if(level.MapName=="MAP01"){Garden(user,cmd);return;}
        if(level.MapName=="MAP03")
        {
            if(cmd==9 || cmd==10)shopIndex=(shopIndex+(cmd==9?1:63))%64;
            Shop(user,shopIndex,cmd==11);
            return;
        }
        if(level.MapName!="CAPATIO")return;
        if(cmd==14 && category==3)
        {
            user.bNoGravity=false;
            user.SetOrigin((selection<0?user.Pos.X:-975,user.Pos.Y,0),false);
            user.Pitch=0;
            user.ClearInterpolation();
            return;
        }
        for(int i=0;i<8;i++)
        {
            if(pieces[i])pieces[i].Destroy();
            pieces[i]=null;
        }
        if((cmd>=1 && cmd<=8) || (cmd>=15 && cmd<=17))
        {
            category=cmd>=15?cmd-6:cmd;
            selection=-1;
            page=0;
            rotation=0;
        }
        if(cmd==9 || cmd==10)
        {
            if(category==8)selection=(selection<0?(cmd==9?0:7):(selection+(cmd==9?1:7))%8);
            else page+=cmd==9?1:-1;
            rotation=0;
        }
        if(cmd==11)selection++;
        if(cmd==12)selection=-1;
        if(cmd==13)rotation+=30;
        // GENERATED
        // FIGURES
    }
}
