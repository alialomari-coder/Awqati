# Remove only verified generated outputs within this project. Keep evidence first.
$ErrorActionPreference = 'Stop'
$workspace = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
$evidenceRoot = Join-Path $workspace 'docs\historical_converter_task6\retained_profile_evidence'
New-Item -ItemType Directory -Path $evidenceRoot -Force | Out-Null
$targets = @(
    Get-ChildItem -LiteralPath (Join-Path $workspace 'development_baseline') -Directory |
        Where-Object { $_.Name -like 'task3-live-*' -or $_.Name -like 'final5-package-*' }
)
foreach ($relative in @('build', 'development_baseline\release7-clipboard-package', 'development_baseline\nvda-2026.1-prepare-profile')) {
    $target = Join-Path $workspace $relative
    if (Test-Path -LiteralPath $target) { $targets += Get-Item -LiteralPath $target }
}
foreach ($relative in @('addon', 'tests', 'tools', '.build-deps')) {
    $targets += Get-ChildItem -LiteralPath (Join-Path $workspace $relative) -Directory -Filter '__pycache__' -Recurse
}
if (Test-Path -LiteralPath (Join-Path $workspace '__pycache__')) {
    $targets += Get-Item -LiteralPath (Join-Path $workspace '__pycache__')
}
$rows = @()
foreach ($item in ($targets | Sort-Object FullName -Unique)) {
    $resolved = (Resolve-Path -LiteralPath $item.FullName).Path
    if (-not $resolved.StartsWith($workspace + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw "Outside workspace: $resolved"
    }
    if (($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Refusing reparse point: $resolved" }
    $files = @(Get-ChildItem -LiteralPath $resolved -File -Recurse)
    if ($item.Name -like 'task3-live-*' -or $item.Name -eq 'nvda-2026.1-prepare-profile') {
        $retained = Join-Path $evidenceRoot $item.Name
        New-Item -ItemType Directory -Path $retained -Force | Out-Null
        foreach ($name in @('nvda.log', 'install.log', 'acceptance.log', 'ui.log', 'prepare.log', 'live-result.json', 'old-runtime-settings.json', 'nvda.ini', 'desktop-preflight.json', 'package-inventory.json')) {
            $source = Join-Path $resolved $name
            if (Test-Path -LiteralPath $source) { Copy-Item -LiteralPath $source -Destination (Join-Path $retained $name) }
        }
    }
    $rows += [pscustomobject]@{ path = $resolved; files = $files.Count; bytes = ($files | Measure-Object Length -Sum).Sum; reason = 'Generated test profile, staging output or Python cache' }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
foreach ($relative in @('tools\prepare_release7.py', 'development_baseline\nvda_2026.1.exe', '.sconsign.dblite')) {
    $target = Join-Path $workspace $relative
    if (Test-Path -LiteralPath $target) {
        $resolved = (Resolve-Path -LiteralPath $target).Path
        if (-not $resolved.StartsWith($workspace + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Outside workspace' }
        $item = Get-Item -LiteralPath $resolved
        $rows += [pscustomobject]@{ path = $resolved; files = 1; bytes = $item.Length; reason = 'Completed one-time helper or reproducible intermediate' }
        Remove-Item -LiteralPath $resolved -Force
    }
}
$result = [pscustomobject]@{
    removed = $rows
    removedFiles = ($rows | Measure-Object files -Sum).Sum
    removedBytes = ($rows | Measure-Object bytes -Sum).Sum
    retained = @('Source, tests, maintenance tools and all task reports', '6.0.0 stable archive and 7.0.0 final archive', 'Existing Python/wx and reusable NVDA 2026.1 portable runtime', 'Historical backups, data sources and old delivery ZIPs of uncertain uniqueness', 'Personal settings and all Google Drive files untouched by cleanup')
}
$result | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $workspace 'docs\historical_converter_task6\cleanup.json') -Encoding utf8
Write-Output "Removed $($rows.Count) generated paths; retained test evidence."
