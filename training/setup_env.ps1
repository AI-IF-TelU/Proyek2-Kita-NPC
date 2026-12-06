<#
.SYNOPSIS
  Siapkan venv ML (training\.venv) di Windows native untuk Unsloth + TRL pada GPU NVIDIA.

.DESCRIPTION
  1. Pilih Python 3.13 (py launcher) atau python di PATH; versi 3.11-3.14 diterima, 3.13 disarankan.
  2. Pilih indeks CUDA PyTorch dari versi CUDA driver (nvidia-smi): >= 13.0 -> cu130, >= 12.8 -> cu128.
     RTX 50 (Blackwell, sm_120) butuh minimal cu128.
  3. Pasang torch + torchvision dari indeks itu, lalu requirements.txt dengan torch dikunci
     (constraint), agar pip tidak mengganti torch CUDA dengan build CPU.
  4. Verifikasi: CUDA tersedia, arsitektur GPU didukung build torch, bitsandbytes dan unsloth dapat diimpor.
  5. Tulis daftar paket persis ke env\lock\windows-<indeks>.txt (di-commit setelah ML-01 lulus).

  Pemasangan persis di mesin lain:  .\setup_env.ps1 -Lock env\lock\windows-cu130.txt

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File training\setup_env.ps1
#>
[CmdletBinding()]
param(
    [string]$Python = "",
    [ValidateSet("", "cu128", "cu129", "cu130")][string]$TorchIndex = "",
    [string]$Lock = ""
)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$Root = $PSScriptRoot
$Venv = Join-Path $Root ".venv"
$VPy = Join-Path $Venv "Scripts\python.exe"

function Invoke-Checked([string]$Exe, [string[]]$ArgList) {
    & $Exe @ArgList
    if ($LASTEXITCODE -ne 0) { throw "Gagal (exit $LASTEXITCODE): $Exe $($ArgList -join ' ')" }
}

# 1. Python dasar
if (-not $Python) {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        $Python = (& py -3.13 -c "import sys; print(sys.executable)" 2>$null)
    }
    if (-not $Python) { $Python = (Get-Command python -ErrorAction Stop).Source }
}
$ver = (& $Python -c "import sys; print('%d.%d' % sys.version_info[:2])").Trim()
if ([version]$ver -lt [version]"3.11" -or [version]$ver -ge [version]"3.15") { throw "Python $ver tidak didukung (butuh 3.11-3.14)" }
if ($ver -ne "3.13") { Write-Warning "Python $ver; versi yang disarankan 3.13 (sama dengan pipeline data). Catat di progres ML-01." }
Write-Host "Python dasar: $Python ($ver)"

# 2. Indeks CUDA PyTorch
if (-not $TorchIndex) {
    $smi = (& nvidia-smi) -join "`n"
    # Driver lama mencetak "CUDA Version: 12.8", driver baru (6xx) "CUDA UMD Version: 13.4".
    if ($LASTEXITCODE -ne 0 -or $smi -notmatch "CUDA (?:UMD )?Version:\s*(\d+)\.(\d+)") { throw "nvidia-smi tidak berjalan atau versi CUDA tidak terbaca; pasang driver NVIDIA terbaru, atau beri -TorchIndex cu128/cu130" }
    $cuda = [version]"$($Matches[1]).$($Matches[2])"
    if ($cuda -ge [version]"13.0") { $TorchIndex = "cu130" }
    elseif ($cuda -ge [version]"12.8") { $TorchIndex = "cu128" }
    else { throw "CUDA driver $cuda terlalu lama untuk RTX 50 (butuh 12.8+); perbarui driver NVIDIA" }
    Write-Host "CUDA driver $cuda -> indeks PyTorch $TorchIndex"
}
$IndexUrl = "https://download.pytorch.org/whl/$TorchIndex"

# 3. venv dan paket
if (-not (Test-Path $VPy)) { Invoke-Checked $Python @("-m", "venv", $Venv) }
Invoke-Checked $VPy @("-m", "pip", "install", "--upgrade", "pip")
if ($Lock) {
    Invoke-Checked $VPy @("-m", "pip", "install", "-r", (Resolve-Path $Lock), "--extra-index-url", $IndexUrl)
} else {
    Invoke-Checked $VPy @("-m", "pip", "install", "torch", "torchvision", "--index-url", $IndexUrl)
    $Constraints = Join-Path $Venv "torch-constraints.txt"
    Invoke-Checked $VPy @("-c", "import sys, torch, torchvision; open(sys.argv[1], 'w', newline='\n').write(f'torch=={torch.__version__}\ntorchvision=={torchvision.__version__}\n')", $Constraints)
    Invoke-Checked $VPy @("-m", "pip", "install", "-r", (Join-Path $Root "requirements.txt"), "-c", $Constraints)
}

# 4. Verifikasi
$check = @'
import torch
assert torch.cuda.is_available(), "torch tidak melihat GPU (build CPU atau driver bermasalah)"
cap = "sm_%d%d" % torch.cuda.get_device_capability(0)
assert cap in torch.cuda.get_arch_list(), f"build torch tidak mendukung {cap}: {torch.cuda.get_arch_list()}"
x = torch.randn(64, 64, device="cuda"); assert torch.isfinite(x @ x).all()
import bitsandbytes, unsloth, trl, peft
print(f"OK torch {torch.__version__} cuda {torch.version.cuda} {torch.cuda.get_device_name(0)} {cap}; "
      f"unsloth {unsloth.__version__} trl {trl.__version__} peft {peft.__version__} bnb {bitsandbytes.__version__}")
'@
Invoke-Checked $VPy @("-c", $check)
Invoke-Checked $VPy @("-I", (Join-Path $Root "scripts\env_report.py"), "--out", (Join-Path $Venv "env_setup.json")) | Out-Null

# 5. Kunci versi persis
if (-not $Lock) {
    $LockOut = Join-Path $Root "env\lock\windows-$TorchIndex.txt"
    New-Item -ItemType Directory -Force (Split-Path $LockOut) | Out-Null
    Invoke-Checked $VPy @("-c", "import subprocess, sys; out = subprocess.run([sys.executable, '-m', 'pip', 'freeze', '--exclude-editable'], capture_output=True, text=True, check=True).stdout; open(sys.argv[1], 'w', newline='\n').write(out)", $LockOut)
    Write-Host "Daftar paket persis: $LockOut (commit setelah ML-01 lulus)"
}
Write-Host "Selesai. Jalankan smoke run: powershell -ExecutionPolicy Bypass -File training\run_ml01.ps1"
