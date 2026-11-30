// Una evaluación por mano. Las máscaras tienen como máximo ocho cartas.
class CaelumChinchonHand : Object
{
    int Card[8];
    bool Meld[256];
    int Dead[256], FirstGroup[256], SecondGroup[256], Points[256], Count[256];
    int Full;

    static bool Fits(int n, int jokers, int ranks, int suits, int lo, int hi)
    {
        if (n < 3 || jokers > 1) return false;
        if ((ranks & (ranks-1)) == 0 && n <= 4) return true;
        // En una escalera el as es bajo. Las cartas naturales son únicas por palo.
        return (suits & (suits-1)) == 0 && n <= 12 && hi-lo+1 <= n;
    }

    void Prepare(CaelumClassicSide side, int extra = -1)
    {
        int n = side.Hand.Size();
        for (int i = 0; i < n; i++) Card[i] = side.Hand[i];
        if (extra >= 0) Card[n++] = extra;
        Full = (1 << n)-1;
        for (int mask = 1; mask <= Full; mask++)
        {
            int ranks = 0, suits = 0, wild = 0, lo = 13, hi = 0;
            for (int i = 0; i < n; i++) if (mask & (1 << i))
            {
                int id = Card[i];
                Count[mask]++;
                Points[mask] += CaelumClassicGame.Penalty(id);
                if (id >= 48) { wild++; continue; }
                int rank = id % 12;
                ranks |= 1 << rank;
                suits |= 1 << (id/12);
                lo = Min(lo, rank); hi = Max(hi, rank);
            }
            Meld[mask] = Fits(Count[mask], wild, ranks, suits, lo, hi);
            Dead[mask] = mask;
            if (Meld[mask]) { Dead[mask] = 0; FirstGroup[mask] = mask; continue; }
            for (int group = (mask-1)&mask; group > 0; group = (group-1)&mask)
            {
                if (!Meld[group]) continue;
                int rest = mask ^ group, loose = Dead[rest];
                if (Points[loose] < Points[Dead[mask]] ||
                    (Points[loose] == Points[Dead[mask]] && Count[loose] < Count[Dead[mask]]))
                {
                    Dead[mask] = loose;
                    FirstGroup[mask] = group;
                    SecondGroup[mask] = FirstGroup[rest];
                }
            }
        }
    }

    int ClosingDead(int mask) const
    {
        int best=Dead[mask];
        if (Count[best]<=1 && Points[best]<=CaelumClassicGame.CUT_LIMIT) return best;
        // La partición de menor puntaje puede dejar dos ases. Otra puede dar un corte legal.
        for (int i=0; (1<<i)<=mask; i++)
        {
            int bit=1<<i;
            if ((mask&bit) && Points[bit]<=CaelumClassicGame.CUT_LIMIT && Dead[mask^bit]==0) return bit;
        }
        return -1;
    }
    bool CanCut(int mask) const { return ClosingDead(mask)>=0; }

    int BestDiscard(int forbidden = -1) const
    {
        int best = -1, low = 10000;
        for (int i = 0; (1<<i) <= Full; i++)
        {
            if (Card[i] == forbidden) continue;
            int mask = Full ^ (1 << i);
            // Con igual descarte muerto, cortar y conservar proyectos cercanos.
            int cost = Points[Dead[mask]] * 64;
            if (CanCut(mask)) cost -= 500;
            for (int j = 0; (1<<j) <= Full; j++)
                for (int k = j+1; (1<<k) <= Full; k++)
                    if ((Dead[mask] & (1<<j)) && (Dead[mask] & (1<<k)) &&
                        Card[j]<48 && Card[k]<48 &&
                        (Card[j]%12 == Card[k]%12 || (Card[j]/12 == Card[k]/12 && abs(Card[j]-Card[k])<=2))) cost--;
            if (cost < low) { low = cost; best = i; }
        }
        return best;
    }

    // Ligar a los juegos del que cortó. Se prueban grupos enteros para admitir
    // extensiones encadenadas, aun cuando las cartas se recibieron desordenadas.
    static bool Extends(CaelumChinchonHand closer, int baseMask, CaelumChinchonHand guest, int addMask)
    {
        if (addMask == 0) return true;
        if (baseMask == 0) return false;
        int n = 0, wild = 0, ranks = 0, suits = 0, lo = 13, hi = 0;
        for (int slot = 0; slot < 14; slot++)
        {
            int index = slot % 7;
            if (!((slot<7 ? baseMask : addMask) & (1<<index))) continue;
            int id = slot<7 ? closer.Card[index] : guest.Card[index]; n++;
            if (id >= 48) { wild++; continue; }
            int rank = id%12;
            ranks |= 1<<rank; suits |= 1<<(id/12); lo=Min(lo,rank); hi=Max(hi,rank);
        }
        return Fits(n,wild,ranks,suits,lo,hi);
    }

    int AfterLayoff(CaelumChinchonHand closer)
    {
        int best = Points[Dead[Full]];
        if (closer.Dead[closer.Full] == 0 || best == 0) return best;
        int groupA = closer.FirstGroup[closer.Full], groupB = closer.SecondGroup[closer.Full];
        for (int a=Full; ; a=(a-1)&Full)
        {
            if (Extends(closer,groupA,self,a))
            {
                int left=Full^a;
                for (int b=left; ; b=(b-1)&left)
                {
                    if (Points[Dead[left^b]] < best && Extends(closer,groupB,self,b))
                        best=Points[Dead[left^b]];
                    if (b==0 || best==0) break;
                }
            }
            if (a==0 || best==0) break;
        }
        return best;
    }
}
