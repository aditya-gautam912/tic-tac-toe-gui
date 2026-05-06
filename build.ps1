param(
    [switch]$Clean
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

if ($Clean) {
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "$projectRoot\build"
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue "$projectRoot\dist"
}

python -m pip install -r requirements.txt
python -m PyInstaller --clean --noconfirm tic_tac_toe.spec

Write-Host "Build complete. Executable available under dist\ProfessionalTicTacToe\"
