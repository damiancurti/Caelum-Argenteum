    void SeedLockWorld(CaelumPlayer user)
    {
        let pair=new('CaelumLockIdentity');
        let lock=CaelumLockRules.Create(1,(-105,15,0),pair);
        let paired=CaelumLockRules.Create(4,(-35,15,0),pair);
        let picks=CaelumLockRules.Create(CaelumLockRules.PICKS,(35,15,0));
        let silver=Actor.Spawn('CaelumSilverKey',(105,15,0),NO_REPLACE);
        lock.ChangeTID(27130);paired.ChangeTID(27131);picks.ChangeTID(27132);silver.ChangeTID(27133);
        let copy=CaelumLockRules.Create(4,user.Pos,pair);
        copy.AttachToOwner(user);
    }

    void VerifyLockWorld(CaelumPlayer user, bool oldFrames)
    {
        let lock=CaelumLockItem(ActorIterator.Create(27130,"CaelumLockItem").Next());
        let paired=CaelumLockItem(ActorIterator.Create(27131,"CaelumLockItem").Next());
        let picks=CaelumLockItem(ActorIterator.Create(27132,"CaelumLockItem").Next());
        let silver=ActorIterator.Create(27133,"CaelumSilverKey").Next();
        bool ok=lock && paired && picks && silver;
        if(ok)ok=lock.frame==(oldFrames?0:1) && paired.frame==0 && picks.frame==(oldFrames?0:2) && silver.frame==(oldFrames?0:3)
            && lock.LockItemType==1 && paired.LockItemType==4
            && CaelumLockRules.SamePair(lock.PairIdentity,paired.PairIdentity)
            && CaelumLockRules.HasAccess(user,lock);
        Console.Printf("ART1013 LOCK WORLD %s token=%s",ok?"PASS":"FAIL",lock && lock.PairIdentity ? lock.PairIdentity.Token : "missing");
    }

    void ShowLock(CaelumPlayer user, int i)
    {
        let model=ActorIterator.Create(27130+i,"Actor").Next();
        if(model==null)return;
        let eye=Actor.Spawn('Inventory1013Eye',model.Pos,NO_REPLACE);
        double radius=i==1?43:i==3?24:23;
        double height=i==1?21:i==3?12:8;
        eye.SetOrigin(model.Pos+(-radius*.16,-radius,height),false);
        eye.Angle=eye.AngleTo(model);eye.Pitch=atan((height-(i==0||i==2?4:1))/radius);
        user.player.Camera=eye;
    }
