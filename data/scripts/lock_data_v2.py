"""DATA-09: kunci versi data `data-v2.0` dalam satu file lock (pola lock_data.py DATA-04).

Dijalankan Dianne setelah split_v2.py dan keluarannya di-commit. Penerima tidak membuat ulang lock; mereka
memakai verify_data_v2.py.

Sebelum menulis, skrip memeriksa (gerbang "siap" arahan data v2 bagian 7; satu saja gagal berarti exit 1):
  - skrip pembangkit dan berkas audit sama dengan HEAD (commit kode = HEAD);
  - SHA masukan: processed_v2 = statistik DATA-05/06/08, raw DATA-08 = DATA-08-stats.json, run DATA-08 = catatan
    Darel; SHA dan jumlah split v2 + paket test + porsi = DATA-09-manifest.json; jumlah = verify_data_v2.REQUIRED;
  - semua split v2 lolos validate_v2 (aturan sapaan D06) dan ber-split benar; paket test lolos test_pack_v2;
  - gerbang DATA-09-stats.json semua benar (K1-K6 antarsplit 0, K7 train 0, median E1 >= 25, ada potongan E3-v2);
  - build ulang split_v2.py di direktori sementara byte-identik dengan split, paket, manifest, statistik, porsi.
Lock ditulis atomik, lalu diverifikasi ulang dengan verify_data_v2.py sebelum mengganti lock lama.

    data/.venv/Scripts/python -I data/scripts/lock_data_v2.py
Kode keluar 1 tanpa traceback jika ada yang tidak cocok; lock lama tidak berubah.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import split_v2 as S2  # noqa: E402
import test_pack_v2 as TP  # noqa: E402
import validate_v2  # noqa: E402
import verify_data_v2  # noqa: E402  (REQUIRED dibaca saat dipanggil: satu sumber daftar wajib)
from audit_sources import sha256_file  # noqa: E402
from verify_data import VerifyError, git_blob_sha1_lf  # noqa: E402

VERSION, TASK = S2.VERSION, S2.TASK
LOCKED_ON = "2026-12-12"
REPO_DIR = Path(__file__).resolve().parents[2]
LOCK_REL = f"data/audit/{VERSION}.lock.json"
SCHEMA_VERSIONS = {"splits_v2_and_processed_v2": "dialog-jsonl/2 (validate_v2.py)", "test_pack": TP.SCHEMA_VERSION}
# Run DATA-08 tidak dicatat di DATA-08-stats.json; SHA-nya dicatat Darel (docs/progres/darel.md, DATA-08-kepatuhan.md).
RAW_RUN_SHA = "b696539020bb56aec2f647fae288ca4219ff0d8c779ad76ad13d98fc5e742ca6"
RAW_REL, RAW_RUN_REL = "data/synth_raw/DATA-08-raw.jsonl", "data/synth_raw/DATA-08-raw-run.json"
PROCESSED = {"npc_v2": "data/processed_v2/npc_v2.jsonl", "light": "data/processed_v2/light_d06.jsonl",
             "synthetic": "data/processed_v2/synthetic_d08.jsonl"}
SPLIT_FILES = {(src, sp): f"data/splits_v2/{src}_{sp}.jsonl" for src, sp in S2.FILES}
DOCS = {key: f"data/audit/{name}" for key, name in S2.OUT_NAMES.items()}
# Skrip yang menghasilkan keluaran DATA-05/06/08/09; harus sama dengan HEAD saat penguncian.
GENERATORS = [f"data/scripts/{n}.py" for n in (
    "split_v2", "token_mask", "test_pack_v2", "validate_v2", "card_v2", "synth_k7", "normalize_v2",
    "select_light", "synth_filter", "synth_spec", "split", "atomic", "audit_sources", "test_pack")]
AUDIT_FILES = [*DOCS.values(), "data/audit/DATA-06-peringkat.csv", "data/audit/DATA-03-manifest.json",
               "data/audit/DATA-05-stats.json", "data/audit/DATA-06-stats.json", "data/audit/DATA-08-stats.json",
               "data/audit/DATA-05-kartu-contoh.json", "data/audit/data-v1.0.lock.json"]


LICENSES = {
    "npc_v2": "Apache-2.0 (card HF). Isi dihasilkan Gemini 2.0 Flash menurut card; ketentuan keluaran Gemini "
              "dicatat sebagai pertimbangan (DATA-01).",
    "light": ("Lisensi data tidak dinyatakan di mirror dap-exp. Keputusan #9 RETRAIN-V2.md menggantikan batas "
              "'hanya lokal' DATA-01: LIGHT diperlakukan sebagai data publik yang boleh dipakai. Data turunan LIGHT "
              "boleh disimpan di penyimpanan tim dan dipakai lintas mesin, tetapi tidak boleh di-commit ke Git "
              "(AGENTS.md). Wajib sitasi Urbanek et al. 2019, arXiv:1903.03094."),
    "synthetic": "Dihasilkan Qwen3-4B-Instruct-2507 (DATA-08); disimpan di penyimpanan tim, tidak di-commit.",
}


class LockError(Exception):
    """Pemeriksaan penguncian gagal; pesan ditampilkan tanpa traceback."""


def jsonl_rows(path: Path) -> list:
    rows = []
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                raise LockError(f"{path.name} baris {n}: bukan JSON yang sah") from None
    return rows


def artifact_entry(repo_dir: Path, rel: str, group: str, counted: bool) -> dict:
    path = repo_dir / rel
    if not path.is_file():
        raise LockError(f"{rel} tidak ada")
    entry = {"group": group, "sha256": sha256_file(path), "bytes": path.stat().st_size}
    if counted:
        rows = jsonl_rows(path)
        entry["rows"] = len(rows)
        entry["rows_by_source"] = {src: sum(1 for r in rows if isinstance(r, dict) and r.get("source") == src)
                                   for src in S2.SOURCES}
    return entry


def git(repo_dir: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", *args], cwd=repo_dir, capture_output=True, text=True)
    except OSError as e:
        raise LockError(f"git tidak dapat dijalankan: {e}") from None


def tracked_scripts(repo_dir: Path) -> list[Path]:
    """Skrip data/scripts/*.py yang dilacak Git. Berkas tidak dilacak (skrip sementara) tidak ikut dikunci."""
    out = git(repo_dir, "ls-files", "--", "data/scripts")
    if out.returncode:
        raise LockError(f"git ls-files gagal: {out.stderr.strip()}")
    return sorted(repo_dir / rel for rel in out.stdout.split() if rel.endswith(".py") and rel.count("/") == 2)


def head_commit(repo_dir: Path, paths: list[str] | None = None) -> str:
    """HEAD saat penguncian. Skrip pembangkit, berkas audit, dan seluruh skrip data/scripts yang dilacak harus
    sama dengan HEAD; pembangkit dan audit juga wajib dilacak Git."""
    head = git(repo_dir, "rev-parse", "HEAD")
    if head.returncode:
        raise LockError(f"git rev-parse HEAD gagal: {head.stderr.strip()}")
    paths = [*GENERATORS, *AUDIT_FILES] if paths is None else paths
    diff = git(repo_dir, "diff", "--name-only", "HEAD", "--", *paths, "data/scripts")
    if diff.returncode or diff.stdout.strip():
        raise LockError("skrip pembangkit atau berkas audit berbeda dari HEAD: "
                        + (diff.stdout.strip().replace("\n", ", ") or diff.stderr.strip()))
    tracked = git(repo_dir, "ls-files", "--", *paths)
    missing = sorted(set(paths) - set(tracked.stdout.split()))
    if tracked.returncode or missing:
        raise LockError(f"belum di-commit: {', '.join(missing) or tracked.stderr.strip()}")
    return head.stdout.strip()


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise LockError(f"{path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise LockError(f"{path} bukan JSON yang sah: {e}") from None


def check_required(artifacts: dict, manifest: dict, required: dict) -> None:
    """Daftar wajib verify_data_v2.REQUIRED = artefak lock, dan jumlahnya = DATA-09-manifest.json."""
    want = {rel for group in required.values() for rel in group}
    if want != set(artifacts):
        raise LockError(f"verify_data_v2.REQUIRED tidak sama dengan artefak lock: REQUIRED tanpa artefak "
                        f"{sorted(want - set(artifacts))}, artefak di luar REQUIRED {sorted(set(artifacts) - want)}")
    need = {rel: n for group in required.values() for rel, n in group.items()}
    counts = manifest.get("counts", {})
    for (src, sp), rel in SPLIT_FILES.items():
        if need.get(rel) != {src: counts.get(src, {}).get(sp)}:
            raise LockError(f"verify_data_v2.REQUIRED {rel} = {need.get(rel)}, manifest {src}/{sp} = "
                            f"{counts.get(src, {}).get(sp)}")
    pack_need = {src: counts.get(src, {}).get("test") for src in TP.SOURCES}
    if need.get(S2.PACK_REL) != pack_need:
        raise LockError(f"verify_data_v2.REQUIRED {S2.PACK_REL} = {need.get(S2.PACK_REL)}, manifest {pack_need}")


def cross_check(repo_dir: Path, artifacts: dict, manifest: dict, stats: dict, raw_run_sha: str) -> None:
    want = S2.expected_shas(repo_dir / "data" / "audit")
    for src, rel in PROCESSED.items():
        if artifacts[rel]["sha256"] != want[src]:
            raise LockError(f"SHA-256 {rel} tidak cocok dengan statistik DATA-05/06/08")
    for rel, sha in ((RAW_REL, want["raw_d08"]), (RAW_RUN_REL, raw_run_sha)):
        if artifacts[rel]["sha256"] != sha:
            raise LockError(f"SHA-256 {rel} tidak cocok dengan catatan DATA-08 ({sha[:12]}…)")
    if manifest.get("version") != VERSION or stats.get("version") != VERSION:
        raise LockError(f"DATA-09-manifest/stats bukan versi {VERSION}")
    rows = []
    for (src, sp), rel in SPLIT_FILES.items():
        out, a = manifest.get("outputs", {}).get(f"{src}_{sp}", {}), artifacts[rel]
        if a["sha256"] != out.get("sha256") or a["rows"] != out.get("rows"):
            raise LockError(f"{rel}: SHA-256/jumlah tidak cocok dengan DATA-09-manifest.json")
        part = jsonl_rows(repo_dir / rel)
        if any(not isinstance(r, dict) or r.get("split") != sp or r.get("source") != src for r in part):
            raise LockError(f"{rel}: ada baris bukan {src}/{sp}")
        rows += part
    bad = validate_v2.validate_rows(rows, validate_v2.GREETING_SOURCES_D06)
    if bad:
        raise LockError(f"split v2 ditolak validate_v2: {len(bad)} baris (baris gabungan {bad[0][0]}: "
                        f"{', '.join(bad[0][1])})")
    if artifacts[S2.PACK_REL]["sha256"] != manifest.get("heldout", {}).get("sha256"):
        raise LockError(f"{S2.PACK_REL}: SHA-256 tidak cocok dengan DATA-09-manifest.json heldout")
    if artifacts[DOCS["porsi"]]["sha256"] != manifest.get("porsi", {}).get("sha256"):
        raise LockError(f"{DOCS['porsi']}: SHA-256 tidak cocok dengan DATA-09-manifest.json porsi")
    try:
        originals = TP.load_originals(repo_dir / "data" / "splits_v2")
        expected = {src: manifest["counts"][src]["test"] for src in TP.SOURCES}
        errors = TP.pack_errors(TP.read_jsonl(repo_dir / S2.PACK_REL, "paket"), originals, expected)
    except (TP.PackError, KeyError, TypeError) as e:
        raise LockError(f"paket test v2: {e}") from None
    if errors:
        raise LockError(f"paket test v2 tidak lolos validator: {'; '.join(errors[:3])}")
    gates = stats.get("gates")
    if not isinstance(gates, dict) or not gates or not all(v is True for v in gates.values()):
        raise LockError(f"gerbang DATA-09-stats.json belum lulus: {gates}")
    k7, audit = stats.get("k7", {}), stats.get("audit_k1_k6", {})
    if k7.get("train_output_hits") != 0 or audit.get("failed") != [] or \
            stats.get("e3v2_portion", {}).get("k_max_within_caps") is None or \
            not stats.get("e1", {}).get("median_ok"):
        raise LockError("DATA-09-stats.json: K7 train, K1-K6 antarsplit, potongan E3-v2, atau median E1 tidak lulus")


def default_rebuild(repo_dir: Path, **inputs) -> dict[str, str]:
    """Jalankan split_v2 ke direktori sementara dari masukan repo (atau `inputs` untuk tes); {rel baku: sha256}."""
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        out, pack, docs = tmp / "splits_v2", tmp / "test_heldout_v2.jsonl", tmp / "audit"
        S2.run(out_dir=out, pack_path=pack, doc_dir=docs, **inputs)
        shas = {rel: sha256_file(out / Path(rel).name) for rel in SPLIT_FILES.values()}
        shas[S2.PACK_REL] = sha256_file(pack)
        shas.update({rel: sha256_file(docs / Path(rel).name) for rel in DOCS.values()})
    return shas


def check_rebuild(repo_dir: Path, artifacts: dict, rebuild: Callable) -> None:
    try:
        fresh = rebuild(repo_dir)
    except S2.InputError as e:
        raise LockError(f"build ulang split_v2 gagal: {e}") from None
    want = [*SPLIT_FILES.values(), S2.PACK_REL, *DOCS.values()]
    diff = [rel for rel in want if fresh.get(rel) != artifacts[rel]["sha256"]]
    if diff:
        raise LockError(f"build ulang tidak byte-identik: {', '.join(diff)}")


def build_lock(repo_dir: Path, base_commit: str, required: dict, rebuild: Callable,
               raw_run_sha: str = RAW_RUN_SHA) -> dict:
    artifacts = {rel: artifact_entry(repo_dir, rel, group, need is not None)
                 for group, rels in required.items() for rel, need in rels.items()}
    manifest = load_json(repo_dir / DOCS["manifest"])
    stats = load_json(repo_dir / DOCS["stats"])
    check_required(artifacts, manifest, required)
    cross_check(repo_dir, artifacts, manifest, stats, raw_run_sha)
    check_rebuild(repo_dir, artifacts, rebuild)

    scripts = tracked_scripts(repo_dir)
    k7, audit, porsi = stats["k7"], stats["audit_k1_k6"], stats["e3v2_portion"]
    return {
        "version": VERSION, "task": TASK, "locked_on": LOCKED_ON,
        "schema_versions": SCHEMA_VERSIONS,
        "code": {
            "base_commit": base_commit,
            "note": ("base_commit = HEAD saat penguncian; split v2, paket test, dan dokumen DATA-09 dibuat oleh skrip "
                     "pada commit ini dan dibuktikan dengan build ulang byte-identik. Semua skrip dikunci lewat SHA-1 "
                     "blob Git (CRLF dinormalisasi ke LF)."),
            "scripts_git_blob_sha1": {f"data/scripts/{p.name}": git_blob_sha1_lf(p) for p in scripts},
        },
        "sources": {"inputs": manifest.get("inputs"), "raw_d08": {"path": RAW_REL, "sha256": artifacts[RAW_REL]["sha256"]},
                    "raw_d08_run": {"path": RAW_RUN_REL, "sha256": raw_run_sha},
                    "licenses": LICENSES},
        "seeds": {"split_DATA-09": manifest.get("rng")},
        "tokenizer": manifest.get("tokenizer"), "max_seq_len": manifest.get("max_seq_len"),
        "counts": manifest["counts"],
        "artifacts": artifacts,
        # Tepat daftar wajib verify_data_v2.REQUIRED; verify_data_v2 menolak daftar yang kurang atau berlebih.
        "packages": {group: list(rels) for group, rels in required.items()},
        "audit_summary": {
            "gates": stats["gates"],
            "k1_k6_failed": audit.get("failed"),
            "k1_k6_train_dropped": manifest.get("reductions", {}).get("k1_k6_train_dropped"),
            "k7_train_dropped": manifest.get("reductions", {}).get("k7_train_dropped"),
            "k7_heldout_reported": len(k7.get("heldout_hits_reported", [])),
            "e1_median_target_words": stats["e1"]["median_target_words"],
            "e3v2_k_max_within_caps": porsi.get("k_max_within_caps"),
            "token_method": stats.get("token_method"),
        },
        "decisions": manifest.get("decisions"),
        "readiness": ("Lock berarti Siap ditinjau, bukan Selesai. DATA-09 selesai setelah paket di penyimpanan tim "
                      "dengan checksum cocok dan Darel, Yasser, Debby mencatat penerimaan."),
    }


def run(repo_dir: Path = REPO_DIR, lock_rel: str = LOCK_REL, base_commit: str | None = None,
        required: dict | None = None, rebuild: Callable = default_rebuild, raw_run_sha: str = RAW_RUN_SHA) -> int:
    required = required if required is not None else verify_data_v2.REQUIRED
    lock_path = repo_dir / lock_rel
    tmp = None
    try:
        lock = build_lock(repo_dir, base_commit if base_commit is not None else head_commit(repo_dir),
                          required, rebuild, raw_run_sha)
        tmp = atomic.stage_text(lock_path, atomic.dump_json(lock))
        problems = [msg for ok, msg in verify_data_v2.verify(tmp, repo_dir, "all", required) if not ok]
        if problems:
            raise LockError("lock baru tidak lolos verify_data_v2: " + "; ".join(problems[:3]))
        atomic.commit_all([(tmp, lock_path)])
    except (LockError, VerifyError) as e:
        atomic.discard([tmp])
        print(f"GAGAL: {e}. Tidak ada berkas yang diubah.")
        return 1
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        atomic.discard([tmp])
        print(f"GAGAL: {type(e).__name__}: {e}. Tidak ada berkas yang diubah.")
        return 1
    print(json.dumps({"version": lock["version"], "base_commit": lock["code"]["base_commit"],
                      "counts": lock["counts"], "artifacts": len(lock["artifacts"])}, indent=2))
    print(f"BERHASIL: diganti {lock_rel} (sha256 {sha256_file(lock_path)}). Status: Siap ditinjau.")
    return 0


def main(args: list[str]) -> int:
    if args:
        print("pemakaian: lock_data_v2.py (tanpa argumen)")
        return 2
    return run()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
