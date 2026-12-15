param([string]$Core=$env:SAFMC_HOME,[switch]$BuildOnly)
$ErrorActionPreference="Stop"
if (!$Core) { $Core=Join-Path $PSScriptRoot '../../SAFMC_SWARM_SLAM' }
$Core=(Resolve-Path -LiteralPath $Core).Path
$pin=(Get-Content "$PSScriptRoot/../firmware-revision.txt" -Raw).Trim()
if ((git -C $Core rev-parse HEAD) -ne $pin) { throw "Select the pinned firmware at $pin using -Core" }
Push-Location $PSScriptRoot
try {
$env:Path="$HOME/miniforge3/envs/cde1302-laptop/Library/bin;$env:Path"
$lib=Join-Path $Core "components/nanoslam"
$main=Join-Path $Core "main"
$files=(Get-Content "$lib/CMakeLists.txt" | Select-String '^    [a-z].*\.c$').Line.Trim() | ForEach-Object { Join-Path $lib $_ }
New-Item -ItemType Directory -Force build | Out-Null
gcc -O2 -shared "-Wl,--export-all-symbols" "-I$lib" "-I$lib/icp" "-I$lib/ls-slam" "-I$main" host.c "$main/motion_history.c" $files -static -lwinpthread -o build/host.dll
if ($LASTEXITCODE) { throw "Build failed" }
if ($BuildOnly) { return }
python simulate.py > build/trace.txt
if ($LASTEXITCODE) { throw "Simulation failed" }
if (Test-Path build/imageio_ffmpeg) {
    python -c "import sys; sys.path.insert(0,'build'); import runpy; runpy.run_path('video.py',run_name='__main__')"
} else {
    python video.py
}
if ($LASTEXITCODE) { throw "Video failed" }
} finally { Pop-Location }
