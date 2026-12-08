param([switch]$Sync)
# Copy-only synchronization. Historical files and independent backups are protected.
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$target = (Resolve-Path -LiteralPath 'G:\ملفاتي\إضافة أوقاتي').Path.TrimEnd('\')
if ($target -ne 'G:\ملفاتي\إضافة أوقاتي') { throw 'Unexpected destination' }
$out = Join-Path $root 'docs\release_7_1_0\closure'
function Digest([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Destination([string]$relative) {
    $full = [IO.Path]::GetFullPath((Join-Path $target $relative))
    if (-not $full.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Outside project destination' }
    if ($relative -match '(^|[\\/])(backups|delivery-local|\.git)([\\/]|$)') { throw 'Protected archive location' }
    $ancestor = $full
    while ($ancestor.Length -ge $target.Length) {
        if (Test-Path -LiteralPath $ancestor) {
            if ((Get-Item -LiteralPath $ancestor).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Linked destination' }
        }
        if ($ancestor -eq $target) { break }
        $ancestor = [IO.Path]::GetDirectoryName($ancestor)
    }
    return $full
}
$files = @(Get-ChildItem -LiteralPath $root -File | Where-Object {
    $_.Extension -in @('.md','.tpl') -or $_.Name -in @('buildVars.py','sconstruct','requirements-build.txt','COPYING.txt','.gitignore','.gitattributes')
})
foreach ($name in @('addon','tests','tools','docs','data_sources','development_baseline/multipress-audit')) {
    $files += Get-ChildItem -LiteralPath (Join-Path $root $name) -Recurse -File | Where-Object {
        $_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -notin @('.pyc','.pyo') -and
        $_.Name -notin @('copy_only_plan.json','copy_only_sync.json')
    }
}
$files += Get-Item -LiteralPath (Join-Path $root 'dist\awqati-7.1.0.nvda-addon')
$changes = @()
foreach ($file in $files) {
    $relative = [IO.Path]::GetRelativePath($root,$file.FullName).Replace('\','/')
    $destination = Destination $relative
    $sha = Digest $file.FullName
    if (-not (Test-Path -LiteralPath $destination) -or (Digest $destination) -ne $sha) {
        $changes += [pscustomobject]@{path=$relative;sha256=$sha;bytes=$file.Length}
    }
}
[ordered]@{mode='copy-only';destination=$target;changedFiles=$changes;historicalFilesPreserved=$true} |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $out 'copy_only_plan.json') -Encoding utf8
if (-not $Sync) { Write-Output "Copy-only plan: $($changes.Count) new or changed files; no external writes."; exit 0 }
foreach ($entry in $changes) {
    $source = Join-Path $root $entry.path
    $destination = Destination $entry.path
    if ((Digest $source) -ne $entry.sha256) { throw 'Source changed during synchronization' }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
    [IO.File]::Copy($source,$destination,$true)
    if ((Digest $destination) -ne $entry.sha256) { throw "Copy mismatch: $($entry.path)" }
}
[ordered]@{successful=$true;mode='copy-only';copied=$changes;historicalFilesPreserved=$true;completedAtUtc=[DateTime]::UtcNow.ToString('o')} |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $out 'copy_only_sync.json') -Encoding utf8
Write-Output "Verified $($changes.Count) new or changed files. Historical and backup files preserved."
