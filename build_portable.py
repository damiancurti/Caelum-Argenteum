"""Build the Windows portable ZIP and the matching per-file GitHub Release assets."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED, ZIP_STORED

from build_release import SUPPORT_FILES, ART_PACK, APPEARANCE, ROOT

SOURCES = ROOT / "assets/portable"
INDEX = "caelum-update-v1.json"
TOOLS = ("CaelumLauncher.cs", "GameIdentity.cs", "Runtime.cs", "Updates.cs", "LauncherWindow.cs",
         "Integrity.cs", "GZDoom.sha256", "Python.sha256", "official-5.18.81.json",
         "official-5.18.106.json", "Perfiles.cmd", "Multijugador.cmd")
ICON = "Caelum Argenteum.ico"


def compile_launcher(binary, check_source=None):
    """Compile a single Win64 executable with no adjacent launcher dependencies."""
    compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
    if binary.exists():
        raise FileExistsError(binary)
    binary.parent.mkdir(parents=True, exist_ok=True)
    refs = ("System.IO.Compression", "System.IO.Compression.FileSystem", "System.Windows.Forms",
            "System.Drawing", "System.Web.Extensions", "System.Security")
    options = ["/target:winexe"] if check_source is None else ["/target:exe", "/main:Check"]
    resources = [f"/resource:{SOURCES / ICON},Caelum.ico"]
    resources.extend(f"/resource:{SOURCES / name},{name}" for name in TOOLS
                     if name.endswith((".sha256", ".json")))
    subprocess.run([compiler, "/nologo", *options, "/platform:x64", "/optimize+", "/codepage:65001",
                    f"/out:{binary}", f"/win32icon:{SOURCES / ICON}",
                    *(f"/reference:{lib}.dll" for lib in refs), *resources,
                    *(SOURCES / name for name in TOOLS if name.endswith(".cs")),
                    *([check_source] if check_source else [])], check=True)


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(release):
    delivery = json.loads((release / "DELIVERY.json").read_bytes())
    version = delivery["version"]
    current = re.search(r"Current release:\s*([\d.]+\d[a-z]?)",
                        (ROOT / "README.md").read_text(encoding="utf-8"))[1]
    if (current != version or delivery["variant"] != "current" or delivery["schema"] != 1
            or delivery["engine_bundled"] or delivery["commercial_iwad_required"]):
        raise ValueError("Use a current independent release of this checkout")
    expected = set(SUPPORT_FILES) | {ART_PACK, APPEARANCE, "caelum_argenteum.ipk3",
                                     "MANIFEST.json", "ORIGINS.json", "PLAYER_GUIDE.txt"}
    rows = {row["path"]: row for row in delivery["files"]}
    if set(rows) != expected or len(rows) != len(delivery["files"]):
        raise ValueError("Unexpected delivery inventory")
    files = []
    checksums = []
    for name in sorted(expected | {"DELIVERY.json", "SHA256SUMS.txt"}):
        file = release / name
        size = file.stat().st_size
        value = digest(file)
        if size >= 2**31:
            raise ValueError(f"GitHub requires assets under 2 GiB. Split {name} before publishing.")
        if name in rows and (value != rows[name]["sha256"] or size != rows[name]["bytes"]):
            raise ValueError(f"Changed delivery file {name}")
        if name != "SHA256SUMS.txt":
            checksums.append(f"{value}  {name}\n")
        files.append(dict(path=name, bytes=size, sha256=value))
    if sorted(checksums) != sorted((release / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines(True)):
        raise ValueError("Release checksums do not match")
    return dict(schema=1, version=version, files=files)


def write_zip(output, source, index):
    root = "Caelum Argenteum " + index["version"]
    archive = output / f"Caelum-Argenteum-{index['version']}-Portable-Win64.zip"
    contents = {"Juego/" + row["path"]: source / row["path"].replace("/", "--")
                for row in index["files"]}
    contents.update({"Herramientas/" + name: SOURCES / name for name in TOOLS})
    contents.update({"Juego/" + ICON: SOURCES / ICON, "Jugar.cmd": SOURCES / "Jugar.cmd",
                     "LEEME.txt": SOURCES / "LEEME.txt"})
    sums = []
    with ZipFile(archive, "x", allowZip64=True) as z:
        for path, file in sorted(contents.items()):
            entry = ZipInfo(root + "/" + path)
            entry.create_system = 0
            entry.external_attr = 0x20
            entry.file_size = file.stat().st_size
            entry.compress_type = ZIP_STORED if file.suffix in (".ipk3", ".pk3", ".zip") else ZIP_DEFLATED
            check = hashlib.sha256()
            with file.open("rb") as src, z.open(entry, "w") as dest:
                while block := src.read(1024 * 1024):
                    dest.write(block)
                    check.update(block)
            sums.append(f"{check.hexdigest()}  {path}\n")
        z.writestr(ZipInfo(root + "/SHA256SUMS.txt"), "".join(sums).encode())
    archive.with_suffix(".zip.sha256").write_bytes(f"{digest(archive)}  {archive.name}\n".encode())
    print(archive)


def build(release, output, portable, *, link_assets=False):
    if output.exists() or any(output.is_relative_to(p) for p in (ROOT / "src", ROOT / "assets", release)):
        raise ValueError("Use a fresh output folder outside assets, src and the release")
    index = inventory(release)
    folder = output / "actualizacion"
    folder.mkdir(parents=True)
    for row in index["files"]:
        target = folder / row["path"].replace("/", "--")
        source = release / row["path"]
        if link_assets:
            # Both folders are immutable and share a filesystem in the release job.
            os.link(source, target)
        else:
            with source.open("rb") as src, target.open("xb") as dest:
                shutil.copyfileobj(src, dest, 1024 * 1024)
        if digest(target) != row["sha256"]:
            raise ValueError(f"Transfer error preparing {target}")
    # Write the index last. An interrupted export must never look complete.
    (folder / INDEX).write_bytes((json.dumps(index, indent=2) + "\n").encode())
    print(f"Release v{index['version']} assets in {folder}")
    if portable:
        write_zip(output, folder, index)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--release", type=Path, help="Fresh build_release.py directory")
    mode.add_argument("--launcher", action="store_true", help="Build just the self-installing Windows EXE")
    cli.add_argument("--output", required=True, type=Path, help="New export directory")
    cli.add_argument("--zip", action="store_true", help="Also create the complete portable ZIP")
    cli.add_argument("--link-assets", action="store_true", help="Hard-link files from an immutable build on the same volume")
    args = cli.parse_args()
    if args.launcher:
        if args.zip or args.link_assets:
            cli.error("--launcher only needs --output")
        exe = args.output.resolve() / "Caelum Argenteum.exe"
        compile_launcher(exe)
        print(exe)
    else:
        build(args.release.resolve(strict=True), args.output.resolve(), args.zip, link_assets=args.link_assets)
