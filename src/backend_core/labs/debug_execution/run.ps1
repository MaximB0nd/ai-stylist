$ErrorActionPreference = 'Stop'
Push-Location (Resolve-Path (Join-Path $PSScriptRoot '../../../..'))
try {
    docker build -t stylist-debug-pz05 -f src/backend_core/labs/debug_execution/Dockerfile .
    if ($LASTEXITCODE -ne 0) { throw 'Debugger image build failed' }
    docker run --rm --cap-add=SYS_PTRACE --security-opt seccomp=unconfined --mount "type=bind,source=$PWD,target=/work" stylist-debug-pz05
    if ($LASTEXITCODE -ne 0) { throw 'Debugger experiment failed' }
} finally {
    Pop-Location
}
