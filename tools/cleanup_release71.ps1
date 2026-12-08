param([switch]$Apply, [switch]$CachesOnly)
# The one-time cleanup is closed. Keep the existing audit and all files.
$ErrorActionPreference = 'Stop'
if ($Apply -or $CachesOnly) { throw 'Cleanup is closed. No files changed. Historical and backup files must be preserved.' }
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$files = @(Get-ChildItem -LiteralPath (Join-Path $root 'dist') -Force)
if ($files.Count -ne 1 -or $files[0].Name -ne 'awqati-7.1.0.nvda-addon' -or $files[0].PSIsContainer) {
    throw 'Expected exactly one final package in local dist'
}
Write-Output 'Local dist is complete: awqati-7.1.0.nvda-addon. No cleanup operations remain.'
