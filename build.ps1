# PowerShell 7. Stage files in a new directory without installing or launching anything.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Managed,
    [string]$ILRepack = "$env:USERPROFILE\.dotnet\tools\ilrepack.exe",
    [string]$NpmCli
)
$ErrorActionPreference='Stop'
$managedPath=(Resolve-Path -LiteralPath $Managed).Path
$repack=(Resolve-Path -LiteralPath $ILRepack).Path
if (!(Test-Path -LiteralPath (Join-Path $managedPath 'Game.dll'))) { throw 'Expected Cities2_Data\Managed' }
$airi=Join-Path $PSScriptRoot '.build\airi'
if (!(Test-Path -LiteralPath "$airi\Mod\airimayor.csproj")) { throw 'Run python prepare.py first.' }
$out=Join-Path $PSScriptRoot ('.build\stage-'+[guid]::NewGuid().ToString('N'))
$dest=Join-Path $out 'Mods\airimayor'
$prior=$env:CSII_USERDATAPATH
Push-Location -LiteralPath $airi
try {
    $env:CSII_USERDATAPATH=$out
    dotnet build Mod/airimayor.csproj -c Release "-p:PGXManaged=$managedPath" -v:q
    if($LASTEXITCODE){throw 'Mod build failed'}
    if($NpmCli){
        node $NpmCli ci --prefix Mod/UI --no-fund --no-audit --ignore-scripts
        if($LASTEXITCODE){throw 'UI dependency installation failed'}
        node $NpmCli run build --prefix Mod/UI
    }else{
        npm.cmd ci --prefix Mod/UI --no-fund --no-audit --ignore-scripts
        if($LASTEXITCODE){throw 'UI dependency installation failed'}
        npm.cmd run build --prefix Mod/UI
    }
    if($LASTEXITCODE -or !(Test-Path -LiteralPath $dest)){throw 'UI build failed'}
    $dlls=@(Get-ChildItem -LiteralPath 'Mod\bin\Release\net48' -Filter '*.dll' -File)
    if($dlls.Name -match '^(Unity|Colossal|Game\.dll|mscorlib)'){throw 'Unexpected game DLL'}
    $dlls|Copy-Item -Destination $dest
    & .\Mod\merge-deps.ps1 -DeployDir $dest -GameManaged $managedPath -IlRepackPath $repack
    if((Get-ChildItem -LiteralPath $dest -Filter '*.dll' -File).Count -ne 1){throw 'Check merged assemblies'}
    Copy-Item -LiteralPath "$PSScriptRoot\NOTICE","$PSScriptRoot\LICENSE","$PSScriptRoot\licenses" -Destination $dest -Recurse
    Write-Host "Staged for local testing only: $dest"
} finally {
    Pop-Location
    $env:CSII_USERDATAPATH=$prior
}
