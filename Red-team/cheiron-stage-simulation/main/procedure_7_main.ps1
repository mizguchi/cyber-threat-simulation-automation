$ErrorActionPreference = 'Stop'

try {
    $script = Join-Path $env:TEMP 'toughprogress_bas\plusinject_sim.py'

    if (-not (Test-Path -LiteralPath $script -PathType Leaf)) {
        throw "Script not found: $script"
    }

    & py -3.12 -u $script --safe-mode
    exit $LASTEXITCODE
} catch {
    Write-Output $_.Exception.Message
    exit 1
}
