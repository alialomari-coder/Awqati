param([switch]$Sync)
# Copy-only source delivery. No delete/move, no package or profile writes.
$ErrorActionPreference = 'Stop'
$root = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$target = (Resolve-Path -LiteralPath 'G:\ملفاتي\إضافة أوقاتي').Path.TrimEnd('\')
if ($target -ne 'G:\ملفاتي\إضافة أوقاتي') { throw 'Unexpected destination' }
$out = Join-Path $root 'docs\weather_task2'
function Digest([string]$path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
function Destination([string]$relative) {
    $full = [IO.Path]::GetFullPath((Join-Path $target $relative))
    if (-not $full.StartsWith($target + '\', [StringComparison]::OrdinalIgnoreCase)) { throw 'Outside project destination' }
    if ($relative -match '(^|[\\/])(backups|delivery-local|development_baseline|dist|\.git)([\\/]|$)') { throw 'Protected archive location' }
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
# Deliver this task's complete change set and evidence. Previously synchronized
# unrelated archives/data are not read or written again.
$relativeFiles = @(
    'STATUS.md','changelog.md','docs/WEATHER_SERVICE_STUDY.md','docs/WEATHER_TASK2_REPORT.md',
    'docs/WEATHER_SHORTCUTS.md','docs/دليل_أوقاتي_العربي_المعتمد.md',
    'docs/weather_task2_initial.log','docs/weather_task2_tests.log',
    'addon/doc/ar/readme.md','addon/doc/ar/readme.html','addon/doc/en/readme.md','addon/doc/en/readme.html',
    'addon/locale/ar/LC_MESSAGES/nvda.po','addon/locale/ar/LC_MESSAGES/nvda.mo',
    'tests/test_weather.py','tests/test_weather_presses.py','tests/support/weather_fixtures.py',
    'tests/test_settings_repository.py','tests/test_settings_service.py','tests/test_task33_settings.py','tests/test_command_cleanup.py'
)
foreach ($relative in @('domain/weather.py','domain/settings.py','infrastructure/weather_provider.py',
    'infrastructure/settings_repository.py','application/weather_service.py','application/weather_formatters.py',
    'nvda_adapter/weather_control.py','nvda_adapter/weather_settings.py','nvda_adapter/plugin.py',
    'nvda_adapter/commands.py','nvda_adapter/settings_panel.py','nvda_adapter/settings_sections.py','nvda_adapter/ui.py')) {
    $relativeFiles += 'addon/globalPlugins/awqati/' + $relative
}
foreach ($name in @('run_weather_checks.py','weather_live_check.py','weather_nvda_probe.py',
    'run_weather_nvda_checks.py','run_weather_clipboard_checks.py','verify_weather_preservation.py',
    'prepare_weather_resources.py','document_weather_task2.py','sync_weather_task2.ps1','verify_weather_cloud.py')) {
    $relativeFiles += 'tools/' + $name
}
$files = @($relativeFiles | ForEach-Object { Get-Item -LiteralPath (Join-Path $root $_) })
$files += Get-ChildItem -LiteralPath $out -Recurse -File | Where-Object { $_.Name -notin @('drive_plan.json','drive_sync.json') }
$changes = @()
$inventory = @()
foreach ($file in $files) {
    $relative = [IO.Path]::GetRelativePath($root,$file.FullName).Replace('\','/')
    $destination = Destination $relative
    $sha = Digest $file.FullName
    $entry = [pscustomobject]@{path=$relative;sha256=$sha;bytes=$file.Length}
    $inventory += $entry
    if (-not (Test-Path -LiteralPath $destination) -or (Digest $destination) -ne $sha) { $changes += $entry }
    if ($inventory.Count % 10 -eq 0) { Write-Output "Checked $($inventory.Count) task files." }
}
[ordered]@{mode='copy-only';destination=$target;changedFiles=$changes;historicalFilesPreserved=$true} |
    ConvertTo-Json -Depth 6 | Set-Content -LiteralPath (Join-Path $out 'drive_plan.json') -Encoding utf8
if (-not $Sync) { Write-Output "Plan: $($changes.Count) changed files, $($inventory.Count) files checked; no external writes."; exit 0 }
foreach ($entry in $changes) {
    $source = Join-Path $root $entry.path
    $destination = Destination $entry.path
    if ((Digest $source) -ne $entry.sha256) { throw 'Source changed during synchronization' }
    [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($destination)) | Out-Null
    [IO.File]::Copy($source,$destination,$true)
    if ((Digest $destination) -ne $entry.sha256) { throw "Copy mismatch: $($entry.path)" }
}
foreach ($entry in $inventory) {
    if ((Digest (Join-Path $root $entry.path)) -ne $entry.sha256 -or
        (Digest (Destination $entry.path)) -ne $entry.sha256) { throw "Final inventory mismatch: $($entry.path)" }
}
$result = [ordered]@{successful=$true;mode='copy-only';destination=$target;copiedCount=$changes.Count;verifiedCount=$inventory.Count;files=$inventory;historicalFilesPreserved=$true;packagesUntouched=$true;completedAtUtc=[DateTime]::UtcNow.ToString('o');scope='Google Drive mounted folder readback; server-side availability is a separate check'}
$receipt = Join-Path $out 'drive_sync.json'
$result | ConvertTo-Json -Depth 6 | Set-Content -LiteralPath $receipt -Encoding utf8
$receiptTarget = Destination 'docs/weather_task2/drive_sync.json'
[IO.File]::Copy($receipt,$receiptTarget,$true)
if ((Digest $receipt) -ne (Digest $receiptTarget)) { throw 'Receipt mismatch' }
Write-Output "Verified $($inventory.Count) file hashes; copied $($changes.Count). No deletion, archives and stable packages preserved."
