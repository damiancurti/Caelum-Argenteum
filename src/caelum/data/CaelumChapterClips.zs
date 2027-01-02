// Datos de las pistas aprobadas, en el orden del reparto.
class CaelumChapterClips : Object
{
    static int FrameFor(int clip,int elapsed)
    {
        static const int first[]={ 0,14,22,34,48,64,72,101,122,136,150,151,162,173,184,195,231,267,268,282,290,302,338,374 };
        static const int length[]={ 14,8,12,14,16,8,29,21,14,14,1,11,11,11,11,36,36,1,14,8,12,36,36,1 };
        static const int duration[]={ 70,8,12,14,16,8,56,40,70,70,1,40,40,40,40,10,35,1,70,8,12,10,35,1 };
        int span=max(length[clip],duration[clip]);
        int phase=clip==6?min(elapsed,span-1):elapsed%span;
        return first[clip]+phase*length[clip]/span;
    }
}
