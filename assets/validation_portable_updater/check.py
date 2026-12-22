"""Exercise the real Windows updater with a deterministic, isolated in-memory-size release."""
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from build_portable import SOURCES as PORTABLE, compile_launcher


def write(file, obj):
    file.write_bytes(json.dumps(obj).encode())


def row(path, payload):
    return dict(path=path, sha256=hashlib.sha256(payload).hexdigest(), bytes=len(payload))


def delivery(version, folder, flat=False):
    folder.mkdir(parents=True)
    data = {name: b"same" for name in [
        "caelum_appearance.pk3", "caelum_art.pk3", "LICENSE.md", "MANIFEST.json",
        "ORIGINS.json", "PLAYER_GUIDE.txt", "caelum_standalone.py", "caelum_session_menu.py",
        "assets/profiles/session-menu.json"]}
    data["caelum_argenteum.ipk3"] = version.encode()
    inventory = dict(schema=1, version=version, variant="current",
                     files=[row(k, v) for k, v in data.items()])
    data["DELIVERY.json"] = json.dumps(inventory).encode()
    data["SHA256SUMS.txt"] = "".join(
        f"{row(k, v)['sha256']}  {k}\n" for k, v in sorted(data.items())).encode()
    for path, content in data.items():
        file = folder / (path.replace("/", "--") if flat else path)
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
    if not flat:
        shutil.copyfile(PORTABLE / "Caelum Argenteum.ico", folder / "Caelum Argenteum.ico")
        return
    files = [row(k, v) for k, v in data.items()]
    index = dict(schema=1, version=version, files=files)
    write(folder / "caelum-update-v1.json", index)
    assets = [dict(name=f.name, size=f.stat().st_size,
                   digest="sha256:" + hashlib.sha256(f.read_bytes()).hexdigest())
              for f in sorted(folder.iterdir())]
    write(folder / "latest", dict(tag_name="v" + version, body="Demo", assets=assets))
    write(folder / "duplicate.json", dict(index, files=files + [files[0]]))
    write(folder / "unsafe.json", dict(index, files=files + [row("../Datos/boom.txt", b"x")]))
    write(folder / "missing.json", dict(index, files=files[1:]))


def run(output, runtime_zips):
    output.mkdir(parents=True)
    binary = output / "Check.exe"
    compile_launcher(binary, HERE / "Check.cs")
    root = output / "Prueba local con tilde á"
    data = root / "Datos"
    (data / "Partidas").mkdir(parents=True)
    (data / "Partidas/demo.zds").write_bytes(b"old")
    (data / "gzdoom.ini").write_bytes(b"cfg")
    (data / "profiles.sqlite3").write_bytes(b"db")
    feed = output / "update"
    delivery("5.18.78", root / "Juego")
    delivery("5.18.79", feed, True)
    subprocess.run([binary, "test", root, feed], check=True)
    fresh = output / "Primera instalación"
    fresh.mkdir()
    subprocess.run([binary, "bootstrap", fresh, feed], check=True)
    if runtime_zips:
        first = output / "Empty official install"
        first.mkdir()
        for path in runtime_zips:
            shutil.copyfile(path, feed / path.name)
        subprocess.run([binary, "runtimes", first, feed], check=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), [Path(arg) for arg in sys.argv[2:]])
