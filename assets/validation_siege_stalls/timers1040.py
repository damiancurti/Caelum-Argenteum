"""Inclusive timing and candidate counts for native diagnostic sessions."""

import re

SCOPES = [
    ("actors/CaelumPopulationState", "Refresh"),
    ("actors/CaelumCombatActor", "Tick"),
    ("actors/CaelumCombatActor", "ThermalTryMove"),
    ("actors/CaelumCombatActor", "CollidedWith"),
    ("actors/CaelumCombatActor", "UpdateCombatHealthEffects"),
    ("actors/CaelumFolkloreCharacters", "Tick", "CaelumMandinga"),
    ("world/CaelumPortDefender", "Tick"),
    ("world/CaelumPortDefender", "AdvanceDeployment"),
    ("world/CaelumPortSiege", "Tick"),
    ("world/CaelumPortSiege", "Pulse"),
    ("world/CaelumPortSiege", "WalkTo"),
    ("actors/CaelumVisualPerception", "Acquire"),
    ("actors/CaelumVisualPerception", "Candidate"),
    ("actors/CaelumVisualPerception", "SampleSight"),
    ("actors/CaelumCommunication", "Pulse"),
    ("actors/CaelumCommunication", "Refresh", "CaelumCommandCandidates"),
    ("survival/CaelumThermalRuntime", "NPCStep"),
    ("survival/CaelumContaminationObject", "Tick"),
    ("survival/CaelumContaminationContact", "Tick"),
    ("world/CaelumWorldClock", "AdvanceOnMap"),
    ("world/CaelumWorldClock", "WorldTick", "CaelumWorldClockTicker"),
    ("world/CaelumPortDefender", "AssignHome"),
]
COUNTERS = [
    (
        "actors/CaelumPopulationState",
        "while((body=CaelumCombatActor(it.Next()))!=null)",
        "Census bodies",
    ),
    ("actors/CaelumVisualPerception", "while(local.Next())", "Local visual candidates"),
    (
        "actors/CaelumVisualPerception",
        "for(int i=0;i<group.Candidates.Size();i++)",
        "Group visual candidates",
    ),
    ("actors/CaelumCommunication", "while(local.Next())", "Group and shout neighbors"),
    (
        "survival/CaelumContaminationContact",
        "while(nearby.Next())",
        "Contamination neighbors",
    ),
    (
        "actors/CaelumVisualPerception",
        "for(int i=0;i<localPopulation.UnlinkedGuards.Size();i++)",
        "Off-blockmap guard visits",
    ),
]


THERMAL = [
    ("survival/CaelumThermalRuntime", "NPCStep"),
    ("survival/CaelumThermalEnvironment", "Sample"),
    ("survival/CaelumThermalService", "Advance"),
    ("survival/CaelumThermalService", "Integrate"),
    ("survival/CaelumThermalBody", "Refresh"),
    ("survival/CaelumContaminationNPC", "Step"),
    ("survival/CaelumContaminationNPC", "Advance"),
    (
        "survival/CaelumContaminationSurface",
        "NPCContact",
        "CaelumContaminationSurfaceContact",
    ),
    ("survival/CaelumContaminationContact", "Observe", "CaelumContaminationContacts"),
    ("survival/CaelumContaminationObject", "Tick"),
    ("survival/CaelumContaminationContact", "Tick"),
]


def instrument_all(scripts, read, start, end, folder, counters=True, thermal=False):
    labels = []
    for idx, (file, method, *kind) in enumerate(THERMAL if thermal else SCOPES):
        path = "caelum/" + file + ".zs"
        owner = kind[0] if kind else file.split("/")[-1]
        labels.append(owner + "." + method)
        source = scripts.get(path) or read(path)
        lo = re.search(r"(?mi)^\s*class\s+" + owner + r"\b", source).end()
        m = re.search(r"(?mi)^\s*class\s+", source[lo:])
        block = source[lo : lo + m.start()] if m else source[lo:]
        sig = re.search(
            r"(?m)^( +)((?:(?:override|static|virtual|play) +)*)(\w+(?:,\w+)?) +"
            + method
            + r"\(([^)]*)\)\s*\{",
            block,
        )
        if not sig:
            raise ValueError(labels[-1])
        indent, mod, returns, params = sig.groups()
        args = ",".join(
            p.split("=")[0].split()[-1] for p in params.split(",") if p.strip()
        )
        helper = "Timed1040" + method
        call = helper + "(" + args + ")"
        head, tail = "", ""
        if returns == "bool,bool":
            head, tail = "bool aa,bb;[aa,bb]=", "return aa,bb;"
        elif returns != "void":
            head, tail = returns + " q1040=", "return q1040;"
        keep = "static " if "static" in mod else ""
        code = (
            sig[0]
            + "double before1040=MSTimeF();"
            + head
            + call
            + ";CaelumPopulationState.Log1040("
            + str(idx)
            + ",MSTimeF()-before1040);"
            + tail
            + "}\n"
            + indent
            + keep
            + returns
            + " "
            + helper
            + "("
            + params
            + ")\n    {"
        )
        scripts[path] = source[: lo + sig.start()] + code + source[lo + sig.end() :]
    for file, anchor, name in COUNTERS if counters else ():
        path = "caelum/" + file + ".zs"
        s = scripts.get(path) or read(path)
        if anchor not in s:
            raise ValueError((anchor, file))
        hit = "CaelumPopulationState.Log1040(" + str(len(labels)) + ",0)"
        if anchor.startswith("while"):
            scripts[path] = s.replace(anchor, anchor[:-1] + " && " + hit + ")")
        else:
            scripts[path] = s.replace(
                anchor, anchor.replace(";i++)", " && " + hit + ";i++)")
            )
        labels.append(name)
    n = len(labels)
    path = "caelum/actors/CaelumPopulationState.zs"
    marker = "int Revision, LivingCombatants;"
    # Buffer each thermal sample until the end of the observation.
    span = n * (end - start)
    samples = (
        f"transient double Cost1040[{span}];transient int Calls1040[{span}];"
        if thermal
        else ""
    )
    tally = (
        f"int k=(level.time-{start})*{n}+idx;p.Cost1040[k]+=elapsed;p.Calls1040[k]++;"
        if thermal
        else ""
    )
    dump = (
        f'for(int k=0;k<{span};k++)Console.Printf("HEAT40 %d %d %.6f",k,p.Calls1040[k],p.Cost1040[k]);'
        if thermal
        else ""
    )
    scripts[path] = scripts[path].replace(
        marker,
        marker
        + f"""
    {samples}
    transient double Ms1040[{n}];
    transient int Times1040[{n}];
    static bool Log1040(int idx,double elapsed)
    {{
        if(level.time>={start} && level.time<{end})
        {{
            let p=Get();
            if(p!=null){{p.Ms1040[idx]+=elapsed;p.Times1040[idx]++;{tally}}}
        }}
        return true;
    }}
""",
    )
    (folder / "labels.txt").write_text("\n".join(labels))
    return (
        "if(level.time=="
        + str(end)
        + "){let p=CaelumPopulationState.Get();for(int i=0;i<"
        + str(n)
        + ';i++)Console.Printf("MEASURE40 %d %d %.6f",i,p.Times1040[i],p.Ms1040[i]);'
        + dump
        + "}"
    )
