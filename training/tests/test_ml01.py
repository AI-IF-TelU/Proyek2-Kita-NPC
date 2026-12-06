"""Tes ML-01 tanpa GPU dan tanpa jaringan: loader, masking, konfigurasi, dan perbandingan run.

    python -I -m unittest discover -s training/tests
Tes tokenizer asli berjalan bila `tokenizers` terpasang dan QWEN_TOKENIZER_JSON menunjuk ke
tokenizer.json Qwen revisi terkunci; tes render berjalan bila data/scripts/split.py dapat diimpor.
"""
import copy
import dataclasses
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

TRAINING = Path(__file__).resolve().parents[1]
REPO = TRAINING.parent
sys.path.insert(0, str(TRAINING / "scripts"))
import chat_data as cd  # noqa: E402
import compare_runs  # noqa: E402
import smoke_qlora as sq  # noqa: E402

CONFIG = TRAINING / "configs" / "ml01_smoke.json"
FIXTURE = TRAINING / "fixtures" / "smoke_dialogs.jsonl"
MSGS = [{"role": "system", "content": "Persona X"}, {"role": "assistant", "content": "Halo."},
        {"role": "user", "content": "Siapa kamu?"}, {"role": "assistant", "content": "Aku X."}]


def char_encode(text):
    """Tokenizer palsu: token khusus utuh, karakter lain satu token per karakter."""
    ids, offsets, i = [], [], 0
    while i < len(text):
        for special in (cd.IM_START, cd.IM_END):
            if text.startswith(special, i):
                ids.append(-1 if special == cd.IM_START else -2)
                offsets.append((i, i + len(special)))
                i += len(special)
                break
        else:
            ids.append(ord(text[i]))
            offsets.append((i, i + 1))
            i += 1
    return ids, offsets


def row(**kw):
    base = {"example_id": "x:1", "source": "s", "conversation_id": "x:1", "split": "train",
            "messages": copy.deepcopy(MSGS), "provenance": {}}
    base.update(kw)
    return base


class Encode(unittest.TestCase):
    def test_only_assistant_content_and_im_end_are_targets(self):
        e = cd.encode(MSGS, char_encode, 10_000)
        target = "".join("<E>" if t == -2 else chr(t) for t, lab in zip(e["input_ids"], e["labels"])
                         if lab != cd.IGNORE)
        self.assertEqual(target, "Halo.<E>Aku X.<E>")
        self.assertEqual(e["n_target"], len("Halo.") + len("Aku X.") + 2)
        self.assertEqual(e["boundary_tokens"], 0)
        self.assertFalse(e["truncated"])

    def test_render_format(self):
        self.assertEqual(cd.render_chat(MSGS[:2]),
                         "<|im_start|>system\nPersona X<|im_end|>\n<|im_start|>assistant\nHalo.<|im_end|>\n")

    def test_truncation_keeps_labels_aligned(self):
        e = cd.encode(MSGS, char_encode, 20)
        self.assertTrue(e["truncated"])
        self.assertEqual(len(e["input_ids"]), 20)
        self.assertEqual(len(e["labels"]), 20)

    def test_token_crossing_boundary_is_not_target(self):
        def merge_encode(text):
            ids, offs = char_encode(text)
            k = text.index("assistant\n") + len("assistant")  # gabungkan '\n' header dengan huruf pertama isi
            j = next(i for i, o in enumerate(offs) if o[0] == k)
            return ids[:j] + [7] + ids[j + 2:], offs[:j] + [(k, k + 2)] + offs[j + 2:]
        e = cd.encode(MSGS, merge_encode, 10_000)
        self.assertEqual(e["boundary_tokens"], 1)
        self.assertEqual(e["n_target"], len("Halo.") + len("Aku X.") + 2 - 1)

    def test_mismatched_encode_fn_rejected(self):
        with self.assertRaises(cd.DataError):
            cd.encode(MSGS, lambda t: ([1, 2], [(0, 1)]), 100)


class Schema(unittest.TestCase):
    def test_valid_row(self):
        self.assertTrue(cd.check_row(row()))

    def test_invalid_rows(self):
        bad = [row(extra=1), row(source=""), row(provenance=[]),
               row(messages=[MSGS[0]]),
               row(messages=[MSGS[1], MSGS[0], MSGS[1]]),
               row(messages=MSGS[:3]),
               row(messages=[MSGS[0], MSGS[1], MSGS[1]]),
               row(messages=[MSGS[0], {"role": "assistant", "content": "  "}]),
               row(messages=[MSGS[0], {"role": "tool", "content": "x"}]),
               row(messages=[MSGS[0], {"role": "assistant", "content": "x", "name": "n"}])]
        for r in bad:
            with self.subTest(r=r), self.assertRaises(cd.DataError):
                cd.check_row(r)

    def test_load_jsonl_rejects_duplicates_empty_and_bad_json(self):
        with tempfile.TemporaryDirectory() as d:
            for name, text in (("dup", json.dumps(row()) + "\n" + json.dumps(row()) + "\n"),
                               ("empty", ""), ("bad", "{bukan json\n")):
                p = Path(d) / f"{name}.jsonl"
                p.write_text(text, encoding="utf-8")
                with self.subTest(name=name), self.assertRaises(cd.DataError):
                    cd.load_jsonl(p)

    def test_fixture_is_valid_and_synthetic(self):
        rows = cd.load_jsonl(FIXTURE)
        self.assertGreaterEqual(len(rows), 8)
        self.assertEqual({r["source"] for r in rows}, {"synthetic"})
        self.assertTrue(any(len(r["messages"]) == 2 for r in rows), "fixture perlu baris opening-only")


class Config(unittest.TestCase):
    def test_config_loads_and_revision_matches_data_lock(self):
        cfg = sq.load_config(CONFIG)
        lock = json.loads((REPO / "data" / "audit" / "data-v1.0.lock.json").read_text(encoding="utf-8"))
        tok = json.dumps(lock)
        self.assertIn(cfg["model"]["revision"], tok, "revisi model harus sama dengan revisi tokenizer di lock data")
        for p in cfg["data"]["train"]:
            self.assertTrue(sq.resolve(p).is_file())

    def test_overrides(self):
        cfg = sq.load_config(CONFIG, {"lora_r": 8, "max_seq_len": 1024, "batch_size": 1, "max_steps": None})
        self.assertEqual((cfg["lora"]["r"], cfg["lora"]["lora_alpha"]), (8, 8))
        self.assertEqual((cfg["max_seq_len"], cfg["vram_stress"]["seq_len"]), (1024, 1024))
        self.assertEqual(cfg["train"]["per_device_train_batch_size"], 1)
        self.assertNotEqual(sq.config_sha256(cfg), sq.config_sha256(sq.load_config(CONFIG)))

    def test_branch_name_revision_rejected(self):
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        cfg["model"]["revision"] = "main"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            p.write_text(json.dumps(cfg), encoding="utf-8")
            with self.assertRaises(sq.ConfigError):
                sq.load_config(p)

    def test_filter_fields(self):
        @dataclasses.dataclass
        class Fake:
            a: int = 0
            b: int = 0
        kept, dropped = sq.filter_fields(Fake, {"a": 1, "zz": 2})
        self.assertEqual((kept, dropped), ({"a": 1}, ["zz"]))


class Compare(unittest.TestCase):
    def report(self, losses=(2.0, 1.5, 1.0), probe=1.0, **kw):
        r = {"status": "ok", "config_sha256": "c", "config": {"checks": {"repeat_loss_abs_tol": 0.05}},
             "model": {"repo": "m", "revision": "r"}, "data": {"files": [{"sha256": "d"}]},
             "train": {"losses": list(losses)}, "probe": {"trained": probe}}
        r.update(kw)
        return r

    def test_identical_runs_pass(self):
        self.assertEqual(compare_runs.compare(self.report(), self.report())["status"], "ok")

    def test_failures(self):
        cases = {"loss_within_tol": self.report(losses=(2.0, 1.5, 1.2)), "same_config": self.report(config_sha256="x"),
                 "same_steps": self.report(losses=(2.0, 1.5)), "both_ok": self.report(status="oom"),
                 "probe_within_tol": self.report(probe=1.2), "same_data": self.report(data={"files": []})}
        for check, b in cases.items():
            with self.subTest(check=check):
                result = compare_runs.compare(self.report(), b)
                self.assertEqual(result["status"], "failed")
                self.assertFalse(result["checks"][check])

    def test_cli_missing_report(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(compare_runs.main([d, d]), 1)


class ReportMl01(unittest.TestCase):
    PROGRES = ("# Progres\n\n| ID tugas | Status | Bukti | Handoff |\n| --- | --- | --- | --- |\n"
               "| ML-01 | Berjalan | lama | lama |\n| ML-02 | Belum mulai | — | — |\n\nTeks.\n\n## Riwayat\n\n"
               "### entri lama\n")

    def make_run(self, d, status="ok", cmp_status="ok"):
        import report_ml01  # noqa: F401
        run = Path(d) / "ml01-x"
        rep = {"status": status, "checks": {"loss_finite": status == "ok"}, "config_sha256": "c" * 64,
               "config": json.loads(CONFIG.read_text(encoding="utf-8")),
               "env": {"os": "Windows-11", "python": "3.13.9", "packages": {"torch": "2.9.0+cu130", "unsloth": "x"},
                       "nvidia_smi": {"gpus": [{"name": "RTX 5060 Ti", "memory.total": "16311 MiB"}],
                                      "driver_cuda_version": "13.4"}},
                "sft_config": {"precision": "bf16", "dropped": []},
               "train": {"losses": [2.5, 1.1], "steps": 20, "seconds": 30.0,
                         "peak_vram_allocated_bytes": 6 * 2**30, "peak_vram_reserved_bytes": 7 * 2**30},
               "vram_stress": {"batch_size": 2, "seq_len": 2048, "status": "ok", "peak_reserved_bytes": 11 * 2**30},
               "probe": {"base": 3.0, "trained": 1.0, "adapter_reloaded": 1.0},
               "adapter": {"sha256": {"adapter_model.safetensors": "ab" * 32}}}
        for n in ("a", "b"):
            (run / n).mkdir(parents=True)
            (run / n / "report.json").write_text(json.dumps(rep), encoding="utf-8")
        (run / "compare.json").write_text(json.dumps({"status": cmp_status, "checks": {"loss_within_tol": True},
                                                      "max_step_loss_diff": 0.001, "tolerance": 0.05}), encoding="utf-8")
        return run

    def run_report(self, d, run, receipt=None, crlf=False):
        import report_ml01
        prog = Path(d) / "darel.md"
        text = self.PROGRES.replace("\n", "\r\n") if crlf else self.PROGRES
        prog.write_bytes(text.encode("utf-8"))
        args = ["--run", str(run), "--progres", str(prog), "--date", "2026-12-07"]
        if receipt:
            args += ["--receipt", str(receipt)]
        code = report_ml01.main(args)
        return code, prog.read_bytes().decode("utf-8")

    def test_pass_updates_row_and_inserts_entry_first(self):
        with tempfile.TemporaryDirectory() as d:
            rc = Path(d) / "receipt.json"
            rc.write_text(json.dumps({"status": "LULUS", "head": "285f0e8b", "python": "3.13.9",
                                      "verify_data": {"last_line": "LULUS: versi data-v1.0 lingkup darel"}}),
                          encoding="utf-8")
            code, text = self.run_report(d, self.make_run(d), rc)
        self.assertEqual(code, 0)
        self.assertIn("| ML-01 | Siap ditinjau | Smoke run GPU `ml01-x`", text)
        self.assertIn("| ML-02 | Belum mulai |", text)
        self.assertLess(text.index("ML-01 · Hasil smoke run GPU `ml01-x`"), text.index("### entri lama"))
        self.assertIn("RTX 5060 Ti", text)
        self.assertIn("7.00 GiB reserved", text)
        self.assertIn("LULUS: versi data-v1.0 lingkup darel", text)

    def test_failure_marks_blocked_and_keeps_crlf(self):
        with tempfile.TemporaryDirectory() as d:
            code, text = self.run_report(d, self.make_run(d, status="oom", cmp_status="failed"), crlf=True)
        self.assertEqual(code, 1)
        self.assertIn("| ML-01 | Terhambat |", text)
        self.assertIn("run a: status oom", text)
        self.assertNotIn("\n", text.replace("\r\n", ""))

    def test_missing_reports_and_receipt_are_problems(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "kosong"
            run.mkdir()
            code, text = self.run_report(d, run, Path(d) / "tidak-ada.json")
        self.assertEqual(code, 1)
        self.assertIn("report.json tidak ada", text)
        self.assertIn("compare.json tidak ada", text)
        self.assertIn("penerimaan data-v1.0 GAGAL", text)


class DriverCuda(unittest.TestCase):
    def test_old_and_new_nvidia_smi_headers(self):
        import env_report
        old = "| NVIDIA-SMI 570.86   Driver Version: 570.86   CUDA Version: 12.8     |"
        new = "| NVIDIA-SMI 617.42   KMD Version: 617.42   CUDA UMD Version: 13.4     |"
        self.assertEqual(env_report.driver_cuda(old), "12.8")
        self.assertEqual(env_report.driver_cuda(new), "13.4")
        self.assertIsNone(env_report.driver_cuda("tanpa versi"))


class SummaryMd(unittest.TestCase):
    def test_summary_for_failed_run_without_env(self):
        r = {"run_id": "x", "status": "error", "config_sha256": "0" * 64, "checks": {"model_revision_pinned": False},
             "error": "boom"}
        text = sq.summary_md(r)
        self.assertIn("**error**", text)
        self.assertIn("| model_revision_pinned | GAGAL |", text)


@unittest.skipUnless(os.environ.get("QWEN_TOKENIZER_JSON"), "QWEN_TOKENIZER_JSON tidak diset")
class RealTokenizer(unittest.TestCase):
    def test_fixture_with_qwen_tokenizer(self):
        encode_fn = cd.load_encode_fn(Path(os.environ["QWEN_TOKENIZER_JSON"]))
        examples = [cd.encode(r["messages"], encode_fn, 2048) for r in cd.load_jsonl(FIXTURE)]
        s = cd.summarize(examples)
        self.assertEqual((s["boundary_tokens"], s["truncated_rows"]), (0, 0))
        im_end = encode_fn(cd.IM_END)[0]
        self.assertEqual(len(im_end), 1, "<|im_end|> harus satu token khusus")
        for e, r in zip(examples, cd.load_jsonl(FIXTURE)):
            n_asst = sum(1 for m in r["messages"] if m["role"] == "assistant")
            self.assertEqual(sum(1 for t, lab in zip(e["input_ids"], e["labels"]) if lab == im_end[0]), n_asst)


class RenderMatchesDataPipeline(unittest.TestCase):
    def test_same_as_split_render_chat(self):
        sys.path.insert(0, str(REPO / "data" / "scripts"))
        try:
            import split
        except ImportError as e:  # pragma: no cover
            self.skipTest(f"data/scripts/split.py tidak dapat diimpor: {e}")
        for r in cd.load_jsonl(FIXTURE):
            self.assertEqual(cd.render_chat(r["messages"]), split.render_chat(r["messages"]))


# ---------- ML-02 / ML-03 ----------
import e3_common as ec  # noqa: E402
import e3_train  # noqa: E402
import report_e3  # noqa: E402

E3_CONFIG = TRAINING / "configs" / "e3.json"


def dialog_row(eid, source, split):
    return {"example_id": eid, "source": source, "conversation_id": eid, "split": split,
            "messages": copy.deepcopy(MSGS), "provenance": {}}


class E3Config(unittest.TestCase):
    def write_cfg(self, d, mutate):
        cfg = json.loads(E3_CONFIG.read_text(encoding="utf-8"))
        mutate(cfg)
        p = Path(d) / "e3.json"
        p.write_text(json.dumps(cfg), encoding="utf-8")
        return p

    def test_locked_config_is_valid_and_consistent(self):
        cfg = ec.load_e3_config(E3_CONFIG)
        smoke = sq.load_config(CONFIG)
        self.assertEqual(cfg["model"], smoke["model"])
        self.assertEqual(cfg["sampling"]["epochs"], 2)
        lock = ec.lock_artifacts(cfg)
        for split in ec.SPLITS:
            for rel in cfg["data"][split].values():
                self.assertIn(rel, lock)

    def test_invalid_configs(self):
        cases = {"test file": lambda c: c["data"]["valid"].update(light="data/splits/light_test.jsonl"),
                 "ladder": lambda c: c["train"].update(micro_batch_ladder=[[4, 2]]),
                 "sampling": lambda c: c["sampling"].update(rule="balanced"),
                 "revision": lambda c: c["model"].update(revision="main"),
                 "sources": lambda c: c["data"]["train"].pop("light")}
        for name, mutate in cases.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d, self.assertRaises(ec.E3Error):
                ec.load_e3_config(self.write_cfg(d, mutate))

    def test_test_file_rejected_even_with_python_O(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            p = self.write_cfg(d, lambda c: c["data"]["valid"].update(light="data/splits/light_test.jsonl"))
            code = ("import sys; sys.path.insert(0, sys.argv[1]); import e3_common as ec\n"
                    "try: ec.load_e3_config(sys.argv[2])\nexcept ec.E3Error: sys.exit(7)")
            r = subprocess.run([sys.executable, "-O", "-I", "-c", code, str(TRAINING / "scripts"), str(p)])
        self.assertEqual(r.returncode, 7)

    def test_counting_collator_counts_target_tokens_per_source(self):
        seen, got = {}, []
        collate = ec.counting_collator(lambda batch: got.append(batch) or "ok", seen)
        rows = [{"src": 0, "input_ids": [1, 2, 3], "labels": [-100, 2, 3], "attention_mask": [1, 1, 1]},
                {"src": 1, "input_ids": [4, 5], "labels": [-100, 5], "attention_mask": [1, 1]}]
        self.assertEqual(collate(rows), "ok")
        collate(rows[:1])
        self.assertEqual(seen, {"npc_v2": 4, "light": 1})
        self.assertNotIn("src", got[0][0])


class E3Data(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cfg = {"data": {"lock": "x", "train": {"npc_v2": "data/splits/npc_v2_train.jsonl",
                                                     "light": "data/splits/light_train.jsonl"},
                             "valid": {"npc_v2": "data/splits/npc_v2_valid.jsonl",
                                       "light": "data/splits/light_valid.jsonl"}},
                    "sampling": {"rule": "natural", "epochs": 2},
                    "train": {"micro_batch_ladder": [[4, 4], [1, 16]]}}
        (self.root / "data" / "splits").mkdir(parents=True)
        for split in ec.SPLITS:
            for src, rel in self.cfg["data"][split].items():
                n = {"npc_v2": 3, "light": 5}[src]
                rows = [dialog_row(f"{src}:{split}:{i}", src, split) for i in range(n)]
                (self.root / rel).write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def lock(self, **override):
        arts = {rel: {"sha256": cd.sha256_file(self.root / rel)} for sp in ec.SPLITS
                for rel in self.cfg["data"][sp].values()}
        arts.update(override)
        return mock.patch.object(ec, "lock_artifacts", return_value=arts)

    def test_verify_files_ok_and_mismatch(self):
        with self.lock():
            self.assertEqual(len(ec.verify_files(self.cfg, self.root)), 4)
        with self.lock(**{"data/splits/light_train.jsonl": {"sha256": "0" * 64}}), self.assertRaises(ec.E3Error):
            ec.verify_files(self.cfg, self.root)

    def test_load_split_rejects_test_and_wrong_rows(self):
        with self.assertRaises(ec.E3Error):
            ec.load_split(self.cfg, self.root, "test")
        rel = self.root / self.cfg["data"]["train"]["light"]
        rel.write_text(json.dumps(dialog_row("x", "light", "valid")) + "\n", encoding="utf-8")
        with self.assertRaises(ec.E3Error):
            ec.load_split(self.cfg, self.root, "train")

    def test_budget_and_steps(self):
        ex = ec.encode_split(ec.load_split(self.cfg, self.root, "train"), char_encode, 10_000)
        b = ec.budget(self.cfg, ex)
        per = len("Halo.") + len("Aku X.") + 2
        self.assertEqual(b["target_tokens_by_source"], {"npc_v2": 3 * per * 2, "light": 5 * per * 2})
        self.assertEqual(b["unique_samples"], {"npc_v2": 3, "light": 5})
        self.assertEqual(b["optimizer_steps_by_ladder"], {"4x4": 2, "1x16": 2})
        self.assertAlmostEqual(sum(b["target_token_share"].values()), 1.0, places=3)
        self.assertEqual(ec.steps_per_epoch(4050, 4, 4), 254)
        self.assertEqual(ec.steps_per_epoch(4050, 1, 16), 254)

    @staticmethod
    def ev(step, macro, npc=1.0, light=1.0):
        return {"step": step, "npc_v2": npc, "light": light, "macro_valid_nll": macro}

    def test_select_best(self):
        evals = [self.ev(50, 1.2), self.ev(100, 1.1), self.ev(150, 1.1)]
        self.assertEqual(ec.select_best(evals)["step"], 100)
        self.assertEqual(ec.macro({"npc_v2": 1.0, "light": 3.0}), 2.0)
        with self.assertRaises(ec.E3Error):
            ec.select_best([])

    def test_select_best_rejects_nonfinite(self):
        nan, inf = float("nan"), float("inf")
        # Reproduksi tinjauan: NaN di langkah 50 dulu terpilih karena min() tidak bisa membandingkan NaN.
        evals = [self.ev(50, nan, npc=nan), self.ev(100, 1.25)]
        self.assertEqual(ec.select_best(evals)["step"], 100)
        self.assertEqual(ec.nonfinite_steps(evals), [50])
        # macro finite tetapi satu sumber Inf juga ditolak
        evals = [self.ev(50, 0.5, light=inf), self.ev(100, 1.25), self.ev(150, -inf)]
        self.assertEqual(ec.select_best(evals)["step"], 100)
        self.assertEqual(ec.nonfinite_steps(evals), [50, 150])
        with self.assertRaisesRegex(ec.E3Error, r"non-finite \(langkah \[50, 100\]\)"):
            ec.select_best([self.ev(50, nan), self.ev(100, inf)])

    def test_nonfinite_losses_from_raw_log(self):
        log = [{"step": 10, "loss": 2.0}, {"step": 20, "loss": float("nan")}, {"step": 30, "loss": float("inf")},
               {"step": 30, "train_loss": 1.0}]
        self.assertEqual(ec.nonfinite_losses(log), [20, 30])
        self.assertEqual(ec.nonfinite_losses([{"step": 10, "loss": 2.0}]), [])


class ReportE3(unittest.TestCase):
    PROGRES = ("| ID | S | B | H |\n| --- | --- | --- | --- |\n| ML-01 | Siap ditinjau | x | x |\n"
               "| ML-02 | Belum mulai | — | — |\n| ML-03 | Belum mulai | — | — |\n\n## Riwayat\n\n### lama\n")

    def make(self, d, r3_status=None):
        run = Path(d) / "run-x"
        r2 = {"status": "ok", "config_sha256": "c" * 64, "checks": {"config_fits_vram": True},
              "env": {"python_executable": "C:\\Users\\nama\\x.exe", "nvidia_smi": {"gpus": [{"name": "RTX"}]}},
              "ladder": {"limit_bytes": 14 * 2**30, "chosen": [4, 4],
                         "tried": [{"micro_batch": 4, "grad_accum": 4, "peak_reserved_bytes": 12 * 2**30}]},
              "throughput": {"tokens_per_second": 5000.0, "estimated_training_minutes": 20.0}}
        (run / "ml02").mkdir(parents=True)
        (run / "ml02" / "report.json").write_text(json.dumps(r2), encoding="utf-8")
        if r3_status:
            r3 = {"status": r3_status, "checks": {"e3_adapter_reloads_on_same_base": r3_status == "ok"},
                  "train": {"global_step": 508, "expected_steps": 508, "seconds": 1200.0},
                  "e0_valid": {"npc_v2": 2.0, "light": 3.0, "macro_valid_nll": 2.5},
                  "best": {"step": 300, "metric": "macro_valid_nll",
                           "valid": {"npc_v2": 1.5, "light": 2.5, "macro_valid_nll": 2.0},
                           "adapter_sha256": {"adapter_model.safetensors": "ab" * 32}}, "deviations": []}
            (run / "ml03").mkdir()
            (run / "ml03" / "report.json").write_text(json.dumps(r3), encoding="utf-8")
        plan = Path(d) / "plan.json"
        plan.write_text(json.dumps({"status": "ok", "budget": {"rule": "natural", "epochs": 2}}), encoding="utf-8")
        prog = Path(d) / "darel.md"
        prog.write_text(self.PROGRES, encoding="utf-8")
        return run, plan, prog

    def call(self, d, run, plan, prog, *extra):
        return report_e3.main(["--run", str(run), "--plan", str(plan), "--progres", str(prog),
                               "--audit-dir", str(Path(d) / "audit"), "--date", "2026-12-08", *extra])

    def test_stage_ml02_only(self):
        with tempfile.TemporaryDirectory() as d:
            run, plan, prog = self.make(d, r3_status="ok")
            self.assertEqual(self.call(d, run, plan, prog, "--stage", "ML-02"), 0)
            text = prog.read_text(encoding="utf-8")
            audit = json.loads((Path(d) / "audit" / "ML-02-feasibility.json").read_text(encoding="utf-8"))
            self.assertFalse((Path(d) / "audit" / "ML-03-E3-run.json").exists())
        self.assertIn("| ML-02 | Siap ditinjau |", text)
        self.assertIn("| ML-03 | Belum mulai |", text)
        self.assertNotIn("python_executable", json.dumps(audit))

    def test_both_stages_newest_first_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            run, plan, prog = self.make(d, r3_status="error")
            self.assertEqual(self.call(d, run, plan, prog), 1)
            text = prog.read_text(encoding="utf-8")
        self.assertIn("| ML-03 | Terhambat |", text)
        self.assertLess(text.index("ML-03 · Pelatihan E3"), text.index("ML-02 · Kelayakan"))
        self.assertLess(text.index("ML-02 · Kelayakan"), text.index("### lama"))
        self.assertIn("macro 2.0000", text)

    def test_missing_stage_report(self):
        with tempfile.TemporaryDirectory() as d:
            run, plan, prog = self.make(d)
            self.assertEqual(self.call(d, run, plan, prog, "--stage", "ML-03"), 1)
            self.assertEqual(prog.read_text(encoding="utf-8"), self.PROGRES)


class E3Summary(unittest.TestCase):
    def test_summary_renders_ladder_and_best(self):
        r = {"task": "ML-02", "mode": "feasibility", "status": "ok", "checks": {"config_fits_vram": True},
             "ladder": {"chosen": [2, 8], "tried": [{"micro_batch": 4, "grad_accum": 4, "oom": True},
                                                    {"micro_batch": 2, "grad_accum": 8,
                                                     "peak_reserved_bytes": 3 * 2**30}]}}
        text = e3_train.summary(r)
        self.assertIn("4x4 OOM; 2x8 3.00 GiB", text)
        self.assertIn("| config_fits_vram | lulus |", text)


import ml02_plan  # noqa: E402
import report_ml01 as rm  # noqa: E402


class StageGates(unittest.TestCase):
    """Temuan review 1: tahap tidak boleh dilewati, dan bukti harus dari mesin yang sama."""
    M, SHA = "m" * 16, "c" * 64

    def ml01_run(self, d, machine=None, cmp_status="ok"):
        run = Path(d) / "run-ml01"
        for n in ("a", "b"):
            (run / n).mkdir(parents=True)
            (run / n / "report.json").write_text(json.dumps(
                {"status": "ok", "env": {"machine_id": machine or self.M}}), encoding="utf-8")
        (run / "compare.json").write_text(json.dumps({"status": cmp_status}), encoding="utf-8")
        return run

    def feas(self, **over):
        f = {"status": "ok", "config_sha256": self.SHA, "env": {"machine_id": self.M},
             "gates": {"ml01": {"ml01_run": "run-ml01", "machine_id": self.M}}, "ladder": {"chosen": [4, 4]}}
        f.update(over)
        return f

    def test_ml01_required_from_this_machine(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ec.E3Error, "tidak ada"):
                ec.require_ml01_pass(Path(d) / "kosong", self.M)
            self.assertEqual(ec.require_ml01_pass(self.ml01_run(d), self.M)["machine_id"], self.M)
            with self.assertRaisesRegex(ec.E3Error, "mesin lain"):
                ec.require_ml01_pass(Path(d) / "run-ml01", "x" * 16)
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ec.E3Error, "pengulangan"):
                ec.require_ml01_pass(self.ml01_run(d, cmp_status="failed"), self.M)

    def test_plan_gate(self):
        ok = {"status": "ok", "config_sha256": self.SHA, "checks": {"a": True}}
        ec.require_plan_pass(ok, self.SHA)
        for bad, msg in ((None, "tidak ada"), ({**ok, "status": "failed", "checks": {"a": False}}, "gagal"),
                         ({**ok, "config_sha256": "d" * 64}, "konfigurasi lain")):
            with self.assertRaisesRegex(ec.E3Error, msg):
                ec.require_plan_pass(bad, self.SHA)

    def test_feasibility_gate(self):
        self.assertEqual(ec.require_feasibility(self.feas(), self.SHA, self.M), [4, 4])
        for bad, msg in ((self.feas(status="oom"), "oom"), (self.feas(config_sha256="d" * 64), "konfigurasi lain"),
                         (self.feas(env={"machine_id": "x"}), "mesin lain"), (self.feas(gates={}), "ML-01"),
                         (self.feas(ladder={}), "micro-batch")):
            with self.assertRaisesRegex(ec.E3Error, msg):
                ec.require_feasibility(bad, self.SHA, self.M)

    def test_run_gates(self):
        with tempfile.TemporaryDirectory() as d:
            run = self.ml01_run(d)
            plan, feas = Path(d) / "plan.json", Path(d) / "run-y" / "ml02" / "report.json"
            plan.write_text(json.dumps({"status": "failed", "checks": {"x": False}}), encoding="utf-8")
            feas.parent.mkdir(parents=True)
            feas.write_text(json.dumps(self.feas()), encoding="utf-8")
            ns = lambda **k: mock.Mock(**{"plan": None, "ml01": None, "feasibility": None, **k})  # noqa: E731
            with self.assertRaisesRegex(ec.E3Error, "butuh --plan"):
                e3_train.run_gates(ns(mode="feasibility"), self.SHA, self.M)
            with self.assertRaisesRegex(ec.E3Error, "CPU ML-02 gagal"):
                e3_train.run_gates(ns(mode="feasibility", plan=plan, ml01=run), self.SHA, self.M)
            plan.write_text(json.dumps({"status": "ok", "config_sha256": self.SHA}), encoding="utf-8")
            self.assertEqual(e3_train.run_gates(ns(mode="feasibility", plan=plan, ml01=run), self.SHA, self.M)
                             ["ml01"]["ml01_run"], "run-ml01")
            with self.assertRaisesRegex(ec.E3Error, "butuh --feasibility"):
                e3_train.run_gates(ns(mode="train"), self.SHA, self.M)
            g = e3_train.run_gates(ns(mode="train", feasibility=feas), self.SHA, self.M)
            self.assertEqual((g["chosen"], g["feasibility_run"]), ([4, 4], "run-y"))
            with self.assertRaisesRegex(ec.E3Error, "mesin lain"):
                e3_train.run_gates(ns(mode="train", feasibility=feas), self.SHA, "x" * 16)

    def test_same_plan(self):
        a = {k: {"v": 1} for k in ml02_plan.PLAN_KEYS}
        self.assertTrue(ml02_plan.same_plan(a, {**a, "checks": {}, "status": "x"}))
        self.assertFalse(ml02_plan.same_plan(a, {**a, "budget": {"v": 2}}))

    def test_machine_id_depends_on_host_and_gpu(self):
        import env_report
        smi = {"gpus": [{"name": "RTX 5060 Ti", "driver_version": "617", "memory.total": "16311 MiB"}]}
        self.assertEqual(env_report.machine_id("pc", smi), env_report.machine_id("pc", smi))
        self.assertNotEqual(env_report.machine_id("pc", smi), env_report.machine_id("laptop", smi))
        self.assertNotEqual(env_report.machine_id("pc", smi), env_report.machine_id("pc", {"gpus": []}))

    def test_report_e3_blocks_when_cpu_plan_failed(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "run-x"
            (run / "ml02").mkdir(parents=True)
            (run / "ml02" / "plan.json").write_text(json.dumps(
                {"status": "failed", "checks": {"matches_committed_plan": False}}), encoding="utf-8")
            prog = Path(d) / "darel.md"
            prog.write_text(ReportE3.PROGRES, encoding="utf-8")
            code = report_e3.main(["--run", str(run), "--progres", str(prog), "--audit-dir", str(Path(d) / "audit"),
                                   "--stage", "ML-02"])
            text = prog.read_text(encoding="utf-8")
            audit = json.loads((Path(d) / "audit" / "ML-02-feasibility.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 1)
        self.assertIn("| ML-02 | Terhambat |", text)
        self.assertIn("matches_committed_plan", text)
        self.assertEqual(audit["status"], "blocked")


class Sanitize(unittest.TestCase):
    """Temuan review 3: traceback dan path lokal tidak boleh masuk berkas yang di-commit."""
    TB = ('Traceback (most recent call last):\n  File "C:\\Users\\Nama Saya\\proj\\training\\scripts\\e3_train.py", '
          'line 10, in main\n    x()\n  File "/home/nama/venv/lib/site.py", line 2\n'
          'torch.OutOfMemoryError: CUDA out of memory saat memuat D:\\Kuliah S1\\data\\x.jsonl')

    def test_scrub_paths(self):
        for raw in ("C:\\Users\\Nama Saya\\x.py", "'D:\\Kuliah S1\\a b\\c.jsonl'", "/home/nama/x.py",
                    "\\\\server\\share\\x", str(REPO / "training" / "x.py"), str(Path.home() / "a b" / "c")):
            out = rm.scrub(f"gagal di {raw} ya")
            self.assertNotIn("Nama", out)
            self.assertNotIn("nama", out)
            self.assertNotIn("Kuliah", out)
            self.assertIn("<path>", out)
        self.assertEqual(rm.scrub("micro 4x4, 12.5 GiB, https://hf.co/x"), "micro 4x4, 12.5 GiB, https://hf.co/x")

    def test_sanitized_report_has_summary_not_traceback(self):
        rep = {"status": "oom", "error": self.TB, "env": {"python_executable": "C:\\Users\\Nama Saya\\py.exe",
                                                          "cwd": "D:\\Kuliah S1\\proj"}}
        s = report_e3.sanitized(rep, "run-x", "ml03")
        blob = json.dumps(s)
        self.assertNotIn("error", {k for k in s if k == "error"})
        self.assertNotIn("Traceback", blob)
        self.assertNotIn("Nama", blob)
        self.assertNotIn("Kuliah", blob)
        self.assertTrue(s["error_summary"].startswith("torch.OutOfMemoryError: CUDA out of memory"))
        self.assertIn("training/runs/run-x/ml03/report.json", s["error_detail"])
        self.assertNotIn("python_executable", s["env"])
        self.assertIn("Traceback", rep["error"])  # laporan asli di runs/ tetap utuh

    def test_progres_entries_have_no_paths(self):
        with tempfile.TemporaryDirectory() as d:
            run = Path(d) / "run-x"
            (run / "ml02").mkdir(parents=True)
            (run / "ml02" / "report.json").write_text(json.dumps(
                {"status": "error", "error": self.TB, "checks": {}}), encoding="utf-8")
            prog = Path(d) / "darel.md"
            prog.write_text(ReportE3.PROGRES, encoding="utf-8")
            plan = Path(d) / "plan.json"
            plan.write_text(json.dumps({"status": "ok"}), encoding="utf-8")
            report_e3.main(["--run", str(run), "--plan", str(plan), "--progres", str(prog),
                            "--audit-dir", str(Path(d) / "audit"), "--stage", "ML-02"])
            text = prog.read_text(encoding="utf-8")
            receipt = Path(d) / "receipt.json"
            receipt.write_text(json.dumps({"status": "GAGAL", "error": "tidak ada C:\\Users\\Nama Saya\\data"}),
                               encoding="utf-8")
            rm.main(["--run", str(run), "--receipt", str(receipt), "--progres", str(prog)])
            text2 = prog.read_text(encoding="utf-8")
        self.assertIn("| ML-02 | Terhambat |", text)
        self.assertIn("OutOfMemoryError", text)
        for t in (text, text2):
            self.assertNotIn("Nama", t)
            self.assertNotIn("Kuliah", t)
            self.assertNotIn("Traceback", t)


class LossGuard(unittest.TestCase):
    """Penjaga loss mentah per micro-batch: NaN/Inf pertama menghentikan run sebelum backward dan batch berikutnya."""

    class FakeLoss:
        def __init__(self, v):
            self.v = v

        def detach(self):
            return self

        def float(self):
            return self

        def __float__(self):
            return float(self.v)

    class FakeTrainer:
        """Meniru urutan Trainer: compute_loss -> backward -> (tiap accum) langkah optimizer."""

        def __init__(self, losses, accum=2, return_tuple=False):
            self.losses, self.accum, self.return_tuple = losses, accum, return_tuple
            self.state = mock.Mock(global_step=0)
            self.computed, self.backward = [], []

        def compute_loss(self, model, inputs, return_outputs=False, num_items_in_batch=None):
            self.computed.append(inputs)
            loss = LossGuard.FakeLoss(self.losses[inputs])
            return (loss, {"logits": None}) if self.return_tuple else loss

        def train(self):
            for i in range(len(self.losses)):
                self.compute_loss(None, i, num_items_in_batch=4)
                self.backward.append(i)
                if (i + 1) % self.accum == 0:
                    self.state.global_step += 1

    def test_stops_at_first_nonfinite_batch(self):
        nan = float("nan")
        for bad, ret_tuple in ((nan, False), (float("inf"), True), (-float("inf"), False)):
            with self.subTest(bad=bad, tuple=ret_tuple):
                tr = ec.guard_nonfinite_loss(self.FakeTrainer)([2.0, 1.9, 1.8, bad, 1.7, 1.6], return_tuple=ret_tuple)
                with self.assertRaises(ec.NonFiniteLoss) as cm:
                    tr.train()
                self.assertEqual(tr.computed, [0, 1, 2, 3])  # batch 4 dan 5 tidak dijalankan
                self.assertEqual(tr.backward, [0, 1, 2])  # backward batch NaN tidak dijalankan
                self.assertEqual(cm.exception.info, {"micro_batch": 4, "optimizer_step": 2,
                                                     "completed_optimizer_steps": 1, "loss": str(bad)})
                self.assertIsInstance(cm.exception, ec.E3Error)

    def test_finite_run_untouched_and_guard_counts_calls(self):
        tr = ec.guard_nonfinite_loss(self.FakeTrainer)([2.0, 1.9, 1.8, 1.7], return_tuple=True)
        tr.train()
        self.assertEqual((tr.backward, tr.loss_guard_calls, tr.state.global_step), ([0, 1, 2, 3], 4, 2))

    def test_main_records_nonfinite_as_failed(self):
        info = {"micro_batch": 7, "optimizer_step": 4, "completed_optimizer_steps": 3, "loss": "nan"}
        with tempfile.TemporaryDirectory() as d,                 mock.patch.dict(sys.modules, {"unsloth": mock.Mock()}),                 mock.patch.object(e3_train.env_report, "collect", return_value={"machine_id": "m"}),                 mock.patch.object(e3_train, "run_gates", return_value={"chosen": [4, 4]}),                 mock.patch.object(e3_train, "train", side_effect=ec.NonFiniteLoss(info)),                 mock.patch("builtins.print"):
            code = e3_train.main(["train", "--data-root", d, "--out", str(Path(d) / "run-x" / "ml03")])
            rep = json.loads((Path(d) / "run-x" / "ml03" / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(code, 1)
        self.assertEqual(rep["status"], "failed")
        self.assertIn("micro-batch ke-7", rep["error"])
        self.assertNotIn("Traceback", rep["error"])


if __name__ == "__main__":
    unittest.main()
