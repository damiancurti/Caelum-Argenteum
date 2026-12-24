// #1133. El nivel conserva una sola copia de los valores de mapa. Un guardado
// nocturno ya contiene los sectores oscurecidos y no debe tomarlos como base.
class CaelumSunlightMap : Actor
{
    int Revision;
    Array<int> Indices,Original,Written;
    int Applied;

    Default { +NOINTERACTION +NOGRAVITY +NOBLOCKMAP +NOSECTOR }
    States { Spawn: TNT1 A -1; Stop; }

    static CaelumSunlightMap Open()
    {
        let existing=ThinkerIterator.Create("CaelumSunlightMap");
        let record=CaelumSunlightMap(existing.Next());
        if(record==null)record=CaelumSunlightMap(Actor.Spawn("CaelumSunlightMap",(0,0,0),NO_REPLACE));
        if(record!=null && record.Revision==0)
        {
            for(int i=0;i<level.Sectors.Size();i++)
            {
                let area=level.Sectors[i];
                if(area.GetTexture(Sector.ceiling)!=skyflatnum || area.special!=0)continue;
                record.Indices.Push(i);
                record.Original.Push(area.lightlevel);
                record.Written.Push(area.lightlevel);
            }
            record.Applied=CaelumLightData.REF_DAY;
            record.Revision=1;
        }
        return record;
    }

    void Apply(int brightness)
    {
        if(brightness==Applied)return;
        Applied=brightness;
        for(int i=0;i<Indices.Size();i++)
        {
            if(Indices[i]<0 || Indices[i]>=level.Sectors.Size())continue;
            let area=level.Sectors[Indices[i]];
            // Una puerta o un mecanismo que cambia la luz conserva su control.
            if(area.lightlevel!=Written[i] || area.special!=0 ||
                area.GetTexture(Sector.ceiling)!=skyflatnum)
            {
                Indices[i]=-1;
                continue;
            }
            int next=int(Floor(.5+double(Original[i])*brightness/CaelumLightData.REF_DAY));
            if(next==Written[i])continue;
            area.SetLightLevel(next);
            Written[i]=area.lightlevel;
        }
    }
}
