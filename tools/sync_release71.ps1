param([switch]$Sync)
$ErrorActionPreference = 'Stop'
$taskRoot = [IO.Path]::GetFullPath((Split-Path -Parent $PSScriptRoot))
$taskTarget = 'G:\ملفاتي\إضافة أوقاتي'
$evidenceFolder = Join-Path $taskRoot 'docs\release_7_1_0'
$taskFiles = @(
    'buildVars.py',
    'tools/build_release_docs.py',
    'addon/doc/ar/readme.md',
    'addon/doc/ar/readme.html',
    'addon/doc/en/readme.md',
    'addon/doc/en/readme.html',
    'docs/دليل_أوقاتي_العربي_المعتمد.md',
    'README.md',
    'DEVELOPMENT_GUIDE.md',
    'STATUS.md',
    'changelog.md',
    'AWQATI_7_1_0_RELEASE_REPORT.md',
    'tests/daily_synopsis_baseline.py',
    'tests/test_architecture.py',
    'tests/test_release_package.py',
    'tests/test_final_help.py',
    'tests/test_lunar_horizon.py',
    'tests/test_lunar_transit.py',
    'tests/test_time_tools_embedding.py',
    'tools/run_release71_checks.py',
    'tools/run_release71_nvda_checks.py',
    'tools/release71_install_probe.py',
    'tools/release71_acceptance_probe.py',
    'tools/run_release71_clipboard_checks.py',
    'tools/verify_release71_artifact.py',
    'tools/sync_release71.ps1',
    'dist/awqati-7.1.0.nvda-addon',
    'dist/awqati-7.1.0.nvda-addon.sha256'
)
$taskFiles += Get-ChildItem -LiteralPath $evidenceFolder -File -Recurse |
    Where-Object { $_.Name -notin @('delivery_manifest.json', 'sync_result.json') -and $_.FullName -notlike '*\pre_version_change\*' } |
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
[ordered]@{ task = '7.1.0 complete package'; destination = $taskTarget; files = $entries } |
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
    if ($relativePath.EndsWith('.nvda-addon') -and [IO.File]::Exists($destination)) {
        if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash) {
            throw 'Refusing to replace an existing differently fingerprinted release package'
        }
    }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
    [IO.File]::Copy($source, $destination, $true)
    $expected = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    $actual = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    if ($expected -ne $actual) { throw "SHA-256 mismatch: $relativePath" }
    [ordered]@{ path = $relativePath; sha256 = $actual.ToLowerInvariant(); matched = $true }
}
$results = @($entries | ForEach-Object { Copy-VerifiedTaskFile $_.path })
$manifestResult = Copy-VerifiedTaskFile 'docs/release_7_1_0/delivery_manifest.json'
$receipt = [ordered]@{
    task = '7.1.0 complete package'; destination = $resolvedTarget; completed_at_utc = [DateTime]::UtcNow.ToString('o')
    successful = $true; matched_task_files = $results.Count; files = $results
    manifest = $manifestResult
}
$receiptPath = Join-Path $evidenceFolder 'sync_result.json'
$receipt | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receiptPath -Encoding utf8
$receiptResult = Copy-VerifiedTaskFile 'docs/release_7_1_0/sync_result.json'
Write-Output "Verified $($results.Count) task files, manifest and sync receipt by SHA-256."
