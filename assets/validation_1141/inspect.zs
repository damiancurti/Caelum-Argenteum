    // Esta observación privada cierra sólo el aviso inicial y toma la muestra
    // después de la última ventana, sin mover ni pausar a los combatientes.
    override void UiTick()
    {
        let activeMenu=Menu.GetCurrentMenu();
        if(activeMenu is "CaelumPalomoConversationMenu")activeMenu.Close();
    }

    void Check1141(CaelumCombatActor body,int side,int index,int step)
    {
        if(body==null)return;
        let t=body.ThermalState;
        let a=body.AltitudeState;
        Console.Printf("BODY1141 %d %d %d %d %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f %.9f %d %d %.9f %.9f %.9f",
            side,index,step,body.health,body.Pos.X,body.Pos.Y,body.Pos.Z,body.CurrentCombatAir,
            t!=null?t.Exposure:0,t!=null?t.AirC:0,t!=null?t.WindMps:0,
            t!=null?t.FireWatts:0,t!=null?t.Hydration:0,t!=null && t.WindSheltered,t!=null && t.Roof,
            a!=null?a.AdaptedDeficit:0,a!=null?a.RecoveryFactor:0,a!=null?a.EffortFactor:0);
    }

    void Dump1141()
    {
        let port=CaelumPortSiege.Get();
        if(port==null)return;
        for(int i=0;i<port.Attackers.Size();i++)
        {
            let entry=port.Attackers[i];
            if(entry!=null && !entry.Exited)Check1141(entry.Body,0,i,entry.FrontMarchCursor);
        }
        for(int j=0;j<port.Defenders.Size();j++)
        {
            let guard=port.Defenders[j];
            if(guard!=null)Check1141(guard,1,j,guard.DeploymentStep);
        }
    }
