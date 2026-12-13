// Poses de presentación exportadas desde el catálogo de agarres.
class CaelumHeldPoses : Object
{
    static String ForWeapon(int kind)
    {
        static const String poses[]={"edge","wand","wide","edge","edge","edge","shaft","edge","shaft","shaft","close","wide","wide","pair","wide","bow","wide","shaft","shaft","palm","shaft","shaft","shaft","palm","palm","palm","shaft"};
        return kind>=0 && kind<poses.Size()?poses[kind]:"";
    }
}
