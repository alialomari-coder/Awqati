param([switch]$Sync)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$taskTarget = 'G:\ملفاتي\إضافة أوقاتي'
$evidenceFolder = Join-Path $taskRoot 'docs\lunar_phases_task24'
$taskFiles = @(
    'addon/globalPlugins/awqati/domain/astronomy.py',
    'addon/globalPlugins/awqati/domain/lunar_phases.py',
    'addon/globalPlugins/awqati/domain/__init__.py',
    'addon/globalPlugins/awqati/application/astronomy_service.py',
    'addon/globalPlugins/awqati/application/lunar_phases_presentation.py',
    'tests/test_lunar_phases.py',
    'tools/verify_lunar_phases.py',
    'tools/verify_lunar_phases_jpl.py',
    'tools/describe_lunar_phases_evidence.py',
    'tools/run_lunar_phases_checks.py',
    'tools/sync_lunar_phases.ps1',
    'LUNAR_PHASES_TASK24_REPORT.md',
    'DEVELOPMENT_GUIDE.md',
    'docs/data_sources.md',
    'ASTRONOMY_ENHANCEMENT_STUDY.md',
    'changelog.md',
    'STATUS.md'
)
$taskFiles += Get-ChildItem -LiteralPath $evidenceFolder -File |
    Where-Object { $_.Name -notin @('delivery_manifest.json', 'sync_result.json') } |
    ForEach-Object { 'docs/lunar_phases_task24/' + $_.Name }
$taskFiles = @($taskFiles | Sort-Object -Unique)
$entries = @($taskFiles | ForEach-Object {
    $source = [IO.Path]::GetFullPath((Join-Path $taskRoot $_))
    if (-not $source.StartsWith($taskRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Source outside project'
    }
    [ordered]@{ path = $_; sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() }
})
$manifestPath = Join-Path $evidenceFolder 'delivery_manifest.json'
[ordered]@{ task = '2.4'; destination = $taskTarget; files = $entries } |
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
$manifestResult = Copy-VerifiedTaskFile 'docs/lunar_phases_task24/delivery_manifest.json'
$receipt = [ordered]@{
    task = '2.4'; destination = $resolvedTarget; completed_at_utc = [DateTime]::UtcNow.ToString('o')
    successful = $true; matched_task_files = $results.Count; files = $results
    manifest = $manifestResult
}
$receiptPath = Join-Path $evidenceFolder 'sync_result.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receiptResult = Copy-VerifiedTaskFile 'docs/lunar_phases_task24/sync_result.json'
Write-Output "Verified $($results.Count) task files, manifest and sync receipt by SHA-256."
