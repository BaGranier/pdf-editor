# Developer PowerShell x64, from the repository root. No dependency installation
# beyond the two locked npm workspaces and the existing Cargo build.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
& (Join-Path $PSScriptRoot 'windows-mig-mvp-002.ps1') -Mvp003
