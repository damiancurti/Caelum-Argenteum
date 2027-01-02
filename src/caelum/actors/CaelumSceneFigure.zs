// La figura sólo dibuja. El actor original conserva colisión, IA y daño.
class CaelumSceneFigure : Actor
{
    int Motion, Started;
    bool Attached;

    static CaelumSceneFigure Place(String kind,vector3 point,double facing)
    {
        let figure=CaelumSceneFigure(Actor.Spawn(Name(kind),point,NO_REPLACE));
        if(figure!=null){figure.Angle=facing;figure.Started=level.time;}
        return figure;
    }

    static CaelumSceneFigure Fit(Actor subject,String kind)
    {
        if(subject==null)return null;
        let figure=Place(kind,subject.Pos,subject.Angle);
        if(figure==null)return null;
        figure.Master=subject;
        figure.Attached=true;
        subject.bInvisible=true;
        return figure;
    }

    void PlayClip(int clip)
    {
        if(Motion==clip)return;
        Motion=clip;Started=level.time;
    }

    override void Tick()
    {
        Super.Tick();
        if(Attached)
        {
            if(Master==null || Master.bDestroyed){Destroy();return;}
            SetOrigin(Master.Pos,true);
            Angle=Master.Angle;
            Master.bInvisible=true;
            int clip=Master.Vel.XY.Length()>0?1:0;
            let pilot=CaelumPlayer(Master);
            if(pilot!=null && pilot.player!=null)
            {
                int buttons=pilot.player.cmd.buttons;
                if(buttons&BT_ATTACK)clip=3;
                else if(buttons&BT_ALTATTACK)clip=18;
                else if(buttons&BT_CROUCH)clip=10;
                else if(pilot.Pos.Z>pilot.FloorZ)clip=17;
                else if(clip==1 && (buttons&BT_SPEED))clip=2;
            }
            else if(Master.health<=0)clip=6;
            else if(Master.InStateSequence(Master.CurState,Master.FindState("Melee")))clip=3;
            else if(Master.InStateSequence(Master.CurState,Master.FindState("Missile")))clip=4;
            else if(Master.InStateSequence(Master.CurState,Master.FindState("Pain")))clip=5;
            PlayClip(clip);
        }
        int key=CaelumChapterClips.FrameFor(Motion,max(0,level.time-Started));
        sprite=Actor.GetSpriteIndex(String.Format("QP%02d",key/26));
        frame=key%26;
    }
    Default { Height 70; Radius 18; +NOGRAVITY +NOINTERACTION }
}
