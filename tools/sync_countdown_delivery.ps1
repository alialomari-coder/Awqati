param(
    [string]$DeliveryRoot = (Join-Path $PSScriptRoot '..\delivery-local\countdown-dev10'),
    [string]$Destination = 'G:\ملفاتي\إضافة أوقاتي'
)
$ErrorActionPreference = 'Stop'

function Get-ContainedPath([string]$Root, [string]$Relative) {
    $absoluteRoot = [IO.Path]::GetFullPath($Root).TrimEnd('\')
    $candidate = [IO.Path]::GetFullPath((Join-Path $absoluteRoot $Relative))
    if (-not $candidate.StartsWith($absoluteRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "A delivery path escapes its intended folder: $Relative"
    }
    return $candidate
}

if (-not (Test-Path -LiteralPath $Destination -PathType Container)) {
    throw "The destination folder is unavailable: $Destination. Connect the drive, then run this file again."
}
$DeliveryRoot = (Resolve-Path -LiteralPath $DeliveryRoot).Path
$manifest = Get-Content -LiteralPath (Join-Path $DeliveryRoot 'manifest.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$filesRoot = Join-Path $DeliveryRoot 'files'
$results = @()
foreach ($entry in $manifest.files) {
    $source = Get-ContainedPath $filesRoot $entry.path
    $target = Get-ContainedPath $Destination $entry.path
    $before = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($before -ne $entry.sha256) { throw "The delivery source changed: $($entry.path)" }
    $parent = Split-Path -Parent $target
    if (-not (Test-Path -LiteralPath $parent)) {
        New-Item -ItemType Directory -Path $parent -Force | Out-Null
    }
    Copy-Item -LiteralPath $source -Destination $target -Force
    $after = (Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($after -ne $before) { throw "SHA-256 mismatch: $($entry.path)" }
    $results += [PSCustomObject]@{ path = $entry.path; sha256 = $after; matched = $true }
}
$record = [PSCustomObject]@{
    destination = $Destination
    copied = $results.Count
    deleted = 0
    cloudUploadVerified = $false
    files = $results
}
$record | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $DeliveryRoot 'sync-result.json') -Encoding UTF8
Write-Output "Copied and verified $($results.Count) files. No files were deleted. Cloud upload has not been verified."
