param([switch]$Sync)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$taskTarget = 'G:\ملفاتي\إضافة أوقاتي'
$evidenceFolder = Join-Path $taskRoot 'docs\daily_synopsis_task32'
$taskFiles = @(
    'addon/globalPlugins/awqati/nvda_adapter/text_dialog.py',
    'tools/run_daily_synopsis_final_checks.py',
    'tools/run_daily_synopsis_nvda_checks.py',
    'tools/daily_synopsis_nvda_probe.py',
    'tools/run_daily_synopsis_clipboard_checks.py',
    'tools/verify_daily_synopsis_final_preservation.py',
    'tools/sync_daily_synopsis_final_verification.ps1',
    'DAILY_SYNOPSIS_TASK32_FINAL_VERIFICATION_REPORT.md',
    'README.md',
    'DEVELOPMENT_GUIDE.md',
    'ASTRONOMY_ENHANCEMENT_STUDY.md',
    'STATUS.md',
    'changelog.md'
)
$taskFiles += Get-ChildItem -LiteralPath $evidenceFolder -File -Recurse |
    Where-Object { $_.Name -notin @('delivery_manifest.json', 'sync_result.json') } |
    ForEach-Object { [IO.Path]::GetRelativePath($taskRoot, $_.FullName).Replace('\', '/') }
$taskFiles = @($taskFiles | Sort-Object -Unique)
$entries = @($taskFiles | ForEach-Object {
    $source = [IO.Path]::GetFullPath((Join-Path $taskRoot $_))
    if (-not $source.StartsWith($taskRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Source outside project'
    }
    [ordered]@{ path = $_; sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant() }
})
$manifestPath = Join-Path $evidenceFolder 'delivery_manifest.json'
[ordered]@{ task = '3.2 final verification'; destination = $taskTarget; files = $entries } |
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
$manifestResult = Copy-VerifiedTaskFile 'docs/daily_synopsis_task32/delivery_manifest.json'
$receipt = [ordered]@{
    task = '3.2 final verification'; destination = $resolvedTarget; completed_at_utc = [DateTime]::UtcNow.ToString('o')
    successful = $true; matched_task_files = $results.Count; files = $results
    manifest = $manifestResult
}
$receiptPath = Join-Path $evidenceFolder 'sync_result.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receiptResult = Copy-VerifiedTaskFile 'docs/daily_synopsis_task32/sync_result.json'
Write-Output "Verified $($results.Count) task files, manifest and sync receipt by SHA-256."
