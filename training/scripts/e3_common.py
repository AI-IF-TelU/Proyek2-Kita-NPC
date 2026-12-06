"""Bagian bersama ML-02/ML-03 (pustaka standar): konfigurasi E3, data terverifikasi, dan anggaran.

- Data train/valid dibaca dari clone data-v1.0 (`data_root`) dan SHA-256 setiap berkas dicocokkan
  dengan lock di repo kerja. Berkas test ditolak di sini, sehingga tidak bisa masuk pelatihan atau
  pemilihan checkpoint.
- Anggaran token dihitung dari tokenisasi nyata (chat_data.encode), bukan perkiraan.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import chat_data as cd

REPO = Path(__file__).resolve().parents[2]
SOURCES = ("npc_v2", "light")
SPLITS = ("train", "valid")


class E3Error(ValueError):
    pass


def load_e3_config(path: Path) -> dict:
    """Muat e3.json dan tolak konfigurasi tidak sah. Pengecekan eksplisit (bukan assert) agar tetap
    berlaku walau Python dijalankan dengan -O."""
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))

    def need(ok: bool, msg: str) -> None:
        if not ok:
            raise E3Error(f"konfigurasi E3 {path} tidak sah: {msg}")

    try:
        need(bool(re.fullmatch(r"[0-9a-f]{40}", cfg["model"]["revision"])), "model.revision harus hash 40 karakter")
        need(cfg["sampling"]["rule"] == "natural", "hanya sampling natural yang diimplementasikan")
        need(isinstance(cfg["sampling"]["epochs"], int) and cfg["sampling"]["epochs"] > 0, "epochs > 0")
        for split in SPLITS:
            need(set(cfg["data"][split]) == set(SOURCES), f"data.{split} harus memuat {SOURCES}")
            for rel in cfg["data"][split].values():
                need("test" not in Path(rel).name, f"berkas test dilarang di konfigurasi: {rel}")
        eff = cfg["train"]["effective_batch_size"]
        for bs, acc in cfg["train"]["micro_batch_ladder"]:
            need(bs * acc == eff, f"tangga micro-batch {bs}x{acc} harus = batch efektif {eff}")
        need(cfg["selection"]["metric"] == "macro_valid_nll", "metrik seleksi tidak dikenal")
    except (KeyError, TypeError) as e:
        raise E3Error(f"konfigurasi E3 {path} tidak sah: {type(e).__name__} {e}") from None
    return cfg


def counting_collator(collate, counts: dict[str, int]):
    """Bungkus collator pelatihan: hitung token target (label != IGNORE) per sumber yang benar-benar
    dikirim ke model. Setiap baris membawa `src` = indeks di SOURCES, yang dibuang sebelum collate."""
    def wrapped(batch: list[dict]):
        for b in batch:
            src = SOURCES[b["src"]]
            counts[src] = counts.get(src, 0) + sum(1 for x in b["labels"] if x != cd.IGNORE)
        return collate([{k: v for k, v in b.items() if k != "src"} for b in batch])
    return wrapped


def lock_artifacts(cfg: dict) -> dict:
    return json.loads((REPO / cfg["data"]["lock"]).read_text(encoding="utf-8"))["artifacts"]


def verify_files(cfg: dict, data_root: Path) -> dict:
    """SHA-256 berkas train/valid harus sama dengan lock. Mengembalikan {path: sha256}."""
    artifacts, out = lock_artifacts(cfg), {}
    for split in SPLITS:
        for rel in cfg["data"][split].values():
            path = Path(data_root) / rel
            if not path.is_file():
                raise E3Error(f"{rel} tidak ada di {data_root}; buat ulang data (receive_data.py --regenerate)")
            sha = cd.sha256_file(path)
            if sha != artifacts[rel]["sha256"]:
                raise E3Error(f"SHA-256 {rel} tidak cocok dengan lock: {sha}")
            out[rel] = sha
    return out


def load_split(cfg: dict, data_root: Path, split: str) -> dict[str, list[dict]]:
    """{sumber: baris} untuk train atau valid; setiap baris harus berasal dari sumber dan split itu."""
    if split not in SPLITS:
        raise E3Error(f"split {split} dilarang (hanya {SPLITS})")
    out = {}
    for src, rel in cfg["data"][split].items():
        rows = cd.load_jsonl(Path(data_root) / rel)
        bad = [r["example_id"] for r in rows if r["source"] != src or r["split"] != split]
        if bad:
            raise E3Error(f"{rel}: {len(bad)} baris bukan {src}/{split}, mis. {bad[:3]}")
        out[src] = rows
    return out


def encode_split(rows_by_src: dict, encode_fn, max_len: int) -> dict[str, list[dict]]:
    return {src: [cd.encode(r["messages"], encode_fn, max_len) for r in rows] for src, rows in rows_by_src.items()}


def steps_per_epoch(n_rows: int, micro: int, accum: int) -> int:
    return max(math.ceil(math.ceil(n_rows / micro) / accum), 1)


def budget(cfg: dict, train_ex: dict[str, list[dict]]) -> dict:
    epochs = cfg["sampling"]["epochs"]
    per_src = {src: cd.summarize(ex) for src, ex in train_ex.items()}
    target = {src: s["target_tokens_total"] * epochs for src, s in per_src.items()}
    total_target = sum(target.values())
    n = sum(len(ex) for ex in train_ex.values())
    return {"rule": cfg["sampling"]["rule"], "epochs": epochs, "unique_samples": {s: len(e) for s, e in train_ex.items()},
            "times_each_sample_seen": epochs, "target_tokens_budget": total_target,
            "target_tokens_by_source": target,
            "target_token_share": {s: round(v / total_target, 4) for s, v in target.items()},
            "forward_tokens_budget": sum(s["tokens_total"] for s in per_src.values()) * epochs,
            "optimizer_steps_by_ladder": {f"{b}x{a}": steps_per_epoch(n, b, a) * epochs
                                          for b, a in cfg["train"]["micro_batch_ladder"]}}


def _load(path: Path) -> dict | None:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def require_ml01_pass(run_dir: Path, machine: str) -> dict:
    """Gerbang ML-02: ML-01 harus lulus (dua smoke run + perbandingan) di mesin yang sama."""
    name = Path(run_dir).name
    cmp = _load(Path(run_dir) / "compare.json")
    if cmp is None:
        raise E3Error(f"bukti ML-01 tidak ada (compare.json di run {name}); jalankan ML-01 dulu di mesin ini")
    if cmp.get("status") != "ok":
        raise E3Error(f"ML-01 run {name} tidak lulus pengulangan")
    for n in ("a", "b"):
        rep = _load(Path(run_dir) / n / "report.json") or {}
        if rep.get("status") != "ok":
            raise E3Error(f"ML-01 run {name}/{n} berstatus {rep.get('status')}")
        if rep.get("env", {}).get("machine_id") != machine:
            raise E3Error(f"ML-01 run {name}/{n} berasal dari mesin lain; jalankan ML-01 di mesin ini")
    return {"ml01_run": name, "machine_id": machine}


def require_plan_pass(plan: dict | None, cfg_sha: str) -> None:
    """Gerbang GPU ML-02: pengecekan CPU (ml02_plan) harus lulus untuk konfigurasi yang sama."""
    if not plan:
        raise E3Error("rencana CPU ML-02 tidak ada; jalankan ml02_plan.py dulu")
    if plan.get("status") != "ok":
        raise E3Error(f"pengecekan CPU ML-02 gagal: {[k for k, v in plan.get('checks', {}).items() if not v]}")
    if plan.get("config_sha256") != cfg_sha:
        raise E3Error("rencana CPU ML-02 dibuat dengan konfigurasi lain")


def require_feasibility(feas: dict | None, cfg_sha: str, machine: str) -> list[int]:
    """Gerbang ML-03: kelayakan ML-02 lulus, konfigurasi sama, dari mesin yang sama, dan memuat bukti ML-01."""
    if not feas:
        raise E3Error("laporan kelayakan ML-02 tidak ada; jalankan ML-02 dulu di mesin ini")
    if feas.get("status") != "ok":
        raise E3Error(f"kelayakan ML-02 berstatus {feas.get('status')}")
    if feas.get("config_sha256") != cfg_sha:
        raise E3Error("kelayakan ML-02 dibuat dengan konfigurasi lain")
    if feas.get("env", {}).get("machine_id") != machine:
        raise E3Error("kelayakan ML-02 berasal dari mesin lain; jalankan ML-02 di mesin ini")
    if feas.get("gates", {}).get("ml01", {}).get("machine_id") != machine:
        raise E3Error("kelayakan ML-02 tidak memuat bukti ML-01 lulus di mesin ini")
    chosen = feas.get("ladder", {}).get("chosen")
    if not (isinstance(chosen, list) and len(chosen) == 2):
        raise E3Error("kelayakan ML-02 tidak memuat micro-batch terpilih")
    return chosen


def macro(metrics: dict[str, float]) -> float:
    return sum(metrics[s] for s in SOURCES) / len(SOURCES)


def nonfinite_steps(evals: list[dict]) -> list[int]:
    """Langkah evaluasi dengan NLL valid NaN/Inf (per sumber atau macro)."""
    keys = (*SOURCES, "macro_valid_nll")
    return [e["step"] for e in evals if not all(math.isfinite(e[k]) for k in keys)]


def select_best(evals: list[dict]) -> dict:
    """Checkpoint dengan macro NLL terendah di antara evaluasi yang finite; seri dipecah ke langkah lebih awal.
    NaN tidak bisa dibandingkan dengan benar oleh min(), jadi evaluasi non-finite dibuang lebih dulu."""
    if not evals:
        raise E3Error("tidak ada evaluasi validasi")
    bad = set(nonfinite_steps(evals))
    ok = [e for e in evals if e["step"] not in bad]
    if not ok:
        raise E3Error(f"semua evaluasi validasi non-finite (langkah {sorted(bad)})")
    return min(ok, key=lambda e: (e["macro_valid_nll"], e["step"]))


def nonfinite_losses(log_history: list[dict]) -> list[int]:
    """Langkah log train dengan loss NaN/Inf. Butuh logging_nan_inf_filter=False agar Trainer tidak
    mengganti loss NaN/Inf dengan rerata sebelumnya."""
    return [h.get("step") for h in log_history if "loss" in h and not math.isfinite(h["loss"])]


class NonFiniteLoss(E3Error):
    """Loss mentah satu micro-batch NaN/Inf; pelatihan dihentikan sebelum backward batch itu."""

    def __init__(self, info: dict):
        self.info = info
        super().__init__(f"loss NaN/Inf pada micro-batch ke-{info['micro_batch']} (langkah optimizer "
                         f"{info['optimizer_step']}, sudah selesai {info['completed_optimizer_steps']}): {info['loss']}")


def guard_nonfinite_loss(trainer_cls):
    """Subkelas Trainer yang memeriksa loss mentah setiap micro-batch di compute_loss.

    Dicek sebelum loss dikembalikan ke training_step, sehingga backward, langkah optimizer, dan batch
    berikutnya tidak dijalankan. `loss_guard_calls` membuktikan jalur ini benar-benar dipakai."""

    class Guarded(trainer_cls):
        loss_guard_calls = 0

        def compute_loss(self, model, inputs, *args, **kwargs):
            out = super().compute_loss(model, inputs, *args, **kwargs)
            loss = out[0] if isinstance(out, tuple) else out
            self.loss_guard_calls += 1
            value = float(loss.detach().float()) if hasattr(loss, "detach") else float(loss)
            if not math.isfinite(value):
                done = self.state.global_step
                raise NonFiniteLoss({"micro_batch": self.loss_guard_calls, "optimizer_step": done + 1,
                                     "completed_optimizer_steps": done, "loss": str(value)})
            return out

    Guarded.__name__ = f"Guarded{trainer_cls.__name__}"
    return Guarded
