"""Regression checks for #1167. Run from a full development checkout."""

import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from assets.generators import generate_inventory_lock_model as locks
from assets.generators import validate_worn_clothing as wardrobe

ROOT = Path(__file__).resolve().parents[2]
BODY = "models/caelum/characters/domingo/underbody.md3"


class SourceChecks(unittest.TestCase):
    def test_runtime_includes(self):
        """Resolve nested includes case-sensitively, even on Windows."""
        src = ROOT / "src"
        scripts = {p.relative_to(src).as_posix() for p in src.rglob("*.zs")}
        pending = ["ZSCRIPT"]
        seen = set()
        while pending:
            name = pending.pop()
            self.assertNotIn(name, seen, f"Duplicate or cyclic inclusion of {name}")
            seen.add(name)
            text = (src / name).read_text(encoding="utf-8-sig")
            for include in re.findall(r'(?mi)^\s*#include\s+"([^"]+)"', text):
                self.assertIn(include, scripts, f"Invalid include in {name}")
                pending.append(include)

        # PROJECT records the divergent crafting copy. The historical test
        # weapon was superseded by the actual selector in the Domingo pass.
        inactive = {
            "crafting/CaelumCraftingStation.zs",
            "caelum/prototypes/CaelumDomingoFirstPersonPrototype.zs",
        }
        self.assertFalse(seen & inactive)
        self.assertEqual(scripts - seen - inactive, set())

    def test_lock_source_line_endings(self):
        """Only equivalent text encodings may produce the same binding."""
        source = ROOT / "src/caelum/equipment/CaelumLocks.zs"
        lf = source.read_bytes().replace(b"\r\n", b"\n")
        read_bytes = Path.read_bytes
        for data, valid in (
            (lf, True),
            (lf.replace(b"\n", b"\r\n"), True),
            (lf + b"// Unexpected edit\n", False),
        ):
            def read(path):
                return data if path == source else read_bytes(path)

            with self.subTest(size=len(data)), patch.object(Path, "read_bytes", read):
                if not valid:
                    with self.assertRaisesRegex(ValueError, "CaelumLocks"):
                        locks.output_files()
                else:
                    actual = locks.output_files()["manifest.json"]
                    self.assertEqual(actual, (locks.SOURCE / "EXPORT.json").read_bytes())

    def test_wardrobe_provenance(self):
        """The wardrobe was authored before the body refit."""
        target = ROOT / "assets/source/art/underbody_827/EXPORT.json"
        report = json.loads(target.read_bytes())
        self.assertNotEqual(report["before_fit_1155"][BODY], report["sha256"][BODY])
        self.assertEqual(wardrobe.validate(ROOT), [])
        report["before_fit_1155"][BODY] = report["sha256"][BODY]
        read_bytes = Path.read_bytes

        def read(path):
            return json.dumps(report).encode() if path == target else read_bytes(path)

        with patch.object(Path, "read_bytes", read):
            self.assertIn("Worn clothing stale original body input", wardrobe.validate(ROOT))

    def test_wardrobe_installed_body(self):
        target = ROOT / "src" / BODY
        digest = wardrobe.digest

        def changed(path):
            return "0" * 64 if path == target else digest(path)

        with patch.object(wardrobe, "digest", changed):
            expected = "Worn clothing stale input " + str(target.relative_to(ROOT))
            self.assertIn(expected, wardrobe.validate(ROOT))


if __name__ == "__main__":
    unittest.main()
