// El motor elige localmente si puede dibujar modelos. El actor auxiliar
// sólo muestra la figura original de ocho vistas a un renderizador sin modelos.
class CaelumGestureSpriteBody : Actor
{
    Default
    {
        RenderHidden 2; // RFF_MODELS, GZDoom 4.14.2.
        +NOBLOCKMAP
        +NOINTERACTION
        +NOGRAVITY
        +MASTERNOSEE
    }

    static void Sync(CaelumPlayer body,int sourceSprite,int sourceFrame,bool active)
    {
        let proxy=body.GestureSpriteBody;
        if(!active)
        {
            if(proxy!=null){proxy.Destroy();body.GestureSpriteBody=null;}
            return;
        }
        if(proxy==null)
        {
            proxy=CaelumGestureSpriteBody(Actor.Spawn('CaelumGestureSpriteBody',body.Pos,NO_REPLACE));
            if(proxy==null)return;
            proxy.Master=body;
            body.GestureSpriteBody=proxy;
        }
        proxy.sprite=sourceSprite;proxy.frame=sourceFrame;
        proxy.SetOrigin(body.Pos,true);proxy.Prev=body.Prev;
        proxy.WorldOffset=body.WorldOffset;proxy.FloorClip=body.FloorClip;
        proxy.Angle=body.Angle;proxy.Scale=body.Scale;
        proxy.bInvisible=body.bInvisible;proxy.A_SetRenderStyle(body.Alpha,body.GetRenderStyle());
        if(body.player!=null && body.player.mo==body && body.player.crouchfactor<0.75
            && body.player.playerstate!=PST_DEAD && body.crouchsprite==0)proxy.Scale.Y*=0.5;
    }

    override void Tick()
    {
        Super.Tick();
        let owner=CaelumPlayer(Master);
        if(!owner || owner.GestureSpriteBody!=self || (!owner.VisualActionBank && !owner.VisualMotionBank))Destroy();
    }
    States { Spawn: TNT1 A -1; Stop; }
}
