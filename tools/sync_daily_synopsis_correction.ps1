param([switch]$Sync)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$taskTarget = 'G:\ملفاتي\إضافة أوقاتي'
$evidenceFolder = Join-Path $taskRoot 'docs\daily_synopsis_task31\correction'
$taskFiles = @(
    'addon/globalPlugins/awqati/domain/astronomy.py',
    'addon/globalPlugins/awqati/application/daily_info_formatters.py',
    'addon/globalPlugins/awqati/application/daily_astronomy_presentation.py',
    'addon/globalPlugins/awqati/application/lunar_phases_presentation.py',
    'tests/test_daily_synopsis_correction.py',
    'tests/test_daily_synopsis_integration.py',
    'tests/test_daily_info_formatters.py',
    'tests/test_astronomy.py',
    'tools/run_daily_synopsis_correction_checks.py',
    'tools/sync_daily_synopsis_correction.ps1',
    'DAILY_SYNOPSIS_TASK31_CORRECTION_REPORT.md',
    'DAILY_SYNOPSIS_TASK31_REPORT.md',
    'README.md',
    'DEVELOPMENT_GUIDE.md',
    'ASTRONOMY_ENHANCEMENT_STUDY.md',
    'docs/data_sources.md',
    'changelog.md',
    'STATUS.md',
    'docs/daily_synopsis_task31/example_ar.txt',
    'docs/daily_synopsis_task31/example_en.txt'
)
$taskFiles += Get-ChildItem -LiteralPath $evidenceFolder -File |
    Where-Object { $_.Name -notin @('delivery_manifest.json', 'sync_result.json', 'preview_ar.txt', 'preview_en.txt') } |
    ForEach-Object { 'docs/daily_synopsis_task31/correction/' + $_.Name }
$taskFiles = @($taskFiles | Sort-Object -Unique)
$entries = @($taskFiles | ForEach-Object {
    $source = [IO.Path]::GetFullPath((Join-Path $taskRoot $_))
    if (-not $source.StartsWith($taskRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Source outside project'
    }
    [ordered]@{ path = $_; sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() }
})
$manifestPath = Join-Path $evidenceFolder 'delivery_manifest.json'
[ordered]@{ task = '3.1'; destination = $taskTarget; files = $entries } |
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
$manifestResult = Copy-VerifiedTaskFile 'docs/daily_synopsis_task31/correction/delivery_manifest.json'
$receipt = [ordered]@{
    task = '3.1'; destination = $resolvedTarget; completed_at_utc = [DateTime]::UtcNow.ToString('o')
    successful = $true; matched_task_files = $results.Count; files = $results
    manifest = $manifestResult
}
$receiptPath = Join-Path $evidenceFolder 'sync_result.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receiptResult = Copy-VerifiedTaskFile 'docs/daily_synopsis_task31/correction/sync_result.json'
Write-Output "Verified $($results.Count) task files, manifest and sync receipt by SHA-256."
