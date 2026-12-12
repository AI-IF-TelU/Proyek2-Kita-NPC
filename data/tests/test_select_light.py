"""Tes DATA-06: select_light.py dengan fixture sintetis, tanpa data asli, tokenizer, atau jaringan."""
import collections
import contextlib
import csv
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
import select_light as S  # noqa: E402
import validate_v2 as V  # noqa: E402

LONG1 = "The lantern by the mill gate needs fresh oil before the storm reaches our valley tonight."
LONG2 = "I counted every sack of barley twice, and the miller still owes me three silver coins."
LONG3 = "Follow the river path north until you see the broken bridge covered in green moss."
LONG4 = "My brother sails the grey sea and sends letters only when the harvest moon is full."
LONG5 = "These stones were cut by hand when the old king still ruled the eastern hills."


def card(persona="I keep the mill lantern burning.", world="Zq Mill. A wooden mill beside a river."):
    return C.render_card({"who": "the miller", "persona": persona, "world": world, "partner": "farmer"}, 1)


def row(src, eid, split, turns, system=None):
    """turns: list of (role, content) or (role, content, loss)."""
    msgs = [{"role": "system", "content": system or card()}]
    for t in turns:
        m = {"role": t[0], "content": t[1]}
        if t[0] == "assistant":
            m["loss"] = t[2] if len(t) > 2 else True
        msgs.append(m)
    return {"example_id": eid, "source": src, "conversation_id": eid, "split": split, "language": "en",
            "messages": msgs,
            "provenance": {"repo": "r", "revision": "v", "file": "f", "row_index": 0, "content_sha256": "0" * 64,
                           "transforms": ["card_v2"], "template_variant": 1,
                           "card_source": {"file": "f", "row_index": 0, "content_sha256": "0" * 64}}}


def npc(i, split="unassigned"):
    return row("npc_v2", f"npc_v2:{i:05d}", split,
               [("assistant", "Welcome to the mill, traveler.", False), ("user", "Hello there."),
                ("assistant", LONG1 + " " + LONG2)])


def light_rows():
    return [
        # train 0: pembuka + 3 target panjang, grounded semua (mill/lantern/river)
        row("light", "light:train:00000", "train",
            [("assistant", "Good morning to you, farmer, and welcome."), ("user", "Hi."),
             ("assistant", LONG1), ("user", "Ok."), ("assistant", LONG3), ("user", "Fine."),
             ("assistant", "The mill wheel turns slowly when the river runs low in summer.")]),
        # train 1: 3 target, tidak grounded
        row("light", "light:train:00001", "train",
            [("assistant", "Opening words spoken first here."), ("user", "Yes?"),
             ("assistant", LONG2.replace("barley", "turnips").replace("miller", "baker")), ("user", "And?"),
             ("assistant", LONG4), ("user", "So?"), ("assistant", LONG5)]),
        # train 2: hanya 2 target tersisa -> dibuang (< 3)
        row("light", "light:train:00002", "train",
            [("assistant", "First line before the player speaks."), ("user", "Hm."),
             ("assistant", "Yes."), ("user", "What?"),
             ("assistant", "Every winter the frozen pond near our farm cracks loudly at dawn."), ("user", "Oh."),
             ("assistant", "A cart of apples rolled down the hill and broke against the fence.")]),
        # train 3: bukan anggota v1.0 -> tidak ikut
        row("light", "light:train:00003", "train", [("assistant", "Outside the mill a dog sleeps on warm dusty boards.")]),
        # valid 0: semua target hilang -> fallback giliran terakhir
        row("light", "light:valid:00000", "valid",
            [("assistant", "Hi."), ("user", "Hello, miller."), ("assistant", "Good day.")]),
        # test 0: target panjang tetap
        row("light", "light:test:00000", "test",
            [("assistant", "Hello."), ("user", "Tell me about the mill."),
             ("assistant", "The mill was built by my grandmother with oak from the northern forest.")]),
    ]


def fake_tokenizer():
    return (lambda texts: [len(t.split()) for t in texts]), {"available": True}


class Fixture:
    def __init__(self, d: Path, light=None):
        self.d = d
        self.in_dir = d / "processed_v2"
        self.in_dir.mkdir()
        data = {"npc_v2": [npc(0), npc(1), npc(2)], "light": light or light_rows()}
        stats = {}
        for src, rows in data.items():
            p = self.in_dir / f"{src}.jsonl"
            p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
            stats[src] = {"output": {"sha256": a.sha256_file(p)}}
        self.stats = d / "DATA-05-stats.json"
        self.stats.write_text(json.dumps(stats), encoding="utf-8")
        self.manifest = d / "DATA-03-manifest.json"
        self.manifest.write_text(json.dumps({"ids": {
            "npc_v2": {"train": ["npc_v2:00000", "npc_v2:00001"], "valid": ["npc_v2:00002"], "test": ["npc_v2:00002"]},
            "light": {"train": ["light:train:00000", "light:train:00001", "light:train:00002"],
                      "valid": ["light:valid:00000"], "test": ["light:test:00000"]}}}), encoding="utf-8")
        self.out = {"out_path": d / "out" / "light_d06.jsonl", "rank_path": d / "audit" / "rank.csv",
                    "stats_path": d / "audit" / "stats.json", "sample_path": d / "samples" / "sample.md"}

    def kwargs(self, **over):
        kw = {"in_dir": self.in_dir, "data05_stats": self.stats, "manifest_path": self.manifest,
              "tokenizer": fake_tokenizer, **self.out}
        kw.update(over)
        return kw

    def outputs(self):
        return {p.name: p.read_bytes() if p.exists() else None for p in self.out.values()}

    def leftovers(self):
        return sorted(p.name for p in self.d.rglob("*") if p.suffix in (".tmp", ".bak"))


def run_main(**kw):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = S.main([], **kw)
    return code, out.getvalue()


class Markers(unittest.TestCase):
    def test_each_reason_and_priority(self):
        counts = collections.Counter({S.norm_text(LONG1): 2, S.norm_text(LONG2): 1})
        self.assertEqual(S.marker_reason(LONG2, False, counts), "greeting")  # pembuka menang
        self.assertEqual(S.marker_reason("...", True, counts), "punct_or_greeting")
        self.assertEqual(S.marker_reason("Good morning, sir!", True, counts), "punct_or_greeting")
        self.assertEqual(S.marker_reason("I want bread now.", True, counts), "short")
        self.assertEqual(S.marker_reason("Hello there my good friend, welcome!", True, counts), "punct_or_greeting")
        self.assertEqual(S.marker_reason(LONG1.upper(), True, counts), "duplicate")
        self.assertIsNone(S.marker_reason(LONG2, True, counts))
        self.assertIsNone(S.marker_reason("I want fresh bread right now.", True, counts))  # 6 kata

    def test_duplicate_counts_assistant_turns_only_across_rows(self):
        r1 = row("light", "x1", "train", [("assistant", LONG1), ("user", LONG2)])
        r2 = row("light", "x2", "train", [("assistant", LONG2 + " "), ("user", LONG1)])
        r3 = row("light", "x3", "train", [("assistant", "*nods* " + LONG2.lower())])
        c = S.assistant_counts([r1, r2, r3])
        self.assertEqual(c[S.norm_text(LONG1)], 1)  # sebagai user tidak dihitung
        self.assertEqual(c[S.norm_text(LONG2)], 1)  # aksi *nods* membuat teksnya berbeda
        c = S.assistant_counts([r1, r2, row("light", "x4", "train", [("assistant", LONG2.upper())])])
        self.assertEqual(c[S.norm_text(LONG2)], 2)

    def test_mark_row_keeps_text_and_data05_markers(self):
        r = row("light", "x", "train", [("assistant", "Hello."), ("user", "Hi."), ("assistant", LONG1, False),
                                        ("user", "Ok."), ("assistant", "Sure."), ("user", "So."), ("assistant", LONG2)])
        new, marked, fb = S.mark_row(r, collections.Counter(), heldout=False)
        self.assertEqual([m["content"] for m in new["messages"]], [m["content"] for m in r["messages"]])
        self.assertEqual([m.get("loss") for m in new["messages"] if m["role"] == "assistant"],
                         [False, False, False, True])
        self.assertEqual(marked, [(1, "greeting"), (5, "short")])
        self.assertFalse(fb)
        self.assertEqual(new["provenance"]["transforms"], ["card_v2", "loss_false_greeting", "loss_false_short"])
        self.assertTrue(r["messages"][1]["loss"], "baris masukan tidak boleh diubah di tempat")

    def test_heldout_fallback_only_when_no_target_left(self):
        r = row("light", "x", "valid", [("assistant", "Hi."), ("user", "Hello."), ("assistant", "Yes.")])
        new, marked, fb = S.mark_row(r, collections.Counter(), heldout=True)
        self.assertTrue(fb)
        self.assertEqual([m["loss"] for m in new["messages"] if m["role"] == "assistant"], [False, True])
        self.assertEqual(marked, [(1, "greeting")])
        self.assertIn("loss_kept_heldout", new["provenance"]["transforms"])
        self.assertEqual(V.row_errors(new), [])
        _, _, fb = S.mark_row(r, collections.Counter(), heldout=False)
        self.assertFalse(fb)
        r2 = row("light", "y", "valid", [("assistant", "Hi."), ("user", "Hello."), ("assistant", LONG1)])
        new2, _, fb2 = S.mark_row(r2, collections.Counter(), heldout=True)
        self.assertFalse(fb2)
        self.assertNotIn("loss_kept_heldout", new2["provenance"]["transforms"])


class Grounding(unittest.TestCase):
    def test_stopwords_ignored(self):
        self.assertEqual(S.content_words("The mill and THE river, of it all!"), {"mill", "river"})

    def test_zero_partial_full(self):
        def g(*targets):
            return S.grounding(row("light", "x", "train", [("user", "Hm.")] + [("assistant", t) for t in targets]))
        self.assertEqual(g("Bread is warm today.")[0], 0.0)
        self.assertEqual(g("The lantern glows.", "Bread is warm today.")[:3], (0.5, 1, 2))
        self.assertEqual(g("The river is high.", "Zq mill again.")[0], 1.0)  # world ikut
        r = row("light", "x", "train", [("user", "Hm."), ("assistant", "Lantern!", False), ("assistant", "Bread.")])
        self.assertEqual(S.grounding(r)[:3], (0.0, 0, 1), "hanya giliran loss:true yang dihitung")


class EndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_success_rank_shares_and_byte_identical(self):
        fx = Fixture(self.d)
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        rows = V.read_jsonl(fx.out["out_path"])
        self.assertEqual(V.validate_rows(rows), [])
        ids = [r["example_id"] for r in rows]
        self.assertEqual(ids, ["light:train:00000", "light:train:00001", "light:valid:00000", "light:test:00000"])
        stats = json.loads(fx.out["stats_path"].read_text(encoding="utf-8"))
        self.assertEqual(stats["train_dropped_lt_min_targets_ids"], ["light:train:00002"])
        self.assertEqual(stats["heldout_fallback_ids"], ["light:valid:00000"])
        self.assertEqual(stats["light"]["train"]["loss_false_data06_rows_in"]["greeting"], 3)
        self.assertEqual(stats["light"]["train"]["loss_false_data06"]["greeting"], 2)
        self.assertEqual(stats["light"]["valid"]["rows_out"], 1)
        with open(fx.out["rank_path"], encoding="utf-8") as f:
            rank = list(csv.DictReader(f))
        self.assertEqual([x["example_id"] for x in rank], ["light:train:00000", "light:train:00001"])
        self.assertEqual(float(rank[0]["grounding"]), 1.0)
        self.assertEqual(float(rank[1]["grounding"]), 0.0)
        npc_turns = stats["npc_train_v1_denominator"]["loss_true_turns"]
        npc_tok = stats["npc_train_v1_denominator"]["target_tokens_est"]
        self.assertEqual((npc_turns, npc_tok), (2, 2 * len((LONG1 + " " + LONG2).split())))
        cum_t, cum_k = int(rank[1]["cum_light_turns"]), int(rank[1]["cum_light_tokens_est"])
        self.assertEqual(cum_t, 6)
        self.assertAlmostEqual(float(rank[1]["light_share_turns"]), cum_t / (cum_t + npc_turns), places=6)
        self.assertAlmostEqual(float(rank[1]["light_share_tokens_est"]), cum_k / (cum_k + npc_tok), places=6)
        self.assertIn("DATA-09", stats["recompute_note"])
        self.assertIn("estimasi", stats["token_estimate_note"])  # review Darel PR #18
        self.assertEqual(list(rank[0]), list(S.RANK_COLUMNS))
        self.assertTrue(all(c.endswith("_est") for c in rank[0] if "tokens" in c))
        self.assertNotIn(LONG1, fx.out["rank_path"].read_text(encoding="utf-8") + json.dumps(stats))
        first = fx.outputs()
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        self.assertEqual(fx.outputs(), first)
        self.assertEqual(fx.leftovers(), [])

    def test_duplicate_scope_is_per_split_members(self):
        # Review Darel PR #18: duplikat dihitung per split dari anggota v1.0 saja. Teks yang sama di
        # valid/test atau di baris non-anggota tidak boleh membuat giliran train menjadi loss:false.
        rows = light_rows()
        rows[3] = row("light", "light:train:00003", "train", [("assistant", LONG3)])  # bukan anggota
        rows[5] = row("light", "light:test:00000", "test",
                      [("assistant", "Hello."), ("user", "Tell me about the mill."), ("assistant", LONG1)])
        fx = Fixture(self.d, light=rows)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        out = {r["example_id"]: r for r in V.read_jsonl(fx.out["out_path"])}
        self.assertIn("light:train:00000", out, "LONG1/LONG3 di test/non-anggota tidak boleh menandai train")
        self.assertEqual([m["loss"] for m in out["light:train:00000"]["messages"] if m["role"] == "assistant"],
                         [False, True, True, True])
        self.assertTrue(out["light:test:00000"]["messages"][-1]["loss"], "test juga tidak dipengaruhi train")
        stats = json.loads(fx.out["stats_path"].read_text(encoding="utf-8"))
        for sp in ("train", "valid", "test"):
            self.assertEqual(stats["light"][sp]["loss_false_data06_rows_in"]["duplicate"], 0, sp)

    def test_duplicate_within_train_still_marked(self):
        rows = light_rows()
        extra = [("user", "And then?"), ("assistant", LONG3)]  # LONG3 juga ada di train 0
        rows[1] = row("light", "light:train:00001", "train",
                      [(m["role"], m["content"]) for m in rows[1]["messages"][1:]] + extra)
        fx = Fixture(self.d, light=rows)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        stats = json.loads(fx.out["stats_path"].read_text(encoding="utf-8"))
        self.assertEqual(stats["light"]["train"]["loss_false_data06_rows_in"]["duplicate"], 2)

    def test_rank_tie_breaks_are_deterministic(self):
        ranked = [{"example_id": e, "grounding": g, "loss_true_turns": n}
                  for e, g, n in (("b", 0.5, 3), ("a", 0.5, 3), ("c", 0.5, 4), ("d", 0.9, 3))]
        ranked.sort(key=lambda x: (-x["grounding"], -x["loss_true_turns"], x["example_id"]))
        self.assertEqual([x["example_id"] for x in ranked], ["d", "c", "a", "b"])

    def test_best_cut(self):
        r = [{"rank": 1, "light_share_turns": 0.1, "light_share_tokens_est": 0.05},
             {"rank": 2, "light_share_turns": 0.3, "light_share_tokens_est": 0.2},
             {"rank": 3, "light_share_turns": 0.35, "light_share_tokens_est": 0.25}]
        self.assertEqual(S.best_cut(r), 2)
        self.assertEqual(S.best_cut(r[2:]), 0)

    def assert_fails_unchanged(self, fx, kw, expect):
        before = fx.outputs()
        code, out = run_main(**kw)
        self.assertEqual(code, 1, out)
        self.assertIn("GAGAL", out)
        self.assertIn(expect, out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(fx.outputs(), before)
        self.assertEqual(fx.leftovers(), [])

    def test_bad_inputs_exit_1_and_change_nothing(self):
        fx = Fixture(self.d)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        self.assert_fails_unchanged(fx, fx.kwargs(tokenizer=lambda: (None, {"reason": "offline"})), "tokenizer")
        self.assert_fails_unchanged(fx, fx.kwargs(manifest_path=self.d / "nope.json"), "tidak ada")
        bad = self.d / "bad.json"
        bad.write_text("{", encoding="utf-8")
        self.assert_fails_unchanged(fx, fx.kwargs(manifest_path=bad), "tidak sah")
        self.assert_fails_unchanged(fx, fx.kwargs(data05_stats=bad), "bukan JSON")
        light = fx.in_dir / "light.jsonl"
        original = light.read_bytes()
        light.write_bytes(original + b"\n")
        self.assert_fails_unchanged(fx, fx.kwargs(), "tidak cocok")
        light.unlink()
        self.assert_fails_unchanged(fx, fx.kwargs(), "tidak ada")
        light.write_bytes(original)
        self.assertEqual(run_main(**fx.kwargs())[0], 0)

    def test_broken_jsonl_and_missing_member_fail(self):
        fx = Fixture(self.d)
        light = fx.in_dir / "light.jsonl"
        light.write_text("{broken\n", encoding="utf-8")
        stats = json.loads(fx.stats.read_text(encoding="utf-8"))
        stats["light"]["output"]["sha256"] = a.sha256_file(light)
        fx.stats.write_text(json.dumps(stats), encoding="utf-8")
        self.assert_fails_unchanged(fx, fx.kwargs(), "ditolak validate_v2")
        sub = self.d / "b"
        sub.mkdir()
        fx2 = Fixture(sub, light=[r for r in light_rows() if r["example_id"] != "light:test:00000"])
        self.assert_fails_unchanged(fx2, fx2.kwargs(), "tidak ada di masukan")

    def test_train_member_dropped_by_data05_is_recorded_not_fatal(self):
        fx = Fixture(self.d, light=[r for r in light_rows() if r["example_id"] != "light:train:00002"])
        self.assertEqual(run_main(**fx.kwargs())[0], 0)
        stats = json.loads(fx.out["stats_path"].read_text(encoding="utf-8"))
        self.assertEqual(stats["train_dropped_data05_no_loss_target_ids"], ["light:train:00002"])
        self.assertEqual(stats["train_v1_members"], 3)

    def test_missing_loss_counts_as_target(self):
        """Revisi Darel DATA-05: assistant tanpa loss = target (dulu KeyError)."""
        rows = light_rows()
        for m in rows[0]["messages"]:
            m.pop("loss", None)
        fx = Fixture(self.d, light=rows)
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        kept = {r["example_id"]: r for r in V.read_jsonl(fx.out["out_path"])}
        msgs = kept["light:train:00000"]["messages"]
        self.assertIs(msgs[1]["loss"], False)  # sapaan pembuka ditulis eksplisit
        self.assertEqual(sum(V.is_target(m) for m in msgs), 3)

    def test_npc_train_member_dropped_by_data05_not_fatal(self):
        fx = Fixture(self.d)
        npc_path = fx.in_dir / "npc_v2.jsonl"
        npc_path.write_text("".join(json.dumps(r) + "\n" for r in [npc(1), npc(2)]), encoding="utf-8", newline="\n")
        stats = json.loads(fx.stats.read_text(encoding="utf-8"))
        stats["npc_v2"]["output"]["sha256"] = a.sha256_file(npc_path)
        fx.stats.write_text(json.dumps(stats), encoding="utf-8")
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        den = json.loads(fx.out["stats_path"].read_text(encoding="utf-8"))["npc_train_v1_denominator"]
        self.assertEqual((den["rows"], den["train_v1_dropped_data05_ids"]), (1, ["npc_v2:00000"]))

    def test_output_greeting_validated_except_heldout(self):
        """Permintaan Dianne: sapaan pembuka light_d06 wajib loss:false, kecuali loss_kept_heldout."""
        fx = Fixture(self.d)
        real = S.mark_row
        with mock.patch.object(S, "mark_row", lambda r, c, heldout: (r, [], False)):
            self.assert_fails_unchanged(fx, fx.kwargs(), "greeting_not_loss_false")
        self.assertIs(S.mark_row, real)
        code, out = run_main(**fx.kwargs())
        self.assertEqual(code, 0, out)
        kept = {r["example_id"]: r for r in V.read_jsonl(fx.out["out_path"])}
        heldout = kept["light:valid:00000"]
        self.assertIn("loss_kept_heldout", heldout["provenance"]["transforms"])
        self.assertEqual(V.validate_rows(list(kept.values()), V.GREETING_SOURCES_D06), [])

    def test_check_kept_gates(self):
        rows = light_rows()
        members = {"train": ["light:train:00000"], "valid": ["light:valid:00000"], "test": ["light:test:00000"]}
        ok = [rows[0], rows[4], rows[5]]
        S.check_kept(ok, rows, members)
        with self.assertRaisesRegex(S.InputError, "valid berubah"):
            S.check_kept([rows[0], rows[5]], rows, members)
        with self.assertRaisesRegex(S.InputError, "di luar train"):
            S.check_kept(ok + [rows[1]], rows, members)
        changed = json.loads(json.dumps(rows[5]))
        changed["messages"][-1]["content"] += " extra"
        with self.assertRaisesRegex(S.InputError, "teks pesan berubah"):
            S.check_kept([rows[0], rows[4], changed], rows, members)

    def test_arguments_rejected(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(S.main(["light"]), 1)


if __name__ == "__main__":
    unittest.main()
