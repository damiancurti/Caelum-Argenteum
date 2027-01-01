"""Build the author's offline comparison from unmodified engine captures."""

import csv
import json
import os
import shutil
import sys
from pathlib import Path

from audit import traces
from catalog import HERE, OUT, index, read, stations

LABELS = dict(
    zip(
        [
            "Racial",
            "Summon",
            "Discharge",
            "Seal",
            "Tarot",
            "Stun",
            "Dodge",
            "Swap",
            "Reload",
            "Attack",
            "Alternate",
            "Move",
            "Pain",
            "Fall",
            "Rest",
            "Sit",
            "Eat",
            "Drink",
            "Stand",
            "Lie_down",
            "Get_up",
            "Breathe",
            "Walk",
            "Run",
            "Talk",
            "Laugh",
            "Anger",
            "Joy",
            "Surprise",
            "Sadness",
            "Thought",
            "Seated",
            "Lying",
        ],
        [
            "Raza",
            "Invocar",
            "Descarga",
            "Sello",
            "Tarot",
            "Aturdimiento",
            "Esquiva",
            "Cambio",
            "Recarga",
            "Ataque",
            "Alternativo",
            "Marcha",
            "Dolor",
            "Caída",
            "Reposo",
            "Sentarse",
            "Comer",
            "Beber",
            "Levantarse",
            "Acostarse",
            "Incorporarse",
            "Respirar",
            "Caminar",
            "Correr",
            "Hablar",
            "Reír",
            "Enojo",
            "Alegría",
            "Sorpresa",
            "Tristeza",
            "Reflexión",
            "Sentado",
            "Acostado",
        ],
        strict=True,
    )
)


def group(i):
    if i <= 14:
        return "Jugador"
    if i <= 72:
        return "Bestiario"
    if 74 <= i <= 81:
        return "Residentes y presos"
    if 82 <= i <= 86:
        return "Guardia y bandidos"
    if 92 <= i <= 105:
        return "Clones"
    if i > 105:
        return "Domingo y Palomo"
    return "Otros enemigos"


def notes(i, shared):
    if i == 106:
        return "Este es el piloto animado de Domingo. La escultura de guardia baja con las texturas nuevas conserva una pose fija."
    if i == 107:
        return "Las seis expresiones se mueven. En campaña, el gesto de espera usa 16 fotogramas con 11 formas distintas. La sala reproduce solo la respiración básica."
    if i in (86, 89, 90):
        return "Esta figura usa el cuerpo de Zupay en la sala."
    if i in (87, 88):
        return "Ambos toros comparten cuerpo. El minotauro es un estudio aparte."
    if i in (74, 75, 76, 77):
        return "Se conserva el cuerpo animado de la mansión. El busto de la reunión es un estudio estático. Los dos ataques usan la misma secuencia."
    if i == 67:
        return "Cuero · La membrana conserva su silueta baja y el movimiento del borde."
    if i == 61:
        return "Tejú Jaguá · Las siete cabezas y sus ojos mantienen el recorrido original."
    if i == 41:
        return "La luz conserva el efecto emisivo de la versión de campaña."
    if shared:
        return "Ataque y alternativo comparten la misma secuencia en la sala."
    if 92 <= i <= 105:
        return "El clon comparte las piezas del jugador. El equipo distingue las dos acciones."
    return "La malla revisada conserva el movimiento de todos los vértices originales."


def other_bindings(dest):
    models = index()
    hall = {r[3] for r in stations(models)}
    data = json.loads((OUT / "models.json").read_bytes())
    data.update(json.loads((OUT / "companions.json").read_bytes()))
    with (dest / "Complementarios.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(
            [
                "Clase",
                "Tipo de prueba",
                "Formato",
                "Archivos asociados",
                "Índices de fotogramas distintos",
                "Modelo de referencia",
            ]
        )
        for name, links in sorted(models.items()):
            if name in hall:
                continue
            for ext in (".iqm", ".md3"):
                pairs = {(p, f) for p, f in links.values() if p in data and p.endswith(ext)}
                if not pairs:
                    continue
                files = {p for p, _ in pairs}
                frames = {f for _, f in pairs}
                if ext == ".md3":
                    for p, f in pairs:
                        assert 0 <= f < data[p]["frames"], (name, p, f)
                writer.writerow([name, "Estructural", ext[1:].upper(), len(files), len(frames), min(files)])


def build(dest):
    dest.mkdir(exist_ok=True, parents=True)
    rows = json.loads((OUT / "comparison.json").read_bytes())
    for phase, relative in [("before", "Anterior"), ("after", "Revisión")]:
        base = OUT / read(OUT / (phase + ".txt"))
        folder = dest / relative
        folder.mkdir(exist_ok=True)
        for r in rows:
            code = f"{r['slot']:03}.png"
            shutil.copyfile(base / ("pose" + code), folder / code)
    traces_by_step, _ = traces(base)
    with (
        (dest / "Animaciones.csv").open("w", encoding="utf-8-sig", newline="") as out,
        (OUT / "evidence.tsv").open("w", encoding="utf8", newline="") as file,
    ):
        writer = csv.writer(out, delimiter=";")
        writer.writerow(
            [
                "Puesto",
                "Nombre",
                "Grupo",
                "Clase",
                "Modelo de sala",
                "Acción",
                "Poses distintas",
                "Estado en sala",
                "Cambio frente al original",
                "Observación",
            ]
        )
        table = csv.writer(file, delimiter="\t", lineterminator="\n")
        table.writerow(
            [
                "Station",
                "Actor",
                "Body in hall",
                "Motion samples (distinct positions per stage)",
                "Same first two tracks",
                "Visible pixels",
                "Changed pixels",
            ]
        )
        for r in rows:
            i = r["slot"]
            shared = traces_by_step[i, 0] == traces_by_step[i, 1]
            r["category"] = group(i)
            r["note"] = notes(i, shared)
            table.writerow(
                [
                    i,
                    r["source"],
                    r["model"],
                    " ".join(s["label"].replace(" ", "_") + "=" + str(s["unique"]) for s in r["steps"]),
                    int(shared),
                    r["visible"],
                    r["changed"],
                ]
            )
            for j, step in enumerate(r["steps"]):
                label = LABELS[step["label"].replace(" ", "_")]
                if j < 2 and i in (33, 86, 89, 90):
                    label = ["Golpe al suelo", "Lanzamiento"][j]
                elif j < 2 and i in (87, 88):
                    label = ["Cornada", "Embestida"][j]
                elif j < 2 and 92 <= i <= 105:
                    label = ["Espada", "Estatuilla"][j]
                step["title"] = label
                writer.writerow(
                    [
                        i,
                        r["title"],
                        r["category"],
                        r["source"],
                        r["model"],
                        label,
                        step["unique"],
                        "Movimiento" if step["unique"] > 1 else "Pose fija",
                        "Sin pérdida",
                        r["note"],
                    ]
                )
    other_bindings(dest)
    shutil.copyfile(OUT / "files.csv", dest / "Archivos.csv")
    page = read(HERE / "gallery.html").replace(
        "__ACTORS__", json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")
    )
    steps = [s for r in rows for s in r["steps"]]
    page = (
        page.replace("__TOTAL__", str(len(steps)))
        .replace("__MULTI__", str(sum(s["unique"] > 1 for s in steps)))
        .replace("__FIXED__", str(sum(s["unique"] == 1 for s in steps)))
    )
    (dest / "index.html").write_text(page, "utf8", newline="\n")
    script = os.path.relpath(HERE / "review.py", dest)
    cmd = (
        '@echo off\nsetlocal\ncd /d "%~dp0"\npython -B "'
        + script
        + '" visit\nif errorlevel 1 pause\nendlocal\n'
    )
    (dest / "Sala-Elenco.cmd").write_text(cmd, "ascii")
    print(len(rows), "paired views under", dest)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else OUT / "gallery")
