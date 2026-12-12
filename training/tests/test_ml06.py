"""Tes ML-06 tanpa GPU: perbandingan pilot, laporan tersanitasi, dan 4 kurva loss PNG.

    python -I -m unittest discover -s training/tests -v
"""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

TRAINING = Path(__file__).resolve().parents[1]
REPO = TRAINING.parent
sys.path.insert(0, str(TRAINING / "scripts"))
import plot_ml06_curves as pm  # noqa: E402
import report_ml06 as rm6  # noqa: E402


def fake_report(run_id: str, exp: str, lr: float, nlls: list[tuple[int, float, bool]],
                with_light: bool = False, status: str = "ok") -> dict:
    evals = []
    for step, nll, probe_ok in nlls:
        ev = {
            "step": step,
            "npc_v2": nll,
            "macro_valid_nll": nll if not with_light else round((nll + nll + 0.4) / 2, 4),
            "adapter_sha256": {"adapter_model.safetensors": f"{step:064x}"},
            "probe": {
                "n_prompts": 40,
                "median_words": 50.0 if probe_ok else 10.0,
                "english_count": 40 if probe_ok else 30,
                "english_rate": 1.0 if probe_ok else 0.75,
                "out_of_role_count": 0,
                "rule_prompts": 20,
                "rule_keyword_hits": 16,
                "rule_keyword_rate": 0.8,
                "passed": probe_ok,
                "reject_reasons": [] if probe_ok else ["median_words terlalu pendek"],
            },
        }
        if with_light:
            ev["light"] = round(nll + 0.4, 4)
        evals.append(ev)
    best_ev = next((e for e in sorted(evals, key=lambda x: (x["macro_valid_nll"], x["step"]))
                    if e["probe"]["passed"]), evals[-1])
    rep = {
        "task": "ML-06",
        "mode": "train",
        "experiment_id": exp,
        "run_id": run_id,
        "status": status,
        "env": {
            "os": "Linux-test",
            "python": "3.13.18",
            "python_executable": "/content/secret/python3",
            "packages": {"torch": "2.14.1", "unsloth": "2026.12.7"},
            "nvidia_smi": {"gpus": [{"name": "NVIDIA L4", "memory.total": "23034 MiB"}]},
        },
        "sft_config": {"applied": {"learning_rate": lr}, "precision": "bf16"},
        "e0_valid": {"npc_v2": 3.15, "macro_valid_nll": 3.15 if not with_light else 4.2,
                     **({"light": 5.25} if with_light else {})},
        "train": {
            "seconds": 600.0,
            "global_step": evals[-1]["step"],
            "expected_steps": evals[-1]["step"],
            "target_tokens_actual": {"npc_v2": 1365004, **({"light": 107409, "synthetic": 39446} if with_light else {})},
            "peak_vram_reserved_bytes": 18 * 2**30,
            "log": [{"step": 5, "loss": 2.8}, {"step": 50, "loss": 1.9}, {"step": 100, "loss": 1.7}, {"step": 150, "loss": 1.6}],
        },
        "deviations": [],
        "evals": evals,
        "best": {
            "step": best_ev["step"],
            "metric": "macro_valid_nll",
            "valid": {k: best_ev[k] for k in ("npc_v2", "macro_valid_nll", *(["light"] if with_light else []))},
            "probe": best_ev["probe"],
            "adapter_sha256": best_ev["adapter_sha256"],
            "rejected_nonfinite_steps": [],
            "rejected_probe_steps": [e["step"] for e in evals if not e["probe"]["passed"]],
        },
        "checks": {"e0_base_loads_alone": True, "adapter_reloads_on_same_base": True},
        "error": 'Traceback\n  File "C:\\Users\\Rahasia\\train.py"\nRuntimeError: gagal di /content/rahasia/x',
    }
    if with_light:
        rep["v2_caps"] = {
            "light_share_turns": 0.2999,
            "light_share_tokens": 0.1295,
            "synthetic_share_turns": 0.0806,
            "target_tokens_by_source": {"npc_v2": 682502, "light": 107409, "synthetic": 39446},
            "target_turns_by_source": {"npc_v2": 8834, "light": 4277, "synthetic": 1150},
        }
    return rep


class PilotCompare(unittest.TestCase):
    def test_selects_lower_nll_among_passing(self):
        a = fake_report("p-1e4", "E1", 1e-4, [(50, 1.9, True), (150, 1.80, True)])
        b = fake_report("p-2e4", "E1", 2e-4, [(50, 1.8, True), (150, 1.73, True)])
        res = rm6.compare_pilots(a, b, step=150)
        self.assertEqual((res["status"], res["chosen_run_id"], res["chosen_lr"]), ("go", "p-2e4", 2e-4))
        self.assertTrue(res["both_passed_probe"])

    def test_rejects_candidate_failing_probe_even_with_lower_nll(self):
        a = fake_report("p-1e4", "E1", 1e-4, [(150, 1.80, True)])
        b = fake_report("p-2e4", "E1", 2e-4, [(150, 1.60, False)])
        res = rm6.compare_pilots(a, b, step=150)
        self.assertEqual((res["status"], res["chosen_run_id"], res["chosen_lr"]), ("go", "p-1e4", 1e-4))
        self.assertFalse(res["both_passed_probe"])

    def test_no_go_when_both_fail_probe(self):
        a = fake_report("p-1e4", "E1", 1e-4, [(150, 1.80, False)])
        b = fake_report("p-2e4", "E1", 2e-4, [(150, 1.73, False)])
        res = rm6.compare_pilots(a, b, step=150)
        self.assertEqual(res["status"], "no_go")
        self.assertIsNone(res["chosen_run_id"])


class ReportSanitizationAndOutputs(unittest.TestCase):
    def _write_run(self, runs_dir: Path, run_id: str, rep: dict):
        p = runs_dir / run_id / "train" / "report.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps(rep), encoding="utf-8")

    def test_generates_sanitized_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            runs, audit = root / "runs", root / "audit"
            self._write_run(runs, "ml06-pilot-e1-lr1e4", fake_report("ml06-pilot-e1-lr1e4", "E1", 1e-4, [(50, 1.9, True), (150, 1.81, True)]))
            self._write_run(runs, "ml06-e1-run1", fake_report("ml06-e1-run1", "E1", 2e-4, [(50, 1.8, True), (150, 1.73, True), (166, 1.72, True)]))

            # strict gagal saat e3v2 belum ada
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(rm6.main(["--runs-dir", str(runs), "--audit-dir", str(audit), "--strict"]), 1)

            self._write_run(runs, "ml06-e3v2-run1", fake_report("ml06-e3v2-run1", "E3-v2", 2e-4, [(50, 1.9, True), (150, 1.70, True)], with_light=True))
            with contextlib.redirect_stdout(io.StringIO()):
                code = rm6.main(["--runs-dir", str(runs), "--audit-dir", str(audit), "--strict"])
            self.assertEqual(code, 0)

            for name in ("ML-06-pilot.json", "ML-06-E1-run.json", "ML-06-E3v2-run.json"):
                text = (audit / name).read_text(encoding="utf-8")
                self.assertNotIn("python_executable", text)
                self.assertNotIn("Rahasia", text)
                self.assertNotIn("/content/rahasia", text)
                self.assertNotIn("Traceback", text)

            md = (audit / "ML-06-laporan.md").read_text(encoding="utf-8")
            for needle in ("ML-06-kurva-pilot.png", "ML-06-kurva-e1.png", "ML-06-kurva-e3v2.png",
                           "ML-06-kurva-e3v1.png", "1365004", "0.2999", "ml06-e1-run1"):
                self.assertIn(needle, md)


@unittest.skipUnless(importlib.util.find_spec("matplotlib"), "matplotlib tidak terpasang")
class PlotCurves(unittest.TestCase):
    def test_renders_all_4_png_deterministically(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            runs, audit = root / "runs", root / "audit"
            for rid, exp, lr, wl in (
                ("ml06-pilot-e1-lr1e4", "E1", 1e-4, False),
                ("ml06-e1-run1", "E1", 2e-4, False),
                ("ml06-e3v2-run1", "E3-v2", 2e-4, True),
            ):
                p = runs / rid / "train" / "report.json"
                p.parent.mkdir(parents=True)
                p.write_text(json.dumps(fake_report(rid, exp, lr, [(50, 1.8, True), (150, 1.7, True)], with_light=wl)),
                             encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(rm6.main(["--runs-dir", str(runs), "--audit-dir", str(audit), "--strict"]), 0)
            first = {k: p.read_bytes() for k, p in pm.render_all(audit, e3v1_path=TRAINING / "audit" / "ML-03-E3-run.json").items()}
            self.assertEqual(set(first), {"ML-06-kurva-pilot.png", "ML-06-kurva-e1.png",
                                          "ML-06-kurva-e3v2.png", "ML-06-kurva-e3v1.png"})
            self.assertTrue(all(b.startswith(b"\x89PNG") for b in first.values()))
            second = {k: p.read_bytes() for k, p in pm.render_all(audit, e3v1_path=TRAINING / "audit" / "ML-03-E3-run.json").items()}
            self.assertEqual(first, second)

    def test_missing_dir_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pm.main(["--audit-dir", d, "--e3v1", str(Path(d) / "none.json")]), 1)


if __name__ == "__main__":
    unittest.main()
