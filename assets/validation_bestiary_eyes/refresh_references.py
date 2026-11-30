"""Refresh export-source digests reached by the bestiary socket and combat generators."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]


def refresh():
    admitted={ROOT/"assets/generators"/f"generate_{name}.py" for name in
              ("beast_men_models","hybrid_serpent_models","serpent_models","cuero_combat_model","nahuelito_combat_model","bestiary_falls")}
    families=("beast_men_680","avian_711","basilisco_738","peuchen_718","serpents_720","hybrid_serpents_726","cuero_660","nahuelito_662")
    admitted.update((ROOT/"assets/source/art"/f/"EXPORT.json") for f in families)
    # Include every directly regenerated family, even if a legacy generator uses a different folder name.
    for config in (ROOT/"assets/source/art").glob("*/ANIMATION.json"):
        if any((s.get("catalogue_id") or "") in SUBJECTS for s in json.loads(config.read_bytes()).get("species",{}).values()):
            admitted.add(config.parent/"EXPORT.json")
    metadata=list((ROOT/"assets/source/art").glob("*/EXPORT.json"))+list((ROOT/"assets/source/art").glob("regional_gallery_*/PROVENANCE.json"))+list((ROOT/"assets/source/art").glob("regional_gallery_*/INVENTORY.json"))
    for iteration in range(len(metadata)):
        wrote=False
        reached=len(admitted)
        for p in metadata:
            source=p.read_text(encoding="utf-8")
            d=json.loads(source)
            for key in ("source_sha256","reused_source_sha256"):
                refs=d.get(key,{})
                if not isinstance(refs,dict):continue
                for path,old in refs.items():
                    dep=ROOT/path.replace("\\","/")
                    if not dep.exists():dep=p.parent/path
                    if dep not in admitted or not dep.is_file():continue
                    admitted.add(p)
                    want=hashlib.sha256(dep.read_bytes()).hexdigest()
                    if old!=want:
                        source=source.replace(old,want);wrote=True
            if source!=p.read_text(encoding="utf-8"):p.write_bytes(source.encode("utf-8"))
        if not wrote and reached==len(admitted):return
    raise RuntimeError("Cycle in the source digest graph")


SUBJECTS=json.loads((ROOT/"assets/source/art/bestiary_eyes_970/DESIGN.json").read_bytes())["species"]

if __name__=="__main__":
    refresh()
