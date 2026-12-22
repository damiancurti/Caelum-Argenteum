version "4.14.2"

class PeriodPiece : Actor
{
    Default { +NOINTERACTION +NOGRAVITY +NOBLOCKMAP RenderRadius 1200; }
    States { Spawn: CDLS A -1; Stop; }
}

class PeriodQA : EventHandler
{
    int category, page, selection, rotation, shopIndex;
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
                if(category<=3)suffix=String.Format("%d",index);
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

    void Shop(Actor user, int which)
    {
        let it=ThinkerIterator.Create("CaelumShopSign");
        Actor sign;
        for(int i=0;i<=which;i++)
        {
            sign=Actor(it.Next());
            if(!sign){shopIndex=0;return;}
        }
        double a=sign.Angle;
        user.SetOrigin((sign.Pos.X+cos(a)*275,sign.Pos.Y+sin(a)*275,0),false);
        user.Angle=a+180;
        user.Pitch=-atan2(sign.Pos.Z+32-42,275);
        user.ClearInterpolation();
        Console.Printf("Barracas  %d  [%d]  z=%.1f  a=%.1f",which+1,sign.frame,sign.Pos.Z,a);
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name!="qa_show")return;
        let user=players[e.Player].mo;
        if(!user)return;
        int cmd=e.Args[0];
        if(level.MapName=="MAP03")
        {
            shopIndex=cmd==9?(shopIndex+1)%64:cmd==10?(shopIndex+63)%64:0;
            Shop(user,shopIndex);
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
        if(cmd>=1 && cmd<=8)
        {
            category=cmd;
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
    }
}
