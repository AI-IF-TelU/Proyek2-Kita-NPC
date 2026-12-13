"""Bagian bersama ML-02/ML-03/ML-05 (pustaka standar): konfigurasi E3/E1/E3-v2, data terverifikasi, dan anggaran.

- Data train/valid dibaca dari direktori data lokal atau Drive (`data_root`) dan SHA-256 setiap berkas
  dicocokkan dengan lock di repo kerja (`data-v1.0.lock.json` atau `data-v2.0.lock.json`). Berkas test
  ditolak di sini, sehingga tidak bisa masuk pelatihan atau pemilihan checkpoint.
- Anggaran token dihitung dari tokenisasi nyata (`chat_data.encode`), bukan perkiraan.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import json
import math
import re
import statistics
from pathlib import Path

import chat_data as cd

REPO = Path(__file__).resolve().parents[2]
SOURCES = ("npc_v2", "light")
ALLOWED_SOURCES = ("npc_v2", "light", "synthetic", "behavior")
VALID_ALLOWED_SOURCES = ("npc_v2", "light")
SPLITS = ("train", "valid")
V2_VERSIONS = ("data-v2.0", "data-v2.1")


class E3Error(ValueError):
    pass


def is_v2(cfg: dict) -> bool:
    return cfg.get("data", {}).get("version") in V2_VERSIONS


def schema_of(cfg: dict) -> str:
    return cd.SCHEMA_V2 if is_v2(cfg) else cd.SCHEMA


def train_sources(cfg: dict) -> tuple[str, ...]:
    return tuple(cfg["data"]["train"])


def valid_sources(cfg: dict) -> tuple[str, ...]:
    return tuple(cfg["data"]["valid"])


def config_sha256(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True).encode("utf-8")).hexdigest()


def _apply_overrides(cfg: dict, overrides: dict | None, path: Path) -> dict:
    if not overrides:
        return cfg
    out = copy.deepcopy(cfg)
    for name, value in overrides.items():
        if value is None:
            continue
        if name == "max_steps":
            out["train"]["max_steps"] = value
        elif name == "learning_rate":
            out["train"]["learning_rate"] = value
        elif name == "light_max_rank":
            if "light" not in out.get("data", {}).get("train", {}):
                raise E3Error(f"konfigurasi {path}: light_max_rank tidak berlaku tanpa sumber train light")
            out["data"]["light_max_rank"] = value
        else:
            raise E3Error(f"override tidak dikenal: {name}")
    return out


def load_e3_config(path: Path, overrides: dict | None = None) -> dict:
    """Muat konfigurasi E3/E1/E3-v2 dan tolak konfigurasi tidak sah. Pengecekan eksplisit (bukan assert)
    agar tetap berlaku walau Python dijalankan dengan -O."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cfg = _apply_overrides(raw, overrides, Path(path))

    def need(ok: bool, msg: str) -> None:
        if not ok:
            raise E3Error(f"konfigurasi {cfg.get('experiment_id', 'E3')} {path} tidak sah: {msg}")

    try:
        need(bool(re.fullmatch(r"[0-9a-f]{40}", cfg["model"]["revision"])), "model.revision harus hash 40 karakter")
        need(cfg["sampling"]["rule"] == "natural", "hanya sampling natural yang diimplementasikan")
        need(isinstance(cfg["sampling"]["epochs"], int) and cfg["sampling"]["epochs"] > 0, "epochs > 0")
        if is_v2(cfg):
            t_srcs = set(cfg["data"]["train"])
            v_srcs = set(cfg["data"]["valid"])
            need(bool(t_srcs) and t_srcs <= set(ALLOWED_SOURCES),
                 f"data.train harus himpunan bagian tidak kosong dari {ALLOWED_SOURCES}")
            need(bool(v_srcs) and v_srcs <= set(VALID_ALLOWED_SOURCES),
                 f"data.valid harus himpunan bagian tidak kosong dari {VALID_ALLOWED_SOURCES}")
            if cfg.get("experiment_id") == "E1":
                need(t_srcs == {"npc_v2"} and v_srcs == {"npc_v2"},
                     "E1 hanya boleh memakai sumber npc_v2 (menolak light dan synthetic)")
            if "light" in t_srcs:
                need(isinstance(cfg["data"].get("light_ranking"), str) and bool(cfg["data"]["light_ranking"]),
                     "data.light_ranking wajib diisi bila train memakai light")
                rank = cfg["data"].get("light_max_rank")
                need(type(rank) is int and rank >= 0, "data.light_max_rank harus integer >= 0")
                caps = cfg["data"].get("caps")
                need(isinstance(caps, dict), "data.caps wajib diisi untuk E3-v2")
                need(0 < float(caps["light_max_share_turns"]) <= 0.30, "caps.light_max_share_turns harus <= 0.30")
                need(0 < float(caps["light_max_share_tokens"]) <= 0.30, "caps.light_max_share_tokens harus <= 0.30")
                need(0 < float(caps["synthetic_max_share_turns"]) <= 0.15,
                     "caps.synthetic_max_share_turns harus <= 0.15")
            probe = cfg.get("probe")
            if probe is not None:
                for key in ("dev_cards", *(["behavior_dev"] if "behavior_dev" in probe else [])):
                    dev = str(probe.get(key, ""))
                    need(bool(dev) and "test" not in Path(dev).name.lower() and Path(dev).name != "cases.jsonl",
                         f"probe.{key} terlarang: {dev}")
        else:
            for split in SPLITS:
                need(set(cfg["data"][split]) == set(SOURCES), f"data.{split} harus memuat {SOURCES}")

        for split in SPLITS:
            for rel in cfg["data"][split].values():
                need("test" not in Path(rel).name.lower(), f"berkas test dilarang di konfigurasi: {rel}")
        if isinstance(cfg["data"].get("light_ranking"), str):
            need("test" not in Path(cfg["data"]["light_ranking"]).name.lower(), "berkas test dilarang di light_ranking")

        eff = cfg["train"]["effective_batch_size"]
        for bs, acc in cfg["train"]["micro_batch_ladder"]:
            need(bs * acc == eff, f"tangga micro-batch {bs}x{acc} harus = batch efektif {eff}")
        need(float(cfg["train"]["learning_rate"]) > 0, "learning_rate harus > 0")
        max_steps = cfg["train"].get("max_steps")
        if max_steps is not None:
            need(type(max_steps) is int and max_steps > 0, "train.max_steps harus integer > 0")
        need(cfg["selection"]["metric"] == "macro_valid_nll", "metrik seleksi tidak dikenal")
    except (KeyError, TypeError, ValueError) as e:
        if isinstance(e, E3Error):
            raise
        raise E3Error(f"konfigurasi {path} tidak sah: {type(e).__name__} {e}") from None
    return cfg


def counting_collator(collate, counts: dict[str, int], sources: tuple[str, ...] = SOURCES):
    """Bungkus collator pelatihan: hitung token target (label != IGNORE) per sumber yang benar-benar
    dikirim ke model. Setiap baris membawa `src` = indeks di `sources`, yang dibuang sebelum collate."""
    def wrapped(batch: list[dict]):
        for b in batch:
            src = sources[b["src"]]
            counts[src] = counts.get(src, 0) + sum(1 for x in b["labels"] if x != cd.IGNORE)
        return collate([{k: v for k, v in b.items() if k != "src"} for b in batch])
    return wrapped


def lock_artifacts(cfg: dict) -> dict:
    return json.loads((REPO / cfg["data"]["lock"]).read_text(encoding="utf-8"))["artifacts"]


def _resolve_aux_file(data_root: Path, rel: str) -> Path:
    in_root = Path(data_root) / rel
    if in_root.is_file():
        return in_root
    in_repo = REPO / rel
    if in_repo.is_file():
        return in_repo
    raise E3Error(f"{rel} tidak ada di {data_root} maupun repo")


def verify_files(cfg: dict, data_root: Path) -> dict:
    """SHA-256 berkas train/valid (dan light_ranking bila ada) harus sama dengan lock."""
    artifacts, out = lock_artifacts(cfg), {}
    for split in SPLITS:
        for rel in cfg["data"][split].values():
            path = Path(data_root) / rel
            if not path.is_file():
                raise E3Error(f"{rel} tidak ada di {data_root}; ambil/buat ulang data sesuai versi lock")
            sha = cd.sha256_file(path)
            if rel not in artifacts or sha != artifacts[rel]["sha256"]:
                raise E3Error(f"SHA-256 {rel} tidak cocok dengan lock: {sha}")
            out[rel] = sha
    ranking_rel = cfg["data"].get("light_ranking")
    if ranking_rel:
        path = _resolve_aux_file(data_root, ranking_rel)
        sha = cd.sha256_file(path)
        if ranking_rel not in artifacts or sha != artifacts[ranking_rel]["sha256"]:
            raise E3Error(f"SHA-256 {ranking_rel} tidak cocok dengan lock: {sha}")
        out[ranking_rel] = sha
    return out


def load_light_rank_ids(cfg: dict, data_root: Path) -> set[str]:
    """Kumpulan example_id train LIGHT dengan rank <= light_max_rank dari DATA-06-peringkat.csv."""
    ranking_rel = cfg["data"]["light_ranking"]
    max_rank = cfg["data"]["light_max_rank"]
    path = _resolve_aux_file(data_root, ranking_rel)
    with open(path, encoding="utf-8", newline="") as f:
        return {row["example_id"] for row in csv.DictReader(f) if int(row["rank"]) <= max_rank}


def load_split(cfg: dict, data_root: Path, split: str) -> dict[str, list[dict]]:
    """{sumber: baris} untuk train atau valid; setiap baris harus berasal dari sumber dan split itu."""
    if split not in SPLITS:
        raise E3Error(f"split {split} dilarang (hanya {SPLITS})")
    schema = schema_of(cfg)
    rank_ids = None
    if split == "train" and is_v2(cfg) and "light" in cfg["data"]["train"] \
            and cfg["data"].get("light_max_rank") is not None:
        rank_ids = load_light_rank_ids(cfg, data_root)
    out = {}
    for src, rel in cfg["data"][split].items():
        if cfg.get("experiment_id") == "E1" and src != "npc_v2":
            raise E3Error(f"E1 menolak sumber {src}")
        rows = cd.load_jsonl(Path(data_root) / rel, schema=schema)
        bad = [r["example_id"] for r in rows if r["source"] != src or r["split"] != split]
        if bad:
            raise E3Error(f"{rel}: {len(bad)} baris bukan {src}/{split}, mis. {bad[:3]}")
        if split == "train" and src == "light" and rank_ids is not None:
            rows = [r for r in rows if r["example_id"] in rank_ids]
            if cfg["data"]["light_max_rank"] > 0 and not rows:
                raise E3Error(f"tidak ada baris train light pada rank <= {cfg['data']['light_max_rank']}")
        out[src] = rows
    return out


def encode_split(rows_by_src: dict, encode_fn, max_len: int) -> dict[str, list[dict]]:
    return {src: [cd.encode(r["messages"], encode_fn, max_len) for r in rows] for src, rows in rows_by_src.items()}


def check_v2_caps(cfg: dict, rows_by_src: dict[str, list[dict]], ex_by_src: dict[str, list[dict]]) -> dict:
    """Hitung porsi giliran target dan token target E3-v2 dan tolak bila melebihi batas (30% LIGHT, 15% sintetis)."""
    turns_by_src = {
        src: sum(1 for r in rows for m in r["messages"] if cd.is_target(m))
        for src, rows in rows_by_src.items()
    }
    tokens_by_src = {
        src: sum(e["n_target"] for e in ex)
        for src, ex in ex_by_src.items()
    }
    total_turns = sum(turns_by_src.values())
    total_tokens = sum(tokens_by_src.values())
    light_share_turns = turns_by_src.get("light", 0) / total_turns if total_turns else 0.0
    light_share_tokens = tokens_by_src.get("light", 0) / total_tokens if total_tokens else 0.0
    synth_share_turns = turns_by_src.get("synthetic", 0) / total_turns if total_turns else 0.0
    caps = cfg["data"].get("caps")
    if caps:
        if light_share_turns > float(caps["light_max_share_turns"]) + 1e-12:
            raise E3Error(f"porsi giliran LIGHT {light_share_turns:.4f} melebihi batas {caps['light_max_share_turns']}")
        if light_share_tokens > float(caps["light_max_share_tokens"]) + 1e-12:
            raise E3Error(f"porsi token LIGHT {light_share_tokens:.4f} melebihi batas {caps['light_max_share_tokens']}")
        if synth_share_turns > float(caps["synthetic_max_share_turns"]) + 1e-12:
            raise E3Error(f"porsi giliran synthetic {synth_share_turns:.4f} melebihi batas "
                          f"{caps['synthetic_max_share_turns']}")
    return {
        "target_turns_by_source": turns_by_src,
        "target_tokens_by_source": tokens_by_src,
        "light_share_turns": round(light_share_turns, 6),
        "light_share_tokens": round(light_share_tokens, 6),
        "synthetic_share_turns": round(synth_share_turns, 6),
    }


def valid_reference_median_words(valid_rows: dict[str, list[dict]]) -> float:
    """Median jumlah kata giliran target (`is_target`) di seluruh berkas validasi aktif."""
    words = [
        len(m["content"].split())
        for rows in valid_rows.values()
        for r in rows
        for m in r["messages"]
        if cd.is_target(m)
    ]
    if not words:
        raise E3Error("tidak ada giliran target valid untuk menghitung median referensi")
    return float(statistics.median(words))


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
    """Gerbang ML-02 (v1): ML-01 harus lulus (dua smoke run + perbandingan) di mesin yang sama."""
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


def require_feasibility(feas: dict | None, cfg_sha: str, machine: str, require_ml01: bool = True) -> list[int]:
    """Gerbang ML-03/v2: kelayakan lulus, konfigurasi sama, dari mesin/sesi yang sama."""
    if not feas:
        raise E3Error("laporan kelayakan ML-02 tidak ada; jalankan feasibility dulu di mesin ini")
    if feas.get("status") != "ok":
        raise E3Error(f"kelayakan ML-02 berstatus {feas.get('status')}")
    if feas.get("config_sha256") != cfg_sha:
        raise E3Error("kelayakan ML-02 dibuat dengan konfigurasi lain")
    if feas.get("env", {}).get("machine_id") != machine:
        raise E3Error("kelayakan ML-02 berasal dari mesin lain; jalankan feasibility di mesin ini")
    if require_ml01 and feas.get("gates", {}).get("ml01", {}).get("machine_id") != machine:
        raise E3Error("kelayakan ML-02 tidak memuat bukti ML-01 lulus di mesin ini")
    chosen = feas.get("ladder", {}).get("chosen")
    if not (isinstance(chosen, list) and len(chosen) == 2):
        raise E3Error("kelayakan ML-02 tidak memuat micro-batch terpilih")
    return chosen


def macro(metrics: dict[str, float], sources: tuple[str, ...] = SOURCES) -> float:
    return sum(metrics[s] for s in sources) / len(sources)


def nonfinite_steps(evals: list[dict], sources: tuple[str, ...] = SOURCES) -> list[int]:
    """Langkah evaluasi dengan NLL valid NaN/Inf (per sumber atau macro)."""
    keys = (*sources, "macro_valid_nll")
    return [e["step"] for e in evals if not all(math.isfinite(e[k]) for k in keys)]


def select_best(evals: list[dict], sources: tuple[str, ...] = SOURCES, require_probe_ok: bool = False) -> dict:
    """Checkpoint dengan macro NLL terendah di antara evaluasi finite (dan lulus probe bila diwajibkan)."""
    if not evals:
        raise E3Error("tidak ada evaluasi validasi")
    bad = set(nonfinite_steps(evals, sources=sources))
    ok = [e for e in evals if e["step"] not in bad]
    if not ok:
        raise E3Error(f"semua evaluasi validasi non-finite (langkah {sorted(bad)})")
    if require_probe_ok:
        ok = [e for e in ok if e.get("probe", {}).get("passed") is True]
        if not ok:
            raise E3Error("semua checkpoint ditolak oleh gerbang probe perilaku")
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
