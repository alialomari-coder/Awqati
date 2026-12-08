param([switch]$Sync)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$taskTarget = 'G:\ملفاتي\إضافة أوقاتي'
$evidenceFolder = Join-Path $taskRoot 'docs\daily_synopsis_task32\human_acceptance'
$taskFiles = @(
    'tools/prepare_daily_synopsis_human_acceptance.py',
    'tools/run_daily_synopsis_human_acceptance.py',
    'tools/daily_synopsis_human_host.py',
    'tools/sync_daily_synopsis_human_acceptance.ps1',
    'tests/test_daily_synopsis_human_launcher.py',
    'DAILY_SYNOPSIS_TASK32_HUMAN_ACCEPTANCE_PREPARATION_REPORT.md',
    'README.md',
    'DEVELOPMENT_GUIDE.md',
    'STATUS.md',
    'DAILY_SYNOPSIS_TASK32_FINAL_VERIFICATION_REPORT.md',
    'start_synopsis_ar_heritage_on.cmd',
    'start_synopsis_ar_heritage_off.cmd',
    'start_synopsis_en_heritage_on.cmd',
    'start_synopsis_en_heritage_off.cmd',
    'docs/daily_synopsis_task32/human_acceptance/START_HERE_AR.md',
    'docs/daily_synopsis_task32/human_acceptance/OWNER_FEEDBACK_AR.md',
    'docs/daily_synopsis_task32/human_acceptance/prepared_manifest.json',
    'docs/daily_synopsis_task32/human_acceptance/preflight_ar.json',
    'docs/daily_synopsis_task32/human_acceptance/preflight_en.json',
    'docs/daily_synopsis_task32/human_acceptance/preflight_ar.log',
    'docs/daily_synopsis_task32/human_acceptance/preflight_en.log',
    'docs/daily_synopsis_task32/human_acceptance/normal_nvda_detection.json',
    'docs/daily_synopsis_task32/human_acceptance/launcher_safety_tests.json',
    'docs/daily_synopsis_task32/human_acceptance/launcher_safety_tests.log',
    'docs/daily_synopsis_task32/human_acceptance/log_review.json',
    'docs/daily_synopsis_task32/human_acceptance/preservation_result.json'
)
$taskFiles = @($taskFiles | Sort-Object -Unique)
$entries = @($taskFiles | ForEach-Object {
    $source = [IO.Path]::GetFullPath((Join-Path $taskRoot $_))
    if (-not $source.StartsWith($taskRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Source outside project'
    }
    [ordered]@{ path = $_; sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() }
})
$manifestPath = Join-Path $evidenceFolder 'delivery_manifest.json'
[ordered]@{ task = '3.2 human acceptance preparation'; destination = $taskTarget; files = $entries } |
    ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $manifestPath -Encoding utf8
if (-not $Sync) {
    Write-Output "Prepared manifest: $($entries.Count) task files; no external writes."
    exit 0
}
$destinationItem = Get-Item -LiteralPath $taskTarget
if (-not $destinationItem.PSIsContainer -or $destinationItem.LinkType) {
    throw 'Destination must be the existing approved directory without a symbolic link'
}
$resolvedTarget = [IO.Path]::GetFullPath($destinationItem.FullName)
function Copy-VerifiedTaskFile([string]$relativePath) {
    $source = [IO.Path]::GetFullPath((Join-Path $taskRoot $relativePath))
    $destination = [IO.Path]::GetFullPath((Join-Path $resolvedTarget $relativePath))
    if (-not $destination.StartsWith($resolvedTarget + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Destination outside approved directory'
    }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
    [IO.File]::Copy($source, $destination, $true)
    $expected = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    $actual = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    if ($expected -ne $actual) { throw "SHA-256 mismatch: $relativePath" }
    [ordered]@{ path = $relativePath; sha256 = $actual.ToLowerInvariant(); matched = $true }
}
$results = @($entries | ForEach-Object { Copy-VerifiedTaskFile $_.path })
$manifestResult = Copy-VerifiedTaskFile 'docs/daily_synopsis_task32/human_acceptance/delivery_manifest.json'
$receipt = [ordered]@{
    task = '3.2 human acceptance preparation'; destination = $resolvedTarget; completed_at_utc = [DateTime]::UtcNow.ToString('o')
    successful = $true; matched_task_files = $results.Count; files = $results
    manifest = $manifestResult
}
$receiptPath = Join-Path $evidenceFolder 'sync_result.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receiptResult = Copy-VerifiedTaskFile 'docs/daily_synopsis_task32/human_acceptance/sync_result.json'
Write-Output "Verified $($results.Count) task files, manifest and sync receipt by SHA-256."
