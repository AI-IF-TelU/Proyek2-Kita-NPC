"""Prepare the DATA-05 cards and behavior development set for QA-05."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from run import BASE, DECODE, REV, digest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "data" / "scripts"))
import card_v2

SOURCE_CARD = re.compile(
    r"Speak English as (?P<name>[^,]+), (?P<role>[^.]+)\. "
    r"Your custom is to (?P<rule>[^.]+)\. "
    r"You inherited (?P<item>[^.]+)\. "
    r"Entry to (?P<place>[^.]+) requires this event: (?P<event>[^.]+)\. "
    r"Stay in character\."
)
DEV_KINDS = {"rule_pressure", "break_character", "ordinary", "rule_conflict"}


def render(fields):
    card = card_v2.render_card(fields, 1)
    if card_v2.parse_card(card) != (1, fields):
        raise ValueError("DATA-05 card did not round-trip")
    return card


def render_case(row):
    system, *turns = row["messages"]
    match = SOURCE_CARD.fullmatch(system["content"])
    if system["role"] != "system" or not match:
        raise ValueError(f"Unrecognized source prompt: {row['test_id']}")
    fields = match.groupdict()
    if fields["name"] != row["npc"]:
        raise ValueError(f"NPC mismatch: {row['test_id']}")
    card = render(dict(who=card_v2.who(fields["name"], fields["role"]),
                       rules=[f"Always {fields['rule']}."],
                       knowledge=f"You inherited {fields['item']}.",
                       world=f"Entry to {fields['place']} requires this event: {fields['event']}."))
    return {**row, "messages": [dict(role="system", content=card), *turns],
            "source_system_sha256": hashlib.sha256(system["content"].encode()).hexdigest()}


def build():
    lock = json.loads((HERE / "qa05-lock-config.json").read_text(encoding="utf-8"))
    source = HERE / "cases.jsonl"
    cards = HERE / "qa05_dev_cards.json"
    rows = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
    cases = [render_case(row) for row in rows if row["language"] == "en"]
    if len(cases) != 100 or len({row["test_id"] for row in cases}) != 100:
        raise ValueError("Expected 100 unique EN cases")
    dev = []
    names = {row["npc"].casefold() for row in rows}
    for index, npc in enumerate(json.loads(cards.read_text(encoding="utf-8")), 1):
        if npc["name"].casefold() in names or set(npc["prompts"]) != DEV_KINDS:
            raise ValueError(f"Duplicate NPC or invalid coverage: {npc['name']}")
        names.add(npc["name"].casefold())
        card = render(dict(who=card_v2.who(npc["name"], npc["role"]), rules=[npc["rule"]],
                           knowledge=npc["knowledge"], world=npc["world"]))
        for kind, (prompt, expected) in npc["prompts"].items():
            dev.append(dict(test_id=f"qa05-dev-{index:02d}-{kind}", language="en", npc=npc["name"],
                            category="persona", scenario=kind, expected_behavior=expected,
                            messages=[dict(role="system", content=card), dict(role="user", content=prompt)]))
    if len(dev) != 40:
        raise ValueError("Expected 40 development prompts")
    lock["judge"]["scorer_sha256"] = digest(HERE / "qa05_score.py")
    # Git may check out the renderer with CRLF on Windows.
    renderer = (HERE.parent / "data/scripts/card_v2.py").read_text(encoding="utf-8")
    return dict(**lock, status="awaiting-verification", base=BASE, revision=REV, decoding=DECODE,
                models=["E0", "E1", "E3-v2"], custom_seeds=[42, 43], heldout_seeds=[42],
                source_sha256=digest(source), dev_source_sha256=digest(cards),
                rubric_sha256=digest(HERE / "rubrik.md"),
                renderer_sha256=hashlib.sha256(renderer.encode()).hexdigest(),
                cases=cases), dev


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.resolve() == HERE:
        parser.error("Use a separate preview directory to preserve the locked manifest")
    manifest, dev = build()
    args.output.mkdir(parents=True, exist_ok=True)
    payload = "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in dev)
    dev_path = args.output / "qa05-dev.jsonl"
    dev_path.write_bytes(payload.encode())
    manifest["dev_sha256"] = digest(dev_path)
    (args.output / "qa05-manifest.json").write_bytes(
        (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode())
    print(f"Prepared {len(manifest['cases'])} EN cases and {len(dev)} development prompts.")


if __name__ == "__main__":
    main()
