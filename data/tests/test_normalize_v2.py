"""Tes DATA-05: normalize_v2.py dengan fixture sintetis, tanpa data asli, tokenizer, atau jaringan."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_sources as a  # noqa: E402
import card_v2 as C  # noqa: E402
import normalize_v2 as N  # noqa: E402
import validate_v2 as V  # noqa: E402

LONG_BIO = " ".join(f"Zorvak counted crate number {i} beside the quiet harbor wall at dusk again." for i in range(30))


def npc_prompt(name, bio, loc):
    return (f"Enter roleplay mode. You are {name}. Background: {bio} Current Location: {loc} "
            "Roleplaying Instructions: - Zq rule one. - Zq rule two.")


def info_row(name, bio, loc, extracted):
    return {"System Prompt": npc_prompt(name, bio, loc), "Character Bio": bio, "Location Description": loc,
            "Extracted Info": extracted}


INFO = [
    info_row("Zorvak", "Zorvak is a gruff ferryman. Zorvak never ferries anyone after midnight. "
             "His courage never fades.", "A foggy pier. Ropes creak in the wind.",
             "Character Name: Zorvak, Character Biography: Zorvak is a gruff ferryman of the river. "
             "He owns a cracked green lantern. Sample Question: Why? Zorvak's response: Because. "
             "Current Emotion: Wary"),
    info_row("Mirelle", LONG_BIO, "A salt market. " * 40,
             "Character Name: Mirelle, Character Biography: Mirelle sells salt. Current Emotion: Calm"),
    info_row("Unused", "Unused bio.", "Nowhere.", "Character Name: Unused, Character Biography: Unused."),
]

LIGHT_RAW = {
    "data/train-00000-of-00001.parquet": [
        {"characters": {"self_name": "guard", "partner_name": "king",
                        "self_persona": "I guard the gate. I always polish my spear at dawn."},
         "setting": {"name": "Gate House", "description": "A cold stone room."}, "dialogue": ["x"]},
        {"characters": {"self_name": "a knight", "partner_name": "squire", "self_persona": "I ride far."},
         "setting": {"name": "Field", "description": "Open grass."}, "dialogue": ["y"]},
    ],
    "data/valid-00000-of-00001.parquet": [
        {"characters": {"self_name": "rat", "partner_name": "cat", "self_persona": "I hide."},
         "setting": {"name": "Cellar", "description": "Damp."}, "dialogue": ["z"]},
    ],
    "data/test-00000-of-00001.parquet": [],
}


def v1_npc(i, info):
    eid = f"npc_v2:{i:05d}"
    return {"example_id": eid, "source": "npc_v2", "conversation_id": eid, "split": "unassigned",
            "messages": [{"role": "system", "content": info["System Prompt"]},
                         {"role": "assistant", "content": "Well met, stranger."},
                         {"role": "user", "content": "Can you take me across?"},
                         {"role": "assistant", "content": "[grunts] Not tonight. The river is high."}],
            "provenance": {"repo": "r", "revision": "v", "file": "npc_dialogue.jsonl", "row_index": i,
                           "content_sha256": f"{i:064x}", "transforms": ["first_user_to_system"]}}


def v1_light(split, i, turns):
    file = f"data/{split}-00000-of-00001.parquet"
    eid = f"light:{split}:{i:05d}"
    return {"example_id": eid, "source": "light", "conversation_id": eid, "split": split,
            "messages": [{"role": "system", "content": "Character: x.\ny\nSetting: z. w\nTalking to: q."}] + [
                {"role": "assistant" if j % 2 == 0 else "user", "content": t} for j, t in enumerate(turns)],
            "provenance": {"repo": "r", "revision": "v", "file": file, "row_index": i,
                           "content_sha256": a.text_hash(LIGHT_RAW[file][i]),
                           "transforms": ["speaker_by_parity_even_self"]}}


def fake_tokenizer(per_text=None):
    return lambda: ((lambda texts: [per_text or len(t.split()) for t in texts]), {"available": True})


class Fixture:
    """Direktori sementara berisi masukan DATA-02 sintetis dan jalur keluaran."""

    def __init__(self, d: Path, light=None, protected=("light:valid:00000",)):
        self.d = d
        self.in_dir = d / "processed"
        self.in_dir.mkdir()
        npc = [v1_npc(0, INFO[0]), v1_npc(1, INFO[1])]
        light = light or [v1_light("train", 0, ["Halt. (raises spear) Who goes there?", "A friend.",
                                                  "Then pass, friend, and mind the mud by the gate."]),
                          v1_light("train", 1, ["Onward to the field, my squire, before dusk falls on us."]),
                          v1_light("valid", 0, ["I hide in the cellar where the cat never comes looking."])]
        stats = {}
        for src, rows in (("npc_v2", npc), ("light", light)):
            p = self.in_dir / f"{src}.jsonl"
            p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
            stats[src] = {"output": {"sha256": a.sha256_file(p)}}
        self.stats = d / "DATA-02-stats.json"
        self.stats.write_text(json.dumps(stats), encoding="utf-8")
        self.manifest = d / "DATA-03-manifest.json"
        self.manifest.write_text(json.dumps({"ids": {"npc_v2": {"valid": [], "test": []},
                                                     "light": {"valid": list(protected), "test": []}}}),
                                 encoding="utf-8")
        self.out = {"out_dir": d / "out", "stats_path": d / "audit" / "DATA-05-stats.json",
                    "example_path": d / "audit" / "DATA-05-kartu-contoh.json",
                    "rules_sample_path": d / "samples" / "rules.md", "paren_sample_path": d / "samples" / "paren.md"}

    def kwargs(self, **over):
        kw = {"in_dir": self.in_dir, "data02_stats": self.stats, "manifest_path": self.manifest,
              "raw_loader": lambda: (INFO, LIGHT_RAW), "tokenizer": fake_tokenizer(), **self.out}
        kw.update(over)
        return kw

    def outputs(self):
        paths = [self.out["out_dir"] / "npc_v2.jsonl", self.out["out_dir"] / "light.jsonl",
                 self.out["stats_path"], self.out["example_path"], self.out["rules_sample_path"],
                 self.out["paren_sample_path"]]
        return {p.name: p.read_bytes() if p.exists() else None for p in paths}

    def rows(self, src):
        return V.read_jsonl(self.out["out_dir"] / f"{src}.jsonl")


def run_main(**kw):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = N.main([], **kw)
    return code, out.getvalue()


class Actions(unittest.TestCase):
    def test_forms_become_single_star(self):
        cases = {"[smiles] Hello.": "*smiles* Hello.", "**waves** Hi.": "*waves* Hi.", "_nods_ Yes.": "*nods* Yes.",
                 "(sighs) Fine.": "*sighs* Fine.", "Fine. (sighs)": "Fine. *sighs*", "*bows* Sir.": "*bows* Sir.",
                 "[ grins ] Ok.": "*grins* Ok.", "Hm. *[Zed laughs dryly.]* Fine.": "Hm. *Zed laughs dryly.* Fine.",
                 "*(bows low)* Sir.": "*bows low* Sir.", "**[waves]** Hi.": "*waves* Hi."}
        for src, want in cases.items():
            self.assertEqual(N.normalize_actions(src)[0], want, src)

    def test_speech_is_not_changed(self):
        for text in ("I went there (yesterday) to buy bread.", "Use snake_case_names here.", "Rate: 5 * 3 * 2.",
                     "Plain words only.", "Welcome, [player name].", "[NPC responds, showing zq] Ok.",
                     "[Insert class here]", "Hello *[player name]* there."):
            self.assertEqual(N.normalize_actions(text), (text, []), text)

    def test_nonconforming(self):
        self.assertTrue(N.action_nonconforming("*a* hi *b*"))
        self.assertTrue(N.action_nonconforming("*" + " ".join(["w"] * 16) + "* hi"))
        self.assertFalse(N.action_nonconforming("*" + " ".join(["w"] * 15) + "* hi"))
        self.assertFalse(N.action_nonconforming("no action"))


class ActionLimitReviewDarel(unittest.TestCase):
    """Revisi Darel DATA-05: batas aksi berlaku di giliran user dan assistant, tanpa mengubah ucapan."""

    def test_emphasis_is_not_an_action(self):
        cases = {"Why think *I* fit that? *shrugs* Fine.": "Why think I fit that? *shrugs* Fine.",
                 "If you *do* find it, *grins* tell me.": "If you do find it, *grins* tell me.",
                 "Is it *mine*? *frowns*": "Is it mine? *frowns*"}
        for src, want in cases.items():
            text, forms = N.normalize_actions(src)
            self.assertEqual(text, want, src)
            self.assertIn("emphasis", forms)
            self.assertFalse(N.action_nonconforming(text))
        for keep in ("Well, *sighs* fine.", "*nods* Yes.", "Fine. *smiles warmly*"):
            self.assertEqual(N.normalize_actions(keep)[0], keep)

    def test_adjacent_actions_merged_when_short(self):
        self.assertEqual(N.normalize_actions("Zq. *woof* *wags tail.*")[0], "Zq. *woof, wags tail.*")
        long_pair = "*" + " ".join(["zq"] * 8) + "* *" + " ".join(["qz"] * 8) + "*"
        self.assertEqual(N.normalize_actions(long_pair)[0], long_pair)
        self.assertTrue(N.action_nonconforming(long_pair))
        split = "*bows* Hello there. *waves*"
        self.assertEqual(N.normalize_actions(split)[0], split)
        self.assertTrue(N.action_nonconforming(split))

    def test_user_turn_counts(self):
        turns, tr, _ = N.convert_turns("light", [{"role": "assistant", "content": "Hi."},
                                                 {"role": "user", "content": "So *I* ask *you*. *bows*"}])
        self.assertEqual(turns[1]["content"], "So I ask you. *bows*")
        self.assertIn("emphasis_unstarred", tr)


class RulesReviewDarel(unittest.TestCase):
    """Revisi Darel DATA-05: rules NPC hanya kebiasaan/larangan eksplisit dari bio."""

    def test_explicit_habit_in_bio_becomes_rule(self):
        info = info_row("Tovin", "Tovin is a bell ringer. Tovin never skips the evening bell. "
                        "He always sweeps the zq steps at noon.", "A tower.",
                        "Character Name: Tovin, Character Biography: Tovin is a bell ringer.")
        parts, _ = N.npc_parts("Tovin", info)
        self.assertEqual(parts["rules"], ["Tovin never skips the evening bell.",
                                          "He always sweeps the zq steps at noon."])
        self.assertEqual(parts["persona"], ["Tovin is a bell ringer."])

    def test_personality_or_past_bio_has_no_rules(self):
        bio = ("Tovin is always ready with a joke. Though he never forgets a face, he rarely speaks. "
               "He never knew his father. Despite his age, Tovin never backs down. "
               "His gaze is cold, yet he would never admit any zq fear. "
               "Driven by zq wanderlust, Tovin always welcomes a new road.")
        info = info_row("Tovin", bio, "A tower.", "Character Name: Tovin, Character Biography: Tovin rings.")
        parts, _ = N.npc_parts("Tovin", info)
        self.assertEqual(parts["rules"], [])
        self.assertEqual(parts["persona"], N.sentences(bio))


class Loss(unittest.TestCase):
    def test_npc_greeting_is_context(self):
        turns, tr, reasons = N.convert_turns("npc_v2", [
            {"role": "assistant", "content": "Hello."}, {"role": "user", "content": "Hi."},
            {"role": "assistant", "content": "*a* two *b*"}, {"role": "user", "content": "Ok."},
            {"role": "assistant", "content": "Good."}])
        self.assertEqual([m.get("loss") for m in turns], [False, None, False, None, True])
        self.assertNotIn("loss", turns[1])
        self.assertEqual(dict(reasons), {"greeting": 1, "action_nonconforming": 1})
        self.assertIn("loss_false_greeting", tr)

    def test_placeholder_turn_is_context(self):
        turns, _, reasons = N.convert_turns("npc_v2", [
            {"role": "user", "content": "Zq calls, [Player Name] here."},
            {"role": "assistant", "content": "Welcome, [player name]."}, {"role": "user", "content": "Hi."},
            {"role": "assistant", "content": "Good to see you."}])
        self.assertEqual(turns[0]["content"], "Zq calls, [Player Name] here.")
        self.assertEqual([m.get("loss") for m in turns], [None, False, None, True])
        self.assertEqual(dict(reasons), {"placeholder": 1})

    def test_light_first_turn_stays_target_in_data05(self):
        turns, _, reasons = N.convert_turns("light", [{"role": "assistant", "content": "Hello."}])
        self.assertTrue(turns[0]["loss"])
        self.assertEqual(reasons, {})


class Rules(unittest.TestCase):
    def test_clear_habits_are_rules(self):
        for s, names in (("I always sweep the stairs at noon.", set()), ("I will always guard the mill.", set()),
                         ("Tovin never skips the evening bell.", {"Tovin"}), ("He will never sell the old boat.", set()),
                         ("She refuses to lend her key.", set()), ("I would never burn a letter.", set())):
            self.assertTrue(N.is_rule(s, names), s)

    def test_doubtful_stays_in_persona(self):
        for s in ("Her courage never fades.", "I can never swim.", "He never knew his uncle.",
                  "Music has always been part of her.", "He is always ready to help.", "They will never catch me.",
                  "Never resting, he walks.", "Honor always comes first.", "I will never know rest.",
                  "Do you always lie?", "Tovin's dog always follows him.", "I always win at cards."):
            self.assertFalse(N.is_rule(s, {"Tovin"}), s)


class Card(unittest.TestCase):
    def test_fit_card_is_extractive_and_bounded(self):
        parts = {"who": "Mirelle", "persona": N.sentences(LONG_BIO), "rules": [], "knowledge": [],
                 "world": N.sentences("A salt market. " * 40), "partner": "the traveler"}
        fields, summarized = N.fit_card(parts)
        self.assertTrue(summarized)
        for v in C.VARIANTS:
            self.assertLessEqual(C.word_count(C.render_card(fields, v)), 180)
        for k in ("persona", "world"):
            kept = N.sentences(fields[k])
            self.assertGreaterEqual(len(kept), 1)
            self.assertEqual(kept, parts[k][:len(kept)])  # awalan kalimat sumber, tanpa kalimat baru

    def test_light_name_article(self):
        self.assertEqual(N.light_name("guard"), "the guard")
        self.assertEqual(N.light_name("a  knight"), "a knight")
        self.assertEqual(N.light_name("The king"), "The king")

    def test_npc_role(self):
        self.assertEqual(N.npc_role("Dovrik", "Dovrik is a stern salt merchant from the dunes, Vell."),
                         "a stern salt merchant from the dunes")
        self.assertEqual(N.npc_role("Pell Marrow", "Pell is a young cartographer who is famous."),
                         "a young cartographer")
        self.assertIsNone(N.npc_role("Dovrik", "The town is a maze."))

    def test_npc_card_drops_boilerplate(self):
        parts, flags = N.npc_parts("Zorvak", INFO[0])
        fields, _ = N.fit_card(parts)
        card = C.render_card(fields, 1)
        self.assertTrue(card.startswith("You are Zorvak, a gruff ferryman of the river."))
        for junk in ("Enter roleplay mode", "Roleplaying Instructions", "Sample Question", "Because."):
            self.assertNotIn(junk, card)
        # Revisi Darel DATA-05: larangan eksplisit di bio menjadi rules; deskripsi tetap di persona.
        self.assertEqual(fields["rules"], ["Zorvak never ferries anyone after midnight."])
        self.assertNotIn("Zorvak never ferries", fields["persona"])
        self.assertIn("His courage never fades.", fields["persona"])
        self.assertIn("Current mood: Wary.", fields["persona"])
        self.assertEqual(fields["knowledge"], "He owns a cracked green lantern.")
        self.assertTrue(flags["role"])


class ReviewPr17(unittest.TestCase):
    """Regresi review Darel di PR #17 (c331b50)."""

    def test_first_bio_sentence_is_knowledge_when_not_used_as_role(self):
        info = info_row("Quillan", "Quillan keeps the archive.", "A dusty hall.",
                        "Character Name: Quillan, Character Biography: The brass compass points to the old mill.")
        parts, flags = N.npc_parts("Quillan", info)
        self.assertFalse(flags["role"])
        self.assertEqual(parts["knowledge"], ["The brass compass points to the old mill."])
        # Bila dipakai sebagai peran, kalimat itu tetap dilewati.
        parts, flags = N.npc_parts("Zorvak", INFO[0])
        self.assertTrue(flags["role"])
        self.assertNotIn("Zorvak is a gruff ferryman of the river.", parts["knowledge"])

    def test_same_content_in_all_three_variants(self):
        persona = " ".join(f"Zq step number {i:02d}." for i in range(40))      # 40 x 4 kata
        world = " ".join(f"Zq dock plank {i:02d}." for i in range(10))
        extracted = "Character Name: X, Character Biography: Ropes hang everywhere. Ropes smell of tar."
        names = ("Zorvak", "Mirelle", "Tovinn")  # satu kata, panjang kartu sama
        idx = {}
        for i in range(200):
            idx.setdefault(C.variant_for(f"npc_v2:{i:05d}"), i)
        infos = [info_row(n, persona, world, extracted.replace("X", n)) for n in names]
        rows = {"npc_v2": [v1_npc(idx[v], infos[k]) for k, v in enumerate(C.VARIANTS)], "light": []}
        records, _, _, _ = N.build(rows, infos, LIGHT_RAW)
        parsed = [C.parse_card(r["messages"][0]["content"]) for r in records["npc_v2"]]
        self.assertEqual(sorted(v for v, _ in parsed), [1, 2, 3])
        contents = [{k: x for k, x in f.items() if k != "who"} for _, f in parsed]
        self.assertEqual(contents[0], contents[1])
        self.assertEqual(contents[0], contents[2])
        for _, fields in parsed:
            for v in C.VARIANTS:
                self.assertLessEqual(C.word_count(C.render_card(fields, v)), 180, v)


class ReviewPr17Kedua(unittest.TestCase):
    """Regresi review kedua Darel di PR #17 (42c75bd)."""

    def test_cut_role_keeps_whole_first_sentence(self):
        bio = "Quorra is the miller of Fenhollow, who feeds the river geese. She hums at work."
        info = info_row("Quorra", "Quorra bakes bread.", "A mill.",
                        f"Character Name: Quorra, Character Biography: {bio}")
        parts, flags = N.npc_parts("Quorra", info)
        self.assertTrue(flags["role"])
        self.assertEqual(parts["who"], "Quorra, the miller of Fenhollow")
        self.assertEqual(parts["knowledge"], N.sentences(bio))
        # Peran mencakup seluruh kalimat: kalimat itu tetap dilewati.
        info = info_row("Quorra", "Quorra bakes bread.", "A mill.",
                        "Character Name: Quorra, Character Biography: Quorra is the miller of Fenhollow. "
                        "She hums at work.")
        self.assertEqual(N.npc_parts("Quorra", info)[0]["knowledge"], ["She hums at work."])

    def test_paren_speech_is_kept(self):
        for text in ("Run home now. (If you can.)", "(Is that so?) Fine.", "Go. (I mean it.)",
                     "Wait. (We should hide.)", "Stay. (Trust the ferry.)"):
            self.assertEqual(N.normalize_actions(text), (text, []), text)

    def test_paren_narration_becomes_action(self):
        cases = {"Fine. (He taps the lantern twice.)": "Fine. *He taps the lantern twice.*",
                 "(Zed quickly bows.) Hello.": "*Zed quickly bows.* Hello.",
                 "(Tamsin Vorn moves aside.) Go.": "*Tamsin Vorn moves aside.* Go.",
                 "(Crying softly) Leave.": "*Crying softly* Leave.",
                 "(The door creaks.) Who?": "*The door creaks.* Who?",
                 "Hm. (Zed's eyes narrow.)": "Hm. *Zed's eyes narrow.*",
                 "(sighs) Fine.": "*sighs* Fine.", "Ok. (Nods)": "Ok. *Nods*"}
        for src, want in cases.items():
            self.assertEqual(N.normalize_actions(src)[0], want, src)


class MapInfo(unittest.TestCase):
    def test_exact_and_near(self):
        near = INFO[1]["System Prompt"].replace("harbor", "harbour", 1)
        self.assertEqual(N.map_info([INFO[0]["System Prompt"]], INFO), [(0, 1.0)])
        (i, ratio), = N.map_info([near], INFO)
        self.assertEqual(i, 1)
        self.assertLess(ratio, 1.0)

    def test_unmatched_or_reused_fails(self):
        with self.assertRaises(N.InputError):
            N.map_info([npc_prompt("Ghost", "Nothing.", "Void.")], INFO)
        with self.assertRaises(N.InputError):
            N.map_info([INFO[0]["System Prompt"]] * 2, INFO)


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_success_validates_and_is_byte_identical(self):
        fx = Fixture(self.d)
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        first = fx.outputs()
        self.assertNotIn(None, first.values())
        self.assertEqual(V.validate_rows(fx.rows("npc_v2") + fx.rows("light")), [])
        npc = fx.rows("npc_v2")
        self.assertEqual([m.get("loss") for m in npc[0]["messages"][1:]], [False, None, True])
        self.assertEqual(npc[0]["messages"][3]["content"], "*grunts* Not tonight. The river is high.")
        self.assertTrue(all(r["language"] == "en" for r in npc))
        light = {r["example_id"]: r for r in fx.rows("light")}
        self.assertTrue(light["light:train:00000"]["messages"][0]["content"].count("the guard") == 1)
        self.assertEqual(light["light:train:00000"]["messages"][1]["content"], "Halt. *raises spear* Who goes there?")
        stats = json.loads(first["DATA-05-stats.json"])
        self.assertEqual(stats["npc_v2"]["loss_false_turns"], {"greeting": 2})
        self.assertEqual(stats["light"]["paren_standalone"], {"converted": 1, "kept_as_speech": 0})
        self.assertIn("(raises spear)", first["paren.md"].decode("utf-8"))
        self.assertEqual(stats["light"]["rows_with_rules"], 1)
        self.assertIn("target_words", stats["light"])
        self.assertEqual(sum(stats["light"]["template_variant"].values()), 3)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        self.assertEqual(fx.outputs(), first)

    def test_row_without_target_dropped_unless_protected(self):
        bad = v1_light("train", 1, ["Welcome, [player name]."])
        fx = Fixture(self.d, light=[bad, v1_light("valid", 0, ["I hide quietly in the damp cellar corner."])])
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        stats = json.loads(fx.outputs()["DATA-05-stats.json"])
        self.assertEqual(stats["light"]["rows_dropped_no_target_ids"], ["light:train:00001"])

        d2 = self.d / "p"
        d2.mkdir()
        fx2 = Fixture(d2, light=[bad], protected=("light:train:00001",))
        code, out = run_main(**fx2.kwargs())
        self.assertEqual(code, 1)
        self.assertIn("anggota valid/test", out)
        self.assertEqual(set(fx2.outputs().values()), {None})

    def test_action_review_cuts_or_keeps_protected(self):
        long_act = "*" + " ".join(["zq"] * 16) + "*"
        cut = v1_light("train", 0, ["Halt there, traveler, and state your zq business.", "A friend.",
                                    "Then pass, friend, and mind the zq mud by the gate.",
                                    f"{long_act} Fine.", "Good."])
        cut_all = v1_light("train", 1, ["*bows low* Onward, my squire. *waves at the zq field*"])
        kept = v1_light("valid", 0, [f"I hide here. {long_act}", "Who?", "Only the zq rat, hiding from the cat."])
        fx = Fixture(self.d, light=[cut, cut_all, kept])
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        rows = {r["example_id"]: r for r in fx.rows("light")}
        msgs = rows["light:train:00000"]["messages"][1:]
        self.assertEqual([m["role"] for m in msgs], ["assistant", "user", "assistant"])
        self.assertIn("cut_action_review", rows["light:train:00000"]["provenance"]["transforms"])
        self.assertNotIn("light:train:00001", rows)
        self.assertEqual(rows["light:valid:00000"]["messages"][1]["content"], f"I hide here. {long_act}")
        self.assertIn("action_review", rows["light:valid:00000"]["provenance"]["transforms"])
        review = json.loads(fx.outputs()["DATA-05-stats.json"])["light"]["action_review"]
        self.assertEqual(review["flagged_turns"], {"user": 1, "assistant": 2})
        self.assertEqual(review["rows_cut_ids"], ["light:train:00000"])
        self.assertEqual(review["rows_dropped_after_cut_ids"], ["light:train:00001"])
        self.assertEqual(review["protected_kept_for_review_ids"], ["light:valid:00000"])

    def assert_fails_unchanged(self, fx, before, **over):
        code, out = run_main(**fx.kwargs(**over))
        self.assertEqual(code, 1, out)
        self.assertIn("GAGAL", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(fx.outputs(), before)
        leftovers = [p for p in self.d.rglob("*") if p.suffix in (".tmp", ".bak")]
        self.assertEqual(leftovers, [])
        return out

    def test_bad_inputs_exit_1_and_change_nothing(self):
        fx = Fixture(self.d)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        before = fx.outputs()

        def raw_broken():
            raise N.InputError("checksum data mentah tidak cocok")

        def raw_crash():
            raise RuntimeError("boom")

        self.assert_fails_unchanged(fx, before, in_dir=self.d / "missing")
        self.assert_fails_unchanged(fx, before, manifest_path=self.d / "missing.json")
        self.assert_fails_unchanged(fx, before, raw_loader=raw_broken)
        self.assertIn("RuntimeError", self.assert_fails_unchanged(fx, before, raw_loader=raw_crash))
        self.assert_fails_unchanged(fx, before, raw_loader=lambda: (INFO[1:], LIGHT_RAW))  # info tidak 1:1
        self.assert_fails_unchanged(fx, before, tokenizer=fake_tokenizer(per_text=5000))
        self.assert_fails_unchanged(fx, before, tokenizer=lambda: (None, {"reason": "offline"}))
        tampered = {**LIGHT_RAW, "data/valid-00000-of-00001.parquet": [
            {**LIGHT_RAW["data/valid-00000-of-00001.parquet"][0], "dialogue": ["changed"]}]}
        self.assert_fails_unchanged(fx, before, raw_loader=lambda: (INFO, tampered))
        # SHA DATA-02 tidak cocok, lalu JSON rusak.
        p = fx.in_dir / "light.jsonl"
        p.write_bytes(p.read_bytes() + b"\n")
        self.assert_fails_unchanged(fx, before)
        fx.manifest.write_text("{broken", encoding="utf-8")
        self.assert_fails_unchanged(fx, before)

    def test_failure_on_second_source_changes_nothing(self):
        fx = Fixture(self.d)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        before = fx.outputs()
        real = N.stage_jsonl
        calls = []

        def flaky(path, records):
            calls.append(path.name)
            if len(calls) == 2:
                raise N.InputError(f"{path.name}: 1 baris ditolak validate_v2")
            return real(path, records)

        with mock.patch.object(N, "stage_jsonl", flaky):
            self.assert_fails_unchanged(fx, before)
        self.assertEqual(calls, ["npc_v2.jsonl", "light.jsonl"])

    def test_arguments_rejected(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(N.main(["light"]), 1)


if __name__ == "__main__":
    unittest.main()
