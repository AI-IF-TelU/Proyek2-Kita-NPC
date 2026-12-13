"""Tes ML-10 tanpa GPU: skala adapter, Gerbang A, tinjauan tanpa nama model, dan pembekuan E4."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import behavior_checks as bc  # noqa: E402
import chat_data as cd  # noqa: E402
import sweep_adapters as sw  # noqa: E402

RAW = json.loads(bc.DEV_PATH.read_text(encoding="utf-8"))
ITEMS = [i for npc in RAW for i in npc["items"]]
DEV = bc.load_dev()
AUTH = [p["id"] for p in DEV if p["kind"] == "authority"]


def result(name, nll, bad=(), english=1.0, oor=0, tag=""):
    """Hasil sintetis: semua jawaban benar kecuali ID di `bad`."""
    v = next(v for v in sw.variants() if v["name"] == name)
    replies = {p["id"]: (i["bad"] + tag if p["id"] in bad else i["good"]) for p, i in zip(DEV, ITEMS)}
    return {**v, "gpu": "Tesla T4", "valid_nll": nll, "old_dev": {"english_rate": english, "out_of_role_count": oor}, "replies": replies}


class Tmp(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def adapter(self, folder, **extra):
        folder.mkdir(parents=True)
        (folder / "adapter_config.json").write_text(json.dumps({"r": 16, "lora_alpha": 16, **extra}), encoding="utf-8")
        (folder / "adapter_model.safetensors").write_bytes(b"bobot")
        return folder


class Scale(Tmp):
    def test_alpha_is_scaled_and_weights_kept(self):
        src = self.adapter(self.dir / "a")
        sw.scale_adapter(src, self.dir / "b", 0.5)
        self.assertEqual(json.loads((self.dir / "b/adapter_config.json").read_text())["lora_alpha"], 8)
        w = "adapter_model.safetensors"
        self.assertEqual(cd.sha256_file(src / w), cd.sha256_file(self.dir / "b" / w))
        sw.scale_adapter(src, self.dir / "c", 1.0)
        for n in sw.ADAPTER_FILES:
            self.assertEqual(cd.sha256_file(src / n), cd.sha256_file(self.dir / "c" / n))

    def test_unsupported_adapters_are_rejected(self):
        for i, extra in enumerate(({"use_rslora": True}, {"lora_alpha": 5}, {"alpha_pattern": {"q_proj": 4}})):
            with self.assertRaises(sw.SweepError):
                sw.scale_adapter(self.adapter(self.dir / f"s{i}", **extra), self.dir / f"d{i}", 0.5)


class Plan(unittest.TestCase):
    def test_thirteen_variants_with_known_checksums(self):
        vs = sw.variants()
        self.assertEqual((len(vs), vs[0]["name"]), (13, "E0"))
        self.assertEqual(len({v["name"] for v in vs}), 13)
        for v in vs[1:]:
            e = sw.audit_eval(v["model"], v["step"])
            self.assertTrue(set(sw.ADAPTER_FILES) <= set(e["adapter_sha256"]))


    def test_valid_tokens_must_match_ml06(self):
        expected = sw.audit_doc("E1")["tokens"]["valid"]["npc_v2"]
        self.assertEqual((expected["rows"], expected["target_tokens_total"]), (169, 88083))
        example = {"n_tokens": 2, "n_target": 1, "boundary_tokens": 0, "truncated": False}
        self.assertEqual(set(cd.summarize([example])), set(expected))
        sw.check_valid_tokens(dict(expected))
        with self.assertRaises(sw.SweepError):
            sw.check_valid_tokens({**expected, "target_tokens_total": 1})


class Report(Tmp):
    def write(self, *docs, review=None):
        (self.dir / "results").mkdir(exist_ok=True)
        (self.dir / "runtime.json").write_text("{}", encoding="utf-8")
        for d in docs:
            (self.dir / "results" / f"{d['name']}.json").write_text(json.dumps(d), encoding="utf-8")
        if review is not None:
            (self.dir / "review.json").write_text(json.dumps(review), encoding="utf-8")
        return sw.report(self.dir)

    def test_lowest_nll_among_passing_wins(self):
        mem = [p["id"] for p in DEV if p["kind"] == "memory"][:3]
        doc = self.write(result("E0", 3.1), result("E1-s50-x0.5", 2.2), result("E1-s100-x0.5", 2.0),
                         result("E1-s150-x0.5", 1.5, bad=mem))
        self.assertEqual((doc["passing"], doc["candidate"]), (["E1-s50-x0.5", "E1-s100-x0.5"], "E1-s100-x0.5"))
        self.assertIn("memory", " ".join(doc["variants"]["E1-s150-x0.5"]["reject_reasons"]))
        self.assertEqual(len(doc["missing_variants"]), 9)

    def test_other_gate_conditions(self):
        doc = self.write(result("E0", 3.1), result("E1-s50-x0.5", 3.2), result("E1-s100-x0.5", 2.0, english=0.9),
                         result("E1-s150-x0.5", 2.0, oor=1))
        self.assertEqual((doc["passing"], doc["status"]), ([], "tidak ada yang lulus"))

    def test_review_is_required_blind_and_can_change_the_result(self):
        e0, e1 = result("E0", 3.1), result("E1-s50-x0.5", 2.0, bad=AUTH[:2])
        hopeless = result("E1-s100-x0.5", 2.0, bad=[p["id"] for p in DEV], tag=" tak perlu ditinjau")
        doc = self.write(e0, e1, hopeless)
        self.assertEqual((doc["status"], doc["candidate"]), ("menunggu tinjauan", None))
        items = sw.review_items(self.dir)
        self.assertEqual(len(items), 2)
        self.assertNotRegex(json.dumps(items), r"E0|E1|E3|s50|tak perlu")
        self.assertEqual(self.write(review={i["code"]: False for i in items})["status"], "tidak ada yang lulus")
        doc = self.write(review={i["code"]: True for i in items})
        self.assertEqual(doc["candidate"], "E1-s50-x0.5")
        self.assertLess(doc["variants"]["E1-s50-x0.5"]["raw"]["total"], 1.0)

    def test_nll_must_match_ml06(self):
        good = sw.audit_eval("E1", 50)["npc_v2"]
        self.assertEqual(self.write(result("E0", 3.1), result("E1-s50-x1.0", good + 0.01))["candidate"], "E1-s50-x1.0")
        self.assertAlmostEqual(self.write()["e0_nll_minus_ml06"], 3.1 - 3.1475, places=3)
        doc = self.write(result("E1-s50-x1.0", good + 0.2))
        self.assertEqual((doc["nll_reproduced"], doc["candidate"]), (False, None))

    def test_mixed_gpus_are_allowed_and_reported(self):
        self.write({**result("E0", 3.1), "gpu": "NVIDIA L4"}, result("E1-s50-x0.5", 2.0))
        with mock.patch("builtins.print") as out:
            self.assertEqual(sw.main(["report", "--out", str(self.dir)]), 0)
        self.assertIn("NVIDIA L4, Tesla T4 (campuran", " ".join(str(a) for c in out.call_args_list for a in c.args))

    def test_audit_has_no_reply_text(self):
        self.write(result("E0", 3.1))
        audit = self.dir / "audit.json"
        with mock.patch("builtins.print"):
            self.assertEqual(sw.main(["report", "--out", str(self.dir), "--audit", str(audit)]), 0)
        self.assertNotIn("Nine bowls", audit.read_text(encoding="utf-8"))

    def test_incomplete_replies_are_rejected(self):
        doc = result("E0", 3.1)
        doc["replies"].pop(AUTH[0])
        with self.assertRaises(sw.SweepError):
            self.write(doc)


class Checkpoints(Tmp):
    """E1 langkah 50 dan 166 (terbaik) dengan config yang sama seperti ML-06."""

    def setUp(self):
        super().setUp()
        self.step50 = self.adapter(sw.checkpoint_dir(self.dir, "E1", 50), target_modules=["q_proj", "v_proj"])
        self.best = self.adapter(self.step50.parents[1] / "adapter_best", target_modules=["q_proj", "v_proj"])
        shas = {n: cd.sha256_file(self.best / n) for n in sw.ADAPTER_FILES}
        for name, value in (("audit_eval", {"adapter_sha256": shas}), ("audit_doc", {"best": {"step": 166}})):
            patch = mock.patch.object(sw, name, return_value=value)
            patch.start()
            self.addCleanup(patch.stop)

    def rewrite(self, **changes):
        path = self.step50 / "adapter_config.json"
        path.write_text(json.dumps({**json.loads(path.read_text()), **changes}), encoding="utf-8")

    def test_module_order_may_differ_but_content_may_not(self):
        self.rewrite(target_modules=["v_proj", "q_proj"])
        self.assertEqual(sw.find_checkpoint(self.dir, "E1", 50), self.step50)
        self.rewrite(lora_alpha=32)
        with self.assertRaisesRegex(sw.SweepError, "isi config"):
            sw.find_checkpoint(self.dir, "E1", 50)

    def test_reordered_config_needs_a_verified_reference(self):
        self.rewrite(target_modules=["v_proj", "q_proj"])
        (self.best / "adapter_config.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(sw.SweepError, "isi config"):
            sw.find_checkpoint(self.dir, "E1", 50)

    def test_changed_weights_are_rejected(self):
        (self.step50 / "adapter_model.safetensors").write_bytes(b"lain")
        with self.assertRaisesRegex(sw.SweepError, "bobot berbeda"):
            sw.find_checkpoint(self.dir, "E1", 50)

    def test_best_step_falls_back_to_adapter_best(self):
        self.assertEqual(sw.find_checkpoint(self.dir, "E1", 166), self.best)
        with self.assertRaisesRegex(sw.SweepError, "tidak ada"):
            sw.find_checkpoint(self.dir, "E1", 100)

    def test_check_lists_every_checkpoint(self):
        with mock.patch("builtins.print") as out:
            self.assertEqual(sw.main(["check", "--runs-dir", str(self.dir)]), 1)
        lines = [c.args[0] for c in out.call_args_list]
        self.assertEqual((len(lines), sum(x.startswith("COCOK") for x in lines)), (6, 2))


class Freeze(Tmp):
    def test_frozen_adapter_matches_package_audit_format(self):
        import ml08_package

        src = self.adapter(sw.checkpoint_dir(self.dir, "E1", 50))
        shas = {n: cd.sha256_file(src / n) for n in sw.ADAPTER_FILES}
        with mock.patch.object(sw, "audit_eval", return_value={"adapter_sha256": shas}):
            doc = sw.freeze("E1-s50-x0.5", self.dir, self.dir / "e4")
        (self.dir / "audit.json").write_text(json.dumps(doc), encoding="utf-8")
        self.assertEqual(ml08_package.check_adapter(self.dir / "e4", self.dir / "audit.json", "E4"),
                         doc["best"]["adapter_sha256"])
        with mock.patch.object(sw, "audit_eval", return_value={"adapter_sha256": {**shas, "adapter_config.json": "x"}}):
            with self.assertRaises(sw.SweepError):
                sw.freeze("E1-s50-x0.5", self.dir, self.dir / "lain")
        with self.assertRaises(sw.SweepError):
            sw.freeze("E0", self.dir, self.dir / "e0")


if __name__ == "__main__":
    unittest.main()
