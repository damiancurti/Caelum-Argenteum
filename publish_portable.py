"""Stage and verify a portable update before promoting it to GitHub's stable channel."""
import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path

from build_portable import INDEX, ROOT, digest, inventory

REPO = "damiancurti/Caelum-Argenteum"
VERSION = r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)([a-z]?)"


def version_key(value):
    """Use the same component and hotfix order as the Windows launcher."""
    match = re.fullmatch(VERSION, value)
    if not match or any(int(part) > 2147483647 for part in match.groups()[:3]):
        raise ValueError(f"Invalid launcher version {value!r}")
    major, minor, patch, suffix = match.groups()
    return int(major), int(minor), int(patch), suffix


def api(endpoint, **fields):
    command = ["gh", "api", f"repos/{REPO}/{endpoint}"]
    if fields:
        command.extend(["--method", fields.pop("method", "POST"), "--input", "-"])
    result = subprocess.run(command, input=json.dumps(fields).encode() if fields else None,
                            stdout=subprocess.PIPE, check=True)
    return json.loads(result.stdout)


def candidate():
    readme = (ROOT / "README.md").read_text("utf8")
    version = re.search(r"Current release:\s*(\d+\.\d+\.\d+[a-z]?)\b", readme)[1]
    version_key(version)
    return version


def eligible(version, pending, releases):
    # A stacked PR may carry older entries. Only the candidate's review gates it.
    if any(len(fields := line.split("|")) >= 3 and fields[1].strip() == version
           for line in pending.splitlines()):
        print(f"Waiting for author checks for {version}.")
        return False
    for item in releases:
        if item["draft"] or item["prerelease"]:
            continue
        tag = item["tag_name"]
        if not tag.startswith("v"):
            raise ValueError(f"Unknown stable release format {tag!r}")
        if version_key(tag[1:]) >= version_key(version):
            print(f"{tag} already covers {version}.")
            return False
    return True


def check_main():
    sha = os.environ["GITHUB_SHA"]
    if (os.environ["GITHUB_REPOSITORY"] != REPO or os.environ["GITHUB_REF"] != "refs/heads/main"
            or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() != sha
            or api("git/ref/heads/main")["object"]["sha"] != sha):
        raise RuntimeError("Only the current main commit may publish.")
    return sha


def plan(version):
    sha = check_main()
    pending = (ROOT / "pending_test.txt").read_text("utf8")
    releases = api("releases?per_page=100")
    if not eligible(version, pending, releases):
        return None
    tag = "v" + version
    for release in releases:
        if release["tag_name"] == tag:
            if not release["draft"] or release["prerelease"] or release["target_commitish"] != sha:
                raise RuntimeError(f"{tag} is reserved by another release.")
            return sha, release
    if any(ref["ref"] == "refs/tags/" + tag for ref in api("git/matching-refs/tags/" + tag)):
        raise RuntimeError(f"Review the existing tag {tag} before publishing.")
    return sha, None


def local_assets(release, folder):
    """Match the validated game, its index and the exact files sent to GitHub."""
    index = inventory(release)
    path = folder / INDEX
    if path.stat().st_size > 1024 * 1024 or json.loads(path.read_bytes()) != index:
        raise ValueError("The update index does not match the independent build.")
    expected = {row["path"].replace("/", "--"): (row["bytes"], "sha256:" + row["sha256"])
                for row in index["files"]}
    expected[INDEX] = (path.stat().st_size, "sha256:" + digest(path))
    if len(expected) != len(index["files"]) + 1 or set(expected) != {p.name for p in folder.iterdir()}:
        raise ValueError("Unexpected or missing local asset.")
    for name, (size, checksum) in expected.items():
        asset = folder / name
        if not size or asset.stat().st_size != size or "sha256:" + digest(asset) != checksum:
            raise ValueError(f"Damaged local asset {name}")
    return expected


def missing(release, expected):
    """Never replace an uploaded file, even when resuming an interrupted draft."""
    remaining = dict(expected)
    for asset in release["assets"]:
        if (asset["state"] != "uploaded" or asset["name"] not in remaining or
                remaining.pop(asset["name"]) != (asset["size"], asset.get("digest"))):
            raise ValueError(f"Review unexpected or damaged GitHub asset {asset['name']}")
    return list(remaining)


def notes(version):
    messages = json.loads((ROOT / "assets/portable/release-notes.json").read_bytes())
    summary = messages.get(version, "Nueva versión de Caelum Argenteum para Windows.")
    return (summary + "\n\nEn el lanzador, elegí «Buscar actualizaciones» y luego «Actualizar juego». "
            "Se guardará un respaldo de la versión anterior y de tus datos. "
            "Los archivos adjuntos son para el actualizador de la edición portable.")


def publish(version, release, folder, *, deltas=False):
    expected = local_assets(release, folder)
    selected = plan(version)
    if not selected:
        return
    sha, draft = selected
    additions = {}
    if deltas:
        from portable_delta import stage
        stable = [r for r in api("releases?per_page=100") if not r["draft"] and not r["prerelease"]]
        if stable:
            previous = max(stable, key=lambda r: version_key(r["tag_name"][1:]))
            additions = stage(REPO, previous, folder, expected)
            for key, file in additions.items():
                expected[key] = (file.stat().st_size, "sha256:" + digest(file))
            check_main()
    tag = "v" + version
    if draft is None:
        draft = api("releases", tag_name=tag, target_commitish=sha, draft=True,
                    name="Caelum Argenteum " + version, body=notes(version))
    endpoint = f"releases/{draft['id']}"
    for attempt in range(3):
        draft = api(endpoint)
        if (not draft["draft"] or draft["tag_name"] != tag or draft["prerelease"]
                or draft["target_commitish"] != sha):
            raise RuntimeError("The staged release changed during publication.")
        files = missing(draft, expected)
        if not files:
            break
        print(f"Uploading {len(files)} assets for {tag}.", flush=True)
        # The CLI streams the large packages. Do not overwrite any existing asset.
        result = subprocess.run(["gh", "release", "upload", tag, "--repo", REPO,
                                 *(str(additions.get(name, folder / name)) for name in files)])
        if result.returncode:
            time.sleep(5)
    staged = api(endpoint)
    if (missing(staged, expected) or not staged["draft"] or staged["prerelease"]
            or staged["target_commitish"] != sha or staged["tag_name"] != tag):
        raise RuntimeError("Incomplete or changed draft. Nothing published.")
    # A later merge or a new stable version must win over a slow build.
    latest = plan(version)
    if not latest or not latest[1] or latest[1]["id"] != draft["id"]:
        raise RuntimeError("Publication superseded. Draft retained.")
    stable = api(endpoint, method="PATCH", draft=False, make_latest="true")
    if stable["draft"] or missing(stable, expected) or api("releases/latest")["id"] != stable["id"]:
        raise RuntimeError("Check the stable release on GitHub.")
    print(f"Published {stable['html_url']} with {len(expected)} verified assets.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", type=Path, metavar="BUILD",
                        help="Publish BUILD/portable/actualizacion against BUILD/independent")
    parser.add_argument("--deltas", action="store_true", help="Also publish verified deltas against the last stable archives.")
    args = parser.parse_args()
    current = candidate()
    if args.publish:
        publish(current, args.publish / "independent", args.publish / "portable/actualizacion", deltas=args.deltas)
    else:
        selected = plan(current) is not None
        print(f"Release {current} eligible: {selected}")
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf8") as output:
            print(f"publish={str(selected).lower()}", file=output)
