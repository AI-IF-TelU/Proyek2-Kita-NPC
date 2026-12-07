param(
    [Parameter(Mandatory)][string]$Adapter,
    [Parameter(Mandatory)][string]$Output
)
$ErrorActionPreference = 'Stop'
$pythonML = Join-Path (Split-Path -Parent $PSScriptRoot) 'training\.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $pythonML -PathType Leaf)) {
    throw "Interpreter ML-01 belum tersedia di $pythonML. Siapkan environment ML-01 pada checkout ini."
}
if (Test-Path -LiteralPath $Output) { throw "Gunakan folder hasil baru: $Output" }
if (!(Test-Path -LiteralPath (Join-Path $Adapter 'adapter_config.json'))) {
    throw "adapter_config.json belum tersedia di $Adapter"
}
$runner = Join-Path $PSScriptRoot 'run.py'
$denominators = @{}
foreach ($experiment in 'E0', 'E3') {
    $folder = Join-Path $Output $experiment
    $options = @('--smoke', '--experiment', $experiment, '--output', $folder)
    if ($experiment -eq 'E3') { $options += @('--adapter', $Adapter) }
    & $pythonML $runner @options
    if ($LASTEXITCODE -ne 0) { throw "Smoke $experiment gagal." }
    $rows = @(Get-Content (Join-Path $folder 'predictions.jsonl') -Encoding UTF8 | ForEach-Object { ConvertFrom-Json $_ })
    if (($rows.test_id -join ',') -ne 'smoke-opening,smoke-reply') { throw "Kasus smoke $experiment tidak lengkap." }
    $loss = @(Import-Csv (Join-Path $folder 'test_loss_results.csv'))
    if (($loss.source -join ',') -ne 'light,npc_v2,all') { throw "Sumber loss $experiment tidak lengkap." }
    foreach ($entry in $loss) {
        if ([int]$entry.target_tokens -le 0 -or [int]$entry.failed_samples -ne 0) { throw "Loss $experiment gagal." }
        if ($experiment -eq 'E3' -and $denominators[$entry.source] -ne $entry.target_tokens) {
            throw "Jumlah token target berbeda untuk $($entry.source)."
        }
        $denominators[$entry.source] = $entry.target_tokens
    }
}
Write-Output 'LULUS: smoke GPU E0 dan E3.'
