"""DATA-09: verifikasi artefak `data-v2.0` terhadap data/audit/data-v2.0.lock.json, untuk Darel, Yasser, dan Debby.

Pola sama dengan verify_data.py (data-v1.0, review Darel PR #5): daftar berkas wajib per lingkup beserta jumlah per
sumber ditulis tetap di REQUIRED (skrip ini), bukan diambil dari lock. Lock harus memuat tepat daftar itu; daftar
yang kurang, berlebih, duplikat, atau rusak, serta berkas yang hilang, menghasilkan exit 1. Untuk setiap berkas
wajib, SHA-256, jumlah baris, dan jumlah per sumber dihitung ulang. SHA-1 blob Git skrip data/scripts/*.py yang
dicatat lock juga dicek. Hanya pustaka standar Python.

    python -I data/scripts/verify_data_v2.py --scope e1       # train/valid NPC (E1) + audit bersama
    python -I data/scripts/verify_data_v2.py --scope e3v2     # E1 + LIGHT + sintetis + peringkat/porsi
    python -I data/scripts/verify_data_v2.py --scope yasser   # split test v2 + paket test-pack/2
    python -I data/scripts/verify_data_v2.py --scope debby    # kartu contoh + card_v2.py + validate_v2.py
    python -I data/scripts/verify_data_v2.py                  # semua (termasuk masukan untuk membangun ulang)
Kode keluar 0 jika semua cocok, 1 jika ada yang tidak cocok atau lock tidak sah, 2 jika argumen salah.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_data import VerifyError, count_rows, git_blob_sha1_lf, sha256_file  # noqa: E402

REPO_DIR = Path(__file__).resolve().parents[2]
DEFAULT_LOCK = REPO_DIR / "data" / "audit" / "data-v2.0.lock.json"
VERSION = "data-v2.0"
GROUPS = ("e1", "e3v2", "yasser", "debby", "shared_audit", "regenerate_only")
SCOPES = {"e1": ("e1", "shared_audit"), "e3v2": ("e1", "e3v2", "shared_audit"),
          "yasser": ("yasser", "shared_audit"), "debby": ("debby",), "all": GROUPS}
SPLITS_PREFIX = "data/splits_v2/"
# Berkas wajib per grup paket data-v2.0: {path: {sumber: jumlah baris}}, atau None untuk berkas non-JSONL/teks.
REQUIRED = {
    "e1": {
        "data/splits_v2/npc_v2_train.jsonl": {"npc_v2": 1318},
        "data/splits_v2/npc_v2_valid.jsonl": {"npc_v2": 169},
    },
    "e3v2": {
        "data/splits_v2/light_train.jsonl": {"light": 2421},
        "data/splits_v2/light_valid.jsonl": {"light": 169},
        "data/splits_v2/synthetic_train.jsonl": {"synthetic": 387},
        "data/audit/DATA-06-peringkat.csv": None,
        "data/audit/DATA-09-porsi.csv": None,
    },
    "yasser": {
        "data/splits_v2/npc_v2_test.jsonl": {"npc_v2": 169},
        "data/splits_v2/light_test.jsonl": {"light": 169},
        "data/packages/v2/test_heldout_v2.jsonl": {"npc_v2": 169, "light": 169},
    },
    "debby": {
        "data/audit/DATA-05-kartu-contoh.json": None,
        "data/scripts/card_v2.py": None,
        "data/scripts/validate_v2.py": None,
    },
    "shared_audit": {
        "data/audit/DATA-09-manifest.json": None,
        "data/audit/DATA-09-stats.json": None,
        "data/audit/DATA-03-manifest.json": None,
        "data/audit/DATA-05-stats.json": None,
        "data/audit/DATA-06-stats.json": None,
        "data/audit/DATA-08-stats.json": None,
    },
    "regenerate_only": {
        "data/processed_v2/npc_v2.jsonl": {"npc_v2": 1659},
        "data/processed_v2/light_d06.jsonl": {"light": 2760},
        "data/processed_v2/synthetic_d08.jsonl": {"synthetic": 387},
        "data/synth_raw/DATA-08-raw.jsonl": None,
        "data/synth_raw/DATA-08-raw-run.json": None,
    },
}
HINT = "ambil dari penyimpanan tim atau buat ulang dengan langkah di data/audit/DATA-09-kunci-v2.md"


def load_lock(path: Path) -> dict:
    try:
        lock = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise VerifyError(f"lock {path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise VerifyError(f"lock {path} bukan JSON yang sah: {e}") from None
    try:
        ok = (lock["version"] == VERSION and isinstance(lock["artifacts"], dict) and isinstance(lock["counts"], dict)
              and isinstance(lock["code"]["scripts_git_blob_sha1"], dict)
              and all(isinstance(lock["packages"][k], list) and all(isinstance(r, str) for r in lock["packages"][k])
                      for k in GROUPS))
    except (KeyError, TypeError):
        ok = False
    if not ok:
        raise VerifyError(f"lock {path} bukan lock {VERSION} dengan version/artifacts/counts/packages/code yang sah")
    return lock


def split_of(rel: str) -> tuple[str, str] | None:
    """('npc_v2', 'train') untuk data/splits_v2/npc_v2_train.jsonl."""
    if not rel.startswith(SPLITS_PREFIX):
        return None
    src, _, sp = Path(rel).stem.rpartition("_")
    return src, sp


def check_artifact(repo_dir: Path, rel: str, entry, counts: dict, need: dict | None) -> list[tuple[bool, str]]:
    if not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str):
        return [(False, f"LOCK TIDAK SAH {rel}: entri artefak tanpa sha256")]
    if need is not None and not isinstance(entry.get("rows"), int):
        return [(False, f"LOCK TIDAK SAH {rel}: entri artefak tanpa jumlah baris")]
    path = repo_dir / rel
    if not path.is_file():
        return [(False, f"HILANG {rel}: {HINT}")]
    sha = sha256_file(path)
    if sha != entry["sha256"]:
        return [(False, f"SHA-256 TIDAK COCOK {rel}: dihitung {sha}, lock {entry['sha256']}")]
    results = [(True, f"cocok {rel} sha256 {sha[:12]}…")]
    if need is not None:
        counted = count_rows(path)
        if counted is None:
            return [(False, f"JSONL RUSAK {rel}: ada baris yang bukan JSON")]
        n, by_source = counted
        if n != entry["rows"] or by_source != {k: v for k, v in entry.get("rows_by_source", {}).items() if v}:
            results.append((False, f"JUMLAH TIDAK COCOK {rel}: dihitung {n} {by_source}, "
                                   f"lock {entry['rows']} {entry.get('rows_by_source')}"))
        sp = split_of(rel)
        if sp and counts.get(sp[0], {}).get(sp[1]) != n:
            results.append((False, f"JUMLAH TIDAK COCOK {rel}: {n} baris, counts lock {sp[0]}/{sp[1]} = "
                                   f"{counts.get(sp[0], {}).get(sp[1])}"))
        if by_source != need:
            results.append((False, f"JUMLAH WAJIB TIDAK COCOK {rel}: dihitung {by_source}, wajib {need}"))
        if len(results) == 1:
            results.append((True, f"cocok {rel} {n} baris {by_source}"))
    return results


def verify(lock_path: Path, repo_dir: Path = REPO_DIR, scope: str = "all",
           required: dict = REQUIRED) -> list[tuple[bool, str]]:
    lock = load_lock(lock_path)
    results = []
    for group in SCOPES[scope]:
        need_group, listed = required[group], lock["packages"][group]
        missing = sorted(set(need_group) - set(listed))
        extra = sorted(set(listed) - set(need_group))
        dup = sorted({r for r in listed if listed.count(r) > 1})
        if missing or extra or dup:
            results.append((False, f"DAFTAR LOCK TIDAK SESUAI packages.{group}: kurang {missing}, "
                                   f"berlebih {extra}, duplikat {dup}"))
        for rel, need in need_group.items():  # yang diperiksa selalu daftar wajib, bukan daftar di lock
            if rel not in lock["artifacts"]:
                results.append((False, f"LOCK TIDAK LENGKAP {rel}: berkas wajib tidak ada di artifacts"))
            else:
                results += check_artifact(repo_dir, rel, lock["artifacts"][rel], lock["counts"], need)
    if scope == "all":
        want, have = {r for g in required.values() for r in g}, set(lock["artifacts"])
        if have != want:
            results.append((False, f"ARTIFACTS LOCK TIDAK SESUAI: berlebih {sorted(have - want)}, "
                                   f"kurang {sorted(want - have)}"))
    for rel, blob in sorted(lock["code"]["scripts_git_blob_sha1"].items()):
        path = repo_dir / rel
        if not path.is_file():
            results.append((False, f"SKRIP HILANG {rel}"))
        elif git_blob_sha1_lf(path) != blob:
            results.append((False, f"SKRIP BERBEDA {rel}: blob {git_blob_sha1_lf(path)}, lock {blob}. "
                                   "Pakai commit kode yang sesuai lock atau minta versi data baru ke Dianne"))
        else:
            results.append((True, f"cocok {rel} blob {blob[:12]}…"))
    return results


def main(args: list[str]) -> int:
    scope, lock_path = "all", DEFAULT_LOCK
    try:
        while args:
            flag, value, args = args[0], args[1], args[2:]
            if flag == "--scope" and value in SCOPES:
                scope = value
            elif flag == "--lock":
                lock_path = Path(value)
            else:
                raise IndexError
    except IndexError:
        print(f"pemakaian: verify_data_v2.py [--scope {'|'.join(SCOPES)}] [--lock <berkas>]")
        return 2
    try:
        results = verify(lock_path, REPO_DIR, scope)
    except VerifyError as e:
        print(f"GAGAL: {e}")
        return 1
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        print(f"GAGAL: {type(e).__name__}: {e}")
        return 1
    bad = [msg for ok, msg in results if not ok]
    print(f"lock {lock_path.name} versi {VERSION}, lingkup {scope}: {len(results) - len(bad)} cocok, "
          f"{len(bad)} tidak cocok")
    for ok, msg in results:
        if ok:
            print(f"  {msg}")
    for msg in bad:
        print(f"  {msg}")
    print(f"{'GAGAL' if bad else 'LULUS'}: versi {VERSION} lingkup {scope}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
