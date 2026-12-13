"""Inventory tracked code and list ZScript review candidates without modifying sources.

From the checkout root run python assets/validation_code_audit/survey.py > build/survey.json.
This pass is deliberately heuristic. Check hits in context and in an isolated engine.
"""

from collections import Counter
import json
from pathlib import Path
import re
import subprocess

SUFFIXES = {
    ".zs",
    ".py",
    ".ps1",
    ".bat",
    ".cmd",
    ".cpp",
    ".h",
    ".js",
    ".acs",
    ".zsc",
    ".lua",
}
RULES = {
    "self_assignment": r"(?<![\w.])([a-z_]\w*(?:\.\w+)*)\s*=\s*\1\s*;",
    "self_compare": r"(?<![\w.])([a-z_]\w*(?:\.\w+)*)\s*(?:[!=]=|>=?|<=?)\s*\1\s*(?:\)|;|&&|\|\|)",
    "loop_bounds": r"for\s*\([^;]*;[^;]*<=\s*\w+(?:\.\w+)*\.size\(\)",
    "loop_direction": r"for\s*\([^;]*;\s*([a-z_]\w*)\s*(?:<[^;]*;\s*(?:\1--|--\1)|>[^;]*;\s*(?:\1\+\+|\+\+\1))",
    "boolean": r"(?<![\w.])([a-z_][\w.]*)\s*(!=)\s*([\d]+)\s*\|\|\s*\1\s*!=\s*(?!\3)\d+|(?<![\w.])([a-z_][\w.]*)\s*==\s*\d+\s*&&\s*\4\s*==\s*\d+",
    "repeated_logic": r"(?<![\w.])([a-z_]\w*(?:\.\w+)*)\s*(?:&&|\|\|)\s*\1\s*(?:\)|;|&&|\|\|)",
    "bounds_guard": r"(?<![\w.])([a-z_]\w*)\s*>\s*([.\w]+)\.size\(\)",
    "null_guard": r"if\s*\(\s*(\w+)\s*==\s*null\s*\)\s*(?:\{\s*)?(?:return\s+)?\1\.",
    "world_scans": r"thinkeriterator\.create\(\s*(?:\)|,)|actoriterator\.create\(",
    "array_end": r"([\w.]+)\[\1\.size\(\)\]",
    "zero_division": r"/\s*0\s*[;)]",
    "unreachable": r"\breturn\s*(?:true|false|[-.\d]+)?;\s*(?:if|return|while|for)\b",
}
STRINGS = re.compile(r'//[^\n]*|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/', re.S)


def review(text):
    """Preserve line numbers and hide comments and strings before case folding."""
    clean = STRINGS.sub(lambda m: " " + "\n" * m[0].count("\n"), text)
    lines = clean.lower().splitlines()
    source = text.splitlines()
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        for name, pattern in RULES.items():
            if re.search(pattern, line):
                yield name, number
        if (
            number > 1
            and len(line.strip()) > 9
            and ";" in line
            and source[number - 1].strip() == source[number - 2].strip()
        ):
            yield "duplicate_line", number
        if re.search(
            r"(?<![\w.])([a-z_]\w*)\s*(?:==\s*null\s*&&|!=\s*null\s*\|\|)\s*\1\.", line
        ):
            yield "null_deref", number


def survey():
    names = (
        subprocess.check_output(["git", "ls-files", "-z"]).decode("utf8").split("\x00")
    )
    files, lines, issues = Counter(), Counter(), []
    for name in names:
        path = Path(name)
        ext = path.suffix.lower()
        if name != "src/ZSCRIPT" and ext not in SUFFIXES:
            continue
        text = path.read_text("utf-8-sig", errors="replace")
        group = (
            "runtime"
            if name.startswith("src/")
            else "archive"
            if name.startswith("archive/")
            else "root"
            if len(path.parts) == 1
            else "generators"
            if "generators" in path.parts
            else "support"
        )
        key = group + ":" + (ext or "ZSCRIPT")
        files[key] += 1
        lines[key] += len(text.splitlines())
        if ext == ".py":
            try:
                compile(text, name, "exec")
            except SyntaxError as error:
                issues.append(["invalid_python", name, error.lineno, str(error)])
        if group == "runtime" and ext in ("", ".zs"):
            rows = text.splitlines()
            for rule, line in review(text):
                issues.append([rule, name, line, rows[line - 1].strip()[:200]])
    print(json.dumps(dict(files=files, lines=lines, candidates=issues), indent=2))


if __name__ == "__main__":
    survey()
