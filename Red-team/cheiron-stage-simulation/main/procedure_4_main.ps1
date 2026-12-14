$ErrorActionPreference = 'Stop'
try {
    $base = Join-Path $env:TEMP 'toughprogress_bas'
    $script = Join-Path $base 'zip_validate_extract.py'
    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
        throw "Missing execution module: $script. Run deploy.cmd as the Agent account."
    }
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw 'Python Launcher (py) is unavailable to this Agent account.'
    }
    & py -3 $script
    $resultCode = $LASTEXITCODE
    if ($null -eq $resultCode) { throw 'Python exit code is unavailable.' }
    exit $resultCode
} catch {
    Write-Output $_.Exception.Message
    exit 1
}
