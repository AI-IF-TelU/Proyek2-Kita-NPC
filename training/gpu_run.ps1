<#
.SYNOPSIS
  ML-01 lengkap di PC GPU dalam satu perintah: setup, penerimaan data, smoke run, progres, commit, push.

.DESCRIPTION
  1. Lingkungan ML: jalankan setup_env.ps1 bila training\.venv belum ada.
  2. Data (DATA-04): clone bersih repo ini pada commit rilis ke folder saudara
     ..\kita-npc-data-v1.0 (bila belum ada), buat venv data, buat ulang data, lalu
     receive_data.py menulis training\runs\data_receipt.json. Langkah ini dilewati dengan -SkipData.
  3. run_ml01.ps1: dua smoke run dengan seed sama, lalu perbandingan.
  4. report_ml01.py: tulis hasil ke docs\progres\darel.md (baris ML-01 dan riwayat).
  5. -Commit: commit training\env\lock\ dan progres dengan identitas Git Darel. -Push: push branch.
  Langkah 4-5 tetap berjalan bila smoke run gagal, sehingga status Terhambat dan penyebabnya tercatat.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File training\gpu_ml01.ps1 -Commit -Push
#>
param(
    [switch]$Commit,
    [switch]$Push,
    [switch]$SkipData,
    [string]$DataClone = "",
    [string]$ReleaseCommit = "285f0e8b5118cc5d7f23c8afe6f0bc5cf6b2124a",
    [Parameter(ValueFromRemainingArguments = $true)][string[]]$SmokeArgs = @()
)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$Root = $PSScriptRoot
$Repo = Split-Path $Root
$VPy = Join-Path $Root ".venv\Scripts\python.exe"
$RunId = "ml01-" + (Get-Date -Format "yyyyMMdd-HHmmss")
$Receipt = Join-Path $Root "runs\data_receipt.json"

function Invoke-Checked([string]$Exe, [string[]]$ArgList) {
    & $Exe @ArgList
    if ($LASTEXITCODE -ne 0) { throw "Gagal (exit $LASTEXITCODE): $Exe $($ArgList -join ' ')" }
}

# 0. Identitas Git diperiksa di awal agar commit di akhir tidak gagal setelah run panjang.
if ($Commit) {
    $name = (git -C $Repo config user.name)
    if ($name -notmatch "^(darel|dar\.)$") { throw "Identitas Git '$name' bukan Darel; set user.name/email Darel di repo ini dulu" }
    if ((git -C $Repo branch --show-current) -ne "darel/ml-01-gpu") { throw "Commit hanya di branch darel/ml-01-gpu" }
}

# 1. Lingkungan ML
if (-not (Test-Path $VPy)) { & (Join-Path $Root "setup_env.ps1") }

# 2. Data DATA-04
if (-not $SkipData) {
    if (-not $DataClone) { $DataClone = Join-Path (Split-Path $Repo) "kita-npc-data-v1.0" }
    if (-not (Test-Path $DataClone)) {
        Invoke-Checked git @("clone", "--quiet", (git -C $Repo remote get-url origin), $DataClone)
        Invoke-Checked git @("-C", $DataClone, "checkout", "--quiet", "--detach", $ReleaseCommit)
    }
    $DPy = Join-Path $DataClone "data\.venv\Scripts\python.exe"
    if (-not (Test-Path $DPy)) {
        Invoke-Checked $VPy @("-m", "venv", (Join-Path $DataClone "data\.venv"))
        Invoke-Checked $DPy @("-m", "pip", "install", "--quiet", "-r", (Join-Path $DataClone "data\requirements-audit.txt"))
    }
    $regen = if (Test-Path (Join-Path $DataClone "data\splits\light_train.jsonl")) { @() } else { @("--regenerate") }
    & $DPy -I (Join-Path $Root "scripts\receive_data.py") --clone $DataClone --python $DPy --out $Receipt @regen
    if ($LASTEXITCODE -ne 0) { Write-Warning "Penerimaan data-v1.0 GAGAL; lihat $Receipt. Smoke run tetap dijalankan (fixture sintetis)." }
}

# 3. Smoke run
& (Join-Path $Root "run_ml01.ps1") -RunId $RunId @SmokeArgs
$smokeCode = $LASTEXITCODE

# 4. Progres
$Lock = Get-ChildItem (Join-Path $Root "env\lock") -Filter "windows-*.txt" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
$reportArgs = @("-I", (Join-Path $Root "scripts\report_ml01.py"), "--run", (Join-Path $Root "runs\$RunId"))
if (-not $SkipData) { $reportArgs += @("--receipt", $Receipt) }
if ($Lock) { $reportArgs += @("--lock", "training/env/lock/$($Lock.Name)") }
& $VPy @reportArgs
$ok = ($LASTEXITCODE -eq 0) -and ($smokeCode -eq 0)

# 5. Commit dan push
if ($Commit) {
    if ($Lock) {
        Invoke-Checked git @("-C", $Repo, "add", "training/env/lock/$($Lock.Name)")
        git -C $Repo diff --cached --quiet
        if ($LASTEXITCODE -ne 0) { Invoke-Checked git @("-C", $Repo, "commit", "-q", "-m", "build(ml): kunci versi paket lingkungan GPU Windows (ML-01)") }
    }
    Invoke-Checked git @("-C", $Repo, "add", "docs/progres/darel.md")
    $msg = if ($ok) { "docs(ml): catat hasil smoke run GPU $RunId (ML-01)" } else { "docs(ml): catat kendala smoke run GPU $RunId (ML-01)" }
    Invoke-Checked git @("-C", $Repo, "commit", "-q", "-m", $msg)
    git -C $Repo log --format="%h %an %s" -3
    if ($Push) { Invoke-Checked git @("-C", $Repo, "push", "--quiet") }
}
Write-Host ($(if ($ok) { "ML-01 LULUS" } else { "ML-01 BELUM LULUS" }) + ": bukti di training\runs\$RunId, ringkasan di docs\progres\darel.md")
exit $(if ($ok) { 0 } else { 1 })
