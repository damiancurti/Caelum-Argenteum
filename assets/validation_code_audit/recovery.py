"""Reproduce campaign anchor errors without opening a user's own saves."""

from pathlib import Path
import io
import json
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from caelum_profiles import ProfileError, validate_anchor
from caelum_campaigns import (
    personal_record,
    native_identity,
    require_world_ledger,
    unpack,
)
from migrate_arena_save import migrate
from caelum_profile_graph import PersonalGraph


def archive(level, info=None):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr(
            "info.json",
            json.dumps(
                info
                if info is not None
                else {"Engine": "GZDOOM", "Save Version": 4560, "Current Map": "MAP01"}
            ),
        )
        z.writestr("map01.map.json", json.dumps(level))
    return data.getvalue()


def sample():
    return {
        "players": [{"mo": 0, "class": "CaelumPlayer"}],
        "saveversion": 4560,
        "objects": [
            {"classtype": "CaelumPlayer", "inventory": 1},
            {
                "classtype": "CaelumPersistentCharacterState",
                "class:Inventory": {"Owner": 0},
                "class:CaelumPersistentCharacterState": {"LawfulIdentity": 2},
                "inventory": 3,
            },
            {
                "classtype": "CaelumLawfulIdentity",
                "class:CaelumLawfulIdentity": {"Token": "abc"},
            },
            {
                "classtype": "CaelumWorldClock",
                "class:Inventory": {"Owner": 0},
                "class:CaelumWorldClock": {"CampaignQuests": 4},
            },
            {
                "classtype": "CaelumCooperativeQuests",
                "class:CaelumCooperativeQuests": {"Revision": 2},
            },
        ],
    }


class Recovery(unittest.TestCase):
    def test_owner_and_ledger(self):
        data = archive(sample())
        level = unpack(data)[2]
        self.assertEqual(native_identity(level, 0), "abc")
        require_world_ledger(level, 0)
        self.assertEqual(migrate(migrate(data)), migrate(data))

    def test_script_reference_case(self):
        level = sample()
        level["objects"][1]["class:CaelumPersistentCharacterState"] = {
            "lawfulidentity": 2
        }
        level["objects"][3]["class:CaelumWorldClock"] = {"campaignquests": 4}
        self.assertEqual(native_identity(level, 0), "abc")
        require_world_ledger(level, 0)

    def test_ambiguous_bindings(self):
        level = sample()
        level["objects"][1]["class:CaelumPersistentCharacterState"][
            "lawfulidentity"
        ] = 3
        with self.assertRaises(ProfileError):
            native_identity(level, 0)
        level = sample()
        level["objects"][3]["class:CaelumWorldClock"]["campaignquests"] = 2
        with self.assertRaises(ProfileError):
            require_world_ledger(level, 0)

    def test_invalid_map_name(self):
        with self.assertRaises(ProfileError):
            validate_anchor(archive(sample(), {"Current Map": 1}), 0)

    def test_invalid_body(self):
        level = sample()
        level["objects"][0] = None
        with self.assertRaises(ProfileError):
            validate_anchor(archive(level), 0)

    def test_other_slot_cannot_alias_owner(self):
        for index in (False, -1, 0, 88):
            level = sample()
            level["players"].append({"mo": index, "class": "CaelumPlayer"})
            with self.subTest(index=index), self.assertRaises(ProfileError):
                personal_record(level, 1)

    def test_inventory_shape(self):
        for bad in (
            None,
            [],
            {"class:Inventory": None},
            {
                "class:Inventory": {"Owner": False},
                "classtype": "CaelumPersistentCharacterState",
                "class:CaelumPersistentCharacterState": {},
            },
        ):
            level = sample()
            level["objects"][1] = bad
            with self.subTest(inventory=bad), self.assertRaises(ProfileError):
                personal_record(level, 0)

    def test_invalid_transfer_references(self):
        adapter = PersonalGraph(None)
        for bad in (False, -1, [], 45):
            level = sample()
            level["objects"][0]["inventory"] = bad
            with self.subTest(inventory=bad), self.assertRaises(ProfileError):
                adapter.transfer_ready(level, 0)
        for bad in (False, -1, [], 45):
            level = sample()
            level["objects"][3]["class:CaelumWorldClock"]["TravelVote"] = bad
            with self.subTest(vote=bad), self.assertRaises(ProfileError):
                adapter.transfer_ready(level, 0)

    def test_invalid_transfer_slots(self):
        adapter = PersonalGraph(None)
        for slot in (-1, False, 1):
            with self.subTest(slot=slot), self.assertRaises(ProfileError):
                adapter.transfer_ready(sample(), slot)

    def test_migration_shape(self):
        for data in (archive([]), archive(sample(), [])):
            with self.assertRaises(ValueError):
                migrate(data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
