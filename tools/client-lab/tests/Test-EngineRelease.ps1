#requires -Version 5.1
param([Parameter(Mandatory)][string]$Workspace)
$ErrorActionPreference='Stop'
. (Join-Path $Workspace 'kit\updater\Update.Common.ps1')
. (Join-Path $Workspace 'kit\updater\Release.Core.ps1')
$script:checks=0
function Check([bool]$Value,[string]$Name){if(-not $Value){throw ('Engine release check failed: '+$Name)};$script:checks++}
function Reject([scriptblock]$Action,[string]$Name){$rejected=$false;try{& $Action|Out-Null}catch{$rejected=$true};Check $rejected $Name}
function Assert-UpdateWritableOnlyByAdmin([string]$Path){if(-not (Test-Path -LiteralPath $Path)){throw 'Mock trust path missing.'}}

$sandbox=Join-Path $Workspace ('checks\engine-release-'+[guid]::NewGuid().ToString('N'))
$runnerKey=New-Object Security.Cryptography.RSACryptoServiceProvider(3072)
$releaseKey=New-Object Security.Cryptography.RSACryptoServiceProvider(3072)
$runnerKey.PersistKeyInCsp=$false
$releaseKey.PersistKeyInCsp=$false
$engine=@'
function Assert-UpdateWorkerIdle {if($script:fixtureBusy){throw 'Mock worker busy.'}}
function Assert-UpdateTrust($Root,$Lab,$Config){Assert-ReleaseTrust $Root $Config}
function Invoke-UpdateTick($Root,$Lab){
    $state=Read-UpdateJson $Root (Join-Path $Root 'private\state.json')
    Write-UpdateJson (Join-Path $Root 'public\state.json') @{sequence=$state.sequence;enabled=$true;
        blocked=(Test-Path -LiteralPath (Join-Path $Lab 'maintenance-revision-06.json'));utc=[DateTime]::UtcNow.ToString('o')}
}
'@
function New-Fixture([string]$Name){
    $directory=Join-Path $sandbox $Name
    $root=Join-Path $directory 'updater';$lab=Join-Path $directory 'lab'
    foreach($part in 'updater\bin','updater\private','updater\public','updater\inbox','lab'){
        New-Item -ItemType Directory -Path (Join-Path $directory $part) -Force|Out-Null
    }
    $trusted=@()
    foreach($name in 'Gateway.Input.ps1','Gateway.ps1','Release.Core.ps1','Task-Budget.ps1','Update.Common.ps1','Update.Engine.ps1','Updater.ps1'){
        $path=Join-Path $root ('bin\'+$name)
        $text=if($name -ceq 'Update.Engine.ps1'){$engine}else{'# inert '+$name}
        [IO.File]::WriteAllText($path,$text)
        $trusted+=@{name=$name;sha256=(Get-UpdateHash (Read-UpdateBytes $root $path))}
    }
    Write-UpdateJson (Join-Path $root 'private\state.json') @{sequence=248;revision=16}
    Write-UpdateJson (Join-Path $lab 'policy.json') @{fixture=$true}
    Write-UpdateJson (Join-Path $root 'bin\config.json') @{target=$env:COMPUTERNAME;sessionId='10000000-0000-4000-8000-000000000001';
        enabled=$true;publicKeyXml=$runnerKey.ToXmlString($false);releasePublicKeyXml=$releaseKey.ToXmlString($false);
        releaseSequence=0;trustedFiles=$trusted}
    $script:fixtureBusy=$false
    return @{root=$root;lab=$lab;slot=(Join-Path $root 'inbox\_engine-release.json');marker=(Join-Path $lab 'maintenance-revision-06.json');
        active=(Join-Path $root 'private\engine-release-active.json');confirm=(Join-Path $root 'inbox\_engine-release-confirm.json');
        configPath=(Join-Path $root 'bin\config.json');statePath=(Join-Path $root 'private\state.json')}
}
function Read-FixtureConfig($Fixture){return Read-UpdateJson $Fixture.root $Fixture.configPath}
function New-Release($Fixture,[string]$EnginePayload=($engine+[Environment]::NewLine+'# new engine')) {
    $config=Read-FixtureConfig $Fixture
    $utc=[DateTime]::UtcNow
    $files=@{'Gateway.ps1'=[Text.Encoding]::UTF8.GetBytes('# new gateway');'Update.Engine.ps1'=[Text.Encoding]::UTF8.GetBytes($EnginePayload)}
    $after=@{}
    foreach($name in (Get-ReleaseNames)){$after[$name]=Get-UpdateHash $files[$name]}
    $manifest=@{schema=1;purpose='gso-updater-engine-release-v1';id=[guid]::NewGuid().ToString();target=$config.target;
        sessionId=$config.sessionId;sequence=$config.releaseSequence+1;createdUtc=$utc.ToString('o');expiresUtc=$utc.AddHours(1).ToString('o');
        before=(Get-ReleasePins $config);after=$after}
    return @{manifest=$manifest;files=$files}
}
function Encode-Release($Release,$SigningKey=$releaseKey) {
    $manifestBytes=[Text.Encoding]::UTF8.GetBytes(($Release.manifest|ConvertTo-Json -Depth 6 -Compress))
    $payload=@{}
    foreach($name in $Release.files.Keys){$payload[$name]=[Convert]::ToBase64String($Release.files[$name])}
    return ,([Text.Encoding]::UTF8.GetBytes((@{manifestBase64=[Convert]::ToBase64String($manifestBytes);
        signatureBase64=[Convert]::ToBase64String($SigningKey.SignData($manifestBytes,'SHA256'));files=$payload}|ConvertTo-Json -Depth 6 -Compress)))
}
function Install-TestTrial($Fixture,$Release){
    $frame=Encode-Release $Release
    [IO.File]::WriteAllBytes($Fixture.slot,$frame)
    Check (Invoke-EngineReleaseTick $Fixture.root $Fixture.lab (Read-FixtureConfig $Fixture)) 'release tick consumes the operation'
    return Get-UpdateHash $frame
}
function Invoke-TestFramedGateway($Fixture,[string]$Command,[byte[]]$Frame) {
    $start=[Diagnostics.ProcessStartInfo]::new((Get-Process -Id $PID).Path)
    $start.Arguments='-NoLogo -NoProfile -NonInteractive -File "'+(Join-Path $Fixture.root 'bin\Fixture-Gateway.ps1')+'"'
    $start.UseShellExecute=$false
    $start.CreateNoWindow=$true
    $start.RedirectStandardInput=$true
    $start.RedirectStandardOutput=$true
    $start.EnvironmentVariables['GSO_RELEASE_FIXTURE_ROOT']=$Fixture.root
    $start.EnvironmentVariables['GSO_RELEASE_FIXTURE_LAB']=$Fixture.lab
    $start.EnvironmentVariables['SSH_ORIGINAL_COMMAND']=$Command
    $frameEncoding=[Text.UTF8Encoding]::new($false)
    $consoleEncoding=$null
    try{
        if($start.PSObject.Properties['StandardInputEncoding']){
            $start.StandardInputEncoding=$frameEncoding
        }else{
            # .NET Framework takes the redirected input encoding from the console.
            $consoleEncoding=[Console]::InputEncoding
            [Console]::InputEncoding=$frameEncoding
        }
        $process=[Diagnostics.Process]::Start($start)
    }finally{
        if($consoleEncoding){[Console]::InputEncoding=$consoleEncoding}
    }
    try{
        if($Frame){$process.StandardInput.BaseStream.Write($Frame,0,$Frame.Length)}
        $process.StandardInput.Close()
        $output=$process.StandardOutput.ReadToEndAsync()
        if(-not $process.WaitForExit(15000)){throw 'Release gateway fixture exceeded timeout.'}
        return @{code=$process.ExitCode;result=($output.GetAwaiter().GetResult()|ConvertFrom-Json)}
    }finally{
        if(-not $process.HasExited){$process.Kill()}
        $process.Dispose()
    }
}
try{
    $fixture=New-Fixture 'signature'
    $config=Read-FixtureConfig $fixture
    $release=New-Release $fixture
    $frame=Encode-Release $release
    Check ((Test-EngineRelease $frame $config).manifest.id -ceq $release.manifest.id) 'separate release key accepted'
    Reject {Test-EngineRelease (Encode-Release $release $runnerKey) $config} 'runner key rejected'
    foreach($case in 'target','session','replay','predecessor','payload','extra-file','syntax'){
        $invalid=New-Release $fixture
        switch($case){
            target {$invalid.manifest.target='OTHER'}
            session {$invalid.manifest.sessionId=[guid]::NewGuid().ToString()}
            replay {$invalid.manifest.sequence=0}
            predecessor {$invalid.manifest.before.'Gateway.ps1'='A'*64}
            payload {$invalid.files.'Gateway.ps1'=[byte[]](3,2,1)}
            'extra-file' {$invalid.files.'Updater.ps1'=[byte[]](1,2,3)}
            syntax {$invalid=New-Release $fixture 'function x {'}
        }
        Reject {Test-EngineRelease (Encode-Release $invalid) $config} $case
    }

    $fixture=New-Fixture 'success'
    $stateHash=Get-UpdateHash (Read-UpdateBytes $fixture.root $fixture.statePath)
    $prior=Read-FixtureConfig $fixture
    $prior|Add-Member -NotePropertyName transportSid -NotePropertyValue ([Security.Principal.WindowsIdentity]::GetCurrent().User.Value)
    Write-UpdateJson $fixture.configPath $prior
    $gateway=Get-Content -LiteralPath (Join-Path $Workspace 'kit\updater\Gateway.ps1') -Raw
    $gateway=$gateway.Replace('$root=''C:\ProgramData\GsoClientLabUpdater''','$root=$env:GSO_RELEASE_FIXTURE_ROOT')
    $gateway=$gateway.Replace('$lab=''C:\ProgramData\GsoClientLab''','$lab=$env:GSO_RELEASE_FIXTURE_LAB')
    $bin=Join-Path $fixture.root 'bin'
    [IO.File]::WriteAllText((Join-Path $bin 'Fixture-Gateway.ps1'),$gateway)
    foreach($name in 'Update.Common.ps1','Gateway.Input.ps1','Release.Core.ps1'){
        Copy-Item -LiteralPath (Join-Path $Workspace ('kit\updater\'+$name)) -Destination $bin
        $entry=@($prior.trustedFiles|Where-Object name -CEQ $name)[0]
        $entry.sha256=Get-UpdateHash (Read-UpdateBytes $fixture.root (Join-Path $bin $name))
    }
    Write-UpdateJson $fixture.configPath $prior
    Write-UpdateJson (Join-Path $fixture.root 'public\state.json') @{enabled=$true;blocked=$false;sequence=248;utc=[DateTime]::UtcNow.ToString('o')}
    $release=New-Release $fixture
    $id=$release.manifest.id
    $frame=Encode-Release $release
    $wrongFrame=Encode-Release $release $runnerKey
    $badStage=Invoke-TestFramedGateway $fixture ('update-release-stage '+$id+' '+$wrongFrame.Length) $wrongFrame
    Check ($badStage.code -eq 1 -and -not (Test-Path -LiteralPath $fixture.slot)) 'gateway rejects a runner-signed frame'
    $consoleEncoding=[Console]::InputEncoding
    try{
        [Console]::InputEncoding=[Text.UTF8Encoding]::new($true)
        $stage=Invoke-TestFramedGateway $fixture ('update-release-stage '+$id+' '+$frame.Length) $frame
    }finally{[Console]::InputEncoding=$consoleEncoding}
    $hash=Get-UpdateHash $frame
    $stageStatus=$stage.result|Select-Object status,phase,errorType,hresult|ConvertTo-Json -Compress
    Check ($stage.code -eq 0 -and $stage.result.sha256 -ceq $hash -and $stage.result.status -ceq 'staged') (
        'gateway stages exactly the signed frame with a BOM console encoding, child exit '+$stage.code+' '+$stageStatus)
    Check (Invoke-EngineReleaseTick $fixture.root $fixture.lab (Read-FixtureConfig $fixture)) 'release tick consumes the operation'
    $trial=Invoke-ReleaseGateway $fixture.root (Read-FixtureConfig $fixture) ('update-release-status '+$id)
    Check ($trial.status -ceq 'trial_ready' -and $trial.sha256 -ceq $hash) 'fresh trial receipt available'
    Check ((Read-FixtureConfig $fixture).releaseSequence -eq 0 -and (Test-Path -LiteralPath $fixture.marker)) 'trial holds runner until confirmation'
    Reject {Invoke-ReleaseGateway $fixture.root (Read-FixtureConfig $fixture) ('update-release-confirm '+$id+' '+('F'*64))} 'wrong confirmed digest'
    $gatewayStatus=Invoke-TestFramedGateway $fixture 'update-status'
    Check ($gatewayStatus.code -eq 0 -and $gatewayStatus.result.engineRelease.files.'Gateway.ps1' -ceq $trial.files.'Gateway.ps1') 'general gateway confirms the trial pin'
    $confirmation=Invoke-TestFramedGateway $fixture ('update-release-confirm '+$id+' '+$hash)
    Check ($confirmation.code -eq 0 -and $confirmation.result.status -ceq 'confirmation_staged') 'exact upload identified through gateway'
    Reject {Invoke-ReleaseGateway $fixture.root (Read-FixtureConfig $fixture) ('update-release-confirm '+$id+' '+$hash)} 'confirmation is not repeatable'
    Check (Invoke-EngineReleaseTick $fixture.root $fixture.lab (Read-FixtureConfig $fixture)) 'confirmation committed'
    $current=Read-FixtureConfig $fixture
    Check ($current.releaseSequence -eq 1 -and $current.publicKeyXml -ceq $prior.publicKeyXml -and
        (Get-UpdateHash (Read-UpdateBytes $fixture.root $fixture.statePath)) -ceq $stateHash) 'separate sequence and unchanged runner'
    Check (-not (Test-Path -LiteralPath $fixture.marker) -and -not (Test-Path -LiteralPath $fixture.slot) -and -not (Test-Path -LiteralPath $fixture.active)) 'terminal trial releases marker and slot'
    Check ((Invoke-ReleaseGateway $fixture.root $current ('update-release-status '+$id)).status -ceq 'installed') 'terminal receipt persists'
    Reject {Test-EngineRelease (Encode-Release $release) $current} 'successful release cannot replay'
    Write-UpdateJson $fixture.confirm @{id=$id;sha256=$hash}
    Check (-not (Invoke-EngineReleaseTick $fixture.root $fixture.lab $current) -and -not (Test-Path -LiteralPath $fixture.confirm)) 'late matching confirmation is retired using the terminal receipt'

    foreach($case in 'timeout','interrupted','bad-engine','missing-entrypoint'){
        $fixture=New-Fixture $case
        $oldConfig=Read-UpdateBytes $fixture.root $fixture.configPath
        $release=switch($case){
            'bad-engine' {New-Release $fixture 'function Invoke-UpdateTick {throw "mock failed engine"}'}
            'missing-entrypoint' {New-Release $fixture '# no compatible entry point'}
            default {New-Release $fixture}
        }
        $hash=Install-TestTrial $fixture $release
        if($case -cin @('timeout','interrupted')){
            if($case -ceq 'interrupted'){
                $active=Read-UpdateJson $fixture.root $fixture.active
                $active.phase='installing'
                Write-UpdateJson $fixture.active $active
            }
            $now=[DateTime]::UtcNow
            if($case -ceq 'timeout'){$now=$now.AddMinutes(6)}
            Check (Invoke-EngineReleaseTick $fixture.root $fixture.lab (Read-FixtureConfig $fixture) $now) ('rollback tick: '+$case)
        }
        Check ((Invoke-ReleaseGateway $fixture.root (Read-FixtureConfig $fixture) ('update-release-status '+$release.manifest.id)).status -ceq 'rolled_back') ('rollback receipt: '+$case)
        Check ((Get-UpdateHash (Read-UpdateBytes $fixture.root $fixture.configPath)) -ceq (Get-UpdateHash $oldConfig)) ('config bytes restored: '+$case)
        Assert-ReleaseTrust $fixture.root (Read-FixtureConfig $fixture)
        Check (-not (Test-Path -LiteralPath $fixture.marker) -and -not (Test-Path -LiteralPath $fixture.slot)) ('known-good runner can resume: '+$case)
    }
    $fixture=New-Fixture 'expired-and-busy'
    $release=New-Release $fixture
    $frame=Encode-Release $release
    [IO.File]::WriteAllBytes($fixture.slot,$frame)
    $script:fixtureBusy=$true
    Check (-not (Invoke-EngineReleaseTick $fixture.root $fixture.lab (Read-FixtureConfig $fixture))) 'busy worker leaves staging and can run normally'
    $future=[DateTime]::UtcNow.AddHours(2)
    Check (Invoke-EngineReleaseTick $fixture.root $fixture.lab (Read-FixtureConfig $fixture) $future) 'valid but expired request is retired'
    Check ((Invoke-ReleaseGateway $fixture.root (Read-FixtureConfig $fixture) ('update-release-status '+$release.manifest.id)).status -ceq 'expired') 'expiry is visible without execution'
    @{passed=$true;checks=$script:checks;runtime=$PSVersionTable.PSVersion.ToString();realTasksChanged=$false;networkUsed=$false}|ConvertTo-Json
}finally{$runnerKey.Dispose();$releaseKey.Dispose()}
