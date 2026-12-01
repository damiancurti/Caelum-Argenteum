// Identidades de minerales con tres cuadros físicos en el suelo.
class CaelumLooseMineralForms : Object
{
    static bool Contains(int material)
    {
        switch(material)
        {
        case 49:
        case 50:
        case 51:
        case 52:
        case 54:
        case 55:
        case 56:
        case 57:
        case 58:
        case 61:
        case 62:
        case 63:
        case 64:
        case 65:
        case 66:
        case 92:
        case 93:
            return true;
        }
        return false;
    }
}
