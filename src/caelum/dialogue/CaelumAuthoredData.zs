// Generado desde dialogues/branches.json por build_dialogue_index.py.
class CaelumAuthoredData : Object
{
    const DailyGroups = 53;
    const TOPIC_ALWAYS = 0;
    const TOPIC_RAIN = 1;
    const TOPIC_SNOW = 2;
    const TOPIC_CLOUDY = 3;
    const TOPIC_CLEAR = 4;
    const TOPIC_WIND = 5;
    const TOPIC_PLAZA = 6;
    const TOPIC_PORT = 7;
    const TOPIC_AIRES = 8;
    const TOPIC_FOOD = 9;
    const TOPIC_WATER = 10;
    const TOPIC_UNITARIANS = 11;
    const TOPIC_OCCUPIED = 12;
    const TOPIC_CLOSED = 13;
    const TOPIC_REBUILDING = 14;
    const TOPIC_REOPENED = 15;
    const TOPIC_LOSS = 16;
    const TOPIC_TRUCO = 17;
    const TOPIC_CHINCHON = 18;
    const TOPIC_ESCOBA = 19;
    const TOPIC_CASITA = 20;
    const TOPIC_CALLING = 21;
    const TOPIC_ENVIDO = 22;
    const TOPIC_CUT = 23;
    const TOPIC_SWEEP = 24;
    const TOPIC_STOLEN = 25;
    const TOPIC_WON = 26;
    const TOPIC_DRAW = 27;
    static clearscope int Root(String i)
    {
        return -1;
    }
    static clearscope String Line(int i)
    {
        return "";
    }
    static clearscope int First(int i)
    {
        return -1;
    }
    static clearscope int Count(int i)
    {
        return -1;
    }
    static clearscope String Label(int i)
    {
        return "";
    }
    static clearscope bool Visible(int i,CaelumPlayer u)
    {
        return false;
    }
    static clearscope bool Passes(int i,CaelumPlayer u)
    {
        return true;
    }
    static clearscope int Success(int i)
    {
        return -1;
    }
    static clearscope int Failure(int i)
    {
        return -1;
    }
    static clearscope String Truth(int i)
    {
        return "";
    }
    static clearscope int Chance(int i,CaelumPlayer u)
    {
        return -1;
    }
    static clearscope String Stamp(int i)
    {
        return "";
    }
    static clearscope String Skill(int i)
    {
        return "";
    }
    static clearscope int Gesture(int i)
    {
        return -1;
    }
    static clearscope int DailyKind(int i)
    {
        switch(i)
        {
            case 0: return 2;
            case 1: return 2;
            case 2: return 2;
            case 3: return 2;
            case 4: return 0;
            case 5: return 0;
            case 6: return 0;
            case 7: return 0;
            case 8: return 0;
            case 9: return 0;
            case 10: return 0;
            case 11: return 0;
            case 12: return 1;
            case 13: return 1;
            case 14: return 1;
            case 15: return 1;
            case 16: return 3;
            case 17: return 3;
            case 18: return 3;
            case 19: return 0;
            case 20: return 0;
            case 21: return 0;
            case 22: return 0;
            case 23: return 0;
            case 24: return 0;
            case 25: return 0;
            case 26: return 0;
            case 27: return 0;
            case 28: return 0;
            case 29: return 0;
            case 30: return 0;
            case 31: return 0;
            case 32: return 0;
            case 33: return 0;
            case 34: return 0;
            case 35: return 0;
            case 36: return 0;
            case 37: return 0;
            case 38: return 0;
            case 39: return 0;
            case 40: return 1;
            case 41: return 1;
            case 42: return 1;
            case 43: return 1;
            case 44: return 1;
            case 45: return 1;
            case 46: return 1;
            case 47: return 1;
            case 48: return 1;
            case 49: return 1;
            case 50: return 1;
            case 51: return 1;
            case 52: return 1;
        }
        return -1;
    }
    static clearscope int DailyTopic(int i)
    {
        switch(i)
        {
            case 0: return 0;
            case 1: return 0;
            case 2: return 0;
            case 3: return 0;
            case 4: return 0;
            case 5: return 0;
            case 6: return 0;
            case 7: return 0;
            case 8: return 0;
            case 9: return 0;
            case 10: return 0;
            case 11: return 0;
            case 12: return 0;
            case 13: return 0;
            case 14: return 0;
            case 15: return 0;
            case 16: return 0;
            case 17: return 0;
            case 18: return 0;
            case 19: return 0;
            case 20: return 1;
            case 21: return 1;
            case 22: return 2;
            case 23: return 3;
            case 24: return 4;
            case 25: return 5;
            case 26: return 6;
            case 27: return 6;
            case 28: return 6;
            case 29: return 7;
            case 30: return 8;
            case 31: return 9;
            case 32: return 10;
            case 33: return 11;
            case 34: return 11;
            case 35: return 12;
            case 36: return 13;
            case 37: return 14;
            case 38: return 15;
            case 39: return 16;
            case 40: return 17;
            case 41: return 17;
            case 42: return 18;
            case 43: return 18;
            case 44: return 19;
            case 45: return 20;
            case 46: return 21;
            case 47: return 22;
            case 48: return 23;
            case 49: return 24;
            case 50: return 25;
            case 51: return 26;
            case 52: return 27;
        }
        return -1;
    }
    static clearscope int DailyFirst(int i)
    {
        switch(i)
        {
            case 0: return 0;
            case 1: return 1;
            case 2: return 2;
            case 3: return 3;
            case 4: return 4;
            case 5: return 6;
            case 6: return 8;
            case 7: return 10;
            case 8: return 13;
            case 9: return 15;
            case 10: return 17;
            case 11: return 19;
            case 12: return 21;
            case 13: return 23;
            case 14: return 25;
            case 15: return 27;
            case 16: return 29;
            case 17: return 30;
            case 18: return 31;
            case 19: return 32;
            case 20: return 34;
            case 21: return 36;
            case 22: return 38;
            case 23: return 40;
            case 24: return 42;
            case 25: return 44;
            case 26: return 46;
            case 27: return 48;
            case 28: return 50;
            case 29: return 52;
            case 30: return 54;
            case 31: return 56;
            case 32: return 58;
            case 33: return 60;
            case 34: return 62;
            case 35: return 64;
            case 36: return 66;
            case 37: return 68;
            case 38: return 70;
            case 39: return 72;
            case 40: return 74;
            case 41: return 76;
            case 42: return 78;
            case 43: return 80;
            case 44: return 82;
            case 45: return 84;
            case 46: return 86;
            case 47: return 88;
            case 48: return 90;
            case 49: return 92;
            case 50: return 94;
            case 51: return 96;
            case 52: return 98;
        }
        return -1;
    }
    static clearscope int DailyCount(int i)
    {
        switch(i)
        {
            case 0: return 1;
            case 1: return 1;
            case 2: return 1;
            case 3: return 1;
            case 4: return 2;
            case 5: return 2;
            case 6: return 2;
            case 7: return 3;
            case 8: return 2;
            case 9: return 2;
            case 10: return 2;
            case 11: return 2;
            case 12: return 2;
            case 13: return 2;
            case 14: return 2;
            case 15: return 2;
            case 16: return 1;
            case 17: return 1;
            case 18: return 1;
            case 19: return 2;
            case 20: return 2;
            case 21: return 2;
            case 22: return 2;
            case 23: return 2;
            case 24: return 2;
            case 25: return 2;
            case 26: return 2;
            case 27: return 2;
            case 28: return 2;
            case 29: return 2;
            case 30: return 2;
            case 31: return 2;
            case 32: return 2;
            case 33: return 2;
            case 34: return 2;
            case 35: return 2;
            case 36: return 2;
            case 37: return 2;
            case 38: return 2;
            case 39: return 2;
            case 40: return 2;
            case 41: return 2;
            case 42: return 2;
            case 43: return 2;
            case 44: return 2;
            case 45: return 2;
            case 46: return 2;
            case 47: return 2;
            case 48: return 2;
            case 49: return 2;
            case 50: return 2;
            case 51: return 2;
            case 52: return 2;
        }
        return -1;
    }
    static clearscope String DailyLine(int i)
    {
        switch(i)
        {
            case 0: return "CA_AUTH_DAILY_0";
            case 1: return "CA_AUTH_DAILY_1";
            case 2: return "CA_AUTH_DAILY_2";
            case 3: return "CA_AUTH_DAILY_3";
            case 4: return "CA_AUTH_DAILY_4";
            case 5: return "CA_AUTH_DAILY_5";
            case 6: return "CA_AUTH_DAILY_6";
            case 7: return "CA_AUTH_DAILY_7";
            case 8: return "CA_AUTH_DAILY_8";
            case 9: return "CA_AUTH_DAILY_9";
            case 10: return "CA_AUTH_DAILY_10";
            case 11: return "CA_AUTH_DAILY_11";
            case 12: return "CA_AUTH_DAILY_12";
            case 13: return "CA_AUTH_DAILY_13";
            case 14: return "CA_AUTH_DAILY_14";
            case 15: return "CA_AUTH_DAILY_15";
            case 16: return "CA_AUTH_DAILY_16";
            case 17: return "CA_AUTH_DAILY_17";
            case 18: return "CA_AUTH_DAILY_18";
            case 19: return "CA_AUTH_DAILY_19";
            case 20: return "CA_AUTH_DAILY_20";
            case 21: return "CA_AUTH_DAILY_21";
            case 22: return "CA_AUTH_DAILY_22";
            case 23: return "CA_AUTH_DAILY_23";
            case 24: return "CA_AUTH_DAILY_24";
            case 25: return "CA_AUTH_DAILY_25";
            case 26: return "CA_AUTH_DAILY_26";
            case 27: return "CA_AUTH_DAILY_27";
            case 28: return "CA_AUTH_DAILY_28";
            case 29: return "CA_AUTH_DAILY_29";
            case 30: return "CA_AUTH_DAILY_30";
            case 31: return "CA_AUTH_DAILY_31";
            case 32: return "CA_AUTH_DAILY_32";
            case 33: return "CA_AUTH_DAILY_33";
            case 34: return "CA_AUTH_DAILY_34";
            case 35: return "CA_AUTH_DAILY_35";
            case 36: return "CA_AUTH_DAILY_36";
            case 37: return "CA_AUTH_DAILY_37";
            case 38: return "CA_AUTH_DAILY_38";
            case 39: return "CA_AUTH_DAILY_39";
            case 40: return "CA_AUTH_DAILY_40";
            case 41: return "CA_AUTH_DAILY_41";
            case 42: return "CA_AUTH_DAILY_42";
            case 43: return "CA_AUTH_DAILY_43";
            case 44: return "CA_AUTH_DAILY_44";
            case 45: return "CA_AUTH_DAILY_45";
            case 46: return "CA_AUTH_DAILY_46";
            case 47: return "CA_AUTH_DAILY_47";
            case 48: return "CA_AUTH_DAILY_48";
            case 49: return "CA_AUTH_DAILY_49";
            case 50: return "CA_AUTH_DAILY_50";
            case 51: return "CA_AUTH_DAILY_51";
            case 52: return "CA_AUTH_DAILY_52";
            case 53: return "CA_AUTH_DAILY_53";
            case 54: return "CA_AUTH_DAILY_54";
            case 55: return "CA_AUTH_DAILY_55";
            case 56: return "CA_AUTH_DAILY_56";
            case 57: return "CA_AUTH_DAILY_57";
            case 58: return "CA_AUTH_DAILY_58";
            case 59: return "CA_AUTH_DAILY_59";
            case 60: return "CA_AUTH_DAILY_60";
            case 61: return "CA_AUTH_DAILY_61";
            case 62: return "CA_AUTH_DAILY_62";
            case 63: return "CA_AUTH_DAILY_63";
            case 64: return "CA_AUTH_DAILY_64";
            case 65: return "CA_AUTH_DAILY_65";
            case 66: return "CA_AUTH_DAILY_66";
            case 67: return "CA_AUTH_DAILY_67";
            case 68: return "CA_AUTH_DAILY_68";
            case 69: return "CA_AUTH_DAILY_69";
            case 70: return "CA_AUTH_DAILY_70";
            case 71: return "CA_AUTH_DAILY_71";
            case 72: return "CA_AUTH_DAILY_72";
            case 73: return "CA_AUTH_DAILY_73";
            case 74: return "CA_AUTH_DAILY_74";
            case 75: return "CA_AUTH_DAILY_75";
            case 76: return "CA_AUTH_DAILY_76";
            case 77: return "CA_AUTH_DAILY_77";
            case 78: return "CA_AUTH_DAILY_78";
            case 79: return "CA_AUTH_DAILY_79";
            case 80: return "CA_AUTH_DAILY_80";
            case 81: return "CA_AUTH_DAILY_81";
            case 82: return "CA_AUTH_DAILY_82";
            case 83: return "CA_AUTH_DAILY_83";
            case 84: return "CA_AUTH_DAILY_84";
            case 85: return "CA_AUTH_DAILY_85";
            case 86: return "CA_AUTH_DAILY_86";
            case 87: return "CA_AUTH_DAILY_87";
            case 88: return "CA_AUTH_DAILY_88";
            case 89: return "CA_AUTH_DAILY_89";
            case 90: return "CA_AUTH_DAILY_90";
            case 91: return "CA_AUTH_DAILY_91";
            case 92: return "CA_AUTH_DAILY_92";
            case 93: return "CA_AUTH_DAILY_93";
            case 94: return "CA_AUTH_DAILY_94";
            case 95: return "CA_AUTH_DAILY_95";
            case 96: return "CA_AUTH_DAILY_96";
            case 97: return "CA_AUTH_DAILY_97";
            case 98: return "CA_AUTH_DAILY_98";
            case 99: return "CA_AUTH_DAILY_99";
        }
        return "";
    }
    static clearscope int DailyCue(int i)
    {
        switch(i)
        {
            case 0: return CaelumGestures.G_WAVE;
            case 1: return CaelumGestures.G_TALK;
            case 2: return CaelumGestures.G_YES;
            case 3: return CaelumGestures.G_NAPE;
            case 4: return CaelumGestures.G_THINK;
            case 5: return CaelumGestures.G_LAUGH;
            case 6: return CaelumGestures.G_THINK;
            case 7: return CaelumGestures.G_YES;
            case 8: return CaelumGestures.G_THINK;
            case 9: return CaelumGestures.G_SHRUG;
            case 10: return CaelumGestures.G_NAPE;
            case 11: return CaelumGestures.G_THINK;
            case 12: return CaelumGestures.G_LAUGH;
            case 13: return CaelumGestures.G_QUIET;
            case 14: return CaelumGestures.G_WHISPER;
            case 15: return CaelumGestures.G_THINK;
            case 16: return CaelumGestures.G_NO;
            case 17: return CaelumGestures.G_WAVE;
            case 18: return CaelumGestures.G_TALK;
            case 19: return CaelumGestures.G_OFFER;
            case 20: return CaelumGestures.G_SHOCK;
            case 21: return CaelumGestures.G_SLAM;
            case 22: return CaelumGestures.G_CALM;
            case 23: return CaelumGestures.G_CROSS;
            case 24: return CaelumGestures.G_NO;
            case 25: return CaelumGestures.G_CARDS;
            case 26: return CaelumGestures.G_YES;
            case 27: return CaelumGestures.G_SLAM;
            case 28: return CaelumGestures.G_LAUGH;
            case 29: return CaelumGestures.G_WAVE;
            case 30: return CaelumGestures.G_WAVE;
            case 31: return CaelumGestures.G_WAVE;
            case 32: return CaelumGestures.G_JOY;
            case 33: return CaelumGestures.G_CLAP;
            case 34: return CaelumGestures.G_POINT;
            case 35: return CaelumGestures.G_YES;
            case 36: return CaelumGestures.G_NAPE;
            case 37: return CaelumGestures.G_LAUGH;
            case 38: return CaelumGestures.G_POINT;
            case 39: return CaelumGestures.G_TALK;
            case 40: return CaelumGestures.G_POINT;
            case 41: return CaelumGestures.G_THINK;
            case 42: return CaelumGestures.G_POINT;
            case 43: return CaelumGestures.G_YES;
            case 44: return CaelumGestures.G_THINK;
            case 45: return CaelumGestures.G_POINT;
            case 46: return CaelumGestures.G_TALK;
            case 47: return CaelumGestures.G_YES;
            case 48: return CaelumGestures.G_POINT;
            case 49: return CaelumGestures.G_LAUGH;
            case 50: return CaelumGestures.G_TALK;
            case 51: return CaelumGestures.G_POINT;
            case 52: return CaelumGestures.G_THINK;
            case 53: return CaelumGestures.G_TALK;
            case 54: return CaelumGestures.G_NAPE;
            case 55: return CaelumGestures.G_POINT;
            case 56: return CaelumGestures.G_THINK;
            case 57: return CaelumGestures.G_TALK;
            case 58: return CaelumGestures.G_TALK;
            case 59: return CaelumGestures.G_YES;
            case 60: return CaelumGestures.G_WHISPER;
            case 61: return CaelumGestures.G_TALK;
            case 62: return CaelumGestures.G_WHISPER;
            case 63: return CaelumGestures.G_CROSS;
            case 64: return CaelumGestures.G_WHISPER;
            case 65: return CaelumGestures.G_YES;
            case 66: return CaelumGestures.G_WHISPER;
            case 67: return CaelumGestures.G_NO;
            case 68: return CaelumGestures.G_THINK;
            case 69: return CaelumGestures.G_NO;
            case 70: return CaelumGestures.G_WHISPER;
            case 71: return CaelumGestures.G_YES;
            case 72: return CaelumGestures.G_WHISPER;
            case 73: return CaelumGestures.G_GRIEF;
            case 74: return CaelumGestures.G_CARDS;
            case 75: return CaelumGestures.G_TALK;
            case 76: return CaelumGestures.G_POINT;
            case 77: return CaelumGestures.G_LAUGH;
            case 78: return CaelumGestures.G_CARDS;
            case 79: return CaelumGestures.G_POINT;
            case 80: return CaelumGestures.G_THINK;
            case 81: return CaelumGestures.G_CARDS;
            case 82: return CaelumGestures.G_CARDS;
            case 83: return CaelumGestures.G_YES;
            case 84: return CaelumGestures.G_CARDS;
            case 85: return CaelumGestures.G_LAUGH;
            case 86: return CaelumGestures.G_SLAM;
            case 87: return CaelumGestures.G_CARDS;
            case 88: return CaelumGestures.G_TALK;
            case 89: return CaelumGestures.G_THINK;
            case 90: return CaelumGestures.G_CARDS;
            case 91: return CaelumGestures.G_TALK;
            case 92: return CaelumGestures.G_CARDS;
            case 93: return CaelumGestures.G_YES;
            case 94: return CaelumGestures.G_CARDS;
            case 95: return CaelumGestures.G_SHOCK;
            case 96: return CaelumGestures.G_JOY;
            case 97: return CaelumGestures.G_CLAP;
            case 98: return CaelumGestures.G_SHOCK;
            case 99: return CaelumGestures.G_CLAP;
        }
        return -1;
    }
    static clearscope int Reading(int i)
    {
        switch(i)
        {
            case 0: return 22;
            case 1: return 36;
            case 2: return 26;
            case 3: return 33;
            case 4: return 32;
            case 5: return 41;
            case 6: return 27;
            case 7: return 36;
            case 8: return 22;
            case 9: return 25;
            case 10: return 39;
            case 11: return 16;
            case 12: return 22;
            case 13: return 36;
            case 14: return 15;
            case 15: return 43;
            case 16: return 29;
            case 17: return 30;
            case 18: return 45;
            case 19: return 29;
            case 20: return 27;
            case 21: return 26;
            case 22: return 23;
            case 23: return 35;
            case 24: return 13;
            case 25: return 27;
            case 26: return 39;
            case 27: return 28;
            case 28: return 45;
            case 29: return 10;
            case 30: return 8;
            case 31: return 12;
            case 32: return 39;
            case 33: return 31;
            case 34: return 29;
            case 35: return 35;
            case 36: return 31;
            case 37: return 35;
            case 38: return 42;
            case 39: return 33;
            case 40: return 39;
            case 41: return 33;
            case 42: return 29;
            case 43: return 25;
            case 44: return 42;
            case 45: return 31;
            case 46: return 32;
            case 47: return 33;
            case 48: return 39;
            case 49: return 43;
            case 50: return 28;
            case 51: return 44;
            case 52: return 37;
            case 53: return 41;
            case 54: return 34;
            case 55: return 48;
            case 56: return 41;
            case 57: return 40;
            case 58: return 43;
            case 59: return 35;
            case 60: return 33;
            case 61: return 43;
            case 62: return 44;
            case 63: return 39;
            case 64: return 38;
            case 65: return 43;
            case 66: return 58;
            case 67: return 38;
            case 68: return 42;
            case 69: return 51;
            case 70: return 59;
            case 71: return 29;
            case 72: return 58;
            case 73: return 51;
            case 74: return 38;
            case 75: return 38;
            case 76: return 39;
            case 77: return 40;
            case 78: return 38;
            case 79: return 38;
            case 80: return 29;
            case 81: return 35;
            case 82: return 31;
            case 83: return 55;
            case 84: return 53;
            case 85: return 29;
            case 86: return 7;
            case 87: return 39;
            case 88: return 8;
            case 89: return 39;
            case 90: return 42;
            case 91: return 38;
            case 92: return 31;
            case 93: return 29;
            case 94: return 19;
            case 95: return 35;
            case 96: return 46;
            case 97: return 36;
            case 98: return 30;
            case 99: return 22;
        }
        return -1;
    }
}
