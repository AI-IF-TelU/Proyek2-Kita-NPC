<#
.SYNOPSIS
  Sekali jalan di PC GPU: ML-01 (smoke run) -> ML-02 (kelayakan konfigurasi E3) -> ML-03 (latih E3),
  lengkap dengan penerimaan data, pencatatan progres, commit per tugas, dan push.

.DESCRIPTION
  0. -Commit: identitas Git Darel dan branch darel/* diperiksa di awal.
  1. Lingkungan ML: setup_env.ps1 bila training\.venv belum ada.
  2. Data DATA-04: clone bersih pada commit rilis ke ..\kita-npc-data-v1.0 (bila belum ada), venv data,
     buat ulang data, receive_data.py -> training\runs\data_receipt.json. Gagal = berhenti (ML-02/03 butuh data).
  3. ML-01: run_ml01.ps1 lalu report_ml01.py.
  4. ML-02: ml02_plan.py (cek ulang rencana CPU terhadap data di PC ini), e3_train.py feasibility, report_e3.py.
  5. ML-03: e3_train.py train dengan micro-batch terpilih ML-02, report_e3.py.
  Setiap tahap hanya berjalan bila tahap sebelumnya lulus. Tahap yang gagal tetap dicatat (Terhambat).
  -Commit membuat commit per tugas: lock paket, ML-01, ML-02, ML-03. -Push mendorong branch di akhir.
  Teks data, adapter, dan checkpoint tetap di training\runs\ (diabaikan Git).

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File training\gpu_run.ps1 -Commit -Push
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File training\gpu_run.ps1 -Stages ML02,ML03 -Commit -Push
#>
param(
    [ValidateSet("ML01", "ML02", "ML03")][string[]]$Stages = @("ML01", "ML02", "ML03"),
    [switch]$Commit,
    [switch]$Push,
    [string]$DataClone = "",
    [string]$ReleaseCommit = "285f0e8b5118cc5d7f23c8afe6f0bc5cf6b2124a"
)
$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:HF_HUB_DISABLE_SYMLINKS_WARNING = "1"
$Root = $PSScriptRoot
$Repo = Split-Path $Root
$VPy = Join-Path $Root ".venv\Scripts\python.exe"
$RunId = "run-" + (Get-Date -Format "yyyyMMdd-HHmmss")
$RunDir = Join-Path $Root "runs\$RunId"
$Receipt = Join-Path $Root "runs\data_receipt.json"
if (-not $DataClone) { $DataClone = Join-Path (Split-Path $Repo) "kita-npc-data-v1.0" }
$DataClone = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($DataClone)  # absolut sebelum Set-Location
Set-Location $Root  # cache kompilasi Unsloth ditulis ke folder kerja; training\.gitignore mengabaikannya
# Drive tanpa data kepemilikan (exFAT/FAT) membuat git menolak clone data ("dubious ownership").
# Izinkan hanya clone ini lewat konfigurasi sesi (diwarisi proses anak), tanpa mengubah konfigurasi global.
$env:GIT_CONFIG_COUNT = "1"
$env:GIT_CONFIG_KEY_0 = "safe.directory"
$env:GIT_CONFIG_VALUE_0 = ([System.IO.Path]::GetFullPath($DataClone)) -replace "\\", "/"

function Invoke-Checked([string]$Exe, [string[]]$ArgList) {
    & $Exe @ArgList
    if ($LASTEXITCODE -ne 0) { throw "Gagal (exit $LASTEXITCODE): $Exe $($ArgList -join ' ')" }
}
# Commit hanya file tahap ini (--only), sehingga isi staging area lain tidak pernah ikut.
function Save-Commit([string[]]$Paths, [string]$Message) {
    if (-not $Commit) { return }
    $existing = @($Paths | Where-Object { Test-Path (Join-Path $Repo $_) })
    if (-not $existing) { return }
    Invoke-Checked git (@("-C", $Repo, "add", "--") + $existing)
    git -C $Repo diff --cached --quiet -- @existing
    if ($LASTEXITCODE -ne 0) { Invoke-Checked git (@("-C", $Repo, "commit", "-q", "--only", "-m", $Message, "--") + $existing) }
}
# Folder run terbaru (selain run ini) yang memuat berkas tertentu; validitasnya diperiksa di Python.
function Find-LatestRun([string]$RelFile) {
    $hit = Get-ChildItem (Join-Path $Root "runs") -Directory -ErrorAction SilentlyContinue |
        Where-Object { Test-Path (Join-Path $_.FullName $RelFile) } | Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if ($hit) { return $hit.FullName } else { return $null }
}
# Keluaran Python ke konsol (Out-Host), agar nilai kembali fungsi hanya kode keluar.
function Invoke-Py([string[]]$ArgList) { & $VPy -X utf8 @ArgList | Out-Host; return $LASTEXITCODE }

# 0. Identitas
if ($Commit) {
    $name = (git -C $Repo config user.name)
    if ($name -notmatch "^(darel|dar\.)$") { throw "Identitas Git '$name' bukan Darel; set user.name/email Darel di repo ini dulu" }
    $branch = (git -C $Repo branch --show-current)
    if ($branch -notlike "darel/*") { throw "Commit hanya di branch darel/* (sekarang '$branch')" }
    git -C $Repo diff --cached --quiet
    if ($LASTEXITCODE -ne 0) { throw "Staging area berisi perubahan lain; commit atau unstage dulu (git restore --staged .) agar tidak ikut commit otomatis" }
}

# 1. Lingkungan
# venv yang ada tapi tidak lengkap (instalasi terputus) juga dipasang ulang.
$envOk = $false
if (Test-Path $VPy) {
    & $VPy -c "import sys, importlib.util as u; sys.exit(0 if all(u.find_spec(m) for m in ('pip', 'torch', 'unsloth')) else 1)"
    $envOk = ($LASTEXITCODE -eq 0)
}
if (-not $envOk) { & (Join-Path $Root "setup_env.ps1") }
$Lock = Get-ChildItem (Join-Path $Root "env\lock") -Filter "windows-*.txt" -ErrorAction SilentlyContinue |
    Sort-Object LastWriteTime -Descending | Select-Object -First 1
$LockRel = if ($Lock) { "training/env/lock/$($Lock.Name)" } else { $null }
if ($LockRel) { Save-Commit @($LockRel) "build(ml): kunci versi paket lingkungan GPU Windows (ML-01)" }

# 2. Data
if (-not (Test-Path $DataClone)) {
    Invoke-Checked git @("clone", "--quiet", (git -C $Repo remote get-url origin), $DataClone)
}
# Juga untuk clone lama yang belum di commit rilis (mis. checkout sebelumnya gagal).
if ((git -C $DataClone rev-parse HEAD) -ne $ReleaseCommit) {
    Invoke-Checked git @("-C", $DataClone, "checkout", "--quiet", "--detach", $ReleaseCommit)
}
$DPy = Join-Path $DataClone "data\.venv\Scripts\python.exe"
if (-not (Test-Path $DPy)) {
    Invoke-Checked $VPy @("-m", "venv", (Join-Path $DataClone "data\.venv"))
    Invoke-Checked $DPy @("-m", "pip", "install", "--quiet", "-r", (Join-Path $DataClone "data\requirements-audit.txt"))
}
# @(...) di luar if: PowerShell membuka array satu elemen jadi string, dan @string di-splat per karakter.
$regen = @(if (-not (Test-Path (Join-Path $DataClone "data\splits\light_train.jsonl"))) { "--regenerate" })
& $DPy -X utf8 -I (Join-Path $Root "scripts\receive_data.py") --clone $DataClone --python $DPy --out $Receipt @regen
$dataOk = ($LASTEXITCODE -eq 0)

$ok = $true
$progres = "docs/progres/darel.md"

# 3. ML-01
if ($ok -and $Stages -contains "ML01") {
    & (Join-Path $Root "run_ml01.ps1") -RunId $RunId  # a\, b\, compare.json di $RunDir
    $smoke = $LASTEXITCODE
    $args01 = @("-I", (Join-Path $Root "scripts\report_ml01.py"), "--run", $RunDir, "--receipt", $Receipt)
    if ($LockRel) { $args01 += @("--lock", $LockRel) }
    $rep = Invoke-Py $args01
    $ok = ($smoke -eq 0) -and ($rep -eq 0)
    Save-Commit @($progres) "docs(ml): catat hasil smoke run GPU $RunId (ML-01)"
}
if (-not $dataOk) { Write-Warning "Penerimaan data-v1.0 GAGAL ($Receipt); ML-02/ML-03 tidak dijalankan."; $ok = $false }

# 4. ML-02: pengecekan CPU dulu; kelayakan GPU hanya bila CPU lulus. e3_train.py juga menolak tanpa bukti
#    ML-01 lulus di mesin ini (run ini, atau run terbaru yang memuat compare.json bila ML01 tidak dijalankan).
if ($ok -and $Stages -contains "ML02") {
    $PlanOut = Join-Path $RunDir "ml02\plan.json"
    $plan = Invoke-Py @("-I", (Join-Path $Root "scripts\ml02_plan.py"), "--data-root", $DataClone, "--out", $PlanOut,
        "--expect", (Join-Path $Root "audit\ML-02-plan.json"))
    $feas = 1
    if ($plan -eq 0) {
        $Ml01Dir = if ($Stages -contains "ML01") { $RunDir } else { Find-LatestRun "compare.json" }
        if (-not $Ml01Dir) { $Ml01Dir = $RunDir }  # tidak ada bukti: e3_train.py mencatat 'blocked'
        $feas = Invoke-Py @("-I", (Join-Path $Root "scripts\e3_train.py"), "feasibility", "--data-root", $DataClone,
            "--out", (Join-Path $RunDir "ml02"), "--plan", $PlanOut, "--ml01", $Ml01Dir)
    } else { Write-Warning "Pengecekan CPU ML-02 gagal; kelayakan GPU tidak dijalankan." }
    $rep = Invoke-Py @("-I", (Join-Path $Root "scripts\report_e3.py"), "--run", $RunDir, "--stage", "ML-02")
    $ok = ($plan -eq 0) -and ($feas -eq 0) -and ($rep -eq 0)
    Save-Commit @("training/audit/ML-02-feasibility.json", $progres) "docs(ml): catat kelayakan GPU konfigurasi E3 $RunId (ML-02)"
}

# 5. ML-03: e3_train.py menolak laporan kelayakan yang gagal, beda konfigurasi, atau dari mesin lain.
if ($ok -and $Stages -contains "ML03") {
    $feasReport = Join-Path $RunDir "ml02\report.json"
    if (-not (Test-Path $feasReport)) {
        $last = Find-LatestRun "ml02\report.json"
        $feasReport = if ($last) { Join-Path $last "ml02\report.json" } else { $feasReport }
    }
    $train = Invoke-Py @("-I", (Join-Path $Root "scripts\e3_train.py"), "train", "--data-root", $DataClone,
        "--out", (Join-Path $RunDir "ml03"), "--feasibility", $feasReport)
    $rep = Invoke-Py @("-I", (Join-Path $Root "scripts\report_e3.py"), "--run", $RunDir, "--stage", "ML-03")
    $ok = ($train -eq 0) -and ($rep -eq 0)
    Save-Commit @("training/audit/ML-03-E3-run.json", $progres) "docs(ml): catat pelatihan E3 $RunId (ML-03)"
}

if ($Commit) { git -C $Repo log --format="%h %an %s" -5 }
if ($Commit -and $Push) { Invoke-Checked git @("-C", $Repo, "push", "--quiet", "-u", "origin", "HEAD") }  # branch baru belum punya upstream
Write-Host ($(if ($ok) { "LULUS" } else { "BELUM LULUS" }) + ": tahap $($Stages -join ', '). Bukti di $RunDir, ringkasan di docs\progres\darel.md")
exit $(if ($ok) { 0 } else { 1 })
