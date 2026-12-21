"""Offline checks of the portable publication boundary. Never contact GitHub."""
import unittest
from unittest.mock import patch

import publish_portable as pub


def release(tag, **fields):
    return dict(tag_name=tag, draft=False, prerelease=False, **fields)


class PublicationTests(unittest.TestCase):
    def test_launcher_order(self):
        versions = ["5.18.9", "5.18.10", "5.18.10a", "5.18.10z", "5.18.11", "5.19.0"]
        self.assertEqual(sorted(reversed(versions), key=pub.version_key), versions)
        for bad in ("v5.18.81", "5.18", "5.18.81-rc", "5.18.81\n", "5.18.081"):
            with self.assertRaises(ValueError):
                pub.version_key(bad)

    def test_acceptance(self):
        test = "CA1060-01 | 5.18.81 | #1060 | Check\n"
        self.assertFalse(pub.eligible("5.18.81", test, []))
        self.assertTrue(pub.eligible("5.18.82", test, []))

    def test_repeat_and_downgrade(self):
        self.assertTrue(pub.eligible("5.18.81", "", [release("v5.18.79")]))
        for version in ("5.18.81", "5.18.81a", "5.19.0"):
            self.assertFalse(pub.eligible("5.18.81", "", [release("v" + version)]))

    @patch.object(pub, "check_main", return_value="accepted")
    @patch.object(pub, "api")
    def test_foreign_draft_or_existing_tag(self, api, main):
        draft = dict(release("v5.18.81"), draft=True, target_commitish="another")
        api.return_value = [draft]
        with self.assertRaises(RuntimeError):
            pub.plan("5.18.81")
        api.side_effect = [[], [{"ref": "refs/tags/v5.18.81"}]]
        with self.assertRaises(RuntimeError):
            pub.plan("5.18.81")

    def test_partial_or_corrupt_upload(self):
        expected = {"index": (8, "sha256:a"), "game": (16, "sha256:b")}
        item = dict(name="game", state="uploaded", size=16, digest="sha256:b")
        self.assertEqual(pub.missing({"assets": [item]}, expected), ["index"])
        for change in (dict(state="starter"), dict(size=1), dict(digest=None),
                       dict(digest="sha256:c"), dict(name="extra")):
            with self.assertRaises(ValueError):
                pub.missing({"assets": [dict(item, **change)]}, expected)
        with self.assertRaises(ValueError):
            pub.missing({"assets": [item, item]}, expected)

    @patch.object(pub, "local_assets", return_value={"game": (16, "sha256:b")})
    @patch.object(pub, "plan")
    @patch.object(pub, "api")
    def test_resume_verified_draft_and_recheck_before_promotion(self, api, plan, local):
        draft = dict(release("v5.18.81"), draft=True, target_commitish="accepted", id=8,
                     assets=[dict(name="game", state="uploaded", size=16, digest="sha256:b")])
        stable = dict(draft, draft=False, html_url="stable")
        plan.side_effect = [("accepted", draft), None]
        api.return_value = draft
        with self.assertRaises(RuntimeError):
            pub.publish("5.18.81", None, None)
        self.assertTrue(all(not call.kwargs for call in api.call_args_list))
        plan.side_effect = [("accepted", draft)] * 2
        api.side_effect = [draft, draft, stable, stable]
        pub.publish("5.18.81", None, None)
        api.assert_any_call("releases/8", method="PATCH", draft=False, make_latest="true")


if __name__ == "__main__":
    unittest.main()
