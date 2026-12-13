version "4.14.2"
class FittingEye : Actor
{
    Default { +NOGRAVITY +NOINTERACTION CameraHeight 8; }
    States { Spawn: TNT1 A -1; Stop; }
}
class FittingRoom : StaticEventHandler
{
    Actor eye;
    CaelumEquipmentItem groundItem;
    bool onFloor;
    CaelumShieldPickup testShield;
    int form, item, rotation, face, hair, skinTone, hairTint;
    bool portrait, eyeDetail;
    int selectedItems[6], selectedTiers[6];
    bool hideHUD;
    bool still;
    bool weaponShow, scrolling;
    int nextWeaponTic;
    bool combination, report, seated, detail;
    int reference, previousReference, appearanceSerial;
    override void ConsoleProcess(ConsoleEvent e)
    {
        if(e.Name!='outfit_creator' || level.MapName!="VESTIDOR")return;
        menuactive=Menu.On;
        Menu.SetMenu('CaelumAppearanceMenu');
    }

    override void NetworkProcess(ConsoleEvent e)
    {
        if(level.MapName!="VESTIDOR")return;
        if(e.Name=='outfit_portrait')
        {
            portrait=!portrait;eyeDetail=false;scrolling=false;combination=false;onFloor=false;
            if(portrait){SelectItem(0);detail=true;still=true;rotation=0;}
        }
        else if(e.Name=='outfit_skin')skinTone=(skinTone+1)%3;
        else if(e.Name=='outfit_shotgun' || e.Name=='outfit_gauntlets')
        {
            portrait=false;scrolling=false;combination=false;onFloor=false;
            int kind=e.Name=='outfit_gauntlets'?CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS:CaelumConstants.WEAPON_TYPE_SHOTGUN;
            SelectItem(ItemFor(0,kind));rotation=0;detail=true;
        }
        else if(e.Name=='outfit_showcase')
        {
            portrait=false;weaponShow=true;scrolling=!scrolling;
            onFloor=false;combination=false;
            SelectItem(selectedItems[0]);
            nextWeaponTic=level.time+4*TICRATE;
        }
        else if(e.Name=='outfit_select')
        {
            form=Clamp(e.Args[0],0,13);SelectItem(Clamp(e.Args[1],0,ITEM_COUNT));combination=false;reference=0;
            static const int slots[]={SLOTS};
            static const int tiers[]={TIERS};
            if(item>0)selectedTiers[slots[item]]=e.Args[2]>0?Clamp(e.Args[2],1,3):tiers[item];
        }
        else if(e.Name=='outfit_reference')reference=e.Args[0];
        else if(e.Name=='outfit_item')SelectItem((ITEM_COUNT+1+item+e.Args[0])%(ITEM_COUNT+1),true);
        else if(e.Name=='outfit_weapon')
        {
            portrait=false;scrolling=false;CycleSlot(0,e.Args[0]<0?-1:1);
        }
        else if(e.Name=='outfit_torso')CycleSlot(3);
        else if(e.Name=='outfit_hands')CycleSlot(4);
        else if(e.Name=='outfit_hud')hideHUD=e.Args[0]==0;
        else if(e.Name=='outfit_form')
        {
            if(portrait)form=(form/2)*2+(form+2+e.Args[0])%2;
            else form=(form+14+e.Args[0])%14;
        }
        else if(e.Name=='outfit_race' && portrait)form=(form+2)%14;
        else if(e.Name=='outfit_hair_tint' && form<6)hairTint=(hairTint+1)%CaelumAppearance.HAIR_COLOR_COUNT;
        else if(e.Name=='outfit_turn')rotation+=e.Args[0];
        else if(e.Name=='outfit_seat')seated=!seated;
        else if(e.Name=='outfit_empty'){SelectItem(0);combination=false;}
        else if(e.Name=='outfit_next_tier' || e.Name=='outfit_tier')
        {
            static const int slots[]={SLOTS};
            if(item>0)
            {
                int slot=slots[item];
                selectedTiers[slot]=e.Name=='outfit_next_tier'?1+selectedTiers[slot]%3:Clamp(e.Args[0],1,3);
            }
        }
        else if(e.Name=='outfit_ground')
        {
            if(item==0)SelectItem(ItemFor(2,CaelumConstants.ARMOR_TYPE_MAGIC));
            onFloor=!onFloor;
        }
        else if(e.Name=='outfit_floor')onFloor=e.Args[0]!=0;
        else if(e.Name=='outfit_helm')cycleSlot(2);
        else if(e.Name=='outfit_face')face=(face+1)%CaelumAppearance.FACE_COUNT;
        else if(e.Name=='outfit_hair')hair=(hair+1)%CaelumAppearance.HAIR_COUNT;
        else if(e.Name=='outfit_still')still=true;
        else if(e.Name=='outfit_shield')cycleSlot(1);
        else if(e.Name=='outfit_detail')detail=e.Args[0]!=0;
        else if(e.Name=='outfit_zoom')
        {
            if(portrait)eyeDetail=!eyeDetail;
            else detail=!detail;
        }
        else if(e.Name=='outfit_angle')rotation=e.Args[0];
        else if(e.Name=='outfit_boots')cycleSlot(5);
        else if(e.Name=='outfit_set')combination=!combination;
        else return;
        if(e.Name!='outfit_showcase' && e.Name!='outfit_turn' && e.Name!='outfit_zoom')
            scrolling=false;
        report=true;
    }
    static int ItemFor(int slot,int kind,int tier=1)
    {
        static const int slots[]={SLOTS};
        static const int kinds[]={KINDS};
        static const int tiers[]={TIERS};
        for(int n=1;n<=ITEM_COUNT;n++)
            if(slots[n]==slot && kinds[n]==kind && tiers[n]==tier)return n;
        return 0;
    }
    void SelectItem(int nextItem,bool catalogueTier=false)
    {
        static const int slots[]={SLOTS};
        item=nextItem;
        if(item>0)
        {
            selectedItems[slots[item]]=item;
            // Los implementos tienen varias entradas históricas con mallas distintas.
            static const int kinds[]={KINDS};
            static const int tiers[]={TIERS};
            if(catalogueTier && slots[item]==0 && ItemFor(0,kinds[item],2)>0)
                selectedTiers[0]=tiers[item];
        }
        else {combination=false;onFloor=false;}
    }
    void CycleSlot(int wanted,int direction=1)
    {
        static const int slots[]={SLOTS};
        static const int kinds[]={KINDS};
        int current=selectedItems[wanted];
        int nextItem=current;
        do
        {
            nextItem=(nextItem+direction+ITEM_COUNT+1)%(ITEM_COUNT+1);
        } while(slots[nextItem]!=wanted || (wanted==0 && kinds[nextItem]==kinds[current]));
        SelectItem(wanted==0?ItemFor(0,kinds[nextItem]):nextItem);
    }
    override void WorldTick()
    {
        if(level.MapName!="VESTIDOR")return;
        let p=CaelumPlayer(players[0].mo);
        if(p==null || !p.CharacterProfile || !p.WeaponModel || !p.ShieldModel || !p.ArmorModel)return;
        if(!eye)
        {
            eye=Actor.Spawn('FittingEye',(0,0,0),NO_REPLACE);
            if(!eye)return;
            testShield=CaelumShieldPickup(Actor.Spawn('CaelumShieldPickup',p.Pos,NO_REPLACE));
            testShield.EquipmentKind=CaelumConstants.EQUIPMENT_KIND_SHIELD;
            testShield.EquipmentSize=p.ShieldModel.Size;testShield.Tier=1;testShield.ArmorSlot=-1;
            testShield.PickupDataInitialized=true;testShield.AcquisitionResolved=true;testShield.ItemId=904001;
            testShield.AttachToOwner(p);testShield.InMagicBox=false;
            selectedItems[0]=ItemFor(0,CaelumConstants.WEAPON_TYPE_SWORD);
            selectedItems[1]=ItemFor(1,CaelumConstants.SHIELD_TYPE_BUCKLER);
            for(int i=0;i<CaelumConstants.ARMOR_SLOT_COUNT;i++)
                selectedItems[i+2]=ItemFor(i+2,CaelumConstants.ARMOR_TYPE_LIGHT);
            for(int slot=0;slot<6;slot++)selectedTiers[slot]=1;
            SelectItem(selectedItems[0]);combination=true;report=true;
            p.SetOrigin((0,0,0),false);
            players[0].Camera=eye;
        }
        if(scrolling && level.time>=nextWeaponTic)
        {
            CycleSlot(0);nextWeaponTic=level.time+4*TICRATE;report=true;
        }
        let look=p.CharacterProfile;
        // Al confirmar la vista de F10, conservar la elección en este probador.
        if(appearanceSerial!=look.AppearanceEditSerial)
        {
            appearanceSerial=look.AppearanceEditSerial;
            form=CaelumAppearance.Identity(look.Race,look.Sex,look.BeastForm);
            skinTone=look.SkinTone;face=look.Face;hair=look.HairStyle;
            if(form<6)hairTint=(look.HairColor+CaelumAppearance.HAIR_COLOR_COUNT-1)%CaelumAppearance.HAIR_COLOR_COUNT;
            report=true;
        }
        look.Race=form<2?CaelumConstants.RACE_HUMAN:form<4?CaelumConstants.RACE_CAELITH:form<6?CaelumConstants.RACE_GOBLIN:CaelumConstants.RACE_BEAST_MAN;
        look.Sex=form%2;look.BeastForm=form<6?0:(form-6)/2;
        look.SkinTone=skinTone;look.Face=face;look.HairStyle=hair;
        look.HairColor=form<6?(hairTint+1)%CaelumAppearance.HAIR_COLOR_COUNT:0;
        static const int slots[]={SLOTS};
        static const int kinds[]={KINDS};
        static const int tiers[]={TIERS};
        int chosen=slots[item];
        p.WeaponModel.WeaponType=kinds[selectedItems[0]];
        p.WeaponModel.Tier=selectedTiers[0];
        p.WeaponModel.Equipped=chosen==0 || combination;
        p.ShieldModel.ShieldType=kinds[selectedItems[1]];
        p.ShieldModel.Tier=selectedTiers[1];
        testShield.ItemType=p.ShieldModel.ShieldType;testShield.Tier=selectedTiers[1];
        testShield.Durability=p.ShieldModel.GetMaximumDurabilityFor(testShield.ItemType,testShield.Tier,testShield.EquipmentSize);
        testShield.Equipped=(chosen==1 || combination) && p.CanUseShieldWithEquippedWeapon();
        p.EquippedShieldItemId=testShield.Equipped?testShield.ItemId:0;
        p.ShieldModel.SourceItem=testShield.Equipped?testShield:null;p.ShieldModel.Durability=testShield.Durability;
        p.ShieldModel.Equipped=testShield.Equipped;
        for(int i=0;i<CaelumConstants.ARMOR_SLOT_COUNT;i++)
        {
            p.ArmorModel.ArmorType[i]=(chosen==i+2 || combination)?kinds[selectedItems[i+2]]:CaelumConstants.ARMOR_TYPE_BASE_CLOTHING;
            p.ArmorModel.Tier[i]=selectedTiers[i+2];
        }
        p.Angle=270;p.Vel=(0,0,0);
        if(seated)p.SetState(p.FindState('RestSeated'));
        else if(still || p.CurState==p.FindState('RestSeated'))p.SetState(p.SpawnState);
        // Quitar una referencia forzada devuelve el control a los enlaces del jugador.
        if(previousReference!=0 && previousReference!=reference)
        {
            p.FamilyVisualKey=0;p.WornVisualKeys[2]=0;
        }
        previousReference=reference;
        p.UpdateWorldCarbineVisual();
        if((reference==3 || reference==4) && chosen==2)
        {
            String base=String.Format("a0_%d",kinds[item]);
            p.A_ChangeModel('None',9,"models/caelum/players/gear",Name(base..".md3"),9,
                "models/caelum/players/gear",Name(base..".png"),CMDL_HIDEMODEL);
            if(reference==4)
            {
                String head=String.Format("head%d_%d",form,face);
                CaelumFamilyModels.BindSlot(p,5,(kinds[item]==3?"tuck/":"open/")..head..".md3",head.."_0.png");
                if(form<6)
                {
                    String style=String.Format("hair%d_%d",form,hair);
                    CaelumFamilyModels.BindSlot(p,6,"tuck/"..style..".md3",style.."_1.png");
                }
            }
        }
        else if(reference && chosen==2)
        {
            // Referencia independiente para comparar el modelo elegido por el juego.
            int family=reference==2?0:form/2;
            int quality=reference==6?1:selectedTiers[2];
            String base=String.Format("a0_%d",kinds[item]);
            String model=family?String.Format("%s_f%d.md3",base,family):base..".md3";
            p.A_ChangeModel('None',9,"models/caelum/players/gear",Name(model),9,
                "models/caelum/players/gear",Name(base..(quality>1?String.Format("_t%d",quality):"")..".png"),0);
        }
        double height=CaelumAppearanceRegistry.StandingHeight(form,false)*p.Scale.Y;
        double direction=292+rotation*30;
        double dist=height*(detail?(chosen==2?.55:.79):1.35);
        double eyeHeight=height*(detail && chosen==2?.62:detail && chosen==5?.10:.40);
        if(portrait)
        {
            direction=p.Angle+rotation*30;
            dist=height*(form>=6?(eyeDetail?.26:.36):(eyeDetail?.18:.30));
            eyeHeight=height*(eyeDetail?.79:.74)-eye.CameraHeight;
        }
        Vector3 eyePos=(cos(direction)*dist,sin(direction)*dist,eyeHeight);
        double pitch=0;
        if(groundItem)groundItem.bInvisible=!onFloor || chosen<0;
        if(onFloor && chosen>=0)
        {
            Class<CaelumEquipmentItem> pickup=chosen==0?'CaelumWeaponPickup':chosen==1?'CaelumShieldPickup':'CaelumArmorPickup';
            if(groundItem && groundItem.GetClass()!=pickup)
            {
                groundItem.Destroy();groundItem=null;
            }
            if(!groundItem)
            {
                groundItem=CaelumEquipmentItem(Actor.Spawn(pickup,(100,0,p.FloorZ),NO_REPLACE));
                if(groundItem)groundItem.bSpecial=false;
            }
            if(groundItem)
            {
                if(report)
                {
                    int quality=selectedTiers[chosen];
                    groundItem.args[0]=chosen>=2?chosen-2:kinds[item];
                    groundItem.args[1]=chosen>=2?kinds[item]:quality;
                    groundItem.args[2]=chosen>=2?quality:0;
                    groundItem.args[4]=chosen==0 && CaelumSupportImplementData.IsSupport(kinds[item])
                        ? CaelumConstants.ESSENCE_QUINTESSENCE+1 : 0;
                    groundItem.Angle=p.Angle;
                    groundItem.SetGroundDisplayTier(quality);
                    Console.Printf("FLOOR kind=%d tier=%d frame=%d",groundItem.PreviewItemType(),quality,groundItem.frame);
                }
                double radius=chosen==2?(detail?18:33):chosen==0?(detail?35:58):(detail?28:46);
                // Mostramos el frente del objeto y apuntamos a media altura al acercar la cámara.
                bool helmet=chosen==2;
                if(!helmet)direction-=90;
                bool book=chosen==0 && kinds[item]==CaelumConstants.WEAPON_TYPE_SUPPORT_BOOK;
                pitch=book || helmet?30:12;
                double center=groundItem.Scale.Y*(helmet?18:book?8:50);
                static const double centres[]={FLOOR_CENTRES};
                static const double radii[]={FLOOR_RADII};
                if(radii[item]>0)
                {
                    center=centres[item];
                    radius=radii[item]*(detail?.8:1);
                }
                eyePos=groundItem.Pos+(cos(direction)*radius,sin(direction)*radius,center+tan(pitch)*radius);
                // GZDoom suma la altura del ojo a su posición antes de dibujar.
                if(radii[item]>0)pitch=atan((eye.CameraHeight+tan(pitch)*radius)/radius);
            }
        }
        eye.SetOrigin(eyePos,false);
        eye.Angle=direction+180;eye.Pitch=pitch;
        if(report)
        {
            Console.Printf("FITTING form=%d resolved=%d item=%d slots=%d,%d,%d,%d,%d,%d",form,CaelumAppearance.Identity(look.Race,look.Sex,look.BeastForm),item,p.WornVisualKeys[0],p.WornVisualKeys[1],p.WornVisualKeys[2],p.WornVisualKeys[3],p.WornVisualKeys[4],p.WornVisualKeys[5]);
            if(chosen>=0)Console.Printf("EQUIPMENT slot=%d kind=%d tier=%d floor=%d",chosen,kinds[item],selectedTiers[chosen],onFloor);
            if(chosen==2)Console.Printf("HELMET kind=%d tier=%d key=%d",kinds[item],p.ArmorModel.Tier[0],p.WornVisualKeys[2]);
            Console.Printf("FITPOSE pose=%d seated=%d",p.AppearancePose,seated);
            if(portrait)
            {
                Console.Printf("HAIR form=%d style=%d color=%d turn=%d",form,look.HairStyle,look.HairColor,rotation);
                Console.Printf("PORTRAIT form=%d face=%d tone=%d turn=%d",form,look.Face,skinTone,rotation);
            }
            if(reference)Console.Printf("REFERENCE form=%d item=%d mode=%d",form,item,reference);
            report=false;
        }
    }
    override void RenderOverlay(RenderEvent e)
    {
        if(level.MapName!="VESTIDOR" || hideHUD)return;
        static const String bodies[]={BODIES};
        static const String pieces[]={PIECES};
        String title=String.Format("%s   |   %s",bodies[form],pieces[item]);
        static const int slots[]={SLOTS};
        static const int kinds[]={KINDS};
        if(portrait)title=String.Format("%s   |   Rostro %d/%d   |   Tono %d/3",bodies[form],face+1,CaelumAppearance.FACE_COUNT,skinTone+1);
        if(item>0)title=title..String.Format("   |   Tier %d",selectedTiers[slots[item]]);
        Screen.DrawText(SmallFont,Font.CR_WHITE,320-SmallFont.StringWidth(title)/2,7,title,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        String mode=combination?"Conjunto equipado":"Pieza sola";
        if(portrait)mode=form>=6?String.Format("Pelaje %d/%d",hair+1,CaelumAppearance.HAIR_COUNT):
            String.Format("Peinado %d/%d   |   Color %d/6",hair+1,CaelumAppearance.HAIR_COUNT,(hairTint+1)%6+1);
        if(onFloor && item>0)mode="En el suelo";
        else if(seated)mode=mode.."  |  Sentado";
        Screen.DrawText(SmallFont,Font.CR_GRAY,320-SmallFont.StringWidth(mode)/2,19,mode,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
        String keys="A/D Arma   E Escudo   H Casco   V Torso   M Manos   B Botas   C Conjunto   T Tier";
        if(weaponShow)
            keys=scrolling?"Espacio: pausar   A/D: elegir arma   Flechas: girar   Z: acercar":
                "Espacio: continuar   A/D: elegir arma   T: tier   F4: cara   Z: acercar";
        if(portrait)keys=form>=6?"R Especie   F2/F3 Cuerpo   F4 Cara   F5 Pelaje   F6 Tono   F10 Vista   Z Zoom":
            "R Raza   F2/F3 Cuerpo   F4 Cara   F5 Pelo   F6 Tono   P Color   F10 Vista   Z Zoom";
        else if(!scrolling && slots[item]==0 && kinds[item]==CaelumConstants.WEAPON_TYPE_GIANT_GAUNTLETS)
            keys="F7 Rostros   Flechas Girar   C Conjunto   T Nivel   A/D Arma   Espacio Recorrido";
        Screen.DrawText(SmallFont,Font.CR_GRAY,320-SmallFont.StringWidth(keys)/2,31,keys,DTA_VirtualWidth,640,DTA_VirtualHeight,360,DTA_KeepRatio,true);
    }
}
