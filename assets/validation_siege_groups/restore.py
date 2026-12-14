"""Reverse one #1042 change in a diagnostic overlay on the final build."""

from zipfile import ZipFile


def restore(name, reference, read, scripts):
    sets = {
        "march": ["world/CaelumFormation"],
        "contact": [
            "survival/CaelumContaminationContact",
            "survival/CaelumContaminationObject",
            "survival/CaelumThermalEnvironment",
        ],
        "structure": ["actors/CaelumActorMaintenance"],
        "perception": ["world/CaelumPortSiege"],
    }
    with ZipFile(reference) as archive:
        names = {n.lower(): n for n in archive.namelist()}
        for stem in sets[name]:
            path = "caelum/" + stem + ".zs"
            old = archive.read(names[path.lower()]).decode("utf8").replace("\r\n", "\n")
            if old == read(path):
                raise ValueError("Reference already contains this change")
            scripts[path] = old
    if name == "structure":
        # Keep current collision and transfer notifications in the common Tick.
        path = "caelum/actors/CaelumCombatActor.zs"
        anchor = "cache.OffenseChanged(self,afterHealth)"
        if read(path).count(anchor) != 1:
            raise ValueError("Offense hook moved")
        scripts[path] = read(path).replace(anchor, "cache.OffenseChanged(self)")
