// Valores de presentación editables. Alcances en unidades de mapa, tiempos en tics.
class CaelumDailyRules : Object
{
    const MaxWalkers=24;
    const MinChairs=6;
    const SeatOffset=13;
    const GuardRatio=0.809195;
    const Soon=15*TICRATE;
    const Late=30*TICRATE;
    const Discovery=TICRATE;
    const ReadingRate=16;
    const SubtitleWidth=42;
    const RangeFactor=8;
    const PairFactor=4;
    const StreetRange=2048;
    const WalkLength=768;
    const Separation=48;
    // Ejes y tramos de calle de assets/buenos_aires/CITY.json.
    const BuenosColumns=4;
    const BuenosStep=1536;
    const BuenosRows=2;
    const BuenosBlock=1728;
    const BuenosHalfStreet=128;
    // Plaza y sendero central en la misma planta de Buenos Aires.
    const SquareLeft=1664;
    const SquareRight=2816;
    const SquareBottom=128;
    const SquareTop=1472;
    const SquarePath=2240;
    const SquareInset=64;
    const GreetingTick=TICRATE/5;
    const Passing=3;
    const Greeting=2;
    const Dining=1;
    const General=0;
    static int Delay(){return Random[CASocial](Soon,Late);}
    static int ReadingTime(int line,int cue)
    {
        int reading=TICRATE+CaelumAuthoredData.Reading(line)*TICRATE/ReadingRate;
        return Max(reading,CaelumGestures.Length(cue),CaelumGestures.Length(CaelumGestures.G_WAVE));
    }
    static clearscope int Infer(String s)
    {
        s.MakeLower();
        if(s.IndexOf("buen día")>=0 || s.IndexOf("hola")>=0 || s.IndexOf("buenas")>=0 ||
           s.IndexOf("hello")>=0 || s.IndexOf("welcome")>=0 || s.IndexOf("bienven")>=0)return CaelumGestures.G_WAVE;
        if(s.IndexOf("no sé")>=0 || s.IndexOf("ni idea")>=0 || s.IndexOf("don't know")>=0)return CaelumGestures.G_SHRUG;
        if(s.IndexOf("no ")==0 || s.IndexOf("no,")==0 || s.IndexOf("no.")==0)return CaelumGestures.G_NO;
        if(s.IndexOf("sí")==0 || s.IndexOf("yes")==0 || s.IndexOf("claro")==0)return CaelumGestures.G_YES;
        if(s.IndexOf("jaja")>=0 || s.IndexOf("haha")>=0)return CaelumGestures.G_LAUGH;
        if(s.IndexOf("?")>=0)return CaelumGestures.G_THINK;
        if(s.IndexOf("!")>=0)return CaelumGestures.G_SHOCK;
        return CaelumGestures.G_TALK;
    }
}
