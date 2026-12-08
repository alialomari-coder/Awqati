$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$output = Join-Path $root 'docs/lunar_horizon_task21'
$cases = Get-Content -LiteralPath (Join-Path $output 'cases.json') -Raw | ConvertFrom-Json
# Fetch whole UTC dates, then convert EACH event with bundled IANA rules in
# the Python verifier. USNO's fixed timezone option cannot model DST folds.
$requests = foreach ($case in $cases) {
    foreach ($offset in -1..1) {
        $date = [datetime]::ParseExact($case.date, 'yyyy-MM-dd', $null).AddDays($offset).ToString('yyyy-MM-dd')
        [pscustomobject]@{ site=$case.site; date=$date; lat=$case.latitude; lon=$case.longitude }
    }
}
$requests | ForEach-Object -Parallel {
    $item = $_
    $folder = $using:output
    $lat = $item.lat.ToString([cultureinfo]::InvariantCulture)
    $lon = $item.lon.ToString([cultureinfo]::InvariantCulture)
    $url = "https://aa.usno.navy.mil/api/rstt/oneday?date=$($item.date)&coords=$lat,$lon&tz=0"
    $name = ($item.site -replace ' ', '_') + '_' + $item.date + '.json'
    $path = Join-Path $folder $name
    if (-not (Test-Path -LiteralPath $path)) {
        Invoke-WebRequest -Uri $url -OutFile $path -TimeoutSec 45
    }
    $body = Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
    if ($body.error -or -not $body.properties.data.moondata) { throw "Invalid USNO data: $name" }
    [pscustomobject]@{ file=$name; url=$url; saved_at_utc=(Get-Item -LiteralPath $path).LastWriteTimeUtc.ToString('o'); sha256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() }
} -ThrottleLimit 4 | Sort-Object file -Unique | ConvertTo-Json -Depth 4 |
    Set-Content -LiteralPath (Join-Path $output 'reference_manifest.json') -Encoding utf8
Write-Output 'Saved USNO UTC responses and SHA-256 request manifest.'
