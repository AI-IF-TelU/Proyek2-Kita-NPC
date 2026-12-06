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


if __name__ == "__main__":
    unittest.main()
