#requires -Version 7.0
param([Parameter(Mandatory)][string]$Workspace,[Parameter(Mandatory)][string]$ToolRoot)
$ErrorActionPreference='Stop'

$jobId='b4527100-0000-4000-8000-000000000001'
. (Join-Path $Workspace 'kit/code/Lab.Common.ps1')
. (Join-Path $Workspace 'kit/code/Diagnostics.ps1')
. (Join-Path $Workspace 'kit/code/Interaction.ps1')
$blocked=$false
try { $null=ConvertFrom-LabRunnerCommand "public-first-spawn $jobId" } catch { $blocked=$true }
if(!$blocked){throw 'Default bundle admitted first spawn.'}

$checks=Join-Path $Workspace 'checks'
$planPath=Join-Path $checks 'first-spawn-plan.json'
$baselinePath=Join-Path $checks 'first-spawn-weapons.json'
$bundle=Join-Path $checks 'first-spawn-bundle'
$profiles=@(foreach($language in 'ru','en'){
    foreach($key in 'primary-default','pistol-default','primary-selected','pistol-selected'){
        $name="$key-$language"
        $hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::ASCII.GetBytes($name)))
        @{key=$name;sha256=$hash}
    }
})
@{schema=1;imagesReviewed=$true;profiles=$profiles} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $baselinePath
$builder=Join-Path $ToolRoot 'New-LabBundle.ps1'
$inputs=@{ProfilePath=(Join-Path $ToolRoot 'examples/profile.example.json');GunsBaselinePath=$baselinePath}
$plan=@{schema=1;id=$jobId;expiresUtc=[DateTime]::UtcNow.AddMinutes(40).ToString('yyyy-MM-ddTHH:mm:ssZ');
    address='192.0.2.10';port=27015;name='First Spawn Test'}
$plan | ConvertTo-Json | Set-Content -LiteralPath $planPath
& $builder @inputs -FirstSpawnPlanPath $planPath -OutputDirectory $bundle | Out-Null
$lanBundle=Join-Path $checks 'first-spawn-lan'
$lanPath=Join-Path $checks 'first-spawn-lan.json'
$lanPlan=$plan.Clone()
$lanPlan.address=(Read-LabJson $inputs.ProfilePath).sourceAddress
$lanPlan.port=27025
$lanPlan.name='First Spawn LAN'
$lanPlan | ConvertTo-Json | Set-Content -LiteralPath $lanPath
& $builder @inputs -FirstSpawnPlanPath $lanPath -OutputDirectory $lanBundle | Out-Null
# The longest allowed address and name must still fit the signed updater's file limit.
$longPlan=$plan.Clone()
$longPlan.address='192.168.254.254'
$longPlan.name='P' * 63
$longPath=Join-Path $checks 'first-spawn-long.json'
$longPlan | ConvertTo-Json | Set-Content -LiteralPath $longPath
& $builder @inputs -FirstSpawnPlanPath $longPath -OutputDirectory (Join-Path $checks 'first-spawn-long') | Out-Null
$overridePath=Join-Path $checks 'first-spawn-override.json'
($plan + @{maxPlayers=4}) | ConvertTo-Json | Set-Content -LiteralPath $overridePath
$blocked=$false
try { & $builder @inputs -FirstSpawnPlanPath $overridePath -OutputDirectory (Join-Path $checks 'bad-capacity') | Out-Null }
catch { if($_.Exception.Message -cne 'Unexpected local profile shape.'){throw}; $blocked=$true }
if(!$blocked){throw 'First-spawn capacity override was accepted.'}
. (Join-Path $bundle 'kit/code/Interaction.ps1')
$request=ConvertFrom-LabRunnerCommand "public-first-spawn $jobId"
if($request.id -cne $jobId -or $request.operation -cne 'public-first-spawn'){throw 'Signed first-spawn command differs.'}
$job=[pscustomobject]@{id=$jobId;action=$request.operation;createdUtc=[DateTime]::UtcNow.ToString('o')}
if((New-LabRunnerInteractionProgram $job) -cne '' -or (Get-LabRunnerImageLimit $job) -ne 3){throw 'Program or evidence limit drift.'}
$program=Add-LabRendererProgram $jobId '' $true
if((($program -split "`r`n" | Where-Object {$_}) -join '|') -cne
    ('echo GSO_RENDERER_BEGIN_'+([guid]$jobId).ToString('N')+'|gl_dump|echo GSO_RENDERER_END_'+([guid]$jobId).ToString('N'))){
    throw 'The startup console program contains more than the renderer marker.'
}
$argsForGame=Get-LabRunnerLaunchArguments $job ('gso_lan_'+([guid]$jobId).ToString('N')+'.cfg')
if($argsForGame -cnotmatch '\+connect 192\.0\.2\.10:27015 \+exec '){throw 'Signed server identity differs.'}
$targetHash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::ASCII.GetBytes('192.0.2.10:27015')))
$report=@{schema=1;result='ready';firstSpawnTargetSha256=$targetHash;observedAtUtc=[DateTime]::UtcNow;
    a2s=@{players=0;bots=0;maxPlayers=32};checks=@{mp_auto_join_team=@{observed='0'};humans_join_team=@{observed='any'};
    'game.maxPlayers'=@{observed=32};'game.maxPlayers.after'=@{observed=32};
    'game.firstSpawnWindow'=@{observed=$true}}}
Assert-LabFirstSpawnPreflight $report
Assert-LabFirstSpawnPreflight ($report | ConvertTo-Json -Depth 4 | ConvertFrom-Json)
foreach($invalidReport in @(
    @{firstSpawnTargetSha256=('A'*64)},@{observedAtUtc=[DateTime]::UtcNow.AddSeconds(-41)},
    @{a2s=@{players=1;bots=0;maxPlayers=32}},@{a2s=@{players=0;bots=1;maxPlayers=32}},
    @{a2s=@{players=0;bots=0}},@{a2s=@{players=0;bots=0;maxPlayers=4}},
    @{a2s=@{players=0;bots=0;maxPlayers='32'}},@{a2s=@{players=0;bots=0;maxPlayers=@(32)}}
)){
    $changed=$report.Clone()
    foreach($key in $invalidReport.Keys){$changed[$key]=$invalidReport[$key]}
    $blocked=$false
    try { Assert-LabFirstSpawnPreflight $changed } catch { $blocked=$true }
    if(!$blocked){throw 'A mismatched, stale, malformed or occupied preflight was accepted.'}
}
foreach($sample in 'game.maxPlayers','game.maxPlayers.after'){
    $changed=$report.Clone()
    $changed.checks=$report.checks.Clone()
    $changed.checks[$sample]=@{observed=4}
    $blocked=$false
    try { Assert-LabFirstSpawnPreflight $changed } catch { $blocked=$true }
    if(!$blocked){throw "The capacity mismatch in $sample was accepted."}
}
foreach($invalid in "public-first-spawn $([guid]::NewGuid())","public-first-spawn $jobId 192.0.2.20", "public-first-spawn $jobId; jointeam 1"){
    $blocked=$false
    try { $null=ConvertFrom-LabRunnerCommand $invalid } catch { $blocked=$true }
    if(!$blocked){throw 'Unexpected argument or attempt was accepted.'}
}
$brokerRoot=Join-Path $bundle 'kit'
Copy-Item -LiteralPath (Join-Path $bundle 'code-hashes.json') -Destination $brokerRoot
$null=New-Item -ItemType Directory -Path (Join-Path $brokerRoot 'queue/steps') -Force
Write-LabJson (Join-Path $brokerRoot 'policy.json') @{targetName='GSO-CLIENT-LAB';expiresUtc=[DateTime]::UtcNow.AddHours(1).ToString('o');
    panelsEnabled=$true;serverAddress='192.168.240.10';serverPort=27025;serverName='GsoClientLab';serverMap='de_dust2'}
foreach($exitCode in 0,1){
    $start=[Diagnostics.ProcessStartInfo]::new((Get-Process -Id $PID).Path)
    $start.UseShellExecute=$false
    $start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true
    foreach($argument in '-NoProfile','-NonInteractive','-File',(Join-Path $brokerRoot 'code/Broker.ps1'),'-Root',$brokerRoot){
        $start.ArgumentList.Add($argument)
    }
    $start.EnvironmentVariables['COMPUTERNAME']='GSO-CLIENT-LAB'
    $start.EnvironmentVariables['SSH_ORIGINAL_COMMAND']="public-first-spawn $jobId"
    $process=[Diagnostics.Process]::Start($start)
    try {
        $output=$process.StandardOutput.ReadToEndAsync()
        if(!$process.WaitForExit(10000)){$process.Kill();throw 'Offline first-spawn broker timed out.'}
        if($process.ExitCode -ne $exitCode){throw 'Broker did not enforce one fixed attempt.'}
        $receipt=$output.GetAwaiter().GetResult() | ConvertFrom-Json
        if($exitCode -eq 0 -and ($receipt.id -cne $jobId -or $receipt.status -cne 'queued')){throw 'Wrong broker receipt.'}
    } finally { $process.Dispose() }
}
$queued=Read-LabJson (Join-Path $brokerRoot "queue/$jobId.json")
Assert-LabRunnerJob $queued
if(!(Get-LabAutonomousMode $brokerRoot $queued) -or
    @(Get-ChildItem -LiteralPath (Join-Path $brokerRoot 'queue') -Filter '*.json' -File).Count -ne 1){
    throw 'First spawn did not produce exactly one autonomous job.'
}
$legacy=Join-Path $env:WINDIR 'System32/WindowsPowerShell/v1.0/powershell.exe'
& $legacy -NoLogo -NoProfile -NonInteractive -File (Join-Path $PSScriptRoot 'Test-FirstSpawnA2s.ps1') -Workspace $bundle -LanWorkspace $lanBundle
if($LASTEXITCODE -ne 0){throw 'First-spawn A2S loopback checks failed.'}
& $legacy -NoLogo -NoProfile -NonInteractive -File (Join-Path $PSScriptRoot 'Test-FirstSpawnAdmission.ps1') -Workspace $bundle -JobId $jobId
if($LASTEXITCODE -ne 0){throw 'First-spawn frame replay failed.'}
$script:LabPublicFirstSpawn.expiresUtc=[DateTime]::UtcNow.AddSeconds(-1).ToString('o')
$blocked=$false
try { $null=ConvertFrom-LabRunnerCommand "public-first-spawn $jobId" } catch { $blocked=$true }
if(!$blocked){throw 'Expired first-spawn attempt remained admissible.'}
Write-Host 'First-spawn signed scenario, finite config and captured-frame replay passed.'
