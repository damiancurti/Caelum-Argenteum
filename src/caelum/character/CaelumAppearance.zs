// #148: identidad visual pura compartida por el mundo y el visor nativo.
// Los índices guardados son semánticos; nunca se serializan TextureID/sprites.
class CaelumAppearance : Object play
{
    const REVISION=4;
    const DETAIL_COUNT=5;
    const PAGE=12;
    const TONE_COUNT=3;
    const FORM_COUNT=4;
    const POSE_COUNT=33;
    const FACE_COUNT=8;
    const HAIR_COUNT=8;
    const HAIR_COLOR_COUNT=6;

    static clearscope bool Valid(int tone,int form)
    {return tone>=0 && tone<TONE_COUNT && form>=0 && form<FORM_COUNT;}

    static clearscope bool ValidDetails(int face,int hair,int color,int detail=0)
    {return face>=0 && face<FACE_COUNT && hair>=0 && hair<HAIR_COUNT && color>=0 && color<HAIR_COLOR_COUNT && detail>=0 && detail<DETAIL_COUNT;}

    // Los tres argumentos nativos incluyen tono, opciones empaquetadas y serial.
    static clearscope int Pack(int form,int face,int hair,int color,int detail=0)
    {return form+FORM_COUNT*(face+FACE_COUNT*(hair+HAIR_COUNT*(color+HAIR_COLOR_COUNT*detail)));}

    static clearscope bool ValidPacked(int tone,int packed)
    {return tone>=0 && tone<TONE_COUNT && packed>=0 && packed<FORM_COUNT*FACE_COUNT*HAIR_COUNT*HAIR_COLOR_COUNT*DETAIL_COUNT;}

    static clearscope int HeadSprite(int id,int tone,int face)
    {
        return DetailSprite((id*FACE_COUNT+Clamp(face,0,FACE_COUNT-1))*TONE_COUNT+Clamp(tone,0,TONE_COUNT-1));
    }

    static clearscope int HairSprite(int id,int tone,int style,int color)
    {
        int start=14*FACE_COUNT*TONE_COUNT;
        style=Clamp(style,0,HAIR_COUNT-1);
        if(id<6)return DetailSprite(start+(id*HAIR_COUNT+style)*HAIR_COLOR_COUNT+Clamp(color,0,HAIR_COLOR_COUNT-1));
        if(style==0)return -1;
        start+=6*HAIR_COUNT*HAIR_COLOR_COUNT;
        return DetailSprite(start+((id-6)*(HAIR_COUNT-1)+style-1)*TONE_COUNT+Clamp(tone,0,TONE_COUNT-1));
    }

    static clearscope int DetailSprite(int look)
    {
        let registry=GetDefaultByType("CaelumAppearanceDetailsRegistry");
        let state=registry.FindStateByString(String.Format("Look%d",look),true);
        return state==null?-1:state.sprite;
    }

    static clearscope int Identity(int race,int sex,int form)
    {
        sex=Clamp(sex,0,1);
        if(race==CaelumConstants.RACE_BEAST_MAN)return 6+Clamp(form,0,3)*2+sex;
        if(race==CaelumConstants.RACE_CAELITH)return 2+sex;
        if(race==CaelumConstants.RACE_GOBLIN)return 4+sex;
        return sex;
    }

    static clearscope int SpriteFor(int race,int sex,int form,int tone,int pose,bool gloved=false)
    {
        int bank=Identity(race,sex,form)*6+Clamp(tone,0,2)*2+Clamp(pose,0,POSE_COUNT-1)/26;
        return RegisteredSprite(String.Format("%s%03d",gloved?"Q":"P",bank));
    }

    static clearscope int RegisteredSprite(String label)
    {
        let registry=GetDefaultByType("CaelumAppearanceRegistry");
        let state=registry.FindStateByString(label,true);
        return state==null?-1:state.sprite;
    }

    static clearscope Vector2 ScaleFor(int race,int sex,int form,double actorHeight,bool gloved=false)
    {
        double scale=actorHeight/CaelumAppearanceRegistry.StandingHeight(Identity(race,sex,form),gloved);
        return (scale,scale);
    }

    static clearscope int PoseFor(int source,int frame)
    {
        if(source==RegisteredSprite("SourceDOWK"))return 2+frame%2;
        if(source==RegisteredSprite("SourceDORN"))return frame%4<2?4+frame%4:27+frame%4;
        if(source==RegisteredSprite("SourceRSDO"))return frame==0?16:frame==1?17:frame==2?6:7+frame%2;
        if(source==RegisteredSprite("SourceCAGN"))return frame==0?18:frame<=2?18+frame:frame==3?21:22;
        if(source==RegisteredSprite("SourceCAGC"))return frame==0?26:frame==1?27:28;
        if(source==RegisteredSprite("SourceSHGW"))return frame==3?24:frame>=4?25:23;
        if(source==RegisteredSprite("SourceDOMI"))
        {
            if(frame>=18)return frame==18?12:frame==19?13:frame<=21?14:15;
            if(frame>=2)
            {
                // Se conservan estados, tics y golpes; sólo cambia la pose.
                int step=frame>=10?frame-10:frame-2;
                return step<2?9:step<4?31:step<6?10:32;
            }
            return 11;
        }
        return frame%2;
    }

    static clearscope String FormKey(int form)
    {return String.Format("CA_APPEARANCE_FORM_%d",Clamp(form,0,3));}
    static clearscope String ToneKey(int race,int tone)
    {
        String family=race==CaelumConstants.RACE_CAELITH?"RGB":race==CaelumConstants.RACE_BEAST_MAN?"FUR":"SKIN";
        return String.Format("CA_APPEARANCE_%s_%d",family,Clamp(tone,0,2));
    }

    static void Apply(CaelumPlayer user,int projected=-1)
    {
        if(user==null || user.CurState==null || user.CharacterProfile==null)return;
        // El cadáver conserva su propio perfil ligado al morir, aunque ya no
        // sea player.mo. Esto no amplía la autoridad de juego sobre otros cuerpos.
        let profile=user.health<=0 && user.AppearanceDeathProfile!=null?user.AppearanceDeathProfile:user.CharacterProfile;
        int pose=PoseFor(user.sprite,user.frame);
        user.AppearancePose=pose;
        bool authoredCrouch=user.crouchsprite!=0 && user.crouchsprite==user.sprite;
        user.AppearanceHasGloves=user.health<=0 && user.AppearanceDeathProfile!=null
            ?user.AppearanceDeathGloves:CaelumAppearanceHands.HasGloves(user);
        user.sprite=SpriteFor(profile.Race,profile.Sex,profile.BeastForm,profile.SkinTone,pose,user.AppearanceHasGloves);
        user.frame=pose%26;
        int sample=CaelumPlayerActionMotion.Sample(user);
        int motion=sample>=0?-1:projected>=0?projected:CaelumPlayerMotion.Sample(user,pose);
        if(user.VisualPipeUntil>level.time &&
            (sample>=0 || user.health<=0 || user.WaterLevel>=3 ||
             (user.player!=null && (user.player.cmd.forwardmove || user.player.cmd.sidemove)) ||
             (user.player!=null && (user.player.cmd.buttons&(BT_ATTACK|BT_ALTATTACK)))))
            user.VisualPipeUntil=0;
        int pipePose=user.VisualPipeUntil>level.time?CaelumSmokingPipe.Pose(user):-1;
        if(pipePose>=0)motion=0;
        bool switchBank=user.VisualActionBank!=(sample>=0) || user.VisualMotionBank!=(motion>=0);
        user.VisualMotionBank=motion>=0;
        int baseSprite=user.sprite;
        if(motion>=0)
        {
            user.sprite=CaelumPlayerMotion.BankSprite(motion);
            user.frame=motion%26;
        }
        user.VisualActionBank=sample>=0;
        if(sample>=0)
        {
            user.sprite=CaelumPlayerActionMotion.BankSprite(sample);
            user.frame=sample%26;
        }
        int cardKey=sample>=0 && sample/CaelumPlayerActionMotion.SAMPLES==CaelumPlayerActionMotion.TAROT?1:-1;
        if(pipePose>=0)
        {
            CaelumSmokingPipe.Present(user,pipePose);
            if(user.VisualCardKey!=2)
                user.A_ChangeModel('None',13,"models/caelum/social",'pipe.iqm',13,
                    "models/caelum/folktales",'workshop.png');
            user.VisualCardKey=2;
        }
        else if(user.VisualCardKey!=cardKey)
        {
            user.A_ChangeModel('None',13,"models/caelum/actions",'tarot.md3',13,
                "graphics/caelum/icons",'ca_tarot_back.png',cardKey<0?CMDL_HIDEMODEL:0);
            user.VisualCardKey=cardKey;
        }
        if(user.DerivedStats!=null)
            user.Scale=ScaleFor(profile.Race,profile.Sex,profile.BeastForm,user.DerivedStats.ActorHeight,user.AppearanceHasGloves);
        if(authoredCrouch)user.crouchsprite=user.sprite;
        user.bNoSkin=true;
        int gestureSprite=sample<0?-1:CaelumPaintedPlayer.Gesture(Identity(profile.Race,profile.Sex,profile.BeastForm),
            user.AppearanceHasGloves,Clamp(profile.SkinTone,0,2),sample);
        // El renderizador sin modelos conserva la silueta direccional original.
        CaelumGestureSpriteBody.Sync(user,motion>=0?baseSprite:gestureSprite,
            motion>=0?pose%26:sample%26,motion>=0 || sample>=0);
        int weaponKey=pipePose>=0?-1:CaelumWornEquipment.WeaponKey(user);
        CaelumFamilyModels.Bind(user,profile,user.AppearanceHasGloves,weaponKey);
        CaelumWornEquipment.Sync(user,weaponKey,switchBank);
        if(user.AppearanceHead==null)
        {
            user.AppearanceHead=CaelumAppearanceHead(Actor.Spawn("CaelumAppearanceHead",user.Pos,NO_REPLACE));
            if(user.AppearanceHead!=null)user.AppearanceHead.Master=user;
        }
        if(user.AppearanceHead!=null)user.AppearanceHead.UpdateVisual();
    }
}

#include "caelum/character/CaelumPlayerActionMotion.zs"
#include "caelum/character/CaelumMotionFrames.zs"
#include "caelum/character/CaelumPlayerMotion.zs"
#include "caelum/data/CaelumHeldPoses.zs"
#include "caelum/character/CaelumFamilyModels.zs"
#include "caelum/character/CaelumTownFigure.zs"
#include "caelum/character/CaelumWornEquipment.zs"

#include "caelum/character/CaelumGestureSpriteBody.zs"
