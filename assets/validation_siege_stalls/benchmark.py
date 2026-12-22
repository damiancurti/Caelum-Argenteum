"""Replay one fixed native checkpoint per isolated switch. Diagnostic overlays only."""

import argparse, json, os, re, shutil, sys, time, zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [
    str(ROOT / "assets/validation_siege_capacity"),
    str(ROOT / "assets/validation_siege_queries"),
]
from prepare import native as n, CONFIG
from switches import instrument

game = ROOT / "build/release-verified-5.18.69/caelum_argenteum.ipk3"
layer = ROOT / "build/layer1037"
experiments = json.loads(
    (ROOT / "assets/validation_siege_queries/experiments.json").read_bytes()
)
experiments.update(
    {"lights": {"commands": "gl_lights false"}, "demonlight": {}, "demonmesh": {}}
)
experiments.update(
    dict(hide_army={}, hide_rest={}, shadows={"commands": "r_actorspriteshadow 0"})
)
for mode, filename, owner, method, value in [
    ("npc_exposure", "CaelumContaminationNPC", "CaelumContaminationNPC", "Step", ""),
    ("npc_transfer", "CaelumContaminationNPC", "CaelumContaminationNPC", "Advance", ""),
    (
        "npc_surface",
        "CaelumContaminationSurface",
        "CaelumContaminationSurfaceContact",
        "NPCContact",
        "",
    ),
    (
        "thermal_balance",
        "CaelumThermalService",
        "CaelumThermalService",
        "Integrate",
        "0",
    ),
    (
        "thermal_sample",
        "CaelumThermalEnvironment",
        "CaelumThermalEnvironment",
        "Sample",
        "false",
    ),
]:
    experiments[mode] = dict(
        methods=[["caelum/survival/" + filename + ".zs", owner, method, value]]
    )
for preset in ("ca_view_fast", "ca_view_balanced", "ca_view_quality"):
    experiments[preset] = {"commands": preset}

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("label")
parser.add_argument("count", type=int, choices=[40, 190, 500, 1590])
parser.add_argument(
    "tests",
    nargs="+",
    choices=[
        "npc_exposure",
        "npc_transfer",
        "npc_surface",
        "thermal_balance",
        "thermal_sample",
        "skip_group_list",
        "skip_local_list",
        "skip_sight",
        "skip_group_members",
        "body_tick",
        "collision_callbacks",
        "communication",
        "contamination_contacts",
        "contamination_objects",
        "control",
        "demonlight",
        "demonmesh",
        "event_worldclockticker",
        "flats",
        "hide_army",
        "hide_rest",
        "lane_queries",
        "lights",
        "ca_view_fast",
        "ca_view_balanced",
        "ca_view_quality",
        "models",
        "navigation_queue",
        "orders",
        "perception",
        "population",
        "shadows",
        "siege_ai",
        "siege_walk",
        "thermal",
        "thermal_motion",
        "things",
        "tick_cannon",
        "tick_mandinga",
        "tick_portdefender",
        "tick_portsiege",
        "walls",
        "wardrobe",
    ],
)
parser.add_argument("--screenshot", action="store_true")
parser.add_argument(
    "--save", action="store_true", help="Save the last replay after the measurement"
)
parser.add_argument("--profile", action="store_true")
parser.add_argument(
    "--frames", choices=("original", "status", "breath", "both"), default="original"
)
parser.add_argument("--timers", action="store_true")
parser.add_argument("--thermal-profile", action="store_true")
parser.add_argument(
    "--time-only",
    action="store_true",
    help="Omit candidate counters to limit observer overhead",
)
parser.add_argument(
    "--skin", choices=("original", "stored", "fast"), default="original"
)
parser.add_argument("--game", type=Path, default=game)
parser.add_argument("--layer", type=Path, default=layer)
parser.add_argument(
    "--base",
    type=Path,
    help="Checkpoint directory containing bootstrap.pk3 and mature.zds",
)
parser.add_argument("--late", type=Path, default=ROOT / "build/initial1040b/late.zds")
parser.add_argument("--out", type=Path, default=ROOT / "build/profiles1040")
parser.add_argument(
    "--troop-detail",
    action="store_true",
    help="Use the #1042 diagnostic mesh and sprite tiers",
)
parser.add_argument("--front", action="store_true", help="Use the horizontal gate view")
parser.add_argument(
    "--formation", action="store_true", help="Fix the camera among deployed guards"
)
parser.add_argument(
    "--check-groups", action="store_true", help="Run post-window #1042 invariant checks"
)
parser.add_argument(
    "--restore",
    choices=["march", "contact", "structure", "perception"],
    help="Isolate one #1042 change",
)
parser.add_argument(
    "--reference", type=Path, help="5.18.71 IPK3 used to restore one subsystem"
)
parser.add_argument(
    "--classify-only",
    action="store_true",
    help="Compute #1042 tiers without switching models",
)
args = parser.parse_args()
if args.classify_only and not args.troop_detail:
    parser.error("Use --classify-only with --troop-detail")
if args.restore and (not args.reference or args.check_groups or args.save):
    parser.error("Supply --reference for an isolated restore without checks or saving")
if args.formation and args.front:
    parser.error("Choose one camera")
if (args.front or args.formation or args.troop_detail or args.check_groups) and (
    args.count < 500 or args.save
):
    parser.error("Use a dense control, without saving a prototype")
layer = args.layer.resolve()
if not re.fullmatch("[a-zA-Z0-9_-]+", args.label):
    parser.error("Choose a safe label")
if args.thermal_profile:
    args.time_only = True
if args.time_only:
    args.timers = True
if sum((args.profile, args.timers, args.screenshot)) > 1:
    parser.error("Select one diagnostic at a time")
if args.timers and args.tests != ["control"]:
    parser.error("Use timings on a single control")
if len(set(args.tests) - {"control"}) != sum(t != "control" for t in args.tests):
    parser.error("Only controls can repeat")
game = args.game.resolve()
tests = args.tests
count = args.count
street = count == 40
folder = args.out.resolve() / args.label
folder.mkdir(parents=True, exist_ok=False)
base = (
    args.base.resolve()
    if args.base
    else ROOT
    / "build"
    / ("checkpoints1040" if count in (500, 1590) else "checkpoints1037")
    / str(count)
)
source = args.late if street else base / "mature.zds"
shutil.copyfile(source, folder / "in.zds")
start = 4770 if street else 3830
end = 4888 if street else 3990
wait = 205 if street else 262
if n.active_engines():
    raise RuntimeError("Busy renderer")
scripts = {}
with zipfile.ZipFile(game) as z:
    names = {p.lower(): p for p in z.namelist()}

    def read(p):
        return z.read(names[p.lower()]).decode("utf8").replace("\r\n", "\n")

    if args.restore:
        sys.path.insert(0, str(ROOT / "assets/validation_siege_groups"))
        from restore import restore

        restore(args.restore, args.reference, read, scripts)
    for idx, mode in enumerate(tests, 1):
        if mode.startswith("skip_"):
            path = "caelum/actors/CaelumVisualPerception.zs"
            old = scripts.get(path) or read(path)
            # Evaluate the diagnostic switch once before the loop, never per neighbor.
            anchor = {
                "skip_group_list": "for(int i=0;i<group.Candidates.Size();i++)",
                "skip_group_members": "for(int i=0;i<group.Members.Size();i++)",
                "skip_local_list": "while(local.Next())",
                "skip_sight": "return observer.CheckSight(candidate),false;",
            }[mode]
            if old.count(anchor) != 1:
                raise ValueError(anchor)
            when = f"(level.time>={start - 15} && Probe1040.Off({idx}))"
            prefix = (
                f"if{when}return false,false; "
                if mode == "skip_sight"
                else f"if(!{when}) "
            )
            scripts[path] = old.replace(anchor, prefix + anchor)
            continue
        spec = experiments[mode]
        if mode in ("demonmesh", "demonlight"):
            path = "caelum/actors/CaelumDemonBreath.zs"
            old = scripts.get(path) or read(path)
            needle = (
                "flame.Alpha=0.70;"
                if mode == "demonmesh"
                else "CaelumElementalVFX.Light(self,0,!CaelumElementalVFX.Dense() || Segment==0);"
            )
            if old.count(needle) != 1:
                raise ValueError(needle)
            when = f"(level.time>={start - 15} && Probe1040.Off({idx}))"
            scripts[path] = old.replace(
                needle,
                needle + "if" + when + "flame.bInvisible=true;"
                if mode == "demonmesh"
                else "if(!" + when + ")" + needle,
            )
        for path, owner, method, value, *supercall in spec.get("methods", []):
            old = scripts.get(path) or read(path)
            statement = (
                f"if(level.time>={start - 15} && Probe1040.Off({idx})){{"
                + (supercall[0] if supercall else "")
                + " return "
                + value
                + ";}"
            )
            scripts[path] = instrument(old, owner, method, statement)
    pop = "caelum/actors/CaelumPopulationState.zs"
    marker = "int Revision, LivingCombatants;"
    scripts[pop] = (scripts.get(pop) or read(pop)).replace(
        marker,
        marker
        + """
    transient int Diagnostic1040;
    static clearscope bool Off(int index)
    {
        let owner=CaelumMassAIScheduler(EventHandler.Find("CaelumMassAIScheduler"));
        return owner!=null && owner.Population!=null && owner.Population.Diagnostic1040==index;
    }""",
    )
    if args.troop_detail:
        sys.path.insert(0, str(ROOT / "assets/validation_siege_groups"))
        from detail import tier_script, write_tiers

        body = "caelum/actors/CaelumCombatActor.zs"
        scripts[body] = tier_script(scripts.get(body) or read(body))
        if args.classify_only:
            needle = "        TrialTier=tier;"
            if scripts[body].count(needle) != 1:
                raise ValueError("Tier assignment anchor moved")
            scripts[body] = scripts[body].replace(needle, needle + "\n        return;")
    if args.timers:
        from timers1040 import SCOPES, instrument_all

        if args.troop_detail and args.time_only and not args.thermal_profile:
            SCOPES.append(("actors/CaelumCombatActor", "UpdateTier"))

        report = instrument_all(
            scripts, read, start, end, folder, not args.time_only, args.thermal_profile
        )
    with n.FixtureArchive(folder / "diag.pk3", "w") as overlay:
        attackers = round((count - 1) * 0.625)
        if count != 1590:
            n.write_admissions(read, overlay, attackers, count - 1 - attackers)
        for p, s in scripts.items():
            overlay.writestr(p, s.replace("Probe1040.Off", "CaelumPopulationState.Off"))
        for pack in ("status", "breath"):
            if args.frames not in (pack, "both"):
                continue
            art = ROOT / "src/graphics/caelum/vfx"
            binding = art / (
                "elemental.textures" if pack == "status" else "breath.textures"
            )
            for p in [binding, *sorted((art / (pack + "_frames")).glob("*.png"))]:
                overlay.writestr(p.relative_to(ROOT / "src").as_posix(), p.read_bytes())
        if args.skin != "original":
            sys.path.insert(0, str(ROOT / "assets/generators"))
            from register_elemental_vfx import cropped_png, rgba, SOURCE

            width, height, rows = rgba(SOURCE / "breath.png")
            skin, _ = cropped_png(
                rows, 0, 0, width, height, compression=0 if args.skin == "stored" else 1
            )
            overlay.writestr("models/caelum/projectiles/breath.png", skin)
        original = (ROOT / "assets/validation_troop_performance/views.zs").read_text()
        mark = original[
            original.index("    void Mark(") : original.index(
                "    override void WorldLoaded"
            )
        ]
        mark = mark.replace("T985 ", "M40 ")
        sourcecode = (
            original[: original.index("class Troop985Probe")]
            + """
class Probe1040 : StaticEventHandler
{
    Troop985Camera View;
    int Mode;
    override void NetworkProcess(ConsoleEvent e)
    {
        if(e.Name=='case1040'){Mode=e.Args[0];CaelumPopulationState.Get().Diagnostic1040=Mode;Console.Printf("CASE40 %d %d",Mode,level.time);}
    }
    override void WorldLoaded(WorldEvent e){Mode=0;View=null;}
    override void WorldTick()
    {
        if(View==null)
        {
            let u=players[0].mo;
            View=Troop985Camera(Actor.Spawn("Troop985Camera",u.Pos,NO_REPLACE));
            View.SetOrigin(VIEWPOS,false);
            View.Angle=VIEWYAW;View.Pitch=VIEWPITCH;
            players[0].camera=View;
        }
        if(level.time==START_TIC)Mark(Mode,true);
        if(level.time==END_TIC)Mark(Mode,false);
    }
"""
            + mark
            + "}\n"
        )
        sourcecode = (
            sourcecode.replace(
                "VIEWPOS", "(-4365.25,-13888.61,41)" if street else "(-4352,-14016,41)"
            )
            .replace("VIEWYAW", "180" if street else "270")
            .replace("VIEWPITCH", "0" if street or args.front else "89")
            .replace("START_TIC", str(start))
            .replace("END_TIC", str(end))
        )
        for i, mode in enumerate(tests, 1):
            if mode not in ("hide_army", "hide_rest"):
                continue
            test = "isTroop" if mode == "hide_army" else "!isTroop"
            hide = f"""
        if(level.time=={start - 15} && Mode=={i})
        {{
            int hidden=0;
            let world=ThinkerIterator.Create('Actor');
            Actor item;
            while((item=Actor(world.Next()))!=null)
            {{
                if(item==View || item.player!=null || item.bInvisible)continue;
                bool isTroop=item is 'CaelumCombatActor';
                if({test}){{item.bInvisible=true;hidden++;}}
            }}
            Console.Printf("HIDDEN40 %d %d",Mode,hidden);
        }}
"""
            sourcecode = sourcecode.replace("if(View==null)", hide + "if(View==null)")
        if args.timers:
            sourcecode = sourcecode.replace("if(View==null)", report + "if(View==null)")
        if args.formation:
            camera = original[
                original.index("    private Actor Chosen;") : original.index(
                    "    void Mark("
                )
            ]
            sourcecode = sourcecode.replace("    int Mode;", camera + "    int Mode;")
            sourcecode = sourcecode.replace(
                "Mode=0;View=null;", "Mode=0;View=null;Chosen=null;"
            )
            sourcecode = sourcecode.replace("players[0].camera=View;", "PlaceView(2);")
        if args.check_groups:
            checks = (ROOT / "assets/validation_siege_groups/checks.zs").read_text(
                encoding="utf8"
            )
            sourcecode = sourcecode[:-2] + checks + "}\n"
            sourcecode = sourcecode.replace(
                "if(View==null)",
                f"if(level.time=={end + 1})CheckGroups();\n        if(View==null)",
            )
        if args.front or args.formation:
            # Count potential attackers at the two markers only. The original
            # visible field covers nearby defenders, even when facing the army.
            sourcecode = sourcecode.replace(
                "int a = 0,", "int attackersInSight = 0; int a = 0,"
            )
            sourcecode = sourcecode.replace(
                "a++; sx",
                """
                vector2 v = e.Body.Pos.XY - View.Pos.XY;
                if ((v.X*Cos(View.Angle)+v.Y*Sin(View.Angle))>v.Length()*Cos(45)
                    && View.CheckSight(e.Body,SF_IGNOREVISIBILITY))attackersInSight++;
                a++; sx""",
            ).replace(
                'Console.Printf("M40 ',
                'Console.Printf("SIGHT42 %d",attackersInSight);Console.Printf("M40 ',
            )
        if args.troop_detail:
            sourcecode = write_tiers(overlay, z) + sourcecode
            sourcecode = (
                sourcecode.replace("int a = 0,", "int tiers[5]; int a = 0,")
                .replace("a++; sx", "tiers[e.Body.TrialTier]++; a++; sx")
                .replace("d++; sx", "tiers[body.TrialTier]++; d++; sx")
                .replace(
                    'Console.Printf("M40 ',
                    'Console.Printf("TIERS42 %d %d %d %d %d",tiers[0],tiers[1],tiers[2],tiers[3],tiers[4]);Console.Printf("M40 ',
                )
            )
        overlay.writestr("ZSCRIPT", 'version "4.14.2"\n' + sourcecode)
        overlay.writestr("MAPINFO", 'gameinfo { AddEventHandlers="Probe1040" }')
commands = []
for i, mode in enumerate(tests, 1):
    if i > 1:
        commands += ["load in.zds"]
    commands += ["wait 12"]
    cmd = experiments.get(mode, {}).get("commands", "")
    commands += [f"netevent case1040 {i}"]
    if cmd:
        commands += [cmd]
    ticks = wait - 12
    if args.screenshot:
        commands += ["wait 137", f"screenshot sample{i}.png", f"wait {ticks - 137}"]
    elif args.profile:
        commands += (
            ["wait 135"]
            + ["profilethinkers -t", "wait 4"] * 12
            + [f"wait {ticks - 183}"]
        )
    else:
        commands += [f"wait {ticks}"]
    if cmd:
        commands += [
            "r_actorspriteshadow 1"
            if mode == "shadows"
            else "ca_view_balanced" if mode.startswith("ca_view_") else cmd.replace("false", "true"),
            "wait 3",
        ]
if args.save:
    commands += ["save advanced", "wait 15"]
commands += ["quit"]
(folder / "run.cfg").write_text("; ".join(commands) + "\n")
(folder / "native.ini").write_text(CONFIG)
log = folder / "engine.log"
os.environ.update(
    VK_LAYER_PATH=str(layer),
    VK_INSTANCE_LAYERS="VK_LAYER_CA_presentation",
    CA_PRESENT_TRACE=str(folder / "presentation.csv"),
)
cmd = [
    str(n.ENGINE),
    "-iwad",
    str(game),
    "-file",
    str(base / "bootstrap.pk3"),
    str(folder / "diag.pk3"),
    "-noautoload",
    "-nomouse",
    "-rngseed",
    "428",
    "-window",
    "-width",
    "1280",
    "-height",
    "720",
    "-config",
    str(folder / "native.ini"),
    "-savedir",
    str(folder),
    "-shotdir",
    str(folder),
    "+logfile",
    str(log),
    "-loadgame",
    "in.zds",
    "+exec",
    str(folder / "run.cfg"),
]
markers = []
n.keep_display_on()
try:
    with ThreadPoolExecutor(max_workers=1) as pool:
        f = pool.submit(
            n.run_private, cmd, folder, log, time.monotonic() + 120 + 40 * len(tests)
        )
        size = 0
        while not f.done():
            if log.exists() and log.stat().st_size != size:
                size = log.stat().st_size
                lines = [
                    x
                    for x in log.read_text(errors="replace").splitlines()
                    if x.startswith("M40 ") and len(x.split()) == 19
                ]
                for line in lines[len(markers) :]:
                    print(line, flush=True)
                    markers.append([time.perf_counter() * 1000, line])
            time.sleep(0.004)
        rc = f.result()
finally:
    n.release_display()
(folder / "record.json").write_text(
    json.dumps(
        dict(
            tests=tests,
            count=count,
            markers=markers,
            frames=args.frames,
            skin=args.skin,
            timers=args.timers,
            profile=args.profile,
            front=args.front,
            troop_detail=args.troop_detail,
            classify_only=args.classify_only,
            formation=args.formation,
            restore=args.restore,
        ),
        indent=2,
    )
)
if rc or len(markers) != 2 * len(tests):
    raise RuntimeError(log.read_text(errors="replace")[-520:])
if args.check_groups and log.read_text(errors="replace").count("CHECK42 PASS") != len(
    tests
):
    raise RuntimeError(log.read_text(errors="replace")[-800:])
if args.save and not (folder / "advanced.zds").is_file():
    raise RuntimeError("No final save")
print("Complete", folder.name)
