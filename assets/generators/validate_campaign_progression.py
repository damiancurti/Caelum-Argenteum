"""Audit authored campaign structure; unresolved design is not runtime completion.

Run without arguments for the current planning audit. --require-complete rejects
the open authoring fields; it is a delivery gate, not the default project check.
This reads data only and neither generates runtime gates nor changes saves.
"""
from pathlib import Path
import argparse
import json
import sys

try:
    from .campaign_atlas import destinations
except ImportError:
    from campaign_atlas import destinations

ROOT = Path(__file__).resolve().parents[2]


def audit(plan):
    errors = []
    pending = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    chapters = plan["chapters"]
    chapter_ids = [row["id"] for row in chapters]
    check(len(chapter_ids) == len(set(chapter_ids)), "Duplicate chapter IDs")
    check(plan["chapter_order"] == chapter_ids, "Chapter order differs from the authored sequence")
    check([row["major_essences"] for row in chapters] == [1, 7, 7, 7], "Canonical Major distribution changed")
    check(sum(row["major_essences"] for row in chapters) == plan["targets"]["major_essences"], "Major total differs from target")
    cards = json.loads((ROOT / "assets/manifests/tarot_78_v4369.json").read_text(encoding="utf-8-sig"))["cards"]
    card_ids = {row["card_id"] for row in cards}
    check(card_ids == set(range(78)), "Existing Tarot manifest must cover IDs 0..77")
    majors = {row['card_id'] for row in cards if row['arcana'] == 'major'}
    assigned_majors = [card for chapter in chapters for card in chapter['major_essence_ids']]
    check(len(assigned_majors) == len(set(assigned_majors)) and set(assigned_majors) == majors,
          "Chapter Major assignments must cover each canonical identity once")
    for chapter in chapters:
        check(len(chapter['major_essence_ids']) == chapter['major_essences'], "Chapter Major count differs from its assignments")
        check(set(map(int, chapter['major_story_anchors'])) <= set(chapter['major_essence_ids']), "Story anchor belongs to a different chapter")
    check(plan["targets"]["minor_essences"] == sum(row["arcana"] == "minor" for row in cards), "Minor total differs from manifest")
    check(plan["progression_policy"]["final_card_id"] == 21, "Canonical final World card changed")
    route = plan["established_route"]
    nodes = {row["id"]: row for row in route["nodes"]}
    check(len(nodes) == len(route["nodes"]), "Duplicate opening-route node IDs")
    check(route["entry"] in nodes, "Opening-route entry missing")
    placed = [row["essence_id"] for row in nodes.values()]
    check(len(placed) == len(set(placed)), "Duplicate opening essence placement")
    check({row["map"]: row["essence_id"] for row in nodes.values()} == {"MAP01": 0, "MAP02": 36, "MAP03": 60}, "Accepted opening essence placements changed")
    for node in nodes.values():
        check(node["chapter"] in chapter_ids, f"Unknown chapter for {node['id']}")
        check(node["essence_id"] in card_ids, f"Unknown essence for {node['id']}")
        check((ROOT / "src/maps" / (node["map"] + ".wad")).is_file(), f"Missing established map {node['map']}")
    for edge in route["edges"]:
        check(edge["from"] in nodes and edge["to"] in nodes, "Unknown opening-route endpoint")
    reachable = {route["entry"]} if route["entry"] in nodes else set()
    while True:
        expanded = reachable | {edge["to"] for edge in route["edges"] if edge["from"] in reachable and edge["to"] in nodes}
        if expanded == reachable:
            break
        reachable = expanded
    check(reachable == set(nodes), "Unreachable opening-route node")
    for chapter in chapters:
        pending.extend(f"{chapter['id']}: {item}" for item in chapter.get("unresolved", []))
    finale = plan["finale"]
    check(finale['requirement_checkpoint'] == 'before_selene_combat_on_moon', "Approved requirements belong before Selene, already on the Moon")
    check(finale['lunar_travel_requires_finale_eligibility'] is False, "Do not require the lunar World essence before lunar travel")
    world = finale['world_acquisition']
    check(world['region'] == 'Moon', "World acquisition belongs on the Moon")
    check(set(world['requires_acquired_essence_ids']) == card_ids - {plan['progression_policy']['final_card_id']}, "World must require the other77 essences without requiring itself")
    check(world['grant_automatically'] is False, "Chapter allocation does not automatically grant an essence")
    check(finale["condition_operator"] == "AND", "Finale must combine reputation AND acquired essences")
    for field in ("reputation_track", "reputation_minimum", "acquired_essence_minimum", "mandatory_essence_ids", "cooperative_eligibility"):
        if finale[field] is None:
            pending.append("finale: " + field)
    if finale["acquired_essence_minimum"] is not None:
        check(finale["acquired_essence_minimum"] == len(card_ids), "Approved finale requires all acquired essences")
        check(set(finale["mandatory_essence_ids"]) == card_ids, "Finale mandatory identities do not cover the catalogue")
        check(finale["acquired_essence_minimum"] == finale["existing_deity_damage_power"]["required_acquired_essences"], "Finale and existing deity-damage requirements differ")
        check(finale.get("reputation_track_operator") == "ANY", "Finale reputation requires any one approved faction")
        check(finale.get("faction_membership_required") is False, "Finale must not add faction membership")
    cooperative = finale["cooperative_eligibility"]
    if cooperative is not None:
        check(cooperative["operator"] == "ANY_PARTICIPANT", "Finale requires one eligible participant")
        check(cooperative["same_participant_must_meet_both_requirements"] is True, "Do not aggregate partial requirements across players")
        check(cooperative["group_travel_consent_required"] is True, "Finale travel retains group consent")
        check(cooperative["copy_personal_essences_or_reputation"] is False, "Finale entry must not copy personal progress")
    unassigned = sorted(card_ids - {r["carta_id"] for r in destinations()})
    if unassigned:
        pending.append(f"Campaign destinations without an essence assignment: {unassigned}")
    pending.append("Full regional geographic/ability graph and circular-lock audit remain unauthored")
    check(not plan["runtime_enabled"], "This authoring plan must not silently enable runtime behavior")
    return {"issue": plan["issue"], "errors": errors, "pending_authoring": pending,
            "opening_nodes_reachable": sorted(reachable), "unassigned_campaign_essence_ids": unassigned,
            "scope": "Static opening graph and canonical count audit; no full-campaign reachability or native acceptance claim"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    plan = json.loads((ROOT / "assets/campaign/PROGRESSION.json").read_text(encoding="utf-8"))
    result = audit(plan)
    print(json.dumps(result, indent=2))
    return int(bool(result["errors"] or (args.require_complete and result["pending_authoring"])))


if __name__ == "__main__":
    sys.exit(main())
