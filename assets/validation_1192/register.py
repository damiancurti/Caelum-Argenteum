"""Record the palette and available levels, with no changes to item bindings."""

from rig import CAT, OUT, np, json
from forms import finish

for item in CAT:
    with np.load(OUT / "actors" / f"{item['id']}.npz") as a:
        item["paints"] = [finish(json.loads(str(a["palette"])), j + 1) for j in range(item["levels"])]
(OUT / "catalogue.json").write_text(json.dumps(CAT, ensure_ascii=False), encoding="utf8")
