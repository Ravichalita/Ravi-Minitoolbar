# Empacota sem fechar os documentos abertos no LibreOffice.
$ErrorActionPreference = 'Stop'
$ToolbarPython = Join-Path $env:ProgramFiles 'LibreOffice\program\python.exe'
if (-not (Test-Path -LiteralPath $ToolbarPython)) {
    $ToolbarPython = (Get-Command python -ErrorAction Stop).Source
}
& $ToolbarPython (Join-Path $PSScriptRoot 'package_oxt.py')
if ($LASTEXITCODE -ne 0) {
    throw "Falha ao empacotar a extensão (código $LASTEXITCODE)."
}
