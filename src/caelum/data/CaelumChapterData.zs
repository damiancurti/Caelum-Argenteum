// Posiciones de MAP01. La casa terrenal y el reflejo comparten los puntos de referencia.
class CaelumChapterData : Object
{
    const REVISION = 1;
    const QUESTIONS = 10;
    const DELEGATES = 4;
    const OFFER = 1;
    const QUIZ = 2;
    const PRACTICE = 3;
    const WARNING = 4;
    const MEETING = 5;
    const SORTIE = 6;
    const FALL = 7;
    const WAKE = 8;
    const GUIDES = 9;
    const TRIAL = 10;
    const FOOL = 11;
    const RETURNING = 12;
    const SEWER = 13;
    const MAZE = 14;
    const SHELTER = 15;
    const CITY = 16;
    const SIEGE = 17;
    const VICTORY = 18;
    const RUINS = 19;
    const EPILOGUE = 20;
    const FINISHED = 21;

    static clearscope String CommandFor(int index)
    {
        static const String actions[]={"+forward","+back","+moveleft","+moveright","+jump","+crouch","+speed","+attack","+altattack","+use"};
        return actions[clamp(index,0,QUESTIONS-1)];
    }

    static clearscope String Role(int index)
    {
        static const String names[]={"CaelumSceneRulo","CaelumSceneRonnie","CaelumSceneCaella","CaelumSceneArgento"};
        return names[index];
    }

    static vector3 Entrance() { return (-1600,0,0); }
    static vector3 Foyer() { return (-1440,0,0); }
    static vector3 Table() { return (1652,0,0); }
    static vector3 Arena() { return (-2180,0,0); }
    static vector3 Seat(int index)
    {
        // Dos pares enfrentados sobre los ejes de la mesa del comedor.
        vector3 center=Table();
        double space=GetDefaultByType("CaelumArgento").Radius;
        return center+((index%2==0?-1:1)*space*2,(index<2?1:-1)*space*4,0);
    }
    static vector3 Observer()
    {
        return Table()-(Foyer()-Entrance());
    }
}
