$ErrorActionPreference = 'Stop'
$lines = "protocol=https`nhost=github.com`n`n" | git credential fill
$credential = @{}
foreach ($line in $lines) {
    if ($line.Contains('=')) {
        $parts = $line.Split('=', 2)
        $credential[$parts[0]] = $parts[1]
    }
}
$headers = @{Authorization = ('Bearer ' + $credential['password']); Accept = 'application/vnd.github+json'}
$api = 'https://api.github.com/repos/hutusnov/KLTN'
$run = Invoke-RestMethod "$api/actions/runs/48673419156" -Headers $headers
if ($run.status -ne 'completed') { throw 'Run is still active; do not restart or collect partial artifacts' }
if ($run.head_sha -ne 'c47db3d314b0f64974526d257d87453abbef31ef') { throw 'Unexpected source commit' }
$listing = Invoke-RestMethod "$api/actions/runs/48673419156/artifacts" -Headers $headers
foreach ($kind in @('lab', 'cleanup')) {
    $expected = if ($kind -eq 'lab') { 'aws-lab-48673419156-1' } else { 'aws-cleanup-48673419156-1' }
    $artifact = @($listing.artifacts | Where-Object { $_.name -eq $expected -and -not $_.expired })
    if ($artifact.Count -ne 1) { throw "Missing or ambiguous artifact: $expected" }
    $zip = Join-Path $PSScriptRoot "$kind.zip"
    $destination = Join-Path $PSScriptRoot $kind
    if ((Test-Path -LiteralPath $zip) -or (Test-Path -LiteralPath $destination)) { throw 'Output already exists; preserve evidence' }
    Invoke-WebRequest "$api/actions/artifacts/$($artifact[0].id)/zip" -Headers $headers -OutFile $zip
    Expand-Archive -LiteralPath $zip -DestinationPath $destination
}
$metadata = Get-Content (Join-Path $PSScriptRoot 'lab/export-verified.json') -Raw | ConvertFrom-Json
$archive = Join-Path $PSScriptRoot 'lab/evidence.tar.gz'
$actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $metadata.sha256 -or (Get-Item -LiteralPath $archive).Length -ne $metadata.bytes) {
    throw 'Evidence checksum or size mismatch'
}
$run | ConvertTo-Json -Depth 20 | Set-Content (Join-Path $PSScriptRoot 'github-run.json') -Encoding utf8
$listing | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $PSScriptRoot 'github-artifacts.json') -Encoding utf8
Write-Output "Export verified: $actual; $($metadata.bytes) bytes"
Get-Content (Join-Path $PSScriptRoot 'lab/failure.json') -ErrorAction SilentlyContinue
Get-Content (Join-Path $PSScriptRoot 'cleanup/cleanup.json')

