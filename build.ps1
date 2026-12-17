<#
.SYNOPSIS
  Builds Real World and Real World Asset Pack (Release) into bin/realworld_<version>.zip and bin/realworldassets_<version>.zip.
.PARAMETER Install
  Also copy both zips into %APPDATA%\VintagestoryData\Mods (older realworld_*.zip and realworldassets_*.zip there are removed first).
#>
param([switch]$Install)

$ErrorActionPreference = "Stop"
# the 64-bit SDK (an x86 dotnet earlier on PATH may lack the net10.0 SDK), else whatever dotnet is on PATH
$dotnet = "C:\Program Files\dotnet\dotnet.exe"
if (-not (Test-Path $dotnet)) { $dotnet = (Get-Command dotnet -ErrorAction Stop).Source }
$root = $PSScriptRoot
$version = (Get-Content (Join-Path $root "modinfo.json") -Raw | ConvertFrom-Json).version
$contentVersion = (Get-Content (Join-Path $root "realworldassets\modinfo.json") -Raw | ConvertFrom-Json).version

$rel = Join-Path $root "bin\Release"
if (Test-Path $rel) { Remove-Item -Recurse -Force $rel }
# modinfo.json's version names the zip (the csproj's own <Version> is only the default); RealWorld.csproj builds
# realworldassets/RealWorldAssets.csproj after itself, and that one names its zip from realworldassets/modinfo.json
& $dotnet build (Join-Path $root "RealWorld.csproj") -c Release -nologo -clp:NoSummary "-p:Version=$version"
if ($LASTEXITCODE -ne 0) { throw "build failed" }
$zips = @((Join-Path $root "bin\realworld_$version.zip"), (Join-Path $root "bin\realworldassets_$contentVersion.zip"))
foreach ($zip in $zips) {
    if (-not (Test-Path $zip)) { throw "no zip at $zip" }
    Write-Host "Built $zip"
}

if ($Install) {
    $mods = Join-Path $env:APPDATA "VintagestoryData\Mods"
    New-Item -ItemType Directory -Force $mods | Out-Null
    # (realworld_*.zip does not match realworldassets_*.zip)
    Get-ChildItem $mods -Filter "realworld_*.zip" | Remove-Item -Force
    Get-ChildItem $mods -Filter "realworldassets_*.zip" | Remove-Item -Force
    foreach ($zip in $zips) { Copy-Item $zip $mods }
    Write-Host "Installed both into $mods"
}
