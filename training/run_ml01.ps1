<#
.SYNOPSIS
  ML-01 sekali jalan: catat lingkungan, dua smoke run QLoRA dengan seed sama, lalu bandingkan.

.DESCRIPTION
  Hasil di training\runs\<RunId>\ (diabaikan Git): env.json, a\ dan b\ (report.json, summary.md,
  adapter\), serta compare.json. Argumen tambahan diteruskan ke smoke_qlora.py, misalnya untuk
  konfigurasi lebih ringan bila OOM:  .\run_ml01.ps1 --batch-size 1 --grad-accum 4

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File training\run_ml01.ps1
#>
param(
    [string]$Config = "",
    [string]$RunId = "",
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$SmokeArgs = @()
)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$VPy = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $VPy)) { throw "venv belum ada; jalankan training\setup_env.ps1 dulu" }
if (-not $Config) { $Config = Join-Path $Root "configs\ml01_smoke.json" }
if (-not $RunId) { $RunId = "ml01-" + (Get-Date -Format "yyyyMMdd-HHmmss") }
$RunDir = Join-Path $Root "runs\$RunId"
$env:PYTHONUTF8 = "1"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"
Set-Location $Root  # cache kompilasi Unsloth ditulis ke folder kerja; training\ mengabaikannya

& $VPy -X utf8 -I (Join-Path $Root "scripts\env_report.py") --out (Join-Path $RunDir "env.json") | Out-Null
foreach ($n in "a", "b") {
    Write-Host "== smoke run $n"
    & $VPy -X utf8 -I (Join-Path $Root "scripts\smoke_qlora.py") --config $Config --out (Join-Path $RunDir $n) @SmokeArgs
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Smoke run $n gagal (exit $LASTEXITCODE). Lihat $RunDir\$n\report.json"
        exit $LASTEXITCODE
    }
}
& $VPy -X utf8 -I (Join-Path $Root "scripts\compare_runs.py") (Join-Path $RunDir "a") (Join-Path $RunDir "b")
exit $LASTEXITCODE
