"""Tes DATA-09: split_v2.py, test_pack_v2.py, dan validate_v2.py --card dengan fixture sintetis.

Fixture tidak memakai teks dataset: kata dibangkitkan dari tag unik (mis. `qv3k0 qv3k1 ...`), sehingga tidak ada
tabrakan K5/K6 kecuali yang sengaja dibuat, dan tidak ada teks LIGHT/NPC/sintetis di repo.
"""
import contextlib
import copy
import hashlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import card_v2 as C  # noqa: E402
import split_v2 as S  # noqa: E402
import test_pack_v2 as TP  # noqa: E402
import validate_v2 as V  # noqa: E402

PIECE = re.compile(r"<\|im_(?:start|end)\|>|\s+|[^\s<]+|<")


def fake_encoder(_sha):
    def batch(texts):
        out = []
        for t in texts:
            ms = list(PIECE.finditer(t))
            out.append(([len(m.group(0)) for m in ms], [(m.start(), m.end()) for m in ms]))
        return out
    return batch, {"method": "palsu (tes)", "revision": "tes"}


def words(tag, n=30):
    return " ".join(f"{tag}w{i}" for i in range(n)) + "."


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def card(tag, variant=1, persona=None):
    return C.render_card({"who": f"N{tag}, a r{tag}", "persona": persona or words(f"p{tag}", 12),
                          "world": words(f"x{tag}", 8), "partner": "the traveler"}, variant)


def row(src, eid, split, tag, n_targets=2, variant=1, persona=None, extra=None, last_loss=True, sha_key=None):
    msgs = [{"role": "system", "content": card(tag, variant, persona)}]
    for i in range(n_targets):
        msgs.append({"role": "user", "content": words(f"u{tag}{i}", 6)})
        msgs.append({"role": "assistant", "content": words(f"a{tag}{i}"), "loss": True})
    if extra:
        msgs[-1]["content"] += " " + extra
    if not last_loss:
        msgs += [{"role": "user", "content": words(f"uz{tag}", 6)},
                 {"role": "assistant", "content": "Ok.", "loss": False}]
    prov = {"repo": "r", "revision": "v", "file": "f", "row_index": 0, "content_sha256": sha_key or sha(eid),
            "transforms": ["card_v2"], "template_variant": variant,
            "card_source": {"file": "f", "row_index": 0, "content_sha256": "0" * 64}}
    if src == "synthetic":
        prov["generation"] = {"prompt_sha256": "1" * 64, "seed": 7, "category": "no_bait"}
    return {"example_id": eid, "source": src, "conversation_id": eid, "split": split, "language": "en",
            "messages": msgs, "provenance": prov}


CASE = ("Speak English as Zorvex, a glassblower. Your custom is to hum before speaking. You inherited a copper bell "
        "from Quillan. Entry to the salt vault requires this event: the tide turns. Stay in character.")
DEV = [{"name": "Plovna", "role": "a ferry clerk", "rule": "Never stamp a ticket after dusk.",
        "knowledge": "A green tag marks the blue ledger.", "world": "The ferry hut stands by the reeds.",
        "prompts": {"ordinary": ["What does the green tag mark?", "It marks the blue ledger."]}}]


class Env:
    """Direktori sementara berisi semua masukan split_v2 (fixture) dan tempat keluaran."""

    def __init__(self, d: Path, rows: dict | None = None):
        self.d = d
        self.proc, self.audit, self.v1, self.out = d / "proc", d / "audit", d / "v1", d / "out"
        for p in (self.proc, self.audit, self.v1):
            p.mkdir()
        self.pack = d / "packages" / "v2" / "test_heldout_v2.jsonl"
        self.cases, self.devset = d / "cases.jsonl", d / "dev.json"
        self.rows = rows or self.default_rows()
        self.write()

    @staticmethod
    def default_rows():
        npc = [row("npc_v2", f"npc_v2:{i:05d}", "unassigned", f"n{i}", n_targets=4) for i in range(6)]
        npc.append(row("npc_v2", "npc_v2:00099", "unassigned", "n99"))  # bukan anggota v1.0
        light = ([row("light", f"light:train:{i:05d}", "train", f"l{i}") for i in range(2)]
                 + [row("light", "light:valid:00000", "valid", "lv", variant=2),
                    row("light", "light:test:00000", "test", "lt", variant=3, last_loss=False)])
        syn = [row("synthetic", "synthetic:00000", "train", "s0", n_targets=1, sha_key="9" * 64)]
        return {"npc_v2": npc, "light": light, "synthetic": syn}

    members = {"npc_v2": {"train": ["npc_v2:00000", "npc_v2:00001", "npc_v2:00002", "npc_v2:00003",
                                    "npc_v2:00077"],  # 00077 dibuang DATA-05 (boleh)
                          "valid": ["npc_v2:00004"], "test": ["npc_v2:00005"]},
               "light": {"train": ["light:train:00000", "light:train:00001", "light:train:00002"],
                         "valid": ["light:valid:00000"], "test": ["light:test:00000"]}}

    def write(self):
        shas = {}
        for src, name in S.INPUT_FILES.items():
            p = self.proc / name
            p.write_text("".join(json.dumps(r) + "\n" for r in self.rows[src]), encoding="utf-8", newline="\n")
            shas[src] = hashlib.sha256(p.read_bytes()).hexdigest()
        rank = self.audit / "DATA-06-peringkat.csv"
        rank.write_text("rank,example_id\n1,light:train:00001\n2,light:train:00000\n", encoding="utf-8",
                        newline="\n")
        self.devset.write_text(json.dumps(DEV), encoding="utf-8")
        self.cases.write_text(json.dumps({"test_id": "c1", "messages": [
            {"role": "system", "content": CASE}, {"role": "user", "content": "Where is the copper bell kept now?"}]})
            + "\n", encoding="utf-8")
        dump = lambda n, o: (self.audit / n).write_text(json.dumps(o), encoding="utf-8")  # noqa: E731
        dump("DATA-05-stats.json", {"npc_v2": {"output": {"sha256": shas["npc_v2"]}}})
        dump("DATA-06-stats.json", {"outputs": {"light_d06": {"sha256": shas["light"]},
                                                "ranking": {"sha256": hashlib.sha256(rank.read_bytes()).hexdigest()}}})
        dump("DATA-08-stats.json", {"output": {"sha256": shas["synthetic"]}, "inputs": {"raw": {"sha256": "8" * 64}},
                                    "k7": {"references": {"devset": {
                                        "sha256": hashlib.sha256(self.devset.read_bytes()).hexdigest()}}}})
        dump("DATA-03-manifest.json", {"ids": self.members, "tokenizer": {"tokenizer_json_sha256": "f" * 64}})
        arts = {}
        for src in ("npc_v2", "light"):
            for sp in ("valid", "test"):
                p = self.v1 / f"{src}_{sp}.jsonl"
                p.write_text("".join(json.dumps({"example_id": x, "conversation_id": x}) + "\n"
                                     for x in self.members[src][sp]), encoding="utf-8", newline="\n")
                arts[f"data/splits/{src}_{sp}.jsonl"] = {"sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        dump("data-v1.0.lock.json", {"artifacts": arts})

    def kwargs(self):
        return {"proc_dir": self.proc, "audit_dir": self.audit, "v1_dir": self.v1, "out_dir": self.out,
                "pack_path": self.pack, "cases": self.cases, "devset": self.devset, "encoder": fake_encoder}

    def snapshot(self):
        return {p.relative_to(self.d).as_posix(): p.read_bytes() for p in sorted(self.d.rglob("*")) if p.is_file()}


def run_main(env: Env) -> tuple[int, str]:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        code = S.main([], **env.kwargs())
    return code, buf.getvalue()


def read(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


class TestBuild(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = Env(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_outputs_membership_and_variant(self):
        code, out = run_main(self.env)
        self.assertEqual(code, 0, out)
        self.assertIn("BELUM dikunci", out)
        m = json.loads((self.env.audit / "DATA-09-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(m["counts"], {"npc_v2": {"train": 4, "valid": 1, "test": 1},
                                       "light": {"train": 2, "valid": 1, "test": 1}, "synthetic": {"train": 1}})
        self.assertEqual(m["reductions"]["npc_v2_train_v1_missing_data05"], ["npc_v2:00077"])
        self.assertEqual(m["reductions"]["npc_v2_non_members"], 1)
        orig = {r["example_id"]: r for rs in self.env.rows.values() for r in rs}
        for src, sp in S.FILES:
            for r in read(self.env.out / f"{src}_{sp}.jsonl"):
                self.assertEqual(r["split"], sp)
                o = orig[r["example_id"]]
                self.assertEqual(r["messages"][1:], o["messages"][1:])  # giliran tidak berubah
                if sp == "train":
                    self.assertEqual(r["messages"][0], o["messages"][0])
                else:
                    v, f = C.parse_card(r["messages"][0]["content"])
                    self.assertEqual((v, f), (1, C.parse_card(o["messages"][0]["content"])[1]))
                    self.assertEqual(r["provenance"]["template_variant"], 1)
                    if o["provenance"]["template_variant"] != 1:
                        self.assertIn("template_variant_fixed", r["provenance"]["transforms"])
        self.assertEqual(V.validate_rows([r for p in self.env.out.glob("*.jsonl") for r in read(p)],
                                         V.GREETING_SOURCES_D06), [])
        self.assertEqual(m["heldout"]["count"], 2)
        self.assertEqual(set(m["heldout"]), {"count", "by_source", "sha256", "ids_by_source", "path", "schema"})
        st = json.loads((self.env.audit / "DATA-09-stats.json").read_text(encoding="utf-8"))
        self.assertTrue(all(st["gates"].values()))
        self.assertEqual(st["audit_k1_k6"]["failed"], [])

    def test_rerun_byte_identical(self):
        self.assertEqual(run_main(self.env)[0], 0)
        first = self.env.snapshot()
        self.assertEqual(run_main(self.env)[0], 0)
        self.assertEqual(self.env.snapshot(), first)

    def test_bad_input_changes_nothing(self):
        self.assertEqual(run_main(self.env)[0], 0)
        before = self.env.snapshot()
        with open(self.env.proc / "light_d06.jsonl", "a", encoding="utf-8") as f:
            f.write("{}\n")  # SHA tidak cocok lagi dengan DATA-06
        after_input = self.env.snapshot()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("GAGAL", out)
        self.assertNotIn("Traceback", out)
        self.assertEqual(self.env.snapshot(), after_input)
        self.assertFalse([p for p in self.env.d.rglob("*") if p.suffix in (".tmp", ".bak")])
        self.assertNotEqual(before, after_input)

    def test_heldout_member_missing_fails(self):
        self.env.rows["light"] = [r for r in self.env.rows["light"] if r["split"] != "valid"]
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("anggota light valid", out)

    def test_conversation_id_must_match_v1(self):
        self.env.rows["npc_v2"][4]["conversation_id"] = "lain"
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("conversation_id npc_v2 valid", out)

    def test_over_max_seq_len_fails(self):
        with mock.patch.object(S.tm, "MAX_SEQ_LEN", 50):
            code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("melebihi 50 token", out)
        self.assertFalse(self.env.out.exists())


class TestK7(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = Env(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_train_hit_dropped_heldout_hit_reported(self):
        self.env.rows["npc_v2"][1] = row("npc_v2", "npc_v2:00001", "unassigned", "n1", n_targets=4,
                                         extra="Zorvex sends regards.")
        self.env.rows["npc_v2"][4] = row("npc_v2", "npc_v2:00004", "unassigned", "n4", n_targets=4,
                                         extra="The blue ledger is here.")
        self.env.write()
        with mock.patch.object(S, "K7_DROP_GUARD_PCT", 50):
            code, out = run_main(self.env)
        self.assertEqual(code, 0, out)
        st = json.loads((self.env.audit / "DATA-09-stats.json").read_text(encoding="utf-8"))
        self.assertEqual([d["example_id"] for d in st["k7"]["train_dropped"]], ["npc_v2:00001"])
        self.assertEqual(st["k7"]["train_dropped"][0]["entities"], ["zorvex"])
        self.assertEqual([d["example_id"] for d in st["k7"]["heldout_hits_reported"]], ["npc_v2:00004"])
        self.assertEqual(st["k7"]["heldout_hits_reported"][0]["entities"], ["blue ledger"])
        ids = [r["example_id"] for r in read(self.env.out / "npc_v2_train.jsonl")]
        self.assertNotIn("npc_v2:00001", ids)
        self.assertEqual(len(read(self.env.out / "npc_v2_valid.jsonl")), 1)

    def test_single_word_devset_entity_only_reported(self):
        self.env.rows["npc_v2"][2] = row("npc_v2", "npc_v2:00002", "unassigned", "n2", n_targets=4,
                                         extra="A ledger waited.")
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 0, out)
        st = json.loads((self.env.audit / "DATA-09-stats.json").read_text(encoding="utf-8"))
        self.assertEqual(st["k7"]["train_dropped"], [])
        self.assertEqual(st["k7"]["single_word_hit_rows_reported"]["npc_v2"]["train"], 1)
        self.assertEqual(len(read(self.env.out / "npc_v2_train.jsonl")), 4)

    def test_devset_name_is_core_and_ledger_head_noun_single_word(self):
        core, single = S.k7_sets(S.k7.load_refs(self.env.cases, self.env.devset))
        self.assertIn("plovna", core)
        self.assertIn("zorvex", core)
        self.assertIn("ledger", single)
        self.assertNotIn("ledger", core)

    def test_guard_stops_without_dropping(self):
        self.env.rows["npc_v2"][1] = row("npc_v2", "npc_v2:00001", "unassigned", "n1", n_targets=4,
                                         extra="Zorvex sends regards.")
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("perlu keputusan Dianne", out)
        self.assertFalse(self.env.out.exists())

    def test_synthetic_hit_fails(self):
        self.env.rows["synthetic"][0] = row("synthetic", "synthetic:00000", "train", "s0", n_targets=1,
                                            extra="The ledger.", sha_key="9" * 64)
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("K7 sintetis", out)


class TestCrossSplit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = Env(Path(self.tmp.name))

    def tearDown(self):
        self.tmp.cleanup()

    def test_train_side_of_persona_collision_dropped(self):
        same = words("shared", 12)
        self.env.rows["npc_v2"][3] = row("npc_v2", "npc_v2:00003", "unassigned", "n3", n_targets=4, persona=same)
        self.env.rows["npc_v2"][5] = row("npc_v2", "npc_v2:00005", "unassigned", "n5", n_targets=4, persona=same)
        self.env.write()
        with mock.patch.object(S, "K7_DROP_GUARD_PCT", 50):
            code, out = run_main(self.env)
        self.assertEqual(code, 0, out)
        st = json.loads((self.env.audit / "DATA-09-stats.json").read_text(encoding="utf-8"))
        self.assertEqual(st["audit_k1_k6"]["train_dropped"], [{"example_id": "npc_v2:00003", "checks": ["K3"]}])
        self.assertEqual(st["audit_k1_k6"]["failed"], [])
        self.assertEqual([r["example_id"] for r in read(self.env.out / "npc_v2_test.jsonl")], ["npc_v2:00005"])

    def test_valid_test_collision_fails(self):
        same = words("shared", 12)
        self.env.rows["npc_v2"][4] = row("npc_v2", "npc_v2:00004", "unassigned", "n4", n_targets=4, persona=same)
        self.env.rows["npc_v2"][5] = row("npc_v2", "npc_v2:00005", "unassigned", "n5", n_targets=4, persona=same)
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("tidak dapat diselesaikan di train", out)

    def test_duplicate_content_key_fails(self):
        self.env.rows["npc_v2"][0]["provenance"]["content_sha256"] = sha("npc_v2:00001")
        self.env.write()
        code, out = run_main(self.env)
        self.assertEqual(code, 1)
        self.assertIn("K1_duplicate_content_key", out)

    def test_synthetic_rows_share_raw_sha(self):
        a = row("synthetic", "synthetic:00000", "train", "s0", n_targets=1, sha_key="9" * 64)
        b = row("synthetic", "synthetic:00001", "train", "s1", n_targets=1, sha_key="9" * 64)
        b["provenance"]["row_index"] = 1
        self.assertNotEqual(S.content_key(a), S.content_key(b))


class TestPortion(unittest.TestCase):
    def _final(self, npc_turns, light_turns, syn_turns):
        def r(eid, src, n):
            return row(src, eid, "train", eid.replace(":", ""), n_targets=n)
        final = {f: [] for f in S.FILES}
        final[("npc_v2", "train")] = [r("npc_v2:00000", "npc_v2", npc_turns)]
        final[("light", "train")] = [r(f"light:train:{i:05d}", "light", n) for i, n in enumerate(light_turns)]
        final[("synthetic", "train")] = [r("synthetic:00000", "synthetic", syn_turns)] if syn_turns else []
        tok = {x["example_id"]: {"n_target": 10 * len(S.target_words(x)), "n_tokens": 0, "boundary": 0}
               for rs in final.values() for x in rs}
        return final, tok

    def test_integer_caps_inclusive(self):
        # NPC 6 + sintetis 1 + LIGHT 3 = 10 giliran: LIGHT tepat 30% dan sintetis 10% lolos; giliran ke-4 tidak.
        final, tok = self._final(6, [3, 1], 1)
        table, summary = S.portion_table(["light:train:00000", "light:train:00001"], final, tok)
        self.assertEqual([x["within_caps"] for x in table], [1, 1, 0])
        self.assertEqual(table[1]["light_share_turns"], "0.300000")
        self.assertEqual(summary["k_max_within_caps"], 1)
        self.assertTrue(summary["within_caps_contiguous_from_0"])

    def test_synthetic_cap(self):
        final, tok = self._final(5, [], 1)  # 1/6 = 16,7% > 15%
        table, summary = S.portion_table([], final, tok)
        self.assertEqual(table[0]["within_caps"], 0)
        self.assertIsNone(summary["k_max_within_caps"])

    def test_dropped_ranked_row_skipped(self):
        final, tok = self._final(20, [1], 0)
        table, _ = S.portion_table(["light:train:00009", "light:train:00000"], final, tok)
        self.assertEqual([x["light_rows"] for x in table], [0, 0, 1])

    def test_ranked_list_must_cover_light_train(self):
        final, tok = self._final(20, [1], 0)
        with self.assertRaises(S.InputError):
            S.portion_table([], final, tok)


class TestHistogram(unittest.TestCase):
    def test_bins_ordered_after_json_dump(self):
        h = S.word_histogram([1, 5, 6, 150, 151, 900])
        self.assertEqual(h[0], ["1-5", 2])
        self.assertEqual(h[1], ["6-10", 1])
        self.assertEqual(h[-2], ["101-150", 1])
        self.assertEqual(h[-1], ["151+", 2])
        again = json.loads(S.atomic.dump_json({"h": h}))["h"]  # dump_json mengurutkan kunci dict
        self.assertEqual([lab for lab, _ in again], [lab for lab, _ in h])


class TestPackV2(unittest.TestCase):
    def test_cut_at_last_target_and_check(self):
        r = row("light", "light:test:00000", "test", "lt", last_loss=False)
        p = TP.to_pack_row(r)
        self.assertEqual(p["reference_index"], 4)
        self.assertEqual(p["reference"], r["messages"][4]["content"])
        self.assertEqual(p["messages"], [{"role": m["role"], "content": m["content"]} for m in r["messages"][:4]])
        self.assertFalse(p["opening_only"])
        self.assertEqual(tuple(p), TP.PACK_FIELDS)
        originals = {r["example_id"]: r}
        self.assertEqual(TP.pack_errors([p], originals, {"npc_v2": 0, "light": 1}), [])
        bad = copy.deepcopy(p)
        bad["reference"] += " x"
        self.assertTrue(TP.pack_errors([bad], originals, {"npc_v2": 0, "light": 1}))
        self.assertTrue(TP.pack_errors([p], originals))  # bukan 169/169

    def test_opening_only_and_leak(self):
        r = row("light", "light:test:00001", "test", "lo", n_targets=1)
        r["messages"] = [r["messages"][0], {"role": "assistant", "content": "Welcome in, keeper.", "loss": True},
                         {"role": "user", "content": "Hm."}, {"role": "assistant", "content": "Ok.", "loss": False}]
        p = TP.to_pack_row(r)
        self.assertTrue(p["opening_only"])
        self.assertEqual(p["messages"], [{"role": "system", "content": r["messages"][0]["content"]}])
        self.assertTrue(TP.leaks("Welcome in, keeper.", [{"role": "user", "content": "Welcome in, keeper."}]))

    def test_check_cli(self):
        with tempfile.TemporaryDirectory() as d:
            env = Env(Path(d))
            self.assertEqual(run_main(env)[0], 0)
            one = {"npc_v2": 1, "light": 1}
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(TP.check(env.out, env.pack, one), 0)
                self.assertEqual(TP.check(env.out, env.pack), 1)  # bukan 169/169
            self.assertIn("LULUS", buf.getvalue())
            env.pack.write_text(env.pack.read_text(encoding="utf-8").replace('"en"', '"id"', 1),
                                encoding="utf-8", newline="\n")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(TP.check(env.out, env.pack, one), 1)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(TP.main([]), 2)


class TestCardCli(unittest.TestCase):
    def test_card_mode(self):
        with tempfile.TemporaryDirectory() as d:
            good, bad = Path(d) / "good.txt", Path(d) / "bad.txt"
            good.write_text(C.render_card(C.EXAMPLE_FIELDS, 2) + "\n", encoding="utf-8")
            bad.write_text(C.render_card(C.EXAMPLE_FIELDS, 1).replace("Persona: ", "Persona:"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(V.main(["--card", str(good)]), 0)
                self.assertEqual(V.main(["--card", str(good), str(bad)]), 1)
                self.assertEqual(V.main(["--card"]), 2)
            self.assertIn("sah, varian 2", buf.getvalue())
            self.assertIn("bukan_kartu_v2", buf.getvalue())
        self.assertEqual(V.card_errors(""), ["kartu_kosong"])


class TestRankingInput(unittest.TestCase):
    def test_ranking_must_be_contiguous(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "r.csv"
            p.write_text("rank,example_id\n1,a\n3,b\n", encoding="utf-8")
            with self.assertRaises(S.InputError):
                S.load_ranking(p, hashlib.sha256(p.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
