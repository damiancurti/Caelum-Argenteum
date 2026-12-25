"""Pose sheet for the private #1147 rehearsal. Distances use the player bind mesh.
Each hand cue gives a palm centre, elbow pole and palm normal in chest space.
Positive X is forward, Y is the actor's left, Z is up. Angles are in degrees.
"""
# Direct room shortcuts follow the pose sheet order.
SHORTCUTS = "1234567890hcvpmltjkugoyx"
# Existing short action, breathing cycle and town emote (42 samples x 3 tics).
SHORT, BEAT, LONG = 32, 70, 126
STRIDE = 2
SIT_FRAME = 122
HIP = (0, 0, 94)
THROAT = (0, 0, 140)
SHOULDER, ELBOW, PALM = (0, 19.4, 131), (1, 27, 108), (6, 27.7, 81)
FINGER = (6, -27.5, 80.6)
LONG_FINGER = (6, -28, 81.9)
TIP_DISTANCE = 2.6
KNUCKLE_BEND, TIP_BEND = 100, 81
INDEX_EXTENSION = 1.4
THUMB = (8, -27.5, 85)
# Shared timings, including the holds within a single gesture. Poses ending
# with rest finish there. Only the fold remains at its last key.
CLIPS = {
    "rest": ("Reposo", 0, True, [(0, "home")]),
    "cross": ("Brazos cruzados", SHORT, True, [(0,"home"),(.38,"reach"),(.72,"fold"),(1,"cross")]),
    "yes": ("Asentir", SHORT, True, []),
    "no": ("Negar", SHORT, True, []),
    "shrug": ("No sé", BEAT, True, [(0,"home"),(.22,"open"),(.38,"shrug"),(.62,"shrug"),(.8,"open"),(1,"home")]),
    "wave": ("Saludar", BEAT, True, [(0,"home"),(.16,"lift"),(.29,"waveIn"),(.42,"waveOut"),(.55,"waveIn"),(.68,"waveOut"),(.82,"lift"),(1,"home")]),
    "shock": ("Sorpresa", BEAT, False, [(0,"home"),(.18,"shock"),(.38,"shock"),(.69,"startled"),(1,"home")]),
    "think": ("Pensar", LONG, False, [(0,"home"),(.16,"ponder"),(.32,"think"),(.59,"weigh"),(.78,"think"),(.9,"ponder"),(1,"home")]),
    # Five peaks, 16 tics apart, inside the original approach and release.
    "laugh": ("Reír", LONG, False, [
        (0,"home"),(.19,"belly"),
        (32/LONG,"laugh"),(40/LONG,"chuckle"),(48/LONG,"laugh"),(56/LONG,"chuckle"),
        (64/LONG,"laugh"),(72/LONG,"chuckle"),(80/LONG,"laugh"),(88/LONG,"chuckle"),
        (96/LONG,"laugh"),(.83,"belly"),(1,"home"),
    ]),
    "grief": ("Desesperación", LONG, False, [(0,"home"),(.13,"temples"),(.28,"grief"),(.43,"right"),(.61,"left"),(.74,"grief"),(.88,"temples"),(1,"home")]),
    "angry": ("Enojo", BEAT, True, [(0,"home"),(.23,"wind"),(.36,"fist"),(.57,"fist"),(.77,"wind"),(1,"home")]),
    "talk": ("Conversar", LONG, True, [(0,"home"),(.15,"speak"),(.32,"explain"),(.47,"speak"),(.65,"insist"),(.8,"explain"),(1,"home")]),
    "cards": ("Ordenar naipes", LONG, False, [(0,"home"),(.18,"deal"),(.32,"spread"),(.49,"draw"),(.66,"transfer"),(.78,"spread"),(.9,"deal"),(1,"home")]),
    "whisper": ("Susurrar", BEAT, False, [(0,"home"),(.22,"hush"),(.42,"whisper"),(.61,"secret"),(.78,"hush"),(1,"home")]),
    "point": ("Señalar", BEAT, True, [(0,"home"),(.2,"aim"),(.37,"point"),(.7,"point"),(.86,"aim"),(1,"home")]),
    "offer": ("Ofrecer la mano", LONG, True, [(0,"home"),(.15,"invite"),(.29,"offer"),(.7,"offer"),(.86,"invite"),(1,"home")]),
    "quiet": ("Pedir silencio", BEAT, False, [(0,"home"),(.21,"raise"),(.39,"quiet"),(.7,"quiet"),(.84,"raise"),(1,"home")]),
    "calm": ("Calmar", LONG, True, [(0,"home"),(.14,"ease"),(.28,"calm"),(.46,"lower"),(.61,"calm"),(.8,"lower"),(1,"home")]),
    "nape": ("Frotarse la nuca", LONG, False, [(0,"home"),(.15,"reachUp"),(.28,"ear"),(.4,"nape"),(.5,"rub"),(.61,"nape"),(.71,"rub"),(.8,"ear"),(.91,"reachUp"),(1,"home")]),
    "cough": ("Toser", BEAT, False, [(0,"home"),(.16,"catch"),(.28,"cover"),(.37,"cough"),(.48,"cover"),(.57,"cough"),(.7,"cover"),(.84,"catch"),(1,"home")]),
    "sneeze": ("Estornudar", LONG, False, [(0,"home"),(.17,"breath"),(.29,"inhale"),(.39,"shield"),(.47,"sneeze"),(.54,"sneeze"),(.68,"shield"),(.81,"breath"),(1,"home")]),
    "slam": ("Golpear la mesa", BEAT, False, [
        (0,"home"),(.22,"wind"),(.39,"strikeUp"),(.50,"impact"),(.56,"bounce"),
        (.66,"impact"),(.78,"release"),(1,"home")]),
    "kiss": ("Lanzar un beso", BEAT, False, [
        (0,"home"),(.18,"nearLips"),(.33,"kiss"),(.46,"kiss"),(.69,"blow"),
        (.78,"float"),(1,"home")]),
    "joy": ("Festejar", BEAT, False, [
        (0,"home"),(.2,"gather"),(.41,"cheer"),(.56,"cheer"),(.7,"bounceUp"),
        (.83,"gather"),(1,"home")]),
    "clap": ("Aplaudir", BEAT, False, [
        (0,"home"),(6/35,"apart"),(10/35,"meet"),(14/35,"apart"),
        (17/35,"meet"),(21/35,"apart"),(24/35,"meet"),(28/35,"apart"),(1,"home")]),
}
# Indices into (pitch, yaw). Both head tracks start and finish neutral.
HEAD = [(0,0),(6,0),(13,0),(20,0),(27,0),(-6,0),(-12,0)] + [(0,a) for a in (9,18,27,36,-9,-18,-27,-36)]
NOD = [0,5,6,5,0,1,2,3,4,4,3,2,1,0,5,5,0]
SHAKE = [0,7,8,9,10,9,8,7,0,11,12,13,14,13,12,11,0]
# Hand names are local to either side. The rig mirrors these across Y.
FRONT, IN, UP, DOWN = (1,0,0), (0,-1,0), (0,0,1), (0,0,-1)
LOW, OUT, HIGH = (0,1,-1), (.7,1,-.5), (1,.15,-.4)
HANDS = {
    "lap": ((30,16,99),(.1,1,-1),DOWN),
    "reach": ((32,19,100),LOW,IN),
    "under": ((20,-8,114),OUT,(-1,0,.4)),
    "over": ((22,-14,126),OUT,(-1,0,.1)),
    "across": ((32,2,137),OUT,(-1,0,0)),
    "open": ((30,35,107),LOW,UP),
    "up": ((31,42,123),LOW,UP),
    "lift": ((32,33,119),OUT,FRONT),
    "waveIn": ((20,24,159),OUT,FRONT),
    "waveOut": ((16,47,156),OUT,FRONT),
    "guard": ((35,31,136),LOW,FRONT),
    "start": ((34,28,118),LOW,FRONT),
    "prop": ((22,-15,118),OUT,UP),
    "near": ((32,12,130),OUT,IN),
    "chin": ((11,3,141),HIGH,(-.7,-1,.5)),
    "stomach": ((20,-1,107),(.4,1,-.9),(-1,0,0)),
    "temple": ((29,24,146),OUT,IN),
    "crown": ((13,12,160),HIGH,(0,-1,-.4)),
    "nearEar": ((7,16,159),HIGH,(0,-1,-.4)),
    "farEar": ((15,5,161),HIGH,(0,-1,-.4)),
    "wind": ((24,20,121),LOW,UP),
    "fist": ((48,12,142),LOW,UP),
    "offer": ((39,25,121),LOW,UP),
    "wait": ((25,12,111),LOW,IN),
    "present": ((30,16,132),LOW,IN),
    "deck": ((30,7,107),LOW,IN),
    "fan": ((31,10,119),LOW,IN),
    "edge": ((33,3,124),LOW,IN),
    "take": ((37,16,132),LOW,IN),
    "place": ((29,4,121),LOW,IN),
    "hush": ((30,17,137),HIGH,IN),
    "whisper": ((14,3,149),HIGH,(-.7,-1,0)),
    "secret": ((14,3,148),HIGH,(-.7,-1,0)),
    "aim": ((32,30,124),LOW,DOWN),
    "point": ((42,46,143),LOW,DOWN),
    "invite": ((31,23,104),LOW,IN),
    "handshake": ((46,16,112),LOW,IN),
    "raise": ((29,11,134),HIGH,IN),
    "quiet": ((12,-6,142.6),HIGH,(-1,-.3,0)),
    "ease": ((27,32,114),LOW,DOWN),
    "calm": ((34,29,137),LOW,FRONT),
    "lower": ((37,30,124),LOW,FRONT),
    "ear": ((5,25,159),(1,1,0),IN),
    "nape": ((-6,6,147),(.4,1,.1),FRONT),
    "rub": ((-7,4,141),(.4,1,.25),FRONT),
    "catch": ((30,13,128),HIGH,IN),
    "cover": ((15,0,149.5),HIGH,IN),
    "cough": ((16,0,146.5),HIGH,IN),
    "breath": ((26,23,111),LOW,IN),
    "inhale": ((30,5,132),OUT,(-1,0,0)),
    # The elbow pole brings the inside of the sleeve across the mouth.
    "shield": ((11,-18,137),(17,-13,10),(-1,0,-.3)),
    "sneeze": ((11,-18,134),(19,-13,8),(-1,0,-.3)),
    "strikeUp": ((29,17,151),HIGH,IN),
    "impact": ((43,16,123),LOW,IN),
    "bounce": ((42,16,127),LOW,IN),
    "release": ((36,18,126),LOW,IN),
    "nearLips": ((25,13,126),HIGH,IN),
    "kiss": ((15,4,145),HIGH,(-1,0,0)),
    "blow": ((43,8,140),LOW,UP),
    "float": ((46,13,133),LOW,UP),
    "gather": ((25,26,132),LOW,IN),
    "cheer": ((12,37,179),OUT,(-.8,-1,0)),
    "bounceUp": ((17,36,166),OUT,(-.8,-1,0)),
    "apart": ((35,18,130),LOW,IN),
    "meet": ((35,-2.25,130),LOW,IN),
}
# Finger direction for gestures with a pronounced wrist bend.
FINGERS = {
    "apart": (.81,0,.58), "meet": (.81,0,.58),
    "quiet": (0,.08,1), "lower": (.55,0,.84), "calm": (.12,0,1),
    "handshake": (1,.1,.03), "point": (.56,-.8,.19),
}
WRIST = (5,28,87)
# Extra reach for snouts, beaks and projecting goblin profiles.
MUZZLE = {"chin":(16,3,143), "whisper":(19,4,151), "secret":(19,4,150), "quiet":(18,-6,146.5),
          "cover":(22,0,153), "cough":(23,0,149), "shield":(11,-14,138), "sneeze":(11,-13,135), "kiss":(22,4,149)}
# Right, left, head roll/pitch/yaw, torso pitch, shoulder lift, right grip, free index, left grip.
POSES = {
    "home": ("",""),
    "reach": ("reach","reach"), "fold": ("across","under"), "cross": ("over","under"),
    "open": ("open","open"), "shrug": ("up","up",(),0,6),
    "lift": ("lift",""), "waveIn": ("waveIn",""), "waveOut": ("waveOut",""),
    "shock": ("guard","guard",(0,-14,0),-15,4), "startled": ("start","start",(0,4,0),-6),
    "ponder": ("near","reach",(0,6,0),3), "think": ("chin","prop",(14,6,-6),5),
    "weigh": ("chin","prop",(18,1,5),4),
    "belly": ("stomach","",(0,5,0),4), "laugh": ("stomach","",(-4,-28,0),-10,3),
    "chuckle": ("stomach","",(3,-13,0),-3),
    "temples": ("temple","temple",(0,13,0),5),
    "grief": ("crown","crown",(0,28,0),13),
    "left": ("farEar","nearEar",(-5,27,20),15), "right": ("nearEar","farEar",(5,27,-20),15),
    "wind": ("wind","",(),-3,0,1), "fist": ("fist","",(),7,2,1),
    "speak": ("offer","wait"), "explain": ("wait","offer"), "insist": ("present","present",(),5),
    "deal": ("deck","deck",(0,15,0),3), "spread": ("edge","fan",(0,22,7),5),
    "draw": ("take","fan",(0,12,-14),3), "transfer": ("place","fan",(0,17,3),5),
    "hush": ("hush","",(0,4,5),6), "whisper": ("whisper","",(-6,2,6),13),
    "secret": ("secret","",(-8,6,6),16),
    "aim": ("aim","",(),0,0,.7,1), "point": ("point","",(),2,1,1,1),
    "invite": ("invite",""), "offer": ("handshake","",(),4),
    "raise": ("raise","",(0,4,0),2,0,.8,1), "quiet": ("quiet","",(0,3,0),5,0,1,1),
    "ease": ("ease","ease"), "calm": ("calm","calm",(),-2), "lower": ("lower","lower",(),2),
    "reachUp": ("lift","",(0,4,0)), "ear": ("ear","",(-5,10,2),3),
    "nape": ("nape","",(-10,20,11),5,2), "rub": ("rub","",(-8,14,15),4,1),
    "catch": ("catch","",(0,2,0),2,1,.7),
    "cover": ("cover","",(-2,8,-4),5,2,1), "cough": ("cough","",(-2,19,-5),15,3,1),
    "breath": ("breath","",(0,1,0),0,1), "inhale": ("inhale","",(0,-17,-5),-7,4),
    "shield": ("shield","",(-6,18,-27),5,4), "sneeze": ("sneeze","",(-8,26,-31),23,5),
    "strikeUp": ("strikeUp","",(-3,-4,3),-4,3,1),
    "impact": ("impact","",(2,12,-5),4,0,1),
    "bounce": ("bounce","",(1,10,-4),3,0,1),
    "release": ("release","",(0,4,0),2,0,.5),
    "nearLips": ("nearLips","",(0,5,0),2),
    "kiss": ("kiss","",(-5,5,-5),5),
    "blow": ("blow","",(-4,-5,0),8),
    "float": ("float","",(0,-4,0),4),
    "gather": ("gather","gather",(0,4,0),3,1,1,0,1),
    "cheer": ("cheer","cheer",(0,-13,0),-4,6,1,0,1),
    "bounceUp": ("bounceUp","bounceUp",(0,-7,0),-2,4,1,0,1),
    "apart": ("apart","apart",(0,-3,0),-1),
    "meet": ("meet","meet",(0,2,0),1),
}
# Lens distances, standing camera heights and seated adjustment in map units.
DISTANCES = (89, 57, 39)
CENTERS = (28, 41, 47)
RISE = 11
# Seated review stool, expressed as centre / dimensions.
STOOL = [((2,0,43),(40,47,5)), ((2,0,39),(35,42,4))]
for side in (-1,1):
    for end in (-1,1):
        STOOL.append(((2+end*15,side*18,19),(4,4,38)))
    STOOL.append(((2,side*18,13),(31,2,3)))
    STOOL.append(((2+side*15,0,15),(2,37,3)))
# Rehearsal counter, aligned with the 34.1 MU dining top at player scale.
COUNTER = [((55,0,81),(46,90,5))] + [((x,y,39.25),(4,4,78.5)) for x in (36,74) for y in (-40,40)]
CARD_FACES = ("swords_01", "cups_05", "clubs_03")
FAMILIES = ("Humano", "Caelith", "Duende", "Lobo", "Oso", "Puma", "Jaguar")
CAST = ("Argento", "Caella", "Rulo", "Ronnie", "Palomo")
