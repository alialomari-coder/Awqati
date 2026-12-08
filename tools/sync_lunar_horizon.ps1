param([switch]$Sync)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$taskTarget = 'G:\ملفاتي\إضافة أوقاتي'
$evidenceFolder = Join-Path $taskRoot 'docs\lunar_horizon_task21'
$taskFiles = @(
    'addon/globalPlugins/awqati/domain/_lunar_terms.py',
    'addon/globalPlugins/awqati/domain/lunar_horizon.py',
    'addon/globalPlugins/awqati/domain/__init__.py',
    'addon/globalPlugins/awqati/application/astronomy_service.py',
    'addon/globalPlugins/awqati/application/lunar_horizon_presentation.py',
    'tests/test_lunar_horizon.py',
    'tools/verify_lunar_horizon.py',
    'tools/run_lunar_horizon_checks.py',
    'tools/fetch_lunar_horizon_references.ps1',
    'tools/sync_lunar_horizon.ps1',
    'LUNAR_HORIZON_TASK21_REPORT.md',
    'DEVELOPMENT_GUIDE.md',
    'docs/data_sources.md',
    'ASTRONOMY_ENHANCEMENT_STUDY.md',
    'changelog.md',
    'STATUS.md'
)
$taskFiles += Get-ChildItem -LiteralPath $evidenceFolder -File |
    Where-Object { $_.Name -notin @('delivery_manifest.json', 'sync_result.json') } |
    ForEach-Object { 'docs/lunar_horizon_task21/' + $_.Name }
$taskFiles = @($taskFiles | Sort-Object -Unique)
$entries = @($taskFiles | ForEach-Object {
    $source = [IO.Path]::GetFullPath((Join-Path $taskRoot $_))
    if (-not $source.StartsWith($taskRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Source outside project'
    }
    [ordered]@{ path = $_; sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() }
})
$manifestPath = Join-Path $evidenceFolder 'delivery_manifest.json'
[ordered]@{ task = '2.1'; destination = $taskTarget; files = $entries } |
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
$manifestResult = Copy-VerifiedTaskFile 'docs/lunar_horizon_task21/delivery_manifest.json'
$receipt = [ordered]@{
    task = '2.1'; destination = $resolvedTarget; completed_at_utc = [DateTime]::UtcNow.ToString('o')
    successful = $true; matched_task_files = $results.Count; files = $results
    manifest = $manifestResult
}
$receiptPath = Join-Path $evidenceFolder 'sync_result.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receiptResult = Copy-VerifiedTaskFile 'docs/lunar_horizon_task21/sync_result.json'
Write-Output "Verified $($results.Count) task files, manifest and sync receipt by SHA-256."
