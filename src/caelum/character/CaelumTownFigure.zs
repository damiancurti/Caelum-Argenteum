#include "caelum/data/CaelumTownWardrobe.zs"

// El dueño conserva toda la lógica, colisión y figura direccional de respaldo.
// El cuerpo sólo presenta el esqueleto compartido cuando hay modelos activos.
class CaelumTownFigure : Actor
{
    int Wardrobe, IdentitySeed, Style, BodyIndex, WeaponKey;
    transient bool Dressed;
    transient int LastSamplePlusOne, PreviousAttack, StartedAttack;
    Default
    {
        +NOINTERACTION +NOBLOCKMAP +NOGRAVITY
        RenderRadius 96;
    }
    States {Spawn: TNT1 A -1; Stop;}

    static CaelumTownFigure Attach(Actor body,int kind,int serial)
    {
        if(body==null || body.bDestroyed)return null;
        let figure=CaelumTownFigure(Actor.Spawn("CaelumTownFigure",body.Pos,NO_REPLACE));
        if(figure==null)return null;
        figure.Master=body;
        figure.Wardrobe=kind;
        figure.IdentitySeed=serial;
        figure.Present();
        return figure;
    }

    void Piece(int slot,String mesh,String skin,bool visible=true,String grip="")
    {
        CaelumFamilyModels.SetPiece(self,slot,mesh,skin,false,true,visible,grip);
    }

    virtual void Dress(int cut,int id,int tone,int face,int hair,int color,bool gloves,int weapon)
    {
        Style=Wardrobe*CaelumTownWardrobe.CUTS+cut;
        BodyIndex=id;
        WeaponKey=weapon;
        bool hat=CaelumTownWardrobe.Hat(Style);
        String base=String.Format("b%d",id);
        String cloth=base..".png";
        String prop=weapon>0?"":CaelumTownWardrobe.Prop(Wardrobe);
        String grip=weapon>0?CaelumWornEquipment.Grip(weapon):CaelumTownWardrobe.ToolGrip(Wardrobe);
        int item=weapon>0?(weapon-1)/3:-1;
        bool fists=item==CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS;
        if(Wardrobe==CaelumTownWardrobe.MOON)
            Piece(0,base.."_shirt.md3",cloth,true,CaelumWornEquipment.Sleeve(grip));
        else A_ChangeModel('None',0,prop==""?"models/caelum/rig/players":"models/caelum/rig/held/players/single",Name(base.."_shirt.iqm"),0,
            "models/caelum/rig/town",Name(String.Format("sleeve%d.png",Style)));
        Piece(1,base.."_trousers.md3",cloth);
        Piece(2,base.."_belt.md3",cloth,Wardrobe==CaelumTownWardrobe.MOON);
        Piece(3,base.."_boots.md3",cloth);
        int skin=id>=6?6+((id-6)/2)*3+tone:id>=2 && id<=3?3+tone:tone;
        Piece(4,base..(gloves?"_gloves.md3":"_hands.md3"),
            gloves?cloth:String.Format("hskin%d.png",skin),!fists,grip);
        String head=String.Format("head%d_%d",id,face);
        Piece(5,head..".md3",String.Format("%s_%d.png",head,tone));
        String styleName=String.Format("hair%d_%d",id<6?id:0,hair);
        String hairSkin=String.Format("%s_%d.png",styleName,color);
        if(id>=6 && hair>0)
        {
            styleName=String.Format("mane%d_%d",id,hair);
            hairSkin=String.Format("head%d_0_%d.png",id,tone);
        }
        Piece(6,(hat?"tuck/":"")..styleName..".md3",hairSkin,id<6 || hair>0);
        String path="models/caelum/rig/town";
        String coat=String.Format("look%d",Style);
        A_ChangeModel('None',7,path,Name(coat..(id%2?"_f.iqm":".iqm")),7,path,Name(coat..".png"));
        if(weapon>0)
        {
            int tier=1+(weapon-1)%3;
            bool tierMesh=item==CaelumConstants.WEAPON_TYPE_SCEPTER || item==CaelumConstants.WEAPON_TYPE_ORB
                || CaelumSupportImplementData.IsSupport(item);
            String mesh=String.Format("w%d_%d",item,tierMesh?tier:1);
            String finish=CaelumWornEquipment.TierSkin(mesh,tier);
            if(fists && id>0)mesh=mesh..String.Format("_b%d",id);
            String folder=grip!=""?"models/caelum/rig/held/players":"models/caelum/rig/players/gear";
            A_ChangeModel('None',8,folder,Name(mesh..".iqm"),8,"models/caelum/players/gear",Name(finish..".png"));
        }
        else
        {
            if(prop!="")A_ChangeModel('None',8,path,Name(prop),8,path,Name(coat..".png"));
            else A_ChangeModel('None',8,path,Name(coat..".iqm"),8,path,Name(coat..".png"),CMDL_HIDEMODEL);
        }
        Dressed=true;
    }

    virtual void WearDetail(int id,int face,int choice)
    {
        CaelumFamilyModels.BindDetail(self,9,id,face,choice,true,false);
    }

    void WardrobeFor(int cut,int serial)
    {
        // Los testigos usan la pareja de bytes ficha/punto. La mezcla es visual
        // y determinista, sin consumir la secuencia aleatoria del juego.
        int seed=(Wardrobe==CaelumTownWardrobe.WITNESS?(serial*89)%65521:serial*7)+Wardrobe*11+cut*3;
        int id=(cut+serial)%2;
        int hair=(seed/3+cut*2)%CaelumAppearance.HAIR_COUNT;
        int face=(seed+cut*2)%CaelumAppearance.FACE_COUNT;
        int tone=(seed/5+cut)%CaelumAppearance.TONE_COUNT;
        int color=(seed/7+cut*2)%CaelumAppearance.HAIR_COLOR_COUNT;
        Dress(cut,id,tone,face,hair,color,false,-1);
        WearDetail(id,face,(seed/2)%CaelumAppearance.DETAIL_COUNT);
    }

    static int Outfit(int kind,int serial)
    {
        // El catálogo de Barracas alterna seis rubros. El cociente identifica
        // la fila de un mismo oficio. Buenos Aires usa los códigos 64 a 71.
        if(kind<CaelumTownWardrobe.WITNESS)
            return ((serial/CaelumCityData.SHOP_CATEGORIES)+kind)%CaelumTownWardrobe.CUTS;
        return serial%CaelumTownWardrobe.CUTS;
    }

    int Motion()
    {
        int phase=Max(0,Master.CurState.Tics-Master.tics);
        let moon=CaelumTarotClone(Master);
        if(Master is 'CaelumMoonDeathImage')
        {
            int step=Clamp(Master.CurState.Frame-18,0,7);
            return CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.DEATH,
                (step*4+Max(0,step-4)+phase)*CaelumDomingoPilotFrames.Duration(CaelumDomingoPilotFrames.DEATH)/36);
        }
        if(Master is 'CaelumTarotExampleSpirit')
        {
            if(Master.health<=0)
            {
                int age=Master.CurState.Frame>=8?10:(Master.CurState.Frame-6)*5+phase;
                return CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.DEATH,
                    age*CaelumDomingoPilotFrames.Duration(CaelumDomingoPilotFrames.DEATH)/10);
            }
            if(Master.CurState.Frame==5)return CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.PAIN,phase*2);
        }
        if(moon!=null)
        {
            int pose=moon.VisualPose;
            if(pose==11)return CaelumDomingoPilotFrames.FrameFor(CaelumDomingoPilotFrames.PAIN,phase*2);
            // El movimiento empieza al atacar y no en un punto arbitrario del reloj global.
            int attack=0;
            if(pose==21 || pose==24)attack=CaelumDomingoPilotFrames.MISSILE;
            else if(pose==9 || pose==10 || pose==31 || pose==32)attack=CaelumDomingoPilotFrames.MELEE;
            if(attack!=PreviousAttack){PreviousAttack=attack;StartedAttack=level.time;}
            if(attack>0)return CaelumDomingoPilotFrames.FrameFor(attack,level.time-StartedAttack);
            if(pose==2 || pose==3 || pose==19 || pose==20 || (pose==23 && moon.Vel.XY.Length()>0.01))
                return CaelumPlayerMotion.Cycle(CaelumDomingoPilotFrames.WALK);
        }
        int poseId=CaelumTownWardrobe.Gesture(Wardrobe);
        if(poseId>=0 && Master.health>0 && !Master.bInConversation && Master.Vel.XY.Length()<1
           && WeaponKey<=0 && Wardrobe!=CaelumTownWardrobe.SPIRIT)
        {
            int cycle=CaelumTownWardrobe.SAMPLES*CaelumTownWardrobe.HOLD;
            int age=(level.time+Abs(IdentitySeed)%cycle+(Style%CaelumTownWardrobe.CUTS)*cycle/CaelumTownWardrobe.CUTS)%cycle;
            return CaelumTownWardrobe.FIRST+poseId*CaelumTownWardrobe.SAMPLES+age/CaelumTownWardrobe.HOLD;
        }
        int idle=CaelumDomingoPilotFrames.IDLEBREATHING;
        return CaelumDomingoPilotFrames.FrameFor(idle,(level.time+IdentitySeed)%CaelumDomingoPilotFrames.Duration(idle));
    }

    virtual void Present()
    {
        let body=Master;
        if(body==null || body.bDestroyed){Destroy();return;}
        if(body.CurState==null)return;
        body.RenderHidden|=2; // RFF_MODELS
        if(body is 'CaelumTarotClone' || body is 'CaelumMoonDeathImage')
        {
            let moon=CaelumTarotClone(body);
            let fading=CaelumMoonDeathImage(body);
            let look=moon!=null?moon.Look:fading.Look;
            if(look==null)return;
            int weapon=-1;
            if(moon!=null && moon.Companion!=null && moon.Companion.Loadout!=null)
            {
                let item=moon.Companion.Loadout.SelectedWeapon;
                if(item!=null)weapon=item.ItemType*3+Clamp(item.Tier,1,3);
            }
            if(!Dressed || WeaponKey!=weapon)
            {
                Dress(Outfit(Wardrobe,IdentitySeed),CaelumAppearance.Identity(look.Race,look.Sex,look.BeastForm),
                    look.SkinTone,look.Face,look.HairStyle,look.HairColor,moon!=null?moon.Gloves:fading.Gloves,weapon);
                WearDetail(BodyIndex,look.Face,look.FaceDetail);
            }
            Scale=body.Scale;
        }
        else
        {
            let vendor=CaelumCityMerchant(body);
            if(vendor!=null && (vendor.ShopIdentity!=IdentitySeed || vendor.Category!=Wardrobe))
            {
                Wardrobe=vendor.Category;
                IdentitySeed=vendor.ShopIdentity;
                Dressed=false;
            }
            if(!Dressed)WardrobeFor(Outfit(Wardrobe,IdentitySeed),IdentitySeed);
            double ratio=body.Height/CaelumAppearanceRegistry.StandingHeight(BodyIndex,false);
            Scale=(ratio,ratio);
        }
        if(Pos!=body.Pos)SetOrigin(body.Pos,true);
        Prev=body.Prev;
        Angle=body.Angle;
        FloorClip=body.FloorClip;
        WorldOffset=body.WorldOffset;
        bInvisible=body.bInvisible;
        A_SetRenderStyle(body.Alpha,body.GetRenderStyle());
        int sample=Motion();
        if(LastSamplePlusOne!=sample+1)
        {
            sprite=CaelumPlayerMotion.BankSprite(sample);
            frame=sample%26;
            LastSamplePlusOne=sample+1;
        }
    }

    override void Tick()
    {
        Super.Tick();
        Present();
    }
}
