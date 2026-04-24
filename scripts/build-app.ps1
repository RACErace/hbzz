$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot

Push-Location $projectRoot
try {
  Write-Host "[build-app] Installing Node dependencies..."
  npm install

  Write-Host "[build-app] Building renderer + electron main..."
  npm run build

  Write-Host "[build-app] Packaging worker..."
  powershell -ExecutionPolicy Bypass -File (Join-Path $projectRoot "scripts\build-worker.ps1")

  Write-Host "[build-app] Building Electron installer..."
  npx electron-builder --win nsis
}
finally {
  Pop-Location
}

