# Compatibility launcher. Copy the canonical Main content into CHEIRON.
$target = Join-Path $PSScriptRoot '..\cheiron-procedures\main\procedure_4_main.ps1'
if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { throw "Canonical Main missing: $target" }
& $target
