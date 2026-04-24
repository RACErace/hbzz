$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$workerDist = Join-Path $projectRoot "dist-worker"
$pyiDist = Join-Path $projectRoot "build\pyinstaller-dist"
$pyiWork = Join-Path $projectRoot "build\pyinstaller-work"

if (Test-Path $workerDist) {
  Remove-Item -Recurse -Force $workerDist
}
if (Test-Path $pyiDist) {
  Remove-Item -Recurse -Force $pyiDist
}
if (Test-Path $pyiWork) {
  Remove-Item -Recurse -Force $pyiWork
}

Write-Host "[build-worker] Installing worker build deps into hbzz env if missing..."
conda run -n hbzz python -m pip install -r (Join-Path $projectRoot "worker\requirements-worker.txt")
if ($LASTEXITCODE -ne 0) {
  throw "Worker dependency installation failed."
}

Write-Host "[build-worker] Building worker with PyInstaller..."
conda run --no-capture-output -n hbzz pyinstaller `
  --noconfirm `
  --clean `
  --distpath $pyiDist `
  --workpath $pyiWork `
  (Join-Path $projectRoot "worker.spec")
if ($LASTEXITCODE -ne 0) {
  throw "PyInstaller worker build failed. See the error trace above."
}

if (-not (Test-Path (Join-Path $pyiDist "hbzz-worker"))) {
  throw "PyInstaller finished without producing build\pyinstaller-dist\hbzz-worker."
}

New-Item -ItemType Directory -Force -Path $workerDist | Out-Null
Copy-Item -Recurse -Force (Join-Path $pyiDist "hbzz-worker") (Join-Path $workerDist "worker")

Write-Host "[build-worker] Worker packaged into dist-worker\worker"
