"""DATA-04: kunci versi data (data-v1.0) dalam satu file lock.

Dijalankan sekali oleh Dianne setelah split DATA-03 dan paket test terbentuk. Penerima tidak
membuat ulang lock; mereka memakai verify_data.py.

Lock mencatat versi, commit kode, revisi sumber HF, seed, revisi tokenizer, jumlah per sumber
dan split, SHA-256 semua artefak (processed, splits, paket test, dan berkas audit yang
di-commit), versi skema, pembagian paket Darel/Yasser, lisensi, dan ringkasan audit.

Sebelum menulis, skrip memeriksa silang:
  - SHA processed = DATA-02-stats.json, SHA dan jumlah split = DATA-03-manifest.json = target;
  - keenam split lolos validate.py --final bersama-sama;
  - paket test lolos validator test_pack.py;
  - skrip pembangkit dan berkas audit sama dengan HEAD (commit kode = HEAD).
Lock ditulis atomik, lalu diverifikasi ulang dengan verify_data.py sebelum mengganti lock lama.

    data/.venv/Scripts/python -I data/scripts/lock_data.py
Kode keluar 1 tanpa traceback jika ada yang tidak cocok; lock lama tidak berubah.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import atomic  # noqa: E402
import split as S  # noqa: E402
import test_pack as T  # noqa: E402
from audit_sources import SAMPLE_SEED, SOURCES as HF_SOURCES, sha256_file  # noqa: E402
from validate import final_split_errors, validate_rows  # noqa: E402
import verify_data  # noqa: E402  (REQUIRED dibaca saat dipanggil: satu sumber daftar wajib)
from verify_data import VerifyError, git_blob_sha1_lf, verify  # noqa: E402

VERSION = "data-v1.0"
LOCKED_ON = "2026-12-06"
REPO_DIR = Path(__file__).resolve().parents[2]
LOCK_REL = f"data/audit/{VERSION}.lock.json"
SCHEMA_VERSIONS = {"splits_and_processed": "dialog-jsonl/1", "test_pack": T.SCHEMA_VERSION}
# Skrip yang menghasilkan processed/splits/paket test; harus sama dengan HEAD saat penguncian.
GENERATORS = ["data/scripts/audit_sources.py", "data/scripts/normalize.py", "data/scripts/split.py",
              "data/scripts/validate.py", "data/scripts/atomic.py"]
AUDIT_FILES = ["data/audit/source_inventory.json", "data/audit/DATA-02-stats.json",
               "data/audit/DATA-03-manifest.json", "data/audit/DATA-03-stats.json"]
PROCESSED = {src: f"data/processed/{src}.jsonl" for src in S.SOURCES}
SPLIT_FILES = {(src, sp): f"data/splits/{src}_{sp}.jsonl" for src in S.SOURCES for sp in S.SPLITS}
TEST_PACK = "data/packages/test_heldout.jsonl"
LICENSES = {
    "npc_v2": "Apache-2.0 (card HF). Isi dihasilkan Gemini 2.0 Flash menurut card; ketentuan keluaran Gemini "
              "dicatat sebagai pertimbangan (DATA-01).",
    "light": "Lisensi data tidak dinyatakan di mirror dap-exp maupun sumber resmi. Hanya dipakai dan diolah "
             "lokal, tidak didistribusikan dan tidak di-commit (keputusan Darel, 2026-12-06). Wajib sitasi "
             "Urbanek et al. 2019, arXiv:1903.03094.",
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


def artifact_entry(repo_dir: Path, rel: str, group: str) -> dict:
    path = repo_dir / rel
    if not path.exists():
        raise LockError(f"{rel} tidak ada")
    entry = {"group": group, "sha256": sha256_file(path), "bytes": path.stat().st_size}
    if rel.endswith(".jsonl"):
        rows = jsonl_rows(path)
        entry["rows"] = len(rows)
        entry["rows_by_source"] = {src: sum(1 for r in rows if isinstance(r, dict) and r.get("source") == src)
                                   for src in S.SOURCES}
    return entry


def git(repo_dir: Path, *args: str) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", *args], cwd=repo_dir, capture_output=True, text=True)
    except OSError as e:
        raise LockError(f"git tidak dapat dijalankan: {e}") from None


def head_commit(repo_dir: Path) -> str:
    """HEAD saat penguncian. Skrip pembangkit dan berkas audit harus sama dengan HEAD."""
    head = git(repo_dir, "rev-parse", "HEAD")
    if head.returncode:
        raise LockError(f"git rev-parse HEAD gagal: {head.stderr.strip()}")
    diff = git(repo_dir, "diff", "--name-only", "HEAD", "--", *GENERATORS, *AUDIT_FILES)
    if diff.returncode or diff.stdout.strip():
        raise LockError("skrip pembangkit atau berkas audit berbeda dari HEAD: "
                        + (diff.stdout.strip().replace("\n", ", ") or diff.stderr.strip()))
    return head.stdout.strip()


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise LockError(f"{path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise LockError(f"{path} bukan JSON yang sah: {e}") from None


def check_required(artifacts: dict, targets: dict) -> None:
    """Daftar wajib di verify_data.REQUIRED harus sama dengan artefak lock dan target split."""
    required = verify_data.REQUIRED
    want = {rel for group in required.values() for rel in group}
    if want != set(artifacts):
        raise LockError(f"verify_data.REQUIRED tidak sama dengan artefak lock: REQUIRED tanpa artefak "
                        f"{sorted(want - set(artifacts))}, artefak di luar REQUIRED {sorted(set(artifacts) - want)}")
    for (src, sp), rel in SPLIT_FILES.items():
        group = "yasser" if sp == "test" else "darel"
        if required[group].get(rel) != {src: targets[src][sp]}:
            raise LockError(f"verify_data.REQUIRED[{group}][{rel}] = {required[group].get(rel)}, "
                            f"target {src}/{sp} = {targets[src][sp]}")


def cross_check(repo_dir: Path, artifacts: dict, data02: dict, manifest: dict, targets: dict) -> None:
    for src, rel in PROCESSED.items():
        expected = data02.get(src, {}).get("output", {}).get("sha256")
        if artifacts[rel]["sha256"] != expected:
            raise LockError(f"SHA-256 {rel} tidak cocok dengan DATA-02-stats.json")
    split_rows = []
    for (src, sp), rel in SPLIT_FILES.items():
        out = manifest.get("outputs", {}).get(f"{src}_{sp}", {})
        target = targets[src][sp]
        actual = manifest.get("counts", {}).get(src, {}).get(sp, {}).get("actual")
        a = artifacts[rel]
        if a["sha256"] != out.get("sha256") or a["rows"] != out.get("rows"):
            raise LockError(f"{rel}: SHA-256/jumlah tidak cocok dengan DATA-03-manifest.json")
        if not a["rows"] == actual == target or a["rows_by_source"][src] != target:
            raise LockError(f"{rel}: {a['rows']} baris, manifest {actual}, target {target}")
        rows = jsonl_rows(repo_dir / rel)
        bad = final_split_errors(rows, sp)
        if bad:
            raise LockError(f"{rel}: {len(bad)} baris ber-split salah")
        split_rows += rows
    bad = validate_rows(split_rows)
    if bad:
        raise LockError(f"split ditolak validator: {len(bad)} baris (baris gabungan {bad[0][0]}: {', '.join(bad[0][1])})")
    try:
        expect = T.manifest_expectations(manifest)
        originals = T.load_test_rows(repo_dir / "data" / "splits", expect)
        errors = T.pack_errors(T.read_pack(repo_dir / TEST_PACK), originals, expect)
    except T.PackError as e:
        raise LockError(f"paket test: {e}") from None
    if errors:
        raise LockError(f"paket test tidak lolos validator: {'; '.join(errors[:3])}")


def build_lock(repo_dir: Path, base_commit: str, targets: dict = S.TARGETS) -> dict:
    manifest = load_json(repo_dir / "data/audit/DATA-03-manifest.json")
    data02 = load_json(repo_dir / "data/audit/DATA-02-stats.json")
    stats = load_json(repo_dir / "data/audit/DATA-03-stats.json")
    artifacts = {}
    for rel in PROCESSED.values():
        artifacts[rel] = artifact_entry(repo_dir, rel, "processed")
    for (_, sp), rel in SPLIT_FILES.items():
        artifacts[rel] = artifact_entry(repo_dir, rel, f"splits_{sp}")
    artifacts[TEST_PACK] = artifact_entry(repo_dir, TEST_PACK, "test_pack")
    for rel in AUDIT_FILES:
        artifacts[rel] = artifact_entry(repo_dir, rel, "audit")
    check_required(artifacts, targets)
    cross_check(repo_dir, artifacts, data02, manifest, targets)

    scripts = sorted((repo_dir / "data" / "scripts").glob("*.py"))
    audit = stats.get("audit", {})
    return {
        "version": VERSION, "task": "DATA-04", "locked_on": LOCKED_ON,
        "schema_versions": SCHEMA_VERSIONS,
        "code": {
            "base_commit": base_commit,
            "note": ("base_commit = HEAD saat penguncian; processed dan splits dibuat oleh skrip pada commit ini. "
                     "Skrip DATA-04 yang baru ikut di-commit setelah lock dibuat, sehingga semua skrip dikunci "
                     "lewat SHA-1 blob Git (CRLF dinormalisasi ke LF)."),
            "scripts_git_blob_sha1": {f"data/scripts/{p.name}": git_blob_sha1_lf(p) for p in scripts},
        },
        "sources": {
            "npc_v2": {"repo": HF_SOURCES["npc_dialogue_v2"]["repo_id"],
                       "revision": HF_SOURCES["npc_dialogue_v2"]["revision"], "license": LICENSES["npc_v2"]},
            "light": {"repo": HF_SOURCES["light_dap_exp"]["repo_id"],
                      "revision": HF_SOURCES["light_dap_exp"]["revision"], "license": LICENSES["light"]},
        },
        "seeds": {"samples_DATA-01": SAMPLE_SEED, "split_DATA-03": manifest.get("seed")},
        "tokenizer": {k: manifest.get("tokenizer", {}).get(k) for k in
                      ("repo", "revision", "tokenizer_json_sha256", "tokenizer_config_json_sha256")},
        "counts": {src: {sp: artifacts[SPLIT_FILES[(src, sp)]]["rows"] for sp in S.SPLITS} for src in S.SOURCES},
        "artifacts": artifacts,
        # Tepat daftar wajib verify_data.REQUIRED; verify_data menolak daftar yang kurang atau berlebih.
        "packages": {group: list(rels) for group, rels in verify_data.REQUIRED.items()},
        "audit_summary": {
            "method": audit.get("method"),
            "checks": audit.get("checks"),
            "failed": audit.get("failed"),
            "within_split_near_pairs_reported": audit.get("reported_only", {}).get(
                "K5_dialog_near_pairs_within_split_ids"),
            "opening_only_counts": {src: {sp: len(ids) for sp, ids in by_sp.items()}
                                    for src, by_sp in manifest.get("opening_only_ids", {}).items()},
            "test_pack_leak_rule": (f"reference bocor jika sama persis (strip) dengan salah satu pesan, atau "
                                    f">= {T.LEAK_MIN_WORDS} kata dan muncul sebagai substring; 0 bocor"),
        },
    }


def run(repo_dir: Path = REPO_DIR, lock_rel: str = LOCK_REL, base_commit: str | None = None,
        targets: dict = S.TARGETS) -> int:
    lock_path = repo_dir / lock_rel
    tmp = None
    try:
        lock = build_lock(repo_dir, base_commit if base_commit is not None else head_commit(repo_dir), targets)
        tmp = atomic.stage_text(lock_path, atomic.dump_json(lock))
        problems = [msg for ok, msg in verify(tmp, repo_dir, "all") if not ok]
        if problems:
            raise LockError("lock baru tidak lolos verify_data: " + "; ".join(problems[:3]))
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
    print(f"BERHASIL: diganti {lock_rel} (sha256 {sha256_file(lock_path)})")
    return 0


def main(args: list[str]) -> int:
    if args:
        print("pemakaian: lock_data.py (tanpa argumen)")
        return 2
    return run()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
