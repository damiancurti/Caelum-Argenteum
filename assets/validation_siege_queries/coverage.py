"""Inventory saved thinker types and declared recurring callbacks for the measured release."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
CLASSES = re.compile(r"(?im)^\s*(?:mixin\s+)?class\s+(\w+)(?:\s*:\s*(\w+))?")
CALLBACKS = re.compile(r"\boverride\s+void\s+(Tick|WorldTick|WorldPostTick|UiTick|PostUiTick|RenderOverlay|RenderUnderlay)\s*\(",re.I)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("out",type=Path)
    args=parser.parse_args()
    with ZipFile(args.checkpoint) as archive:
        objects=json.loads(archive.read("map03.map.json"))["objects"]
    catalog={}
    registered=set()
    empty_ticks=set()
    with ZipFile(args.game) as archive:
        for path in sorted(archive.namelist()):
            if path.lower().endswith(".mapinfo") or path.upper()=="MAPINFO":
                text=archive.read(path).decode("utf-8-sig")
                for declaration in re.findall(r'(?:AddEventHandlers|EventHandlers)\s*=\s*((?:"[^"]+"\s*,?\s*)+)',text,re.I):
                    registered.update(re.findall(r'"([^"]+)"',declaration))
            if not path.lower().endswith(".zs"):
                continue
            source=archive.read(path).decode("utf-8-sig")
            classes=list(CLASSES.finditer(source))
            for i,cls in enumerate(classes):
                end=classes[i+1].start() if i+1<len(classes) else len(source)
                body=source[cls.end():end]
                catalog[cls[1]]=(cls[2],sorted(set(CALLBACKS.findall(body))))
                if re.search(r"override\s+void\s+Tick\s*\(\s*\)\s*\{\s*}",body):
                    empty_ticks.add(cls[1])
    counts=Counter(o["classtype"] for o in objects)
    ticks=Counter()
    for name,count in counts.items():
        visited=set()
        while name in catalog and name not in visited:
            visited.add(name)
            parent,callbacks=catalog[name]
            if "Tick" in callbacks:
                ticks[name]+=count
            name=parent
    events={name:{"registered_in_mapinfo":name in registered,"callbacks":[k for k in callbacks if k!="Tick"]}
            for name,(_,callbacks) in sorted(catalog.items()) if any(k!="Tick" for k in callbacks)}
    spec=json.loads((HERE/"experiments.json").read_bytes())
    switches={(owner,method) for experiment in spec.values()
              for _,owner,method,*_ in experiment.get("methods",[])}
    missing_ticks=sorted(name for name in ticks if name not in empty_ticks and (name,"Tick") not in switches)
    missing_events=sorted(f"{name}.{method}" for name,event in events.items() for method in event["callbacks"]
                          if (name,method) not in switches)
    def is_native_piece(name):
        while name in catalog:
            if name in ("CaelumGateBlocker","CaelumVehiclePart"):
                return True
            name=catalog[name][0]
        return False
    contact_classes=Counter()
    contact_endpoints=set()
    native_pairs=0
    for item in objects:
        if item["classtype"]!="CaelumContaminationContact":
            continue
        fields={key.lower():value for key,value in item["class:CaelumContaminationContact"].items()}
        ends=(fields["first"],fields["second"])
        classes=tuple(sorted(objects[i]["classtype"] for i in ends))
        contact_endpoints.update(ends)
        contact_classes[" / ".join(classes)]+=1
        if all(is_native_piece(name) for name in classes):
            native_pairs+=1
    data={"checkpoint_sha256":hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
          "serialized_objects_by_class":dict(counts.most_common()),
          "custom_tick_type_or_derived_population":dict(ticks.most_common()),
          "contact_pairs_by_endpoint_class":dict(contact_classes.most_common()),
          "native_structure_contact_pairs":native_pairs,"distinct_contact_endpoints":len(contact_endpoints),
          "recurring_events":events,"empty_tick_definitions_in_checkpoint":sorted(empty_ticks & set(ticks)),
          "custom_ticks_without_switch":missing_ticks,
          "recurring_events_without_switch":missing_events,
          "note":"An object can appear in several parent counts. Saved objects include data records, inventory and dormant actors. Event registration describes eligibility for dispatch. Some callbacks only do work during a different map or game mode."}
    args.out.write_text(json.dumps(data,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(f"{len(ticks)} project Tick definitions in saved ancestry; {len(events)} event owners; uncovered {missing_ticks} {missing_events}")


if __name__=="__main__":
    main()
