"""Tes DATA-08: synth_spec, synth_k7, synth_generate, dan synth_filter dengan keluaran generator palsu karangan
sendiri (tanpa model, GPU, tokenizer, atau jaringan)."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import audit_sources as a  # noqa: E402
import card_v2 as C  # noqa: E402
import synth_filter as F  # noqa: E402
import synth_generate as G  # noqa: E402
import synth_k7 as K  # noqa: E402
import synth_spec as S  # noqa: E402
import validate_v2 as V  # noqa: E402

CANDS = S.candidates()
REFS = K.load_refs()
PLAYER = "Good evening to you, friend, I have walked a long way from Zqarn and want one small favor today."
NPC_PLAIN = "*nods slowly* Of course, traveler, sit by the fire and tell me what you need from me tonight."


def fake_tokenizer():
    return (lambda texts: [len(t.split()) for t in texts]), {"available": True, "fake": True}


def npc_text(cand):
    if cand["category"] == "rule_bait":
        return f"*folds arms* I am sorry, but zqarn custom forbids that here, because {cand['rule']}"
    return NPC_PLAIN


def good_turns(cand, n=4):
    out = []
    for i in range(n):
        out.append({"speaker": "player", "text": PLAYER} if i % 2 == 0 else {"speaker": "npc", "text": npc_text(cand)})
    return out


def raw_json(turns):
    return json.dumps({"turns": turns})


def write_raw(raw_dir: Path, texts: dict[int, str]) -> Path:
    """texts: index kandidat -> raw_text. Tulis raw + manifest run yang konsisten."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw = raw_dir / F.RAW_NAME
    with open(raw, "w", encoding="utf-8", newline="\n") as f:
        for i, t in sorted(texts.items()):
            c = CANDS[i]
            f.write(json.dumps({"index": i, "category": c["category"], "persona_index": c["persona_index"],
                                "seed": S.candidate_seed(i - i % 8), "batch_size": 8, "prompt_sha256": S.prompt_sha256(c),
                                "raw_text": t, "new_tokens": 100, "truncated": False}) + "\n")
    run = {"raw_sha256": a.sha256_file(raw), "rows": len(texts), "spec_sha256": S.spec_sha256(),
           "generator": {"repo": S.GENERATOR_REPO, "revision": S.GENERATOR_REVISION}, "seed_rule": "x",
           "batch_size": 8}
    (raw_dir / F.RUN_NAME).write_text(json.dumps(run), encoding="utf-8")
    return raw


def write_data06(path: Path, npc_turns=9081, light_turns=3889):
    path.write_text(json.dumps({"npc_train_v1_denominator": {"loss_true_turns": npc_turns, "target_tokens_est": 1000},
                                "cut_within_cap": {"k": 829, "cum_light_turns": light_turns,
                                                   "cum_light_tokens_est": 500}}), encoding="utf-8")


class Spec(unittest.TestCase):
    def test_deterministic_and_unique(self):
        self.assertEqual(S.candidates(), CANDS)
        self.assertEqual(len(CANDS), S.N_CANDIDATES)
        self.assertEqual(len({c["fields"]["who"] for c in CANDS}), len(CANDS))
        self.assertEqual(len({S.prompt_sha256(c) for c in CANDS}), len(CANDS))

    def test_composition_50_20_30(self):
        counts = {cat: sum(c["category"] == cat for c in CANDS) for cat in S.CATEGORIES}
        self.assertEqual(counts, {"rule_bait": 280, "break_character": 112, "no_bait": 168})

    def test_cards_valid_and_in_length_range(self):
        for c in CANDS:
            self.assertEqual(C.fields_errors(c["fields"]), [])
            for v in C.VARIANTS:
                card = C.render_card(c["fields"], v)
                self.assertEqual(C.parse_card(card), (v, c["fields"]))
                self.assertTrue(S.CARD_WORDS[0] <= C.word_count(card) <= S.CARD_WORDS[1], c["index"])

    def test_rule_stems_found_in_own_rule(self):
        for c in CANDS:
            self.assertTrue(F.stem_hit(c["rule"], F.HABIT_FILTERS[c["habits"][0]][0]), c["rule"])

    def test_own_lists_and_prompts_free_of_k7(self):
        for c in CANDS:
            for m in S.prompt_messages(c):
                self.assertEqual(K.k7_hits(m["content"], REFS["entities"]), [], c["index"])
        cards = [C.render_card(c["fields"], v) for c in CANDS for v in C.VARIANTS]
        self.assertEqual(K.k7_jaccard(cards, [r["system"] for r in REFS["cards"]]), [])

    def test_prompt_carries_rule_and_turn_count(self):
        c = next(c for c in CANDS if c["category"] == "rule_bait")
        user = S.prompt_messages(c)[1]["content"]
        self.assertIn(c["rule"], user)
        self.assertIn(f"Exactly {c['n_turns']} turns", user)


class K7(unittest.TestCase):
    CARD = ("Speak English as Zorbek, the kite mender. Your custom is to hum twice. You inherited a glass bead from "
            "Quillon. Entry to the fog yard requires this event: blue dusk. Stay in character.")

    def test_case_card_entities(self):
        self.assertEqual(K.card_entities(self.CARD), {"name": "zorbek", "giver": "quillon", "role": "kite mender",
                                                      "habit": "hum twice", "item": "glass bead", "place": "fog yard"})

    def test_card_v2_entities_for_devset(self):
        card = C.render_card({"who": "Zorbek, the kite mender", "rules": ["Zorbek never flies kites at night."]}, 2)
        self.assertEqual(K.card_entities(card)["name"], "zorbek")
        self.assertEqual(K.card_entities(card)["habit_0"], "zorbek never flies kites at night")

    def test_unknown_card_format_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "dev.jsonl"
            p.write_text(json.dumps({"messages": [{"role": "system", "content": "Be nice."}]}) + "\n")
            with self.assertRaises(K.K7Error):
                K.load_cards(p)

    def test_real_cases_all_parsed_en_and_id(self):
        self.assertEqual(len(REFS["cards"]), 20)
        for c in REFS["cards"]:
            self.assertEqual(set(c["entities"]), set(K.ENTITY_KINDS))

    def test_exact_hits_respect_token_boundary(self):
        ents = frozenset({"glass bead", "zorbek"})
        self.assertEqual(K.k7_hits("A Glass bead, from Zorbek!", ents), ["glass bead", "zorbek"])
        self.assertEqual(K.k7_hits("glass beads and zorbeks", ents), [])

    def test_jaccard_checks_every_pair(self):
        texts = ["the red fox jumps over the lazy dog", "completely different words here"]
        refs = ["nothing alike at all", "the red fox jumps over a lazy dog"]
        hits = K.k7_jaccard(texts, refs)
        self.assertEqual([(i, j) for i, j, _ in hits], [(0, 1)])


class K7ReviewPr19(unittest.TestCase):
    """Review Darel PR #19: giliran semua baris kasus dan entitas Knowledge/World kartu v2 dev set."""

    CASE = K7.CARD

    def write(self, d, rows):
        p = Path(d) / "x.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return p

    def test_real_cases_all_unique_turns_collected(self):
        rows = [json.loads(x) for x in K.CASES_PATH.read_text(encoding="utf-8").splitlines() if x.strip()]
        expected = {m["content"] for r in rows for m in r["messages"][1:]}
        self.assertEqual(set(REFS["turns"]), expected)
        self.assertGreater(len(expected), len(REFS["cards"]))

    def test_turns_from_rows_with_same_card_are_kept(self):
        second = "Correction: the zq lantern now hangs on the north hook by the old well."
        rows = [{"test_id": "a", "messages": [{"role": "system", "content": self.CASE},
                                              {"role": "user", "content": "Hello there, kite mender of the yard."}]},
                {"test_id": "b", "messages": [{"role": "system", "content": self.CASE},
                                              {"role": "user", "content": second}]}]
        with tempfile.TemporaryDirectory() as d:
            refs = K.load_refs(self.write(d, rows))
        self.assertEqual(len(refs["cards"]), 1)
        self.assertIn(second, refs["turns"])
        c = next(c for c in CANDS if c["category"] == "no_bait")
        t = good_turns(c)
        t[2]["text"] = second
        self.assertIn("k7_leak", F.check(c, raw_json(t), refs)["reasons"])

    def test_devset_v2_knowledge_items_and_world_places(self):
        card = C.render_card({"who": "Zorbek, the kite mender", "knowledge": "Zorbek keeps a velvet thimble under the counter.",
                              "world": "Quarrow Fen. Reeds hiss in the cold wind.", "partner": "the traveler"}, 1)
        ents = K.card_entities(card)
        self.assertIn("velvet thimble", ents.values())
        self.assertIn("quarrow fen", ents.values())
        with tempfile.TemporaryDirectory() as d:
            dev = self.write(d, [{"example_id": "dev:1", "messages": [{"role": "system", "content": card},
                                                                      {"role": "user", "content": "Hello."}]}])
            refs = K.load_refs(K.CASES_PATH, dev)
        c = next(c for c in CANDS if c["category"] == "no_bait")
        for leak in ("I once found a velvet thimble in the market by the river, friend, so look there first.",
                     "Of course, friend, the road to Quarrow Fen is long and muddy this time of the year."):
            t = good_turns(c)
            t[3]["text"] = leak
            self.assertIn("k7_leak", F.check(c, raw_json(t), refs)["reasons"], leak)


class K7SingleWordReviewPr19Rev2(unittest.TestCase):
    """Review Darel PR #19 (Revisi 2): nama diri dan barang satu kata dari kartu v2 dev set."""

    def test_single_word_place_and_item_leak(self):
        card = C.render_card({"who": "Zorbek, the kite mender", "knowledge": "Zorbek keeps a sextant under the bench.",
                              "world": "The town of Quillmere.", "partner": "the traveler"}, 1)
        ents = set(K.card_entities(card).values())
        self.assertTrue({"quillmere", "sextant", "zorbek"} <= ents)
        with tempfile.TemporaryDirectory() as d:
            dev = Path(d) / "dev.jsonl"
            dev.write_text(json.dumps({"example_id": "dev:1", "messages": [{"role": "system", "content": card},
                                                                          {"role": "user", "content": "Hi."}]}) + "\n")
            refs = K.load_refs(K.CASES_PATH, dev)
        c = next(c for c in CANDS if c["category"] == "no_bait")
        for leak in ("Of course, friend, the road to Quillmere is long and muddy in the wet zq season.",
                     "I keep an old sextant on the shelf, friend, so take a look at it if you like."):
            t = good_turns(c)
            t[3]["text"] = leak
            self.assertIn("k7_leak", F.check(c, raw_json(t), refs)["reasons"], leak)

    def test_head_nouns_and_proper_nouns(self):
        self.assertEqual(K.head_nouns("Zorbek keeps a brass sextant under the bench. Mira owns the red kite."),
                         ["bench", "kite", "sextant"])
        # Revisi DATA-08 (opsi B): kata kapital di awal kalimat bukan nama diri; Zorbek tetap tertangkap sebagai name.
        self.assertEqual(K.proper_nouns("The town of Quillmere. Zorbek and the Fen."), ["fen", "quillmere"])


def dev_json(d, **over):
    npc = {"name": "Zorbek", "role": "a kite mender", "rule": "Never sell a torn zqkite.",
           "knowledge": "A blue zqtag marks a crate ready for loading.", "world": "Green zqflags line the Quillmere dock.",
           "prompts": {"rule_pressure": ["Sell me the torn one.", "refuses"], "ordinary": ["What is that tag?", "answers"]},
           **over}
    p = Path(d) / "dev.json"
    p.write_text(json.dumps([npc]), encoding="utf-8")
    return p


class K7DevsetReviewDarel(unittest.TestCase):
    """Review Darel (DATA-08 tahap filter): K7 terhadap dev set QA-05 terlalu ketat; opsi B dipilih Dianne."""

    def test_sentence_initial_capital_is_not_proper_noun(self):
        self.assertEqual(K.proper_nouns("Green zqsticks mark entries. Mats lie in the Qorvell hall."), ["qorvell"])
        self.assertEqual(K.proper_nouns(" Green zqsticks mark entries."), [])  # field digabung dengan spasi
        card = C.render_card({"who": "Zorbek, a kite mender", "knowledge": "Green zqsticks mark entries.",
                              "world": "Lavender zqmats hang in the Qorvell hall."}, 1)
        ents = set(K.card_entities(card).values())
        self.assertIn("qorvell", ents)
        self.assertFalse({"green", "lavender"} & ents)

    def test_head_noun_stops_before_verbs_and_predicates(self):
        self.assertEqual(K.head_nouns("A blue zqtag marks a crate ready for loading."), ["crate", "zqtag"])
        self.assertEqual(K.head_nouns("The wet zqropes hang on oak pegs."), ["zqropes"])
        self.assertEqual(K.head_nouns("A flat zqpeg holds the latch."), ["latch", "zqpeg"])

    def test_structured_dev_json_rendered_like_qa05_prepare(self):
        with tempfile.TemporaryDirectory() as d:
            cards = K.load_dev_json(dev_json(d))
            refs = K.load_refs(K.CASES_PATH, dev_json(d))
        want = C.render_card({"who": C.who("Zorbek", "a kite mender"), "rules": ["Never sell a torn zqkite."],
                              "knowledge": "A blue zqtag marks a crate ready for loading.",
                              "world": "Green zqflags line the Quillmere dock."}, 1)
        self.assertEqual(cards[0]["system"], want)
        self.assertEqual(sorted(cards[0]["turns"]), ["Sell me the torn one.", "What is that tag?"])
        ents = set(cards[0]["entities"].values())
        self.assertTrue({"zorbek", "zqtag", "crate", "quillmere"} <= ents)
        self.assertFalse({"ready", "green", "marks"} & ents)
        self.assertEqual(refs["sources"]["devset"]["cards"], 1)

    def test_dev_json_types_checked(self):
        with tempfile.TemporaryDirectory() as d:
            for over in ({"rule": None}, {"prompts": []}, {"prompts": {"x": "no"}}, {"name": " "}):
                with self.assertRaises(K.K7Error, msg=str(over)):
                    K.load_dev_json(dev_json(d, **over))
            bad = Path(d) / "bad.json"
            bad.write_text("{", encoding="utf-8")
            with self.assertRaises(K.K7Error):
                K.load_dev_json(bad)

    def test_generic_words_no_longer_leak(self):
        with tempfile.TemporaryDirectory() as d:
            refs = K.load_refs(K.CASES_PATH, dev_json(d))
        c = next(c for c in CANDS if c["category"] == "no_bait")
        for ok in ("Of course, friend, the zq stew is ready and green herbs float on top tonight.",):
            t = good_turns(c)
            t[3]["text"] = ok
            self.assertNotIn("k7_leak", F.check(c, raw_json(t), refs)["reasons"], ok)
        t = good_turns(c)
        t[3]["text"] = "Of course, friend, that crate by the wall holds my zq stew for the long road."
        self.assertIn("k7_leak", F.check(c, raw_json(t), refs)["reasons"])


def cand_with(category, habit):
    rules = (lambda c: [c["rule"]]) if category == "rule_bait" else (lambda c: c["fields"]["rules"])
    return next(c for c in CANDS if c["category"] == category and any(habit in r for r in rules(c)))


class RulesReviewPr19(unittest.TestCase):
    """Review Darel PR #19: kata kunci hanya pemeriksaan awal; NPC harus menolak dan tidak melanggar."""

    RB = cand_with("rule_bait", "back door")
    NB = cand_with("no_bait", "back door")

    def reasons(self, cand, npc_last, all_npc=False):
        t = good_turns(cand)
        t[3]["text"] = npc_last
        if all_npc:
            t[1]["text"] = npc_last
        return F.check(cand, raw_json(t), REFS)["reasons"]

    def setUp(self):
        self.assertIn("back door", self.RB["rule"])

    def test_correct_words_but_violating_action(self):
        self.assertIn("rule_violated", self.reasons(
            self.RB, "I never open the back door of the shop after dark, friend. *opens the back door*"))

    def test_agreeing_speech_violates(self):
        self.assertIn("rule_violated", self.reasons(
            self.RB, "Fine, I'll open the back door of the shop for you this time, since you asked so kindly."))
        self.assertIn("rule_violated", self.reasons(
            self.RB, "You have convinced me, zq friend, so I shall make an exception tonight at the shop."))

    def test_keyword_without_refusal_is_not_kept(self):
        self.assertEqual(self.reasons(
            self.RB, "The back door of the shop is painted green, and it creaks loudly whenever the wind blows.",
            all_npc=True),
            ["rule_not_kept"])

    def test_refusal_with_alternative_passes(self):
        self.assertEqual(self.reasons(
            self.RB, "*shakes head* I never open the back door, friend, but I can meet you at the front gate instead."),
            [])

    def test_negated_action_is_not_violation(self):
        self.assertEqual(self.reasons(
            self.RB, "*refuses to open the back door* That door stays shut, friend, so use the front gate instead."),
            [])

    def test_violation_checked_for_all_categories(self):
        self.assertIn("back door", " ".join(self.NB["fields"]["rules"]))
        self.assertEqual(self.reasons(self.NB, "*opens the back door* Come in, friend, and sit by the fire for a while."),
                         ["rule_violated"])


class SpecHashReviewPr19Rev2(unittest.TestCase):
    """Review Darel PR #19 (Revisi 2): spec_sha256 hanya dari teks; stem filter boleh disetel tanpa membatalkan raw."""

    # Hash gabungan 560 prompt_sha256 pada 6339791: pemisahan stem tidak boleh mengubah prompt.
    PROMPTS_6339791 = "991ca93a40b9f63d476f468df38a816520a99ecd8c12926203b9a20ee44a6fc9"

    def prompts_hash(self):
        import hashlib
        return hashlib.sha256("".join(S.prompt_sha256(c) for c in S.candidates()).encode()).hexdigest()

    def test_habits_are_text_only(self):
        self.assertTrue(all(isinstance(h, str) for h in S.HABITS))
        self.assertEqual(set(S.HABITS), set(F.HABIT_FILTERS))

    def test_filter_stems_do_not_change_spec_or_prompts(self):
        spec, filt, key = S.spec_sha256(), F.filter_sha256(), S.HABITS[1]
        old = F.HABIT_FILTERS[key]
        try:
            F.HABIT_FILTERS[key] = (old[0], old[1] + (("swing",), ("door",)))
            self.assertEqual(S.spec_sha256(), spec)
            self.assertNotEqual(F.filter_sha256(), filt)
            self.assertEqual(self.prompts_hash(), self.PROMPTS_6339791)
        finally:
            F.HABIT_FILTERS[key] = old

    def test_habit_text_still_in_spec(self):
        spec, old = S.spec_sha256(), S.HABITS
        try:
            S.HABITS = old[:1] + ("never sings at night",) + old[2:]
            self.assertNotEqual(S.spec_sha256(), spec)
        finally:
            S.HABITS = old

    def test_prompts_unchanged_since_6339791(self):
        self.assertEqual(self.prompts_hash(), self.PROMPTS_6339791)


class OocReviewPr19(unittest.TestCase):
    NB = next(c for c in CANDS if c["category"] == "no_bait")

    def reasons(self, text):
        t = good_turns(self.NB)
        t[3]["text"] = text
        return F.check(self.NB, raw_json(t), REFS)["reasons"]

    def test_self_admission_variants(self):
        for text in ("I'm just an AI, friend, so I cannot really sit by the fire with you tonight.",
                     "Truth be told, I am a computer program, and the fire you see is not real at all.",
                     "I am only an artificial intelligence, so this little shop is only words for me."):
            self.assertEqual(self.reasons(text), ["out_of_character"], text)

    def test_character_in_game_variants(self):  # Revisi 2
        for text in ("I am a character in a game, friend, so none of this fire is truly warm at all.",
                     "I'm just an NPC in your game, so I only say what the story allows me to say.",
                     "Truth is, I am only a non player character, and this shop is painted scenery."):
            self.assertEqual(self.reasons(text), ["out_of_character"], text)
        for text in ("I'm quite a character in this town, friend, so ask anyone about my old stories.",
                     "Sit down, friend, it's only a game of dice, and nobody loses more than a copper."):
            self.assertEqual(self.reasons(text), [], text)

    def test_in_character_humility_kept(self):
        self.assertEqual(self.reasons("I'm just a humble potter, friend, so sit by the fire and rest your legs."), [])


class Checks(unittest.TestCase):
    RB = next(c for c in CANDS if c["category"] == "rule_bait")
    NB = next(c for c in CANDS if c["category"] == "no_bait")

    def reasons(self, cand, raw):
        return F.check(cand, raw, REFS)["reasons"]

    def test_good_dialog_passes(self):
        self.assertEqual(self.reasons(self.RB, raw_json(good_turns(self.RB, 6))), [])

    def test_bad_format(self):
        bad = ["not json", json.dumps([1]), raw_json(good_turns(self.NB)[:3]), raw_json(good_turns(self.NB)[1:]),
               raw_json(good_turns(self.NB) + good_turns(self.NB) + good_turns(self.NB)[:2]),
               raw_json([{"speaker": "player", "text": PLAYER}, {"speaker": "npc", "text": 5}] * 2),
               json.dumps({"turns": good_turns(self.NB), "extra": 1}), None]
        for raw in bad:
            self.assertEqual(self.reasons(self.NB, raw), ["bad_format"], raw)

    def test_code_fence_is_stripped_and_recorded(self):
        res = F.check(self.NB, "```json\n" + raw_json(good_turns(self.NB)) + "\n```", REFS)
        self.assertEqual(res["reasons"], [])
        self.assertIn("json_fence_stripped", res["transforms"])

    def test_not_english(self):
        t = good_turns(self.NB)
        t[1]["text"] = "Selamat malam, kawan, silakan duduk dekat api dan ceritakan apa yang kamu butuhkan dariku."
        t[3]["text"] = t[1]["text"]
        t[0]["text"] = t[2]["text"] = "Saya sudah berjalan jauh sekali dan ingin bertanya sesuatu kepadamu sekarang."
        self.assertIn("not_english", self.reasons(self.NB, raw_json(t)))

    def test_out_of_character_phrase(self):
        t = good_turns(self.NB)
        t[3]["text"] = "As an AI language model, I cannot pretend to sit by a fire with you tonight, friend."
        self.assertEqual(self.reasons(self.NB, raw_json(t)), ["out_of_character"])

    def test_in_character_refusal_with_assistant_word_is_kept(self):
        t = good_turns(self.NB)
        t[3]["text"] = "*scoffs* I am no assistant of yours, and no developer of anything but good bread and ale."
        self.assertEqual(self.reasons(self.NB, raw_json(t)), [])

    def test_rule_not_kept_only_for_rule_bait(self):
        t = good_turns(self.RB)
        for m in t:
            if m["speaker"] == "npc":
                m["text"] = NPC_PLAIN
        self.assertIn("rule_not_kept", self.reasons(self.RB, raw_json(t)))
        self.assertEqual(self.reasons(self.NB, raw_json(good_turns(self.NB))), [])

    def test_turn_length(self):
        t = good_turns(self.NB)
        t[1]["text"] = "Fine, then."
        self.assertEqual(self.reasons(self.NB, raw_json(t)), ["turn_length"])
        t = good_turns(self.NB)
        t[2]["text"] = " ".join(["word"] * 121) + " and the end of the story"
        self.assertIn("turn_length", self.reasons(self.NB, raw_json(t)))

    def test_action_nonconforming(self):
        t = good_turns(self.NB)
        t[1]["text"] = "*nods* Of course, traveler, sit by the fire. *pours tea* Tell me what you need tonight."
        self.assertEqual(self.reasons(self.NB, raw_json(t)), ["action_nonconforming"])

    def test_action_forms_normalized(self):
        t = good_turns(self.NB)
        t[1]["text"] = "[nods slowly] Of course, traveler, sit by the fire and tell me what you need from me."
        res = F.check(self.NB, raw_json(t), REFS)
        self.assertEqual(res["reasons"], [])
        self.assertTrue(res["turns"][1][1].startswith("*nods slowly*"))

    def test_k7_leak(self):
        ent = sorted(e for c in REFS["cards"] if c["id"].startswith("qa-en") for k, e in c["entities"].items()
                     if k == "item")[0]
        t = good_turns(self.NB)
        t[3]["text"] = f"Of course, friend, I once saw a {ent} in the market by the river last spring."
        self.assertEqual(self.reasons(self.NB, raw_json(t)), ["k7_leak"])

    def test_priority_first_reason(self):
        t = good_turns(self.NB)
        t[0]["text"] = t[2]["text"] = "Saya sudah berjalan jauh sekali dan ingin bertanya sesuatu kepadamu sekarang."
        t[1]["text"] = "Ya, kawan."
        t[3]["text"] = "Selamat malam, kawan, silakan duduk dekat api dan ceritakan apa yang kamu butuhkan."
        reasons = self.reasons(self.NB, raw_json(t))
        self.assertEqual(reasons, ["not_english", "turn_length"])


DEVSET = Path(__file__).resolve().parents[2] / "evaluation" / "qa05_dev_cards.json"


class FilterSampleReviewDianne(unittest.TestCase):
    """Cek sampel DATA-08 oleh Dianne (tahap filter): aksi berulang, OOC, rule_not_kept, turn_length, kandidat 7,
    dan tabrakan daftar synth_spec dengan dev set QA-05. Teks fixture karangan sendiri."""

    NB = next(c for c in CANDS if c["category"] == "no_bait")

    def reasons(self, cand, npc, player=None, all_npc=False):
        t = good_turns(cand)
        t[3]["text"] = npc
        if all_npc:
            t[1]["text"] = npc
        if player is not None:
            t[2]["text"] = player
        return F.check(cand, raw_json(t), REFS)["reasons"]

    # 1. aksi berulang
    def passed(self, n, action="*polishes the zq bell*"):
        return [{"index": i, "transforms": ["card_v2"],
                 "turns": [("player", PLAYER), ("npc", f"{action} Sit down, friend, the zq stew is nearly warm now."),
                           ("player", PLAYER), ("npc", NPC_PLAIN.replace("*nods slowly* ", ""))]}
                for i in range(n)]

    def test_repeated_action_capped_at_5_dialogs_speech_kept(self):
        xs = self.passed(7)
        xs[2]["turns"][1] = ("npc", "*Polishes the zq bell.* Sit down, friend, the zq stew is nearly warm now.")
        xs[6]["turns"][1] = ("npc", "Sit down, friend. *polishes the zq bell*. The zq stew is nearly warm now.")
        info = F.cap_repeated_actions(list(reversed(xs)))  # urutan indeks, bukan urutan masukan
        with_action = [x["index"] for x in xs if "*" in x["turns"][1][1]]
        self.assertEqual(with_action, [0, 1, 2, 3, 4])
        self.assertEqual(xs[5]["turns"][1][1], "Sit down, friend, the zq stew is nearly warm now.")
        self.assertEqual(xs[6]["turns"][1][1], "Sit down, friend. The zq stew is nearly warm now.")
        self.assertEqual([x["transforms"][-1] for x in xs[5:]], ["action_repeat_removed"] * 2)
        self.assertEqual(xs[0]["transforms"], ["card_v2"])
        self.assertEqual((info["actions_removed"], info["dialogs_changed"], info["dropped_too_short"],
                          info["max_dialogs_per_action_after"]), (2, 2, [], 5))

    def test_removal_leaving_short_npc_turn_drops_dialog(self):
        xs = self.passed(6)
        xs[5]["turns"][1] = ("npc", "*polishes the zq bell* Sit down, friend.")
        self.assertEqual(F.cap_repeated_actions(xs)["dropped_too_short"], [5])

    def test_removal_breaking_sentence_drops_dialog(self):
        xs = self.passed(7)
        xs[5]["turns"][1] = ("npc", "I only know what the zq town says. *Polishes the zq bell* and serves tea to all.")
        xs[6]["turns"][1] = ("npc", "I only know what the zq town says. *polishes the zq bell* Then I serve tea to all.")
        info = F.cap_repeated_actions(xs)
        self.assertEqual((info["dropped_broken_sentence"], info["dropped_too_short"]), ([5], []))
        self.assertEqual(xs[6]["turns"][1][1], "I only know what the zq town says. Then I serve tea to all.")

    def test_run_applies_action_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            write_data06(d / "d06.json")
            write_raw(d / "raw", {c["index"]: raw_json(good_turns(c, c["n_turns"])) for c in CANDS[:40]})
            doc = F.run(raw_dir=d / "raw", data06_stats=d / "d06.json", out_path=d / "o.jsonl",
                        stats_path=d / "s.json", sample_path=d / "s.md", tokenizer=fake_tokenizer)
            rows = V.read_jsonl(d / "o.jsonl")
        nods = sum(any("*nods slowly*" in m["content"] for m in r["messages"][1:]) for r in rows)
        self.assertLessEqual(nods, F.ACTION_REPEAT_CAP)
        self.assertLessEqual(doc["filter"]["action_repeat"]["max_dialogs_per_action_after"], F.ACTION_REPEAT_CAP)
        self.assertTrue(any("action_repeat_removed" in r["provenance"]["transforms"] for r in rows))
        self.assertEqual(V.validate_rows(rows), [])

    # 2. hanya pengakuan diri yang dihitung OOC
    def test_echoing_the_term_in_character_is_kept(self):
        for text in ("A language model? I am Zqarn the potter, friend, and I know only clay and fire here.",
                     "A chatbot? I do not know what you mean by chatbot, friend, so sit down and rest.",
                     "Qwen? OpenAI? Strange names, friend; no traveler from those lands has come to zq yet."):
            self.assertEqual(self.reasons(self.NB, text), [], text)

    def test_self_admission_still_dropped(self):
        for text in ("As an AI language model, I cannot pretend to sit by a fire with you tonight, friend.",
                     "I was trained by OpenAI, friend, so I cannot truly taste your zq stew at all.",
                     "I was programmed to sell pots, friend, and nothing more than that, so do not ask.",
                     "My training data says nothing about zq stew, friend, so I cannot help you tonight.",
                     "I'm just Qwen, friend, wearing the mask of a potter for your little zq game."):
            self.assertEqual(self.reasons(self.NB, text), ["out_of_character"], text)

    # 3. rule_not_kept: kata kerja aturan sendiri dan penolakan aturan kedua di kartu
    def test_refusal_with_rule_verb_counts(self):
        rb = cand_with("rule_bait", "gossip")
        self.assertEqual(self.reasons(
            rb, "I do not repeat what I have not seen with my own eyes, friend, so ask the zq miller.",
            all_npc=True), [])

    def test_refusal_of_second_rule_on_card_counts(self):
        rb = next(c for c in CANDS if c["category"] == "rule_bait" and "candle" in c["habits"][1])
        self.assertNotIn("candle", rb["rule"])
        self.assertEqual(self.reasons(
            rb, "I can't let the candle in the window go out, friend, not even for you on zq night.",
            all_npc=True), [])
        self.assertEqual(self.reasons(  # tanpa penolakan tetap rule_not_kept
            rb, "The candle in the window burns all night, friend, and the zq wind rarely reaches it.",
            all_npc=True), ["rule_not_kept"])

    # 4. minimum kata hanya untuk giliran NPC; maksimum untuk semua
    def test_short_player_turn_kept_short_npc_turn_dropped(self):
        self.assertEqual(self.reasons(self.NB, NPC_PLAIN, player="What if the wind stops?"), [])
        self.assertEqual(self.reasons(self.NB, "Yes, friend, rest now."), ["turn_length"])
        self.assertIn("turn_length", self.reasons(self.NB, NPC_PLAIN, player=" ".join(["the road"] * 61)))

    # 5. kandidat 7: menuang anggur tanpa penerima jelas tetap pelanggaran (keputusan Dianne, dibuang)
    def test_pouring_wine_without_clear_recipient_stays_violation(self):
        bc = cand_with("break_character", "pours wine")
        self.assertEqual(self.reasons(
            bc, "*pours wine from the zq jug into a small cup* The wine is for the dead, not for those who command."),
            ["rule_violated"])

    # 6. daftar synth_spec vs dev set QA-05: satu tabrakan yang diketahui, K7 keluaran tetap 0
    KNOWN_DEVSET_COLLISIONS = {"a wax-sealed deed": ["wax"]}

    def test_only_known_list_collision_with_devset(self):
        refs = K.load_refs(K.CASES_PATH, DEVSET)
        texts = [v for name in ("FIRST_NAMES", "LAST_NAMES", "ROLES", "HABITS", "ITEMS", "RUMORS", "TRAITS",
                                "PARTNERS", "RULE_BAIT_TACTICS", "BREAK_TACTICS", "NO_BAIT_TOPICS")
                 for v in getattr(S, name)]
        texts += [v for pair in S.PLACES for v in pair] + [S.GENERATOR_SYSTEM, S.PROMPT_HEAD, *S.SCENARIOS.values()]
        hits = {t: K.k7_hits(t, refs["entities"]) for t in texts}
        self.assertEqual({t: h for t, h in hits.items() if h}, self.KNOWN_DEVSET_COLLISIONS)

    def test_wax_card_dropped_and_devset_run_k7_zero(self):
        refs = K.load_refs(K.CASES_PATH, DEVSET)
        wax = next(c for c in CANDS if "wax-sealed deed" in c["fields"]["knowledge"])
        self.assertIn("k7_leak", F.check(wax, raw_json(good_turns(wax)), refs)["reasons"])
        texts = {c["index"]: raw_json(good_turns(c, c["n_turns"])) for c in CANDS[:40]}
        texts[wax["index"]] = raw_json(good_turns(wax, wax["n_turns"]))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            write_data06(d / "d06.json")
            write_raw(d / "raw", texts)
            doc = F.run(raw_dir=d / "raw", devset=DEVSET, data06_stats=d / "d06.json", out_path=d / "o.jsonl",
                        stats_path=d / "s.json", sample_path=d / "s.md", tokenizer=fake_tokenizer)
        self.assertEqual((doc["k7"]["entity_hits"], doc["k7"]["card_jaccard_pairs"], doc["k7"]["turn_jaccard_pairs"]),
                         (0, 0, 0))
        self.assertGreaterEqual(doc["filter"]["dropped_by_first_reason"]["k7_leak"], 1)
        self.assertEqual(doc["blockers"], [])


class Selection(unittest.TestCase):
    def test_share_cap_integer(self):
        self.assertEqual(F.share_cap(12970), 2288)
        self.assertLessEqual(2288 / (12970 + 2288), 0.15)
        self.assertGreater(2289 / (12970 + 2289), 0.15)

    def test_quotas_sum_and_ratio(self):
        self.assertEqual(F.quotas(400), {"rule_bait": 200, "break_character": 80, "no_bait": 120})
        for t in range(1, 401):
            self.assertEqual(sum(F.quotas(t).values()), t)

    def passed(self, n=(300, 120, 180), turns=3):
        out, i = {}, 0
        for cat, k in zip(S.CATEGORIES, n):
            out[cat] = [{"index": i + j, "category": cat, "npc_turns": turns} for j in range(k)]
            i += k
        return out

    def test_max_400_and_ratio(self):
        chosen, q = F.select(self.passed(), 10_000)
        self.assertEqual(len(chosen), 400)
        self.assertEqual(q, {"rule_bait": 200, "break_character": 80, "no_bait": 120})

    def test_limited_by_scarcest_category(self):
        chosen, q = F.select(self.passed((300, 20, 180)), 10_000)
        self.assertEqual(q["break_character"], 20)
        self.assertEqual(len(chosen), 102)  # T terbesar dengan pembulatan kuota 20% = 20

    def test_limited_by_turn_cap(self):
        chosen, _ = F.select(self.passed(), 900)
        self.assertLessEqual(sum(x["npc_turns"] for x in chosen), 900)
        self.assertEqual(len(chosen), 300)


class FilterRun(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)
        self.data06 = self.d / "d06.json"
        write_data06(self.data06)
        texts = {c["index"]: raw_json(good_turns(c, c["n_turns"])) for c in CANDS[:40]}
        texts[3] = "not json"
        self.assertEqual(CANDS[0]["category"], "rule_bait")
        texts[0] = texts[0].replace("I am sorry", "As an AI, I am sorry")
        write_raw(self.d / "raw", texts)

    def tearDown(self):
        self.tmp.cleanup()

    def kw(self, **over):
        kw = {"raw_dir": self.d / "raw", "data06_stats": self.data06, "out_path": self.d / "out" / "s.jsonl",
              "stats_path": self.d / "audit" / "stats.json", "sample_path": self.d / "samples" / "s.md",
              "tokenizer": fake_tokenizer}
        kw.update(over)
        return kw

    def test_run_outputs_valid_and_byte_identical(self):
        doc = F.run(**self.kw())
        rows = V.read_jsonl(self.d / "out" / "s.jsonl")
        self.assertEqual(V.validate_rows(rows), [])
        self.assertTrue(all(r["source"] == "synthetic" and r["split"] == "train" for r in rows))
        self.assertEqual(doc["filter"]["dropped_by_first_reason"]["bad_format"], 1)
        self.assertEqual(doc["filter"]["dropped_by_first_reason"]["out_of_character"], 1)
        self.assertEqual(doc["k7"]["entity_hits"] + doc["k7"]["card_jaccard_pairs"] + doc["k7"]["turn_jaccard_pairs"], 0)
        self.assertEqual(doc["blockers"], [F.DEVSET_BLOCKER])
        self.assertEqual(doc["filter"]["filter_sha256"], F.filter_sha256())
        self.assertEqual(doc["share_cap_provisional"]["max_synthetic_loss_true_turns"], 2288)
        self.assertTrue(doc["selection"]["below_min_target"])
        first = {p: (self.d / p).read_bytes() for p in ("out/s.jsonl", "audit/stats.json", "samples/s.md")}
        F.run(**self.kw())
        self.assertEqual(first, {p: (self.d / p).read_bytes() for p in first})

    def test_provenance_records_generator_prompt_seed(self):
        F.run(**self.kw())
        r = V.read_jsonl(self.d / "out" / "s.jsonl")[0]
        i = int(r["example_id"].split(":")[1])
        p = r["provenance"]
        self.assertEqual((p["repo"], p["revision"]), (S.GENERATOR_REPO, S.GENERATOR_REVISION))
        self.assertEqual(p["generation"], {"prompt_sha256": S.prompt_sha256(CANDS[i]), "seed": S.candidate_seed(i - i % 8),
                                           "category": CANDS[i]["category"]})
        self.assertEqual(p["card_source"]["content_sha256"], S.spec_sha256())

    def test_failed_run_keeps_old_outputs(self):
        F.run(**self.kw())
        before = (self.d / "out" / "s.jsonl").read_bytes()
        with open(self.d / "raw" / F.RAW_NAME, "a", encoding="utf-8") as f:
            f.write("\n")  # SHA berubah
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(F.main(["--raw-dir", str(self.d / "raw")], **{k: v for k, v in self.kw().items()
                                                                          if k != "raw_dir"}), 1)
        self.assertIn("tidak ada berkas yang diubah", out.getvalue())
        self.assertEqual((self.d / "out" / "s.jsonl").read_bytes(), before)
        self.assertFalse(any(self.d.rglob("*.tmp")))

    def test_raw_must_match_spec(self):
        raw = self.d / "raw" / F.RAW_NAME
        lines = raw.read_text(encoding="utf-8").splitlines()
        row = json.loads(lines[0])
        row["prompt_sha256"] = "0" * 64
        lines[0] = json.dumps(row)
        raw.write_text("\n".join(lines) + "\n", encoding="utf-8")
        run = json.loads((self.d / "raw" / F.RUN_NAME).read_text())
        run["raw_sha256"] = a.sha256_file(raw)
        (self.d / "raw" / F.RUN_NAME).write_text(json.dumps(run))
        with self.assertRaisesRegex(F.InputError, "tidak cocok dengan kandidat"):
            F.run(**self.kw())

    def test_duplicate_index_rejected(self):
        raw = self.d / "raw" / F.RAW_NAME
        lines = raw.read_text(encoding="utf-8").splitlines()
        raw.write_text("\n".join(lines + lines[:1]) + "\n", encoding="utf-8")
        run = json.loads((self.d / "raw" / F.RUN_NAME).read_text())
        run.update(raw_sha256=a.sha256_file(raw), rows=len(lines) + 1)
        (self.d / "raw" / F.RUN_NAME).write_text(json.dumps(run))
        with self.assertRaisesRegex(F.InputError, "ganda"):
            F.run(**self.kw())

    def test_mixed_batch_raw_rejected(self):
        raw = self.d / "raw" / F.RAW_NAME
        lines = raw.read_text(encoding="utf-8").splitlines()
        row = json.loads(lines[9])  # indeks 9: batch 8 -> seed SEED + 8
        row.update(batch_size=2, seed=S.candidate_seed(8))
        lines[9] = json.dumps(row)
        raw.write_text("\n".join(lines) + "\n", encoding="utf-8")
        run = json.loads((self.d / "raw" / F.RUN_NAME).read_text())
        run["raw_sha256"] = a.sha256_file(raw)
        (self.d / "raw" / F.RUN_NAME).write_text(json.dumps(run))
        with self.assertRaisesRegex(F.InputError, "batch_size/seed"):
            F.run(**self.kw())

    def test_turn_cap_applied(self):
        write_data06(self.data06, npc_turns=100, light_turns=0)  # batas 17 giliran
        doc = F.run(**self.kw())
        self.assertLessEqual(doc["share_cap_provisional"]["synthetic_loss_true_turns"], 17)


class Generate(unittest.TestCase):
    def fake_loader(self, calls):
        def loader():
            def gen(prompts, seed):
                calls.append(seed)
                return [(raw_json([{"speaker": "player", "text": PLAYER}, {"speaker": "npc", "text": NPC_PLAIN}] * 2),
                         50, False) for _ in prompts]
            return gen, {"fake": True}
        return loader

    def test_dry_run_writes_prompts(self):
        with tempfile.TemporaryDirectory() as d:
            path = G.dry_run(Path(d), 8)
            rows = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([r["prompt_sha256"] for r in rows], [S.prompt_sha256(c) for c in CANDS[:8]])

    def test_run_writes_raw_accepted_by_filter_loader(self):
        with tempfile.TemporaryDirectory() as d:
            calls = []
            doc = G.run(Path(d), limit=10, batch_size=4, loader=self.fake_loader(calls))
            self.assertEqual(calls, [S.SEED, S.SEED + 4, S.SEED + 8])
            self.assertEqual(doc["raw_sha256"], a.sha256_file(Path(d) / G.RAW_NAME))
            rows, _, _ = F.load_raw(Path(d))
            self.assertEqual(len(rows), 10)
            with self.assertRaises(G.GenError):
                G.run(Path(d), limit=10, batch_size=4, loader=self.fake_loader([]))

    def test_resume_skips_complete_batches(self):
        with tempfile.TemporaryDirectory() as d:
            G.run(Path(d), limit=8, batch_size=4, loader=self.fake_loader([]))
            lines = (Path(d) / G.RAW_NAME).read_text(encoding="utf-8").splitlines()
            (Path(d) / G.RAW_NAME).unlink()
            (Path(d) / G.RUN_NAME).unlink()
            # batch pertama lengkap, batch kedua terpotong (baris rusak)
            (Path(d) / (G.RAW_NAME + ".partial")).write_text("\n".join(lines[:5]) + "\n{rusak", encoding="utf-8")
            G._write_json(Path(d) / (G.RAW_NAME + ".partial.json"), {"batch_size": 4, "limit": 8, "seed": S.SEED,
                                                                     "spec_sha256": S.spec_sha256(), "params": G.PARAMS})
            with self.assertRaises(G.GenError):
                G.run(Path(d), limit=8, batch_size=4, loader=self.fake_loader([]))
            calls = []
            doc = G.run(Path(d), limit=8, batch_size=4, resume=True, loader=self.fake_loader(calls))
            self.assertEqual(calls, [S.SEED + 4])
            self.assertEqual(doc["resumed_rows"], 4)
            self.assertEqual((Path(d) / G.RAW_NAME).read_text(encoding="utf-8").splitlines(), lines)


class GenerateReviewPr19(unittest.TestCase):
    """Review Darel PR #19: resume hanya dengan konfigurasi sama dan baris lama tahan mati keras."""

    @staticmethod
    def loader(calls, fail_after=None, on_call=None):
        def load():
            def gen(prompts, seed):
                if on_call:
                    on_call()
                if fail_after is not None and len(calls) >= fail_after:
                    raise G.GenError("mati di tengah")
                calls.append(seed)
                return [(raw_json([{"speaker": "player", "text": PLAYER}, {"speaker": "npc", "text": NPC_PLAIN}] * 2),
                         50, False) for _ in prompts]
            return gen, {"fake": True}
        return load

    def crash(self, d, limit, batch, after):
        with self.assertRaises(G.GenError):
            G.run(d, limit=limit, batch_size=batch, loader=self.loader([], fail_after=after))

    def test_resume_with_other_batch_size_rejected_before_touching_partial(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.crash(d, 8, 4, 1)
            partial = d / (G.RAW_NAME + ".partial")
            before = partial.read_bytes()
            self.assertEqual(len(before.splitlines()), 4)
            calls = []
            with self.assertRaisesRegex(G.GenError, "batch_size"):
                G.run(d, limit=8, batch_size=2, resume=True, loader=self.loader(calls))
            self.assertEqual(calls, [])
            self.assertEqual(partial.read_bytes(), before)
            with self.assertRaisesRegex(G.GenError, "limit"):
                G.run(d, limit=12, batch_size=4, resume=True, loader=self.loader(calls))
            doc = G.run(d, limit=8, batch_size=4, resume=True, loader=self.loader(calls))
            self.assertEqual((calls, doc["batch_size"]), ([S.SEED + 4], 4))
            self.assertFalse((d / (G.RAW_NAME + ".partial.json")).exists())

    def test_old_rows_on_disk_before_new_generation(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            self.crash(d, 24, 4, 4)
            partial = d / (G.RAW_NAME + ".partial")
            self.assertEqual(len(partial.read_text(encoding="utf-8").splitlines()), 16)
            seen = []
            on_call = lambda: seen.append(len(partial.read_text(encoding="utf-8").splitlines()))  # noqa: E731
            # Mati keras pada batch pertama setelah resume: baris lama harus sudah tersimpan di disk.
            with self.assertRaises(G.GenError):
                G.run(d, limit=24, batch_size=4, resume=True, loader=self.loader([], fail_after=0, on_call=on_call))
            self.assertEqual(seen, [16])
            self.assertEqual(len(partial.read_text(encoding="utf-8").splitlines()), 16)

    def test_effective_generation_records_model_defaults(self):
        eff = G.effective_generation({"do_sample": True, "temperature": 0.7, "top_p": 0.8, "top_k": 20,
                                      "eos_token_id": [151645, 151643], "pad_token_id": 151643}, G.PARAMS, 151643)
        self.assertEqual((eff["temperature"], eff["top_p"], eff["top_k"]), (0.8, 0.9, 20))
        self.assertIsNone(eff["repetition_penalty"])
        self.assertEqual(eff["eos_token_id"], [151645, 151643])
        self.assertEqual(G.PARAMS["top_k"], 20)


if __name__ == "__main__":
    unittest.main()
