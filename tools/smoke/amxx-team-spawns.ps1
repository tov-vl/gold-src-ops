#Requires -Version 7.0

[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [string]$CacheDirectory
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $IsWindows) { throw 'Use the Windows AMXX compiler runner.' }

$cache = [IO.Path]::GetFullPath($CacheDirectory)
& (Join-Path $PSScriptRoot 'amxx-game-event-producer.ps1') -CacheDirectory $cache -Offline | Out-Null
$tools = Join-Path $cache 'amxx-1.10.0.5481/addons/amxmodx/scripting'
$reApi = '../reapi-5.24.0.300/addons/amxmodx/scripting/include'
$output = Join-Path $cache 'team-spawns'
New-Item -ItemType Directory -Force -Path $output | Out-Null

# Compile from the same layout on every runner so debug paths stay relative.
$sample = Join-Path $PSScriptRoot '../../samples/amxmodx-team-spawns'
Copy-Item -LiteralPath (Join-Path $sample 'team_spawn_points.inc') -Destination $output
Copy-Item -LiteralPath (Join-Path $sample 'goldsrcops_team_spawns.sma') -Destination $output
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'amxx-team-spawns.sma') -Destination $output

function Build-SpawnPlugin([string]$Name) {
    $binary = Join-Path $output "$Name.amxx"
    Push-Location -LiteralPath $output
    try {
        & "$tools/amxxpc.exe" "$Name.sma" '-i../amxx-1.10.0.5481/addons/amxmodx/scripting/include' "-i$reApi" "-o$binary" -E
        if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $binary).Length -eq 0) {
            throw "Team spawn compilation failed for $Name."
        }
        Get-FileHash -LiteralPath $binary -Algorithm SHA256
    }
    finally {
        Pop-Location
    }
}

Build-SpawnPlugin 'goldsrcops_team_spawns'
Build-SpawnPlugin 'amxx-team-spawns'
