$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot

Write-Host "[check] Node"
node --version
npm --version

Write-Host "[check] Conda env"
conda env list

Write-Host "[check] Worker core packages"
conda run -n hbzz python -m pip list | Select-String -Pattern "paddleocr|paddlepaddle|opencv|mss|rapidfuzz|pydirectinput|pywin32|pyinstaller"

Write-Host "[check] Running worker unit tests"
conda run --no-capture-output -n hbzz python -m unittest discover -s (Join-Path $projectRoot "worker\tests")

Write-Host "[check] Running frontend typecheck"
Push-Location $projectRoot
try {
  npm run typecheck
}
finally {
  Pop-Location
}

Write-Host "[check] Completed"
