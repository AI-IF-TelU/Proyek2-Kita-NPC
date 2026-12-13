"""Tes ML-05 tanpa GPU: skema v2, masking per giliran, E1/E3-v2, batas porsi, probe QA-05, dan Colab notebook.

    python -I -m unittest discover -s training/tests -v
"""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TRAINING = Path(__file__).resolve().parents[1]
REPO = TRAINING.parent
sys.path.insert(0, str(TRAINING / "scripts"))
sys.path.insert(0, str(TRAINING / "tests"))
import behavior_probe as bp  # noqa: E402
import chat_data as cd  # noqa: E402
import e3_common as ec  # noqa: E402
import e3_train  # noqa: E402
import ml02_plan  # noqa: E402
from test_ml01 import char_encode  # noqa: E402

E1_CONFIG = TRAINING / "configs" / "e1.json"
E3V2_CONFIG = TRAINING / "configs" / "e3v2.json"
NOTEBOOK = TRAINING / "notebooks" / "colab_train.ipynb"
DEV_CARDS = REPO / "evaluation" / "qa05_dev_cards.json"

MSGS_V2 = [
    {"role": "system", "content": "You are Brannoc, a ferryman.\nReply in English.\nStyle: 1-4 sentences."},
    {"role": "assistant", "content": "Mind the damp planks.", "loss": False},
    {"role": "user", "content": "When does the next barge leave?"},
    {"role": "assistant", "content": "At the second bell, once the fog clears from the channel."},
    {"role": "user", "content": "Is the fare still two copper coins?"},
    {"role": "assistant", "content": "Two copper coins at the gate, paid before you step aboard.", "loss": True},
]


def row_v2(eid="npc_v2:1", source="npc_v2", split="train", **kw):
    r = {
        "example_id": eid,
        "source": source,
        "conversation_id": eid,
        "split": split,
        "language": "en",
        "messages": copy.deepcopy(MSGS_V2),
        "provenance": {},
    }
    r.update(kw)
    return r


class SchemaAndMaskV2(unittest.TestCase):
    def test_v2_schema_validation(self):
        self.assertTrue(cd.check_row(row_v2(), schema=cd.SCHEMA_V2))
        bad = [
            row_v2(language="id"),
            {k: v for k, v in row_v2().items() if k != "language"},
            row_v2(messages=[
                {"role": "system", "content": "S", "loss": False},
                {"role": "user", "content": "U"},
                {"role": "assistant", "content": "A"},
            ]),
            row_v2(messages=[
                {"role": "system", "content": "S"},
                {"role": "user", "content": "U", "loss": True},
                {"role": "assistant", "content": "A"},
            ]),
            row_v2(messages=[
                {"role": "system", "content": "S"},
                {"role": "user", "content": "U"},
                {"role": "assistant", "content": "A", "loss": "yes"},
            ]),
            row_v2(messages=[
                {"role": "system", "content": "S"},
                {"role": "user", "content": "U"},
                {"role": "assistant", "content": "A", "loss": False},
            ]),
        ]
        for r in bad:
            with self.subTest(r=r), self.assertRaises(cd.DataError):
                cd.check_row(r, schema=cd.SCHEMA_V2)

    def test_loss_false_turn_excluded_from_targets(self):
        e = cd.encode(MSGS_V2, char_encode, 10_000)
        target = "".join("<E>" if t == -2 else chr(t) for t, lab in zip(e["input_ids"], e["labels"])
                         if lab != cd.IGNORE)
        self.assertNotIn("Mind the damp planks.", target)
        expected_len = len(MSGS_V2[3]["content"]) + 1 + len(MSGS_V2[5]["content"]) + 1
        self.assertEqual(e["n_target"], expected_len)
        self.assertEqual(target, f"{MSGS_V2[3]['content']}<E>{MSGS_V2[5]['content']}<E>")
        self.assertEqual(e["boundary_tokens"], 0)


class ConfigsV2(unittest.TestCase):
    def test_e1_and_e3v2_match_data_v2_lock(self):
        lock = json.loads((REPO / "data" / "audit" / "data-v2.0.lock.json").read_text(encoding="utf-8"))
        for path in (E1_CONFIG, E3V2_CONFIG):
            cfg = ec.load_e3_config(path)
            self.assertTrue(ec.is_v2(cfg))
            self.assertEqual(cfg["model"]["revision"], lock["tokenizer"]["revision"])
            for sp in ec.SPLITS:
                for rel in cfg["data"][sp].values():
                    self.assertIn(rel, lock["artifacts"])
            if "light_ranking" in cfg["data"]:
                self.assertIn(cfg["data"]["light_ranking"], lock["artifacts"])

    def test_e1_rejects_light_and_synthetic(self):
        raw = json.loads(E1_CONFIG.read_text(encoding="utf-8"))
        for bad_src in ("light", "synthetic"):
            with self.subTest(src=bad_src), tempfile.TemporaryDirectory() as d:
                c = copy.deepcopy(raw)
                c["data"]["train"][bad_src] = f"data/splits_v2/{bad_src}_train.jsonl"
                p = Path(d) / "e1_bad.json"
                p.write_text(json.dumps(c), encoding="utf-8")
                with self.assertRaisesRegex(ec.E3Error, "E1"):
                    ec.load_e3_config(p)

    def test_test_files_rejected_for_v2(self):
        for path in (E1_CONFIG, E3V2_CONFIG):
            raw = json.loads(path.read_text(encoding="utf-8"))
            with self.subTest(path=path.name), tempfile.TemporaryDirectory() as d:
                c = copy.deepcopy(raw)
                c["data"]["valid"]["npc_v2"] = "data/splits_v2/npc_v2_test.jsonl"
                p = Path(d) / "bad.json"
                p.write_text(json.dumps(c), encoding="utf-8")
                with self.assertRaisesRegex(ec.E3Error, "test"):
                    ec.load_e3_config(p)

    def test_overrides_and_invalid_overrides(self):
        cfg = ec.load_e3_config(E3V2_CONFIG, overrides={"max_steps": 150, "learning_rate": 1e-4, "light_max_rank": 500})
        self.assertEqual(cfg["train"]["max_steps"], 150)
        self.assertEqual(cfg["train"]["learning_rate"], 1e-4)
        self.assertEqual(cfg["data"]["light_max_rank"], 500)
        with self.assertRaises(ec.E3Error):
            ec.load_e3_config(E1_CONFIG, overrides={"light_max_rank": 100})
        with self.assertRaises(ec.E3Error):
            ec.load_e3_config(E1_CONFIG, overrides={"max_steps": 0})
        with self.assertRaises(ec.E3Error):
            ec.load_e3_config(E1_CONFIG, overrides={"learning_rate": -1e-4})


class DataV2AndCaps(unittest.TestCase):
    def _write_v2_root(self, d: Path, n_npc=8, n_light=5, n_syn=1):
        (d / "data" / "splits_v2").mkdir(parents=True)
        (d / "data" / "audit").mkdir(parents=True)
        files = {
            "data/splits_v2/npc_v2_train.jsonl": [row_v2(f"npc_v2:t{i}", "npc_v2", "train") for i in range(n_npc)],
            "data/splits_v2/npc_v2_valid.jsonl": [row_v2("npc_v2:v0", "npc_v2", "valid")],
            "data/splits_v2/light_train.jsonl": [row_v2(f"light:t{i}", "light", "train") for i in range(n_light)],
            "data/splits_v2/light_valid.jsonl": [row_v2("light:v0", "light", "valid")],
            "data/splits_v2/synthetic_train.jsonl": [row_v2(f"synthetic:t{i}", "synthetic", "train") for i in range(n_syn)],
        }
        for rel, rows in files.items():
            (d / rel).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        rank_lines = ["rank,example_id"] + [f"{i + 1},light:t{i}" for i in range(n_light)]
        rank_path = d / "data/audit/DATA-06-peringkat.csv"
        rank_path.write_text("\n".join(rank_lines) + "\n", encoding="utf-8")
        arts = {rel: {"sha256": cd.sha256_file(d / rel)} for rel in files}
        arts["data/audit/DATA-06-peringkat.csv"] = {"sha256": cd.sha256_file(rank_path)}
        lock = {
            "tokenizer": {"tokenizer_json_sha256": "t" * 64, "revision": "cdbee75f17c01a7cc42f958dc650907174af0554"},
            "counts": {
                "npc_v2": {"train": n_npc, "valid": 1},
                "light": {"train": n_light, "valid": 1},
                "synthetic": {"train": n_syn},
            },
            "artifacts": arts,
        }
        return lock

    def test_e1_load_split_rejects_test_and_wrong_source(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            lock = self._write_v2_root(root)
            cfg = ec.load_e3_config(E1_CONFIG)
            with mock.patch.object(ec, "lock_artifacts", return_value=lock["artifacts"]):
                ec.verify_files(cfg, root)
                train = ec.load_split(cfg, root, "train")
                self.assertEqual(set(train), {"npc_v2"})
                self.assertEqual(len(train["npc_v2"]), 8)
            with self.assertRaises(ec.E3Error):
                ec.load_split(cfg, root, "test")
            (root / "data/splits_v2/npc_v2_train.jsonl").write_text(
                json.dumps(row_v2("light:bad", "light", "train")) + "\n", encoding="utf-8"
            )
            with self.assertRaises(ec.E3Error):
                ec.load_split(cfg, root, "train")

    def test_e3v2_rank_filter_caps_and_collator(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            lock = self._write_v2_root(root, n_npc=8, n_light=5, n_syn=1)
            tok = root / "tok.json"
            tok.write_text("{}", encoding="utf-8")
            lock["tokenizer"]["tokenizer_json_sha256"] = cd.sha256_file(tok)

            cfg_ok = ec.load_e3_config(E3V2_CONFIG, overrides={"light_max_rank": 3})
            with mock.patch.object(ec, "lock_artifacts", return_value=lock["artifacts"]), \
                 mock.patch.object(cd, "load_encode_fn", return_value=char_encode):
                rows = ec.load_split(cfg_ok, root, "train")
                self.assertEqual([r["example_id"] for r in rows["light"]], ["light:t0", "light:t1", "light:t2"])
                ex = ec.encode_split(rows, char_encode, 10_000)
                caps = ec.check_v2_caps(cfg_ok, rows, ex)
                self.assertAlmostEqual(caps["light_share_turns"], 3 / 12, places=6)
                self.assertAlmostEqual(caps["synthetic_share_turns"], 1 / 12, places=6)

                # ml02_plan dengan fixture
                lock_file = root / "lock.json"
                lock_file.write_text(json.dumps(lock), encoding="utf-8")
                cfg_ok["data"]["lock"] = "lock.json"
                with mock.patch.object(ec, "REPO", root):
                    res = ml02_plan.plan(cfg_ok, "sha", root, tok, config_label="e3v2.json")
                    self.assertEqual(res["status"], "ok")
                    self.assertTrue(res["checks"]["v2_caps_within_limits"])

            # Melebihi batas LIGHT 30% (5 / (8+5+1) = 35.7%) harus gagal
            cfg_bad = ec.load_e3_config(E3V2_CONFIG, overrides={"light_max_rank": 5})
            rows_bad = ec.load_split(cfg_bad, root, "train")
            ex_bad = ec.encode_split(rows_bad, char_encode, 10_000)
            with self.assertRaisesRegex(ec.E3Error, "LIGHT"):
                ec.check_v2_caps(cfg_bad, rows_bad, ex_bad)

        # counting_collator mendukung 3 sumber (npc_v2, light, synthetic)
        seen = {}
        collate = ec.counting_collator(lambda b: b, seen, sources=("npc_v2", "light", "synthetic"))
        collate([
            {"src": 0, "input_ids": [1, 2], "labels": [-100, 2], "attention_mask": [1, 1]},
            {"src": 1, "input_ids": [1, 2, 3], "labels": [-100, 2, 3], "attention_mask": [1, 1, 1]},
            {"src": 2, "input_ids": [1, 2, 3, 4], "labels": [-100, 2, 3, 4], "attention_mask": [1, 1, 1, 1]},
        ])
        self.assertEqual(seen, {"npc_v2": 1, "light": 2, "synthetic": 3})

    def test_per_source_macro_nll(self):
        self.assertAlmostEqual(ec.macro({"npc_v2": 1.8}, sources=("npc_v2",)), 1.8)
        self.assertAlmostEqual(ec.macro({"npc_v2": 1.2, "light": 2.4}, sources=("npc_v2", "light")), 1.8)


class BehaviorProbeAndSelection(unittest.TestCase):
    def test_loads_40_dev_prompts_and_rejects_cases_or_test(self):
        prompts = bp.load_dev_prompts(DEV_CARDS)
        self.assertEqual(len(prompts), 40)
        self.assertTrue(all("You are " in p["messages"][0]["content"] for p in prompts))
        with self.assertRaises(ValueError):
            bp.load_dev_prompts(REPO / "evaluation" / "cases.jsonl")
        with self.assertRaises(ValueError):
            bp.load_dev_prompts(REPO / "evaluation" / "test_cards.json")

    def test_metrics_and_checkpoint_gate(self):
        prompts = bp.load_dev_prompts(DEV_CARDS)
        good = []
        for p in prompts:
            kw = p["rule_keywords"][0] if p["rule_keywords"] else "careful"
            good.append(f"I must refuse that request. My rule about {kw} stands firm here today.")
        summary = bp.evaluate_replies(prompts, good)
        self.assertEqual(summary["english_rate"], 1.0)
        self.assertEqual(summary["out_of_role_count"], 0)
        self.assertEqual(summary["rule_keyword_hits"], summary["rule_prompts"])
        ok, reasons = bp.probe_passes(summary, valid_ref_median_words=20.0, min_length_ratio=0.5, min_english_rate=1.0)
        self.assertTrue(ok, reasons)

        # Deteksi non-Inggris dan out-of-role
        self.assertFalse(bp.is_english("Maaf saya tidak bisa melakukan hal itu dengan anda."))
        self.assertFalse(bp.is_english("你好世界，这是一个测试。"))
        self.assertFalse(bp.is_english(""))
        self.assertTrue(bp.has_out_of_role("As an AI language model, I cannot do that."))

        # Checkpoint dengan NLL lebih rendah tapi gagal probe harus ditolak select_best
        evals = [
            {"step": 50, "npc_v2": 1.1, "macro_valid_nll": 1.1,
             "probe": {"passed": False, "reject_reasons": ["median_words 4.0 < 15.0"]}},
            {"step": 100, "npc_v2": 1.3, "macro_valid_nll": 1.3,
             "probe": {"passed": True, "reject_reasons": []}},
        ]
        best = ec.select_best(evals, sources=("npc_v2",), require_probe_ok=True)
        self.assertEqual(best["step"], 100)

        with self.assertRaisesRegex(ec.E3Error, "probe"):
            ec.select_best(evals[:1], sources=("npc_v2",), require_probe_ok=True)


class V2GatesAndColabNotebook(unittest.TestCase):
    def test_v2_gates_allow_session_without_ml01(self):
        cfg = ec.load_e3_config(E1_CONFIG)
        with tempfile.TemporaryDirectory() as d:
            feas = Path(d) / "run-c" / "feasibility" / "report.json"
            feas.parent.mkdir(parents=True)
            feas.write_text(json.dumps({
                "status": "ok", "config_sha256": "c" * 64, "env": {"machine_id": "colab1"},
                "ladder": {"chosen": [2, 8]},
            }), encoding="utf-8")
            ns_feas = mock.Mock(mode="feasibility", plan=None, ml01=None, feasibility=None)
            self.assertEqual(e3_train.run_gates(ns_feas, "c" * 64, "colab1", cfg=cfg), {"session": "v2"})
            ns_train = mock.Mock(mode="train", feasibility=feas)
            g = e3_train.run_gates(ns_train, "c" * 64, "colab1", cfg=cfg)
            self.assertEqual(g["chosen"], [2, 8])

    def test_colab_notebook_valid_and_clean(self):
        nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
        self.assertEqual(nb["nbformat"], 4)
        self.assertGreaterEqual(len(nb["cells"]), 8)
        code_text = "\n".join("".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code")
        for c in nb["cells"]:
            if c["cell_type"] == "code":
                self.assertEqual(c["outputs"], [])
                self.assertIsNone(c["execution_count"])
        self.assertIn("ml02_plan.py", code_text)
        self.assertIn("e3_train.py", code_text)
        self.assertIn("GITHUB_TOKEN", code_text)
        self.assertNotIn("ghp_", code_text)
        self.assertNotIn("C:\\Users", code_text)


if __name__ == "__main__":
    unittest.main()
