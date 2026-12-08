param([switch]$Sync)
# Authorized copy/update of this correction only, without deletion or mirroring.
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$target = (Resolve-Path -LiteralPath 'G:\ملفاتي\إضافة أوقاتي').Path.TrimEnd('\')
if ($target -ne 'G:\ملفاتي\إضافة أوقاتي') { throw 'Unexpected sync destination' }
$out = Join-Path $root 'docs/weather_801'
function Digest([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Destination([string]$relative) {
    if ($relative -match '(^|[\\/])(backups|development_baseline|\.git)([\\/]|$)' -or $relative -match '^(dist|delivery-local)/') { throw 'Protected path; release artifacts use the Drive connector' }
    $full = [IO.Path]::GetFullPath((Join-Path $target $relative))
    if (-not $full.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Outside project' }
    $ancestor = $full
    while ($ancestor.Length -ge $target.Length) {
        if ((Test-Path -LiteralPath $ancestor) -and ((Get-Item -LiteralPath $ancestor).Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Linked destination' }
        if ($ancestor -eq $target) { break }
        $ancestor = [IO.Path]::GetDirectoryName($ancestor)
    }
    return $full
}
$files = @(Get-Content -LiteralPath (Join-Path $out 'changed_files.json') -Raw | ConvertFrom-Json)
$files += Get-ChildItem -LiteralPath $out -Recurse -File | Where-Object { $_.Name -notin @('drive_plan.json','drive_sync.json') } | ForEach-Object { [IO.Path]::GetRelativePath($root,$_.FullName).Replace('\','/') }
# The report is uploaded via the Drive connector; do not create a duplicate.
$inventory = @()
foreach ($relative in ($files | Sort-Object -Unique)) {
    $source = Join-Path $root $relative
    $destination = Destination $relative
    $sha = Digest $source
    $changed = (-not (Test-Path -LiteralPath $destination)) -or (Digest $destination) -ne $sha
    $inventory += [pscustomobject]@{path=$relative;sha256=$sha;bytes=(Get-Item -LiteralPath $source).Length;changed=$changed}
}
$inventory | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $out 'drive_plan.json') -Encoding utf8
if (-not $Sync) { Write-Output "Plan: $($inventory.Count) files"; exit 0 }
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
$receipt = Join-Path $out 'drive_sync.json'
[ordered]@{successful=$true;verifiedCount=$inventory.Count;mode='copy-update-only';destination=$target;files=$inventory;historicalFilesPreserved=$true} | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receipt -Encoding utf8
[IO.File]::Copy($receipt,(Destination 'docs/weather_801/drive_sync.json'),$true)
Write-Output "Verified $($inventory.Count) destination SHA-256 hashes; no deletions."
