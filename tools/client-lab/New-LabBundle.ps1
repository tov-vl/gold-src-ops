#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ProfilePath,
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [string]$GunsBaselinePath,
    [string]$RendererRecoveryPlanPath,
    [string]$FirstSpawnPlanPath
)
$ErrorActionPreference = 'Stop'
Import-Module (Join-Path $PSScriptRoot 'Lab.Tooling.psm1') -Force
$profile = Read-LabProfile $ProfilePath
$output = Assert-LabOutputPath $OutputDirectory
if (Test-Path -LiteralPath $output) { throw 'Never overwrite a generated bundle; use a fresh directory.' }
$tokens = @{SOURCE_IPV4=$profile.sourceAddress;TARGET_IPV4=$profile.targetAddress;TARGET_NAME=$profile.targetName;FIXTURE_NAME=$profile.fixtureName}
$tokens.RENDERER_RECOVERY_PLAN=''
if($RendererRecoveryPlanPath){
    $item=Get-Item -LiteralPath $RendererRecoveryPlanPath
    if($item.Length -gt 4096 -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Invalid renderer recovery review.'}
    $bytes=[IO.File]::ReadAllBytes($item.FullName)
    $plan=(New-Object Text.UTF8Encoding($false,$true)).GetString($bytes)|ConvertFrom-Json
    if((@($plan.PSObject.Properties.Name|Sort-Object)-join ',') -cne 'bytes,completedUtc,createdUtc,gamePid,gameStartedUtc,jobId,modifiedUtc,operationId,schema,sha256' -or
        $plan.schema -ne 1 -or $plan.sha256 -cnotmatch '\A[0-9a-f]{64}\z' -or
        $plan.bytes -lt 1 -or $plan.bytes -gt 4MB){throw 'Renderer recovery review differs.'}
    [void][guid]::ParseExact($plan.operationId,'D');[void][guid]::ParseExact($plan.jobId,'D')
    $tokens.RENDERER_RECOVERY_PLAN=[Convert]::ToBase64String($bytes)
}
$guns = @{}
if ($GunsBaselinePath) {
    $item=Get-Item -LiteralPath $GunsBaselinePath
    if($item.Length -gt 65536 -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Invalid weapons baseline file.'}
    $baseline = Get-Content -LiteralPath $GunsBaselinePath -Raw | ConvertFrom-Json
    if ($baseline.schema -ne 1 -or $baseline.imagesReviewed -isnot [bool] -or -not $baseline.imagesReviewed -or @($baseline.profiles).Count -ne 8) { throw 'Eight reviewed weapons baselines required.' }
    foreach ($entry in $baseline.profiles) {
        if ($entry.key -isnot [string] -or $entry.sha256 -isnot [string] -or
            $entry.key -cnotmatch '\A(primary-default|pistol-default|primary-selected|pistol-selected)-(ru|en)\z' -or
            $entry.sha256 -cnotmatch '\A[0-9A-F]{64}\z' -or $guns.ContainsKey($entry.key)) { throw 'Weapons baseline differs.' }
        $guns[$entry.key] = $entry.sha256
    }
    if(@($guns.Values|Select-Object -Unique).Count -ne 8){throw 'Weapons baseline identities must be distinct.'}
}
$orderedGuns=[ordered]@{}
if($guns.Count){foreach($language in @('ru','en')){foreach($name in @('primary-default','pistol-default','primary-selected','pistol-selected')){
    $key=$name+'-'+$language;$orderedGuns[$key]=$guns[$key]
}}}
$tokens.GUNS_BASELINES = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($orderedGuns | ConvertTo-Json -Compress)))
$tokens.FIRST_SPAWN_PLAN = ''
if ($FirstSpawnPlanPath) {
    $item = Get-Item -LiteralPath $FirstSpawnPlanPath
    if ($item.PSIsContainer -or $item.Length -gt 4096 -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Invalid first-spawn plan file.'
    }
    $plan = [IO.File]::ReadAllText($item.FullName) | ConvertFrom-Json
    Assert-LabShape $plan @('schema','id','expiresUtc','address','port','name')
    if (($plan.schema -isnot [int] -and $plan.schema -isnot [long]) -or $plan.schema -ne 1 -or
        $plan.id -isnot [string] -or $plan.id -cnotmatch '\A[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}\z' -or
        [guid]$plan.id -eq [guid]::Empty -or $plan.name -isnot [string] -or $plan.name -cnotmatch '\A[A-Za-z0-9][A-Za-z0-9 ._-]{1,61}[A-Za-z0-9]\z' -or
        ($plan.port -isnot [int] -and $plan.port -isnot [long]) -or $plan.port -notin @(27015,27025) -or $guns.Count -ne 8) {
        throw 'First-spawn plan requires a fixed job, server and eight reviewed weapons baselines.'
    }
    $ip = $null
    if ($plan.address -isnot [string] -or ![Net.IPAddress]::TryParse($plan.address, [ref]$ip) -or
        $ip.AddressFamily -ne [Net.Sockets.AddressFamily]::InterNetwork -or $plan.address -cne $ip.ToString()) {
        throw 'First-spawn endpoint must be a canonical IPv4 address.'
    }
    $octets = $ip.GetAddressBytes()
    if ($octets[0] -in @(0,127) -or $octets[0] -ge 224 -or ($plan.port -eq 27025 -and $plan.address -cne $profile.sourceAddress)) {
        throw 'First-spawn endpoint is outside the fixed game or fixture route.'
    }
    $expires = if ($plan.expiresUtc -is [DateTime]) { $plan.expiresUtc.ToUniversalTime() } else {
        [DateTime]::ParseExact($plan.expiresUtc, 'yyyy-MM-ddTHH:mm:ssZ', [Globalization.CultureInfo]::InvariantCulture,
            [Globalization.DateTimeStyles]'AssumeUniversal,AdjustToUniversal')
    }
    $now = [DateTime]::UtcNow
    if ($expires -le $now -or $expires -gt $now.AddMinutes(45)) { throw 'First-spawn plan must expire within 45 minutes.' }
    $plan.expiresUtc = $expires.ToString('yyyy-MM-ddTHH:mm:ssZ', [Globalization.CultureInfo]::InvariantCulture)
    # Bind capacity to the reviewed route. It is not a caller-supplied plan field.
    $capacity = if ($plan.port -eq 27015) { 32 } else { 4 }
    $plan | Add-Member -NotePropertyName maxPlayers -NotePropertyValue $capacity
    $tokens.FIRST_SPAWN_PLAN = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($plan | ConvertTo-Json -Compress)))
}
$scenario = Join-Path $PSScriptRoot 'templates/scenario/FirstSpawn.ps1.in'
$tokens.FIRST_SPAWN_SCENARIO = Expand-LabTemplate ([IO.File]::ReadAllText($scenario)) $tokens
$scenario = Join-Path $PSScriptRoot 'templates/scenario/MapCycle.ps1.in'
$tokens.MAP_CYCLE_SCENARIO = Expand-LabTemplate ([IO.File]::ReadAllText($scenario)) $tokens
New-Item -ItemType Directory -Path $output -ErrorAction Stop | Out-Null
foreach ($area in @('code','controller','updater')) {
    $destination = if ($area -eq 'controller') { Join-Path $output 'kit' } else { Join-Path $output ('kit/' + $area) }
    New-Item -ItemType Directory -Path $destination -Force | Out-Null
    foreach ($source in @(Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot ('templates/' + $area)) -File)) {
        if ($source.Extension -cne '.in' -or ($source.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Unexpected source template.' }
        $name = $source.Name.Substring(0, $source.Name.Length - 3)
        $text = Expand-LabTemplate ([IO.File]::ReadAllText($source.FullName)) $tokens
        [IO.File]::WriteAllText((Join-Path $destination $name), $text, (New-Object Text.UTF8Encoding($false)))
    }
}
Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'native/Rules.Input.cs') -Destination (Join-Path $output 'kit/code/Rules.Input.cs')
$files = @(Get-ChildItem -LiteralPath (Join-Path $output 'kit/code') -File | Sort-Object Name | ForEach-Object {
    @{name=$_.Name;sha256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash;bytes=$_.Length}
})
if ($files.Count -ne 9) { throw 'Exact nine-file runner required.' }
$oversized = @($files | Where-Object { $_.bytes -gt 131072 })
if ($oversized.Count) {
    throw ('Runner file exceeds the signed updater limit of 131072 bytes: ' + ($oversized.name -join ', '))
}
[IO.File]::WriteAllText((Join-Path $output 'code-hashes.json'), (@{files=$files} | ConvertTo-Json -Depth 5))
[IO.File]::WriteAllText((Join-Path $output 'profile.json'), ($profile | ConvertTo-Json -Depth 5))
$policy = @{targetName=$profile.targetName;targetAddress=$profile.targetAddress;sourceAddress=$profile.sourceAddress;port=2222;
    sessionId=$profile.sessionId;leaseMode='manual';expiresUtc=$null;gameRoot=$profile.gameRoot;steamRoot=$profile.steamRoot;
    gameUserSid=$profile.gameUserSid;gameSessionId=$profile.gameSessionId;panelsEnabled=$true;serverAddress=$profile.sourceAddress;
    serverPort=27025;serverName=$profile.fixtureName;serverMap='de_dust2'}
[IO.File]::WriteAllText((Join-Path $output 'policy.example.json'), ($policy | ConvertTo-Json -Depth 5))
# This is local preparation only. No permission, task, account, connection or game is created.
@{schema=1;status='prepared-not-installed';revision=16;directory=$output;runnerFiles=9;networkUsed=$false;runtimeChanged=$false} | ConvertTo-Json
