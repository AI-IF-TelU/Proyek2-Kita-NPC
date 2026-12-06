"""Tes DATA-03 (split.py dan validate.py --final) dengan fixture sintetis, tanpa data asli dan tanpa jaringan."""
import collections
import contextlib
import copy
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import atomic  # noqa: E402
import split as S  # noqa: E402
import validate as v  # noqa: E402


def words(tag, n=8):
    return " ".join(f"{tag}x{i}" for i in range(n))


def prov(i, transforms):
    return {"repo": "r", "revision": "v", "file": "f", "row_index": i,
            "content_sha256": f"{i:064x}", "transforms": transforms}


def npc_row(i, name, truncated=False):
    msgs = [{"role": "system", "content": f"Enter roleplay mode. You are {name}. Background: {words(f'nb{i}', 12)}"},
            {"role": "assistant", "content": words(f"na{i}")}, {"role": "user", "content": words(f"nu{i}")},
            {"role": "assistant", "content": words(f"nc{i}")}]
    tr = ["first_user_to_system"] + (["truncated_before_empty_message"] if truncated else [])
    eid = f"npc_v2:{i:05d}"
    return {"example_id": eid, "source": "npc_v2", "conversation_id": eid, "split": "unassigned",
            "messages": msgs, "provenance": prov(i, tr)}


def light_row(split, i, persona, name="qor", partner="vek", setting="Zq Hall", dialog=None):
    d = dialog or [words(f"l{split}{i}u{j}") for j in range(3)]
    system = f"Character: {name}.\n{persona}\nSetting: {setting}. A sintetis hall.\nTalking to: {partner}."
    msgs = [{"role": "system", "content": system}] + [
        {"role": "assistant" if j % 2 == 0 else "user", "content": u} for j, u in enumerate(d)]
    eid = f"light:{split}:{i:05d}"
    offset = {"train": 1000, "valid": 2000, "test": 3000}[split]  # content_sha256 unik per baris
    return {"example_id": eid, "source": "light", "conversation_id": eid, "split": split,
            "messages": msgs, "provenance": prov(offset + i, ["speaker_by_parity_even_self"])}


PA, PB, PC = words("pa", 12), words("pb", 12), words("pc", 12)
PC_NEAR = " ".join(PC.split()[:-1] + ["zzz"])  # Jaccard bigram 10/12 >= 0.5


def light_rows():
    shared = [words(f"pair{j}") for j in range(6)]
    test = [light_row("test", 0, PA), light_row("test", 1, PB), light_row("test", 2, PC)]
    valid = [light_row("valid", 0, PA),
             light_row("valid", 1, words("pd", 12), dialog=[words("vo1")]),   # pembuka NPC (system + assistant)
             light_row("valid", 2, words("pe", 12), dialog=[words("vo2")])]
    train = [light_row("train", 0, PA), light_row("train", 1, PC_NEAR),
             light_row("train", 2, words("pf", 12), name="qor", partner="vek", dialog=shared[:5]),
             light_row("train", 3, words("pg", 12), name="vek", partner="qor", dialog=shared[1:6]),  # perspektif lain
             light_row("train", 4, words("ph", 12)), light_row("train", 5, words("pi", 12))]
    return test + valid + train


NPC_NAMES = ["Rocky (K.G.F)"] * 2 + ["Dr. Quill Vane"] * 2 + ["Quill the Brave"] + ["Bram"] * 3 + ["Cyra"] * 3 \
    + ["Dax"] * 2 + ["Eon"] * 2 + ["Fen"]
TRUNCATED = {0, 5, 8}
TARGETS = {"npc_v2": {"train": 9, "valid": 3, "test": 3}, "light": {"train": 3, "valid": 2, "test": 3}}


def npc_rows():
    return [npc_row(i, n, truncated=i in TRUNCATED) for i, n in enumerate(NPC_NAMES)]


def word_counter(texts):
    return [len(t.split()) for t in texts]


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.write_inputs(npc_rows(), light_rows())

    def tearDown(self):
        self.tmp.cleanup()

    def write_inputs(self, npc, light, raw_lines=None):
        proc = self.dir / "processed"
        proc.mkdir(exist_ok=True)
        stats = {}
        for name, rows in (("npc_v2", npc), ("light", light)):
            p = proc / f"{name}.jsonl"
            text = (raw_lines or {}).get(name)
            if text is None:
                text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
            p.write_text(text, encoding="utf-8", newline="\n")
            stats[name] = {"output": {"sha256": atomic.sha256_file(p)}}
        (self.dir / "data02.json").write_text(json.dumps(stats), encoding="utf-8")

    def run_split(self, out="splits", targets=TARGETS, seed=S.SEED, manifest="m.json", stats="s.json"):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = S.run(in_dir=self.dir / "processed", data02_stats=self.dir / "data02.json",
                         out_dir=self.dir / out, manifest_path=self.dir / manifest, stats_path=self.dir / stats,
                         targets=targets, seed=seed, counter=word_counter, tokenizer_info={"available": "uji"})
        return code, buf.getvalue()

    def outputs(self, out="splits"):
        return {p.name: p.read_bytes() for p in sorted((self.dir / out).glob("*.jsonl"))}

    def manifest(self, name="m.json"):
        return json.loads((self.dir / name).read_text(encoding="utf-8"))


class SplitResult(Fixture):
    def test_counts_and_final_validator(self):
        code, out = self.run_split()
        self.assertEqual(code, 0, out)
        m = self.manifest()
        for src in S.SOURCES:
            for sp in S.SPLITS:
                self.assertEqual(m["counts"][src][sp]["actual"], TARGETS[src][sp])
        files = sorted(str(p) for p in (self.dir / "splits").glob("*.jsonl"))
        self.assertEqual(len(files), 6)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(v.main(["--final"] + files), 0)
        rows = list(v.read_jsonl(files))
        self.assertNotIn("unassigned", {r["split"] for r in rows})
        self.assertTrue(all(set(r) == v.REQUIRED_FIELDS for r in rows))  # skema tidak berubah

    def test_deterministic_and_seed_sensitive(self):
        self.assertEqual(self.run_split("a", manifest="m1.json", stats="s1.json")[0], 0)
        self.assertEqual(self.run_split("b", manifest="m2.json", stats="s2.json")[0], 0)
        self.assertEqual(self.outputs("a"), self.outputs("b"))
        self.assertEqual((self.dir / "m1.json").read_bytes(), (self.dir / "m2.json").read_bytes())
        self.assertEqual((self.dir / "s1.json").read_bytes(), (self.dir / "s2.json").read_bytes())
        base = self.manifest("m1.json")["ids"]["npc_v2"]
        others = []
        for seed in range(1, 6):
            self.assertEqual(self.run_split(f"x{seed}", seed=seed, manifest=f"mx{seed}.json")[0], 0)
            others.append(self.manifest(f"mx{seed}.json")["ids"]["npc_v2"])
        self.assertTrue(any(o != base for o in others))

    def test_npc_groups_names_and_trim(self):
        self.assertEqual(self.run_split()[0], 0)
        m = self.manifest()
        key_split = {}
        for sp, ids in m["ids"]["npc_v2"].items():
            for eid in ids:
                key = S.npc_group_key(NPC_NAMES[int(eid.split(":")[1])])
                self.assertEqual(key_split.setdefault(key, sp), sp, key)  # satu karakter satu split
        groups = [g for gs in m["npc_character_groups"].values() for g in gs]
        self.assertIn(["Rocky (K.G.F)"], groups)                     # nama tidak terpotong
        self.assertIn(["Dr. Quill Vane", "Quill the Brave"], groups)  # honorifik dibuang, token pertama
        trim = m["npc_dropped"]["train_trim"]
        self.assertEqual(len(trim), 1)
        self.assertIn(int(trim[0].split(":")[1]), TRUNCATED)  # utamakan baris terpotong DATA-02
        all_ids = {e for ids in m["ids"]["npc_v2"].values() for e in ids}
        self.assertNotIn(trim[0], all_ids)
        self.assertEqual(m["adjustments"][0]["before"], 10)

    def test_light_official_split_persona_dedup_opening(self):
        self.assertEqual(self.run_split()[0], 0)
        m = self.manifest()
        stats = json.loads((self.dir / "s.json").read_text(encoding="utf-8"))
        for sp, ids in m["ids"]["light"].items():
            self.assertTrue(all(e.startswith(f"light:{sp}:") for e in ids))  # split final = split resmi
        self.assertNotIn("light:valid:00000", m["ids"]["light"]["valid"])   # PA sudah di test (K3)
        self.assertNotIn("light:train:00000", m["ids"]["light"]["train"])   # PA (K3)
        self.assertNotIn("light:train:00001", m["ids"]["light"]["train"])   # persona mirip PC (K4)
        self.assertGreaterEqual(stats["light"]["blocked"]["train"].get("K4_persona_near", 0), 1)
        pair = {"light:train:00002", "light:train:00003"}
        self.assertEqual(len(pair & set(m["ids"]["light"]["train"])), 1)  # dedup perspektif
        self.assertEqual(stats["near_duplicates_in_inputs"]["light_two_perspective_pairs"], 1)
        self.assertEqual(m["opening_only_ids"]["light"]["valid"], ["light:valid:00001", "light:valid:00002"])
        self.assertTrue(all(c == 0 for k, c in stats["audit"]["checks"].items() if "cross" in k))
        self.assertIn("template_overhead_tokens_per_assistant_turn", stats["tokens"])
        self.assertEqual(stats["tokens"]["light_train"]["rows_over_2048_tokens"], 0)
        self.assertEqual(stats["near_duplicates_in_inputs"]["other_dialog_near_pairs"]["total"], 0)


class SplitExcess(Fixture):
    def test_excess_from_test_valid_groups_is_dropped_not_moved(self):
        names = ["Aa"] * 3 + ["Bb"] * 3 + ["Cc"] * 3 + ["Dd"] * 3
        self.write_inputs([npc_row(i, n) for i, n in enumerate(names)], light_rows())
        targets = copy.deepcopy(TARGETS)
        targets["npc_v2"] = {"train": 6, "valid": 2, "test": 2}
        code, out = self.run_split(targets=targets)
        self.assertEqual(code, 0, out)
        m = self.manifest()
        dropped = m["npc_dropped"]["excess_from_test_valid_groups"]
        self.assertEqual((len(dropped["test"]), len(dropped["valid"])), (1, 1))
        kept = {e for ids in m["ids"]["npc_v2"].values() for e in ids}
        self.assertFalse(set(dropped["test"] + dropped["valid"]) & kept)
        self.assertEqual(len(m["ids"]["npc_v2"]["train"]), 6)

    def test_subset_exact(self):
        chosen, goal = S.subset_exact([3, 3], 4)
        self.assertEqual((chosen, goal), ([0, 1], 6))
        chosen, goal = S.subset_exact([4, 2, 3], 5)
        self.assertEqual(goal, 5)
        self.assertEqual(sum([4, 2, 3][i] for i in chosen), 5)


class AllOrNothing(Fixture):
    def setUp(self):
        super().setUp()
        self.out = self.dir / "splits"
        self.out.mkdir()
        self.old = {self.out / f"{src}_{sp}.jsonl": f"lama {src} {sp}\n".encode() for src in S.SOURCES for sp in S.SPLITS}
        self.old[self.dir / "m.json"] = b"manifest lama\n"
        self.old[self.dir / "s.json"] = b"stats lama\n"
        for p, b in self.old.items():
            p.write_bytes(b)

    def assert_unchanged(self):
        for p, b in self.old.items():
            self.assertEqual(p.read_bytes(), b, p.name)
        self.assertEqual([p.name for p in self.dir.rglob("*") if p.suffix in (".tmp", ".bak")], [])

    def test_replace_failure_on_one_output(self):
        real = os.replace

        def flaky(src, dst):
            if str(src).endswith(".tmp") and str(dst).endswith("light_test.jsonl"):
                raise PermissionError("terkunci (simulasi)")
            return real(src, dst)

        with mock.patch("os.replace", flaky):
            code, out = self.run_split()
        self.assertEqual(code, 1)
        self.assertIn("Tidak ada berkas yang diubah", out)
        self.assert_unchanged()

    def test_validation_failure_on_one_output(self):
        real = atomic.stage_jsonl

        def stage(path, records, extra_check=None):
            if path.name == "npc_v2_valid.jsonl":  # satu keluaran gagal validasi
                return real(path, records, lambda rows: 1)
            return real(path, records, extra_check)

        with mock.patch.object(atomic, "stage_jsonl", stage):
            code, out = self.run_split()
        self.assertEqual(code, 1)
        self.assertIn("npc_v2_valid.jsonl", out)
        self.assert_unchanged()

    def test_audit_catches_leak_and_writes_nothing(self):
        # Matikan pemblokiran saat seleksi: persona PA lalu bocor ke valid/train dan audit harus menolak.
        with mock.patch.object(S.Selector, "block_reason", lambda self, k, split: None):
            code, out = self.run_split()
        self.assertEqual(code, 1)
        self.assertIn("audit menemukan overlap", out)
        self.assert_unchanged()


class BadInput(Fixture):
    def expect_fail(self, fragment):
        code, out = self.run_split()
        self.assertEqual(code, 1, out)
        self.assertIn("GAGAL", out)
        self.assertIn(fragment, out)
        self.assertNotIn("Traceback", out)
        self.assertFalse((self.dir / "splits").exists())
        self.assertFalse((self.dir / "m.json").exists())

    def test_missing_input(self):
        (self.dir / "processed" / "light.jsonl").unlink()
        self.expect_fail("tidak ada")

    def test_missing_or_broken_data02_stats(self):
        (self.dir / "data02.json").unlink()
        self.expect_fail("normalize.py")
        (self.dir / "data02.json").write_text("{bukan json", encoding="utf-8")
        self.expect_fail("bukan JSON")
        (self.dir / "data02.json").write_text("[]", encoding="utf-8")
        self.expect_fail("output.sha256")

    def test_sha_mismatch(self):
        with open(self.dir / "processed" / "npc_v2.jsonl", "a", encoding="utf-8") as f:
            f.write("\n")
        self.expect_fail("tidak cocok dengan DATA-02")

    def test_empty_file(self):
        self.write_inputs([], light_rows(), raw_lines={"npc_v2": ""})
        self.expect_fail("kosong")

    def test_broken_json(self):
        self.write_inputs(None, light_rows(), raw_lines={"npc_v2": "{rusak\n"})
        self.expect_fail("bukan JSON")

    def test_wrong_types(self):
        for field, value in (("source", []), ("split", {}), ("messages", "teks"), ("provenance", None)):
            bad = npc_rows()
            bad[0][field] = value
            self.write_inputs(bad, light_rows())
            self.expect_fail("ditolak validator")

    def test_wrong_split_value_or_system_format(self):
        bad = npc_rows()
        bad[0]["split"] = "train"
        self.write_inputs(bad, light_rows())
        self.expect_fail("source/split tidak sesuai")
        bad = npc_rows()
        bad[0]["messages"][0]["content"] = "Persona tanpa format."
        self.write_inputs(bad, light_rows())
        self.expect_fail("system NPC")

    def test_not_enough_candidates(self):
        targets = copy.deepcopy(TARGETS)
        targets["light"]["train"] = 5
        code, out = self.run_split(targets=targets)
        self.assertEqual(code, 1)
        self.assertIn("target tidak tercapai", out)
        self.assertFalse((self.dir / "splits").exists())


class FinalValidator(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, rows):
        p = self.dir / name
        p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return str(p)

    def check(self, *paths):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            code = v.main(["--final", *paths])
        return code, buf.getvalue()

    def rows(self, split, start):
        rows = [npc_row(start, "Ax"), npc_row(start + 1, "Ax")]
        for r in rows:
            r["split"] = split
        return rows

    def test_accepts_matching_files(self):
        self.assertEqual(self.check(self.write("npc_v2_train.jsonl", self.rows("train", 0)),
                                    self.write("npc_v2_test.jsonl", self.rows("test", 2)))[0], 0)

    def test_rejects_unassigned_and_wrong_split(self):
        code, out = self.check(self.write("npc_v2_train.jsonl", self.rows("unassigned", 0)))
        self.assertEqual(code, 1)
        self.assertIn("unassigned_split", out)
        code, out = self.check(self.write("npc_v2_valid.jsonl", self.rows("train", 0)))
        self.assertEqual(code, 1)
        self.assertIn("split_not_valid", out)
        self.assertEqual(v.final_split_errors([None, {"split": "test"}], "test"), [(1, ["split_not_test"])])

    def test_rejects_same_id_in_two_split_files(self):
        code, out = self.check(self.write("npc_v2_train.jsonl", self.rows("train", 0)),
                               self.write("npc_v2_test.jsonl", self.rows("test", 1)))
        self.assertEqual(code, 1)
        self.assertIn("duplicate_example_id", out)

    def test_rejects_unknown_file_name(self):
        code, out = self.check(self.write("lain.jsonl", self.rows("train", 0)))
        self.assertEqual(code, 1)
        self.assertIn("nama berkas", out)


class ExhaustiveAudit(unittest.TestCase):
    """Review Darel PR #4: pasangan mirip yang shingle-nya sebagian besar umum (> 50 dokumen)
    lolos dari indeks cepat. Audit akhir harus menghitung Jaccard dari semua shingle."""

    COMMON_DIALOG = words("umum", 20)          # 16 shingle 5-gram, dipakai 62 dokumen
    COMMON_PERSONA = words("pumum", 10)        # 9 bigram, dipakai 62 persona

    def build(self, a_split, b_split, kind):
        rows = []
        for i in range(60):  # pengisi: frasa umum + ekor unik panjang (Jaccard ke A/B < 0,5)
            if kind == "dialog":
                rows.append(light_row("train", 100 + i, words(f"fp{i}", 12),
                                      dialog=[self.COMMON_DIALOG, words(f"fu{i}", 20), words(f"fv{i}", 20)]))
            else:
                rows.append(light_row("train", 100 + i, f"{self.COMMON_PERSONA} {words(f'fp{i}', 30)}"))
        for tag, split, i in (("a", a_split, 1), ("b", b_split, 2)):
            if kind == "dialog":  # 20 shingle per dialog, 16 bersama -> Jaccard 16/24 = 0,67
                rows.append(light_row(split, i, words(f"p{tag}", 12),
                                      dialog=[self.COMMON_DIALOG, f"{tag}q1 {tag}q2", f"{tag}q3 {tag}q4"]))
            else:  # 11 bigram per persona, 9 bersama -> Jaccard 9/13 = 0,69
                rows.append(light_row(split, i, f"{self.COMMON_PERSONA} {tag}z1 {tag}z2"))
        feats = [S.features(r) for r in rows]
        final = collections.defaultdict(list)
        for k, r in enumerate(rows):
            final[("light", r["split"])].append(k)
        return S.audit(rows, feats, dict(final))

    def test_dialog_pair_with_common_shingles_cross_split(self):
        aud = self.build("train", "valid", "dialog")
        self.assertEqual(aud["checks"]["K5_dialog_near_pairs_cross_split"], 1)
        self.assertIn("K5_dialog_near_pairs_cross_split", aud["failed"])

    def test_persona_pair_with_common_shingles_cross_split(self):
        aud = self.build("train", "test", "persona")
        self.assertEqual(aud["checks"]["K4_persona_near_pairs_cross_split"], 1)
        self.assertIn("K4_persona_near_pairs_cross_split", aud["failed"])

    def test_size_bound_matches_brute_force(self):
        import random
        rng = random.Random(7)
        sets = [{f"s{rng.randrange(12)}" for _ in range(rng.randrange(1, 14))} for _ in range(80)]
        brute = []
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                c = len(sets[i] & sets[j])
                jac = c / len(sets[i] | sets[j])
                if jac >= 0.5:
                    brute.append((i, j, jac))
        got = S.exhaustive_pairs(sets, 0.5)
        self.assertEqual([(i, j) for i, j, _ in got], [(i, j) for i, j, _ in brute])
        self.assertTrue(all(abs(a[2] - b[2]) < 1e-12 for a, b in zip(got, brute)))
        self.assertGreater(len(brute), 10)

    def test_same_split_pairs_reported_not_failed(self):
        aud = self.build("train", "train", "dialog")
        self.assertEqual(aud["failed"], [])
        self.assertEqual(aud["checks"]["K5_dialog_near_pairs_within_split"], 1)
        aud = self.build("train", "train", "persona")
        self.assertEqual(aud["failed"], [])
        self.assertEqual(aud["checks"]["K4_persona_near_pairs_within_split"], 1)


class Features(unittest.TestCase):
    def test_group_key(self):
        self.assertEqual(S.npc_group_key("Rocky (K.G.F)"), "rocky")
        self.assertEqual(S.npc_group_key("Dr. Shaun Murphy"), "shaun")
        self.assertEqual(S.npc_group_key("Captain Jack Sparrow"), S.npc_group_key("Jack Bauer"))
        self.assertEqual(S.features(npc_row(0, "Monkey D. Luffy"))["name"], "Monkey D. Luffy")

    def test_render_chat_matches_qwen_template(self):
        msgs = [{"role": "system", "content": "s"}, {"role": "assistant", "content": "a"},
                {"role": "user", "content": "u"}, {"role": "assistant", "content": "b"}]
        self.assertEqual(S.render_chat(msgs),
                         "<|im_start|>system\ns<|im_end|>\n<|im_start|>assistant\na<|im_end|>\n"
                         "<|im_start|>user\nu<|im_end|>\n<|im_start|>assistant\nb<|im_end|>\n")

    def test_similar_pairs(self):
        a = S.shingles(S.norm_tokens(PC), 2)
        b = S.shingles(S.norm_tokens(PC_NEAR), 2)
        c = S.shingles(S.norm_tokens(PA), 2)
        self.assertEqual(S.similar_pairs([a, b, c], 0.5), [(0, 1)])


if __name__ == "__main__":
    unittest.main()
