param([switch]$Sync)
# Explicit copy/update delivery only. No deletion, moving or mirror operation.
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$target = (Resolve-Path -LiteralPath 'G:\ملفاتي\إضافة أوقاتي').Path.TrimEnd('\')
if ($target -ne 'G:\ملفاتي\إضافة أوقاتي') { throw 'Unexpected destination' }
$out = Join-Path $root 'docs\weather_task3'
function Digest([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Destination([string]$relative) {
    $full = [IO.Path]::GetFullPath((Join-Path $target $relative))
    if (-not $full.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Outside project' }
    if ($relative -match '(^|[\\/])(backups|development_baseline|\.git)([\\/]|$)') { throw 'Protected path' }
    if ($relative -match '^dist/' -and $relative -ne 'dist/awqati-8.0.0.nvda-addon') { throw 'Protected package' }
    if ($relative -match '^delivery-local/' -and $relative -ne 'delivery-local/awqati-8.0.0-source-and-evidence.zip') { throw 'Protected archive' }
    $ancestor = $full
    while ($ancestor.Length -ge $target.Length) {
        if ((Test-Path -LiteralPath $ancestor) -and ((Get-Item -LiteralPath $ancestor).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Linked destination' }
        if ($ancestor -eq $target) { break }
        $ancestor = [IO.Path]::GetDirectoryName($ancestor)
    }
    return $full
}
$previous = Get-Content -LiteralPath (Join-Path $root 'docs/weather_task2/drive_sync.json') -Raw | ConvertFrom-Json
$relativeFiles = @($previous.files.path)
$relativeFiles += @('buildVars.py','DATA_SOURCES.md','tests/test_release_package.py','tests/test_final_help.py',
    'AWQATI_8_0_0_RELEASE_REPORT.md','tools/build_release_docs.py','dist/awqati-8.0.0.nvda-addon',
    'delivery-local/awqati-8.0.0-source-and-evidence.zip')
$relativeFiles += Get-ChildItem -LiteralPath (Join-Path $root 'tools') -File | Where-Object { $_.Name -match 'release8|weather_release|prepare_weather_release' } | ForEach-Object { 'tools/' + $_.Name }
$relativeFiles += Get-ChildItem -LiteralPath $out -Recurse -File | Where-Object { $_.Name -notin @('drive_plan.json','drive_sync.json','cloud_delivery.json','cloud_hashes.json') } | ForEach-Object { [IO.Path]::GetRelativePath($root,$_.FullName).Replace('\','/') }
$inventory = @()
foreach ($relative in ($relativeFiles | Sort-Object -Unique)) {
    $source = Join-Path $root $relative
    $destination = Destination $relative
    $sha = Digest $source
    $exists = Test-Path -LiteralPath $destination
    $changed = (-not $exists) -or (Digest $destination) -ne $sha
    if ($exists -and $changed -and $relative -match '^(dist|delivery-local)/') { throw 'Refusing to replace release artifact' }
    $inventory += [pscustomobject]@{path=$relative;sha256=$sha;bytes=(Get-Item -LiteralPath $source).Length;changed=$changed}
}
$inventory | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'drive_plan.json') -Encoding utf8
if (-not $Sync) { Write-Output "Plan: $($inventory.Count) files; no external writes."; exit 0 }
foreach ($entry in $inventory) {
    $source = Join-Path $root $entry.path
    $destination = Destination $entry.path
    if ((Digest $source) -ne $entry.sha256) { throw 'Source changed' }
    if ($entry.changed) {
        [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
        [IO.File]::Copy($source,$destination,$true)
    }
    if ((Digest $destination) -ne $entry.sha256) { throw "Hash mismatch: $($entry.path)" }
}
$result = [ordered]@{successful=$true;mode='copy-update-only';verifiedCount=$inventory.Count;files=$inventory;destination=$target;historicalFilesPreserved=$true;scope='Mounted folder readback; cloud server checked separately'}
$receipt = Join-Path $out 'drive_sync.json'
$result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receipt -Encoding utf8
[IO.File]::Copy($receipt,(Destination 'docs/weather_task3/drive_sync.json'),$true)
Write-Output "Verified $($inventory.Count) mounted destination SHA-256 hashes. No deletions."
