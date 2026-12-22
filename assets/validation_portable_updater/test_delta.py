"""Exercise the patch format independently of network availability."""
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile, ZipInfo

from portable_delta import build_delta, reconstructed_digest, digest


class DeltaTests(unittest.TestCase):
    @staticmethod
    def cabinet(path, change):
        with ZipFile(path, "x") as archive:
            archive.writestr(ZipInfo("unchanged"), b"unchanged data" * 1000)
            archive.writestr(ZipInfo("texture"), change)
            archive.writestr(ZipInfo("last"), b"unchanged" * 1000)

    def test_changed_member(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            old, new = base / "old.pk3", base / "new.pk3"
            self.cabinet(old, b"old")
            self.cabinet(new, b"new texture after fitting")
            delta = build_delta(old, new, base / "a")
            self.assertLess(delta.stat().st_size, new.stat().st_size)
            self.assertEqual(reconstructed_digest(old, delta, new.stat().st_size), digest(new))
            self.assertEqual(build_delta(old, new, base / "b").read_bytes(), delta.read_bytes())
            for invalid in (b"BAD1", delta.read_bytes()[:-1], delta.read_bytes() + b"x",
                            b"CAD1" + bytes(8), b"CAD1" + bytes([255]) * 8):
                broken = base / "broken"
                broken.write_bytes(invalid)
                with self.assertRaises(ValueError):
                    reconstructed_digest(old, broken, new.stat().st_size)

    def test_larger_delta_omitted(self):
        with tempfile.TemporaryDirectory() as d:
            old, new = Path(d) / "a", Path(d) / "b"
            for name in (old, new):
                with ZipFile(name, "x") as z:
                    z.writestr(ZipInfo(name.name), name.name.encode())
            self.assertIsNone(build_delta(old, new, Path(d)))


if __name__ == "__main__":
    unittest.main()
