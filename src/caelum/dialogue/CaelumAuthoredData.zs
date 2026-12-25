// Generado desde dialogues/branches.json por build_dialogue_index.py.
class CaelumAuthoredData : Object
{
    const DailyGroups = 20;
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
        }
        return -1;
    }
}
