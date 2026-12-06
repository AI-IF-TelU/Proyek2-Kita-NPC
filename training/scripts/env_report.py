"""Catat lingkungan mesin untuk ML-01: OS, Python, GPU, driver, CUDA, dan versi paket ML.

Pustaka standar saja; torch dibaca bila terpasang. Aman dijalankan di laptop tanpa GPU.

    python -I training/scripts/env_report.py               # cetak JSON
    python -I training/scripts/env_report.py --out env.json
"""
from __future__ import annotations

import hashlib
import json
import platform
import re
import subprocess
import sys
from importlib import metadata
from pathlib import Path

PACKAGES = ("torch", "torchvision", "triton", "triton-windows", "unsloth", "unsloth_zoo", "trl", "transformers",
            "peft", "accelerate", "bitsandbytes", "datasets", "tokenizers", "huggingface_hub", "xformers", "torchao")


def nvidia_smi() -> dict:
    query = "name,driver_version,memory.total,compute_cap"
    try:
        out = subprocess.run(["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader"],
                             capture_output=True, text=True, timeout=30, check=True).stdout
        head = subprocess.run(["nvidia-smi"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError) as e:
        return {"available": False, "reason": f"{type(e).__name__}: {e}"}
    gpus = [dict(zip(query.split(","), (x.strip() for x in line.split(","))))
            for line in out.strip().splitlines() if line.strip()]
    return {"available": True, "gpus": gpus, "driver_cuda_version": driver_cuda(head)}


def driver_cuda(smi_text: str) -> str | None:
    """Versi CUDA driver dari header nvidia-smi: 'CUDA Version: 12.8' (lama) atau 'CUDA UMD Version: 13.4' (baru)."""
    m = re.search(r"CUDA (?:UMD )?Version:\s*(\d+\.\d+)", smi_text)
    return m.group(1) if m else None


def torch_info() -> dict:
    try:
        import torch
    except ImportError:
        return {"available": False}
    info = {"available": True, "version": torch.__version__, "cuda_build": torch.version.cuda,
            "cuda_available": torch.cuda.is_available()}
    if torch.cuda.is_available():
        props = torch.cuda.get_device_properties(0)
        info.update({"device": props.name, "capability": list(torch.cuda.get_device_capability(0)),
                     "vram_total_bytes": props.total_memory, "bf16_supported": torch.cuda.is_bf16_supported(),
                     "cudnn": torch.backends.cudnn.version(), "arch_list": torch.cuda.get_arch_list()})
    return info


def collect() -> dict:
    versions = {}
    for name in PACKAGES:
        try:
            versions[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    smi = nvidia_smi()
    return {"os": platform.platform(), "machine": platform.machine(), "python": sys.version.split()[0],
            "python_executable": sys.executable, "packages": versions, "nvidia_smi": smi,
            "machine_id": machine_id(platform.node(), smi), "torch": torch_info()}


def machine_id(host: str, smi: dict) -> str:
    """Sidik mesin untuk gerbang antartahap: hash host + GPU (nama, driver, VRAM). Hostname tidak disimpan."""
    gpus = [[g.get("name"), g.get("driver_version"), g.get("memory.total")] for g in smi.get("gpus", [])]
    return hashlib.sha256(json.dumps([host, gpus]).encode("utf-8")).hexdigest()[:16]


def main(argv: list[str]) -> int:
    report = json.dumps(collect(), indent=2, ensure_ascii=False)
    if argv[:1] == ["--out"] and len(argv) == 2:
        Path(argv[1]).parent.mkdir(parents=True, exist_ok=True)
        Path(argv[1]).write_text(report + "\n", encoding="utf-8")
    elif argv:
        print("pemakaian: env_report.py [--out <berkas.json>]")
        return 2
    print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
