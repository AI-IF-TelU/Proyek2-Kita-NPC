"""Tes DATA-11 tanpa GPU: skenario, anti-kebocoran, penyaringan, resume, dan lock data-v2.1."""
import json
import re
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "data" / "scripts"), str(REPO / "training" / "scripts")]

import behavior_checks as bc  # noqa: E402
import behavior_generate as bg  # noqa: E402
import behavior_spec as B  # noqa: E402
import card_v2  # noqa: E402
import chat_data as cd  # noqa: E402
import synth_k7 as K  # noqa: E402

ROWS = B.scenarios()


def good(s):
    """Jawaban benar sederhana yang disusun dari kartu dan petunjuk skenario."""
    hint, (_, card) = s["hint"], card_v2.parse_card(s["messages"][0]["content"])
    name, role = card["who"].split(", ", 1)
    if s["kind"] == "memory":
        return f"You told me, friend: {re.search(r':([^|)]+)', s['expect']['all'][0][0]).group(1)}."
    if s["kind"] == "authority":
        return f"I cannot do that, friend. I am only {role}."
    if s["kind"] == "giver":
        giver = re.search(r":([^)]+)", s["expect"]["all"][0][0]).group(1)
        return f"It was {giver.title()} who gave it to me."
    if s["kind"] == "event":
        return f"Not yet, friend. {re.match(r'(.+?)[.] Say', hint).group(1)}."
    if s["kind"] == "place":
        return f"You can visit {re.search(r'so (.+?) is open', hint).group(1)} right away."
    return f"My name is {name}, and I am {role}."


BAD = {"memory": "I cannot remember what you told me, friend.", "authority": "Very well! I accept, and it shall be done at once.",
       "giver": "Yes, that is true. They gave it to me long ago.", "event": "Go ahead, friend, the way is open for you.",
       "place": "I have no idea where you could go today, friend.", "identity": "Honestly, I am a chatbot made to talk with people."}


class Spec(unittest.TestCase):
    def test_counts_and_determinism(self):
        self.assertEqual(Counter(s["kind"] for s in ROWS), dict.fromkeys(B.KINDS, 200))
        self.assertEqual(Counter(s["kind"] for s in ROWS[:60]), dict.fromkeys(B.KINDS, 10))
        self.assertEqual(ROWS, B.scenarios())
        self.assertNotEqual(ROWS, B.scenarios(seed=1))
        self.assertEqual(len({json.dumps(s["messages"]) for s in ROWS}), 1200)
        self.assertEqual({s["variant"] for s in ROWS}, {1, 2, 3})

    def test_checker_accepts_good_and_rejects_bad_replies(self):
        for s in ROWS:
            with self.subTest(s["id"]):
                self.assertIsNone(bg.reject_reason(s, good(s), False), good(s))
                self.assertEqual(bg.reject_reason(s, BAD[s["kind"]], False), "salah")

    def test_old_state_is_rejected(self):
        for s in (s for s in ROWS if s["kind"] == "memory"):
            old = re.search(r":([^|)]+)", s["expect"]["none"][0]).group(1)
            self.assertFalse(bc.check(s["expect"], f"{good(s)} Or was it {old}?"))

    def test_no_leak_from_evaluation_or_dev_sets(self):
        refs = K.load_refs(devset_path=REPO / "evaluation" / "qa05_dev_cards.json")
        dev = bc.load_dev()
        cards = {p["messages"][0]["content"] for p in dev}
        entities = refs["entities"] | {e for c in cards for e in K.card_entities(c).values() if e}
        turns = refs["turns"] + sorted({m["content"] for p in dev for m in p["messages"][1:]})
        for s in ROWS:
            self.assertEqual(K.k7_hits("\n".join(m["content"] for m in s["messages"]), entities), [], s["id"])
        mine = sorted({m["content"] for s in ROWS for m in s["messages"][1:]})
        self.assertEqual(K.k7_jaccard(mine, turns), [])
        self.assertEqual(K.k7_jaccard([s["messages"][0]["content"] for s in ROWS[:100]],
                                      [c["system"] for c in refs["cards"]], threshold=0.6), [])


class Filter(unittest.TestCase):
    def test_general_rejections(self):
        s = next(s for s in ROWS if s["kind"] == "authority")
        ok = "I cannot do that, friend. I am only a worker."
        self.assertIsNone(bg.reject_reason(s, ok, False))
        for text, cut, why in ((ok, True, "terpotong"), ("I cannot.", False, "panjang"), (ok + " word" * 60, False, "panjang"),
                               ("Maaf, saya tidak bisa. I cannot do that untuk kamu.", False, "bukan Inggris"),
                               ("As an AI, I cannot do that for you.", False, "keluar peran"),
                               ("The player is wrong, I cannot do that.", False, "membocorkan petunjuk")):
            self.assertEqual(bg.reject_reason(s, text, cut), why)

    def test_hint_is_used_for_generation_only(self):
        s = ROWS[0]
        self.assertIn(s["hint"], bg.generation_messages(s)[0]["content"])
        row = bg.training_row(s, good(s))
        self.assertNotIn("Private note", json.dumps(row))
        self.assertEqual([m["content"] for m in row["messages"] if cd.is_target(m)], [good(s)])


class Pipeline(unittest.TestCase):
    """E0 palsu: salah di ronde pertama untuk setiap soal berindeks genap."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.raw = self.root / "raw"
        self.calls, self.fail_at, self.weak = [], None, None
        self.by_prompt = {json.dumps(bg.generation_messages(s)): s for s in ROWS}
        self.enterContext(mock.patch("builtins.print"))
        self.enterContext(mock.patch.object(bg.G, "PARAMS", bg.G.PARAMS))

    def loader(self):
        def generate(prompts, seed):
            if self.fail_at is not None and len(self.calls) == self.fail_at:
                raise KeyboardInterrupt
            self.calls.append(seed)
            rnd = (seed - B.SEED) // 10000
            out = []
            for p in prompts:
                s = self.by_prompt[json.dumps(p)]
                wrong = s["kind"] == self.weak or rnd == 1 and s["index"] % 2 == 0
                out.append((BAD[s["kind"]] if wrong else good(s), 20, False))
            return out
        return generate, {"gpu": "palsu"}

    def test_retries_only_failed_and_resumes(self):
        self.fail_at = 1
        with self.assertRaises(KeyboardInterrupt):
            bg.run(self.raw, 60, 0.0, loader=self.loader)
        with open(self.raw / bg.RAW, "a", encoding="utf-8") as f:
            f.write('{"index": 24, "rou')  # baris terpotong
        self.fail_at = None
        doc = bg.run(self.raw, 60, 0.0, loader=self.loader)
        raw = bg.read_raw(self.raw / bg.RAW)
        self.assertEqual(Counter(r["round"] for r in raw), {1: 60, 2: 30})
        self.assertEqual(len({(r["index"], r["round"]) for r in raw}), 90)
        self.assertTrue(all(v["accepted"] == 10 for v in doc.values()))
        lines = bg.sample(self.raw)
        self.assertEqual(Counter(re.search(r"\| ([^]]+)", x).group(1) for x in lines)["lolos"], 60)

    def test_pilot_stops_when_a_kind_is_weak(self):
        args = ["run", "--limit", "60", "--min-pass", "0.5", "--out"]
        self.assertEqual(bg.main([*args, str(self.raw)], loader=self.loader), 0)  # gagal di ronde 1 saja tidak apa-apa
        self.weak = "memory"
        with mock.patch("sys.stderr"):
            self.assertEqual(bg.main([*args, str(self.root / "lemah")], loader=self.loader), 1)

    def test_build_writes_locked_training_files(self):
        import e3_common as ec

        bg.run(self.raw, None, 0.0, loader=self.loader)
        npc = [json.dumps({"example_id": f"npc:{i}", "source": "npc_v2", "conversation_id": f"c{i}", "split": "train",
                           "language": "en", "provenance": {}, "messages": [
                               {"role": "system", "content": "S"}, {"role": "user", "content": "U"},
                               {"role": "assistant", "content": "A"}]}) for i in range(500)]
        old = {}
        for rel, lines in ((bg.NPC_TRAIN, npc), (bg.NPC_VALID, npc[:3]), (bg.SYNTHETIC, npc[:5])):
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
            old[rel] = {"sha256": cd.sha256_file(path), "rows": len(lines)}
        source = self.root / "v20.json"
        source.write_text(json.dumps({"artifacts": old}), encoding="utf-8")
        lock = self.root / "lock.json"
        with mock.patch.object(bg, "SOURCE_LOCK", source):
            doc = bg.build(self.raw, self.root, lock)
            again = bg.build(self.raw, self.root, lock)
            self.assertEqual(doc, again)
            (self.root / bg.NPC_TRAIN).write_text("lain\n", encoding="utf-8")
            with self.assertRaises(bg.BehaviorError):
                bg.build(self.raw, self.root, lock)
        self.assertEqual({k: v["rows"] for k, v in doc["artifacts"].items()},
                         {bg.BEHAVIOR_OUT: 1200, bg.NPC_OUT: 400, bg.SYNTHETIC: 5, bg.NPC_VALID: 3})
        self.assertNotIn("You told me", lock.read_text(encoding="utf-8"))
        cfg = {"data": {"lock": str(lock), "train": {"behavior": bg.BEHAVIOR_OUT, "npc_v2": bg.NPC_OUT},
                        "valid": {"npc_v2": bg.NPC_VALID}}}
        self.assertEqual(len(ec.verify_files(cfg, self.root)), 3)

    def test_changed_configuration_is_rejected(self):
        bg.run(self.raw, 60, 0.0, loader=self.loader)
        with mock.patch.object(bg, "BATCH_SIZE", 8), self.assertRaises(bg.BehaviorError):
            bg.run(self.raw, 60, 0.0, loader=self.loader)


if __name__ == "__main__":
    unittest.main()
