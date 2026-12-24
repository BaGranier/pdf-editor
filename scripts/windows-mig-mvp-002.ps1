param([switch]$Mvp003)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repo = Split-Path -Parent $PSScriptRoot
$stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffZ')
$mission = if ($Mvp003) { 'MIG-MVP-003' } else { 'MIG-MVP-002' }
$proof = Join-Path $repo "data/output/$mission/windows-$stamp"
New-Item -ItemType Directory -Path $proof | Out-Null
Start-Transcript -Path (Join-Path $proof 'smoke.txt') | Out-Null

function Invoke-Checked {
    param([string]$Tool, [string[]]$Arguments)
    & $Tool @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Tool $Arguments returned $LASTEXITCODE"
    }
}

$previousConfig = $env:TAURI_CONFIG
$previousQaDir = $env:PDF_CORE_QA_DIR
$previousTarget = $env:CARGO_TARGET_DIR
Push-Location $repo
try {
    foreach ($tool in @('node', 'npm.cmd', 'cargo', 'rustc', 'cl', 'msbuild', 'dumpbin', 'python', 'qpdf')) {
        Get-Command $tool -ErrorAction Stop | Out-Null
    }
    if ((rustc -vV | Out-String) -notmatch 'host: x86_64-pc-windows-msvc') {
        throw 'Use an x64 MSVC Rust toolchain from an x64 Developer PowerShell.'
    }
    if (-not $env:LIBCLANG_PATH -or -not (Test-Path (Join-Path $env:LIBCLANG_PATH 'libclang.dll'))) {
        throw 'Set LIBCLANG_PATH to the LLVM bin directory containing libclang.dll.'
    }
    Invoke-Checked node @('--version')
    Invoke-Checked rustc @('-vV')
    Invoke-Checked msbuild @('-version', '-nologo')
    Invoke-Checked qpdf @('--version')
    Invoke-Checked python @('-c', 'import pypdf; print(pypdf.__version__); assert pypdf.__version__ == ''6.14.2''')
    Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber
    Invoke-Checked python @('-B', 'experiments/migration-native/MIG-MVP-002/verify.py')

    if ($Mvp003) {
        Invoke-Checked git @('rev-parse', 'HEAD')
        Invoke-Checked python @('-B', 'experiments/migration-native/MIG-MVP-003/verify.py')
        $env:CARGO_TARGET_DIR = Join-Path $repo '.cache/mvp003/windows-msvc'
    } else {
        $env:CARGO_TARGET_DIR = Join-Path $repo '.cache/mvp002/windows-msvc'
    }
    Invoke-Checked node @('experiments/migration-native/MIG-MVP-002/check-alignment.mjs')
    Invoke-Checked npm.cmd @('ci', '--prefix', 'apps/web')
    Invoke-Checked npm.cmd @('ci', '--prefix', 'apps/desktop')
    if ($Mvp003) {
        Invoke-Checked npm.cmd @('--prefix', 'apps/web', 'test', '--', '--run', 'src/native', 'src/editing/state.test.ts', 'src/components/FormLockToolbar.test.tsx')
    } else {
        Invoke-Checked npm.cmd @('--prefix', 'apps/web', 'test', '--', '--run', 'src/native/native.test.ts')
    }
    $priorBuilds = @(Get-ChildItem 'apps/desktop/build' -Directory -Filter 'native-mvp-*' -Name -ErrorAction SilentlyContinue)
    Invoke-Checked npm.cmd @('--prefix', 'apps/desktop', 'run', 'native:build')
    $builds = @(Get-ChildItem 'apps/desktop/build' -Directory -Filter 'native-mvp-*' |
        Where-Object { $_.Name -notin $priorBuilds })
    if ($builds.Count -ne 1) { throw 'Expected one new native build.' }
    $binary = Join-Path $builds[0].FullName 'pdf-studio-local.exe'
    Get-FileHash $binary -Algorithm SHA256 | Format-List
    Invoke-Checked dumpbin @('/nologo', '/dependents', $binary)

    $env:TAURI_CONFIG = Get-Content -Raw 'apps/desktop/src-tauri/tauri.native.conf.json'
    $env:PDF_CORE_QA_DIR = $proof
    Push-Location 'apps/desktop/src-tauri'
    try {
        Invoke-Checked cargo @('test', '--workspace', '--locked', '--features', 'native-mvp')
    } finally { Pop-Location }

    foreach ($source in @('pages', 'complex', 'geometry')) {
        Invoke-Checked python @('-B', 'experiments/migration-native/MIG-MVP-002/verify.py', '--source', $source, (Join-Path $proof "$source.pdf"))
    }
    if ($Mvp003) {
        Invoke-Checked python @('-B', 'experiments/migration-native/MIG-MVP-003/verify.py', $proof)
        Invoke-Checked npm.cmd @('--prefix', 'apps/web', 'run', 'typecheck:e2e')
    }
    $priorRuns = @(Get-ChildItem 'data/output/MIG-MVP-002' -Directory -Filter 'desktop-*' -Name)
    Invoke-Checked npm.cmd @('--prefix', 'apps/desktop', 'run', 'native:qa')
    $newRuns = @(Get-ChildItem 'data/output/MIG-MVP-002' -Directory -Filter 'desktop-*' |
        Where-Object { $_.Name -notin $priorRuns })
    if ($newRuns.Count -ne 1) { throw 'Expected one new copy from WebView QA.' }
    $qaRun = $newRuns[0]
    Invoke-Checked python @('-B', 'experiments/migration-native/MIG-MVP-002/verify.py', '--source', 'complex', (Join-Path $qaRun.FullName 'copy.pdf'))
    if ($Mvp003) {
        $edited = Join-Path $qaRun.FullName 'edited/copy.pdf'
        Invoke-Checked python @('-B', 'experiments/migration-native/MIG-MVP-003/verify.py', '--desktop', $edited)
        # verify.py reads both siblings and compares the radio parent, kids and appearances.
        Get-FileHash $edited -Algorithm SHA256 | Format-List
        Get-FileHash (Join-Path $qaRun.FullName 'radio/copy.pdf') -Algorithm SHA256 | Format-List
        Write-Host "MIG-MVP-003 WebView2 copies: $($qaRun.FullName)"
    }
    Write-Host "PASS build x64 MSVC, archives MuPDF, suites Rust/TS, WebView2 et oracles. Preuves $proof"
} catch {
    Write-Host "FAIL. Preuves $proof"
    throw
} finally {
    Pop-Location
    $env:TAURI_CONFIG = $previousConfig
    $env:PDF_CORE_QA_DIR = $previousQaDir
    $env:CARGO_TARGET_DIR = $previousTarget
    Stop-Transcript | Out-Null
}
