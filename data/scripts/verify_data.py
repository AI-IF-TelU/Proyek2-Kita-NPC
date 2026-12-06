"""DATA-04: verifikasi artefak data terhadap file lock (data-v1.0), untuk Darel dan Yasser.

Menghitung ulang SHA-256, jumlah baris, dan jumlah per sumber setiap artefak di lingkup yang
dipilih, serta SHA-1 blob Git semua skrip data/scripts/*.py, lalu membandingkannya dengan lock.
Hanya memakai pustaka standar Python.

    python -I data/scripts/verify_data.py                   # semua artefak
    python -I data/scripts/verify_data.py --scope darel     # train/valid + berkas audit
    python -I data/scripts/verify_data.py --scope yasser    # test + paket test + berkas audit
    python -I data/scripts/verify_data.py --lock <berkas>   # lock lain (default data/audit/data-v1.0.lock.json)
Kode keluar 0 jika semua cocok, 1 jika ada yang tidak cocok atau lock tidak sah.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[2]
DEFAULT_LOCK = REPO_DIR / "data" / "audit" / "data-v1.0.lock.json"
SCOPES = {"darel": ("darel", "shared_audit"), "yasser": ("yasser", "shared_audit"),
          "all": ("darel", "yasser", "shared_audit", "regenerate_only")}
HINT = "buat ulang dengan langkah di data/audit/DATA-04-serah-terima.md"


class VerifyError(Exception):
    """Lock tidak dapat dibaca atau tidak sah."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1_lf(path: Path) -> str:
    """SHA-1 blob Git dari isi dengan CRLF dinormalisasi ke LF (= `git hash-object` dengan autocrlf)."""
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def load_lock(path: Path) -> dict:
    try:
        lock = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise VerifyError(f"lock {path} tidak ada") from None
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise VerifyError(f"lock {path} bukan JSON yang sah: {e}") from None
    try:
        ok = (isinstance(lock["version"], str) and isinstance(lock["artifacts"], dict)
              and isinstance(lock["counts"], dict) and isinstance(lock["code"]["scripts_git_blob_sha1"], dict)
              and all(isinstance(lock["packages"][k], list) for k in SCOPES["all"]))
    except (KeyError, TypeError):
        ok = False
    if not ok:
        raise VerifyError(f"lock {path} tidak memuat version/artifacts/counts/packages/code yang sah")
    return lock


def count_rows(path: Path) -> tuple[int, dict[str, int]] | None:
    """Jumlah baris dan jumlah per `source`; None jika ada baris yang bukan JSON."""
    n, by_source = 0, {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                return None
            n += 1
            src = row.get("source") if isinstance(row, dict) else None
            if isinstance(src, str):
                by_source[src] = by_source.get(src, 0) + 1
    return n, by_source


def split_of(rel: str) -> tuple[str, str] | None:
    """('npc_v2', 'train') untuk data/splits/npc_v2_train.jsonl."""
    if not rel.startswith("data/splits/"):
        return None
    src, _, sp = Path(rel).stem.rpartition("_")
    return src, sp


def check_artifact(repo_dir: Path, rel: str, entry, counts: dict) -> list[tuple[bool, str]]:
    if not isinstance(entry, dict) or not isinstance(entry.get("sha256"), str):
        return [(False, f"LOCK TIDAK SAH {rel}: entri artefak tanpa sha256")]
    path = repo_dir / rel
    if not path.is_file():
        return [(False, f"HILANG {rel}: {HINT}")]
    sha = sha256_file(path)
    if sha != entry["sha256"]:
        return [(False, f"SHA-256 TIDAK COCOK {rel}: dihitung {sha}, lock {entry['sha256']}")]
    results = [(True, f"cocok {rel} sha256 {sha[:12]}…")]
    if "rows" in entry:
        counted = count_rows(path)
        if counted is None:
            return [(False, f"JSONL RUSAK {rel}: ada baris yang bukan JSON")]
        n, by_source = counted
        if n != entry["rows"] or by_source != {k: v for k, v in entry.get("rows_by_source", {}).items() if v}:
            results.append((False, f"JUMLAH TIDAK COCOK {rel}: dihitung {n} {by_source}, "
                                   f"lock {entry['rows']} {entry.get('rows_by_source')}"))
        sp = split_of(rel)
        if sp and counts.get(sp[0], {}).get(sp[1]) != n:
            results.append((False, f"JUMLAH TIDAK COCOK {rel}: {n} baris, counts lock "
                                   f"{sp[0]}/{sp[1]} = {counts.get(sp[0], {}).get(sp[1])}"))
        if len(results) == 1:
            results.append((True, f"cocok {rel} {n} baris {by_source}"))
    return results


def verify(lock_path: Path, repo_dir: Path = REPO_DIR, scope: str = "all") -> list[tuple[bool, str]]:
    lock = load_lock(lock_path)
    rels: list[str] = []
    for key in SCOPES[scope]:
        rels += [r for r in lock["packages"][key] if r not in rels]
    results = []
    for rel in rels:
        if rel not in lock["artifacts"]:
            results.append((False, f"LOCK TIDAK SAH {rel}: tercantum di packages tetapi tidak di artifacts"))
            continue
        results += check_artifact(repo_dir, rel, lock["artifacts"][rel], lock["counts"])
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
        print("pemakaian: verify_data.py [--scope darel|yasser|all] [--lock <berkas>]")
        return 2
    try:
        version = load_lock(lock_path)["version"]
        results = verify(lock_path, REPO_DIR, scope)
    except VerifyError as e:
        print(f"GAGAL: {e}")
        return 1
    except Exception as e:  # noqa: BLE001 - pesan jelas, bukan traceback
        print(f"GAGAL: {type(e).__name__}: {e}")
        return 1
    bad = [msg for ok, msg in results if not ok]
    print(f"lock {lock_path.name} versi {version}, lingkup {scope}: {len(results) - len(bad)} cocok, "
          f"{len(bad)} tidak cocok")
    for ok, msg in results:
        if ok:
            print(f"  {msg}")
    for msg in bad:
        print(f"  {msg}")
    print(f"{'GAGAL' if bad else 'LULUS'}: versi {version} lingkup {scope}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
