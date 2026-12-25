#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Workspace,[string]$ReportPath)
$ErrorActionPreference='Stop'
. (Join-Path $Workspace 'kit\updater\Update.Common.ps1')
. (Join-Path $Workspace 'kit\updater\Task-Budget.ps1')
. (Join-Path $Workspace 'kit\updater\Update.Engine.ps1')
$script:checks=0
function Check([bool]$Condition,[string]$Name){if(-not $Condition){throw ('Check failed: '+$Name)};$script:checks++}
function Reject([scriptblock]$Action,[string]$Name){$rejected=$false;try{& $Action|Out-Null}catch{$rejected=$true};Check $rejected $Name}
$sandbox=Join-Path $Workspace ('checks\mock-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $sandbox|Out-Null
$rsa=New-Object Security.Cryptography.RSACryptoServiceProvider(3072)
$rsa.PersistKeyInCsp=$false
$script:bytesByName=@{}
$hashes=[ordered]@{}
$pins=[ordered]@{}
foreach($name in (Get-UpdateNames)){
    $data=[Text.Encoding]::UTF8.GetBytes('# '+$name+"`r`n")
    $script:bytesByName[$name]=$data
    $hashes[$name]=Get-UpdateHash $data
    if($name -cin (Get-UpdatePinnedNames)){$pins[$name]=$hashes[$name]}
}
$config=[pscustomobject]@{target=$env:COMPUTERNAME;sessionId='10000000-0000-4000-8000-000000000001';publicKeyXml=$rsa.ToXmlString($false);pinnedHashes=[pscustomobject]$pins;enabled=$true}
$state=[pscustomobject]@{schema=1;sequence=0;revision=10;codeHashes=[pscustomobject]$hashes;workerArguments='//B //Nologo //T:540 C:\ProgramData\GsoClientLab\code\Worker-Quiet.js';taskSeconds=600}
function New-TestManifest {
    $files=@();$baseline=@()
    foreach($name in (Get-UpdateNames)){
        $data=$script:bytesByName[$name]
        $files+=@{name=$name;bytes=$data.Length;sha256=(Get-UpdateHash $data)}
        $baseline+=@{name=$name;sha256=$hashes[$name]}
    }
    $now=[DateTime]::UtcNow
    return @{schema=1;id=[guid]::NewGuid().ToString();target=$config.target;sessionId=$config.sessionId;sequence=1;revision=10;createdUtc=$now.ToString('o');expiresUtc=$now.AddHours(1).ToString('o');baseline=$baseline;files=$files;archive=@();watchdogSeconds=540}
}
function New-TestEnvelope($Manifest) {
    $manifestBytes=[Text.Encoding]::UTF8.GetBytes(($Manifest|ConvertTo-Json -Depth 8 -Compress))
    $payload=@(Get-UpdateNames|ForEach-Object{@{name=$_;contentBase64=[Convert]::ToBase64String($script:bytesByName[$_])}})
    return [Text.Encoding]::UTF8.GetBytes((@{schema=1;manifestBase64=[Convert]::ToBase64String($manifestBytes);signatureBase64=[Convert]::ToBase64String($rsa.SignData($manifestBytes,'SHA256'));files=$payload}|ConvertTo-Json -Depth 8 -Compress))
}
try{
    $manifest=New-TestManifest
    $valid=New-TestEnvelope $manifest
    $verified=Test-UpdateEnvelope $valid $config $state
    Check ($verified.manifest.id -ceq $manifest.id -and $verified.payload.Count -eq 9) 'valid signed package'
    $modified=ConvertFrom-UpdateBytes $valid
    $modified.manifestBase64=[Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes('{}'))
    Reject {Test-UpdateEnvelope ([Text.Encoding]::UTF8.GetBytes(($modified|ConvertTo-Json -Depth 8 -Compress))) $config $state} 'signature rejects changed manifest'
    $modified=ConvertFrom-UpdateBytes $valid
    $modified.files[0].contentBase64=[Convert]::ToBase64String([byte[]](1,2,3))
    Reject {Test-UpdateEnvelope ([Text.Encoding]::UTF8.GetBytes(($modified|ConvertTo-Json -Depth 8 -Compress))) $config $state} 'payload tamper rejected'
    foreach($case in @('target','session','sequence','revision','expired','future','lifetime','file-path','baseline','pin','extra-field','budget','fractional-sequence','duplicate-files','duplicate-archive')){
        $test=New-TestManifest
        switch($case){
            target{$test.target='another-host'}
            session{$test.sessionId=[guid]::NewGuid().ToString()}
            sequence{$test.sequence=2}
            revision{$test.revision=9}
            expired{$test.expiresUtc=[DateTime]::UtcNow.AddSeconds(-1).ToString('o')}
            future{$test.createdUtc=[DateTime]::UtcNow.AddHours(1).ToString('o')}
            lifetime{$test.expiresUtc=[DateTime]::UtcNow.AddDays(2).ToString('o')}
            file-path{$test.files[0].name='..\policy.json'}
            baseline{$test.baseline[0].sha256=('A'*64)}
            pin{$test.files[0].sha256=('A'*64)}
            extra-field{$test.command='whoami'}
            budget{$test.watchdogSeconds=9999}
            fractional-sequence{$test.sequence=1.5}
            duplicate-files{$test.files[1]=$test.files[0]}
            duplicate-archive{$entry=@{id=[guid]::NewGuid().ToString();sha256=('A'*64)};$test.archive=@($entry,$entry)}
        }
        Reject {Test-UpdateEnvelope (New-TestEnvelope $test) $config $state} $case
    }
    $nextState=$state|ConvertTo-Json -Depth 6|ConvertFrom-Json
    $nextState.sequence=1
    Reject {Test-UpdateEnvelope $valid $config $nextState} 'replay sequence rejected'
    $oldPinned=$script:bytesByName['Lab.Common.ps1']
    try{
        $script:bytesByName['Lab.Common.ps1']=[Text.Encoding]::UTF8.GetBytes('# changed shared code')
        $test=New-TestManifest
        Reject {Test-UpdateEnvelope (New-TestEnvelope $test) $config $state} 'validly signed pinned dependency update rejected'
    }finally{$script:bytesByName['Lab.Common.ps1']=$oldPinned}
    $other=New-Object Security.Cryptography.RSACryptoServiceProvider(3072)
    $other.PersistKeyInCsp=$false
    try{$wrong=$config|ConvertTo-Json -Depth 6|ConvertFrom-Json;$wrong.publicKeyXml=$other.ToXmlString($false);Reject {Test-UpdateEnvelope $valid $wrong $state} 'wrong signer rejected'}finally{$other.Dispose()}
    Reject {Test-UpdateEnvelope (New-Object byte[] 1048577) $config $state} 'package byte bound'
    Reject {Assert-UpdatePath $sandbox ([IO.Path]::GetTempPath())} 'path escape rejected'
    $linkTarget=Join-Path $sandbox 'real';$link=Join-Path $sandbox 'linked'
    New-Item -ItemType Directory -Path $linkTarget|Out-Null
    New-Item -ItemType Junction -Path $link -Target $linkTarget|Out-Null
    try{Reject {Assert-UpdatePath $sandbox $link} 'linked path rejected'}finally{Remove-Item -LiteralPath $link -Force}

    # The engine receives disposable roots and mocked task/process functions only.
    $script:productionWait=(Get-Item Function:\Wait-UpdateWorkerPoll).ScriptBlock
    function Wait-UpdateWorkerPoll($Clock) {
        if($script:pollFixture){return (& $script:productionWait $script:pollClock)}
        return $false
    }
    function Start-Sleep([int]$Milliseconds) {
        $target=$script:pollFixture
        $id=$script:pollManifest.id
        if(-not $target -or -not $script:task.Settings.Enabled -or
           (Test-Path -LiteralPath (Join-Path $target.lab 'maintenance-revision-06.json')) -or
           (Test-Path -LiteralPath (Join-Path $target.root 'private\active.json')) -or
           (Test-Path -LiteralPath (Join-Path $target.root ('private\'+$id))) -or
           (Test-Path -LiteralPath (Join-Path $target.root ('public\'+$id+'.json')))){
            throw 'Polling must leave the worker enabled and the package unclaimed.'
        }
        if($Milliseconds -lt 1 -or $Milliseconds -gt 1000){throw 'Unexpected idle poll interval.'}
        $script:pollClock.ElapsedMilliseconds+=$Milliseconds
        $script:pollCalls++
        if($script:pollAction){& $script:pollAction}
    }
    function Assert-UpdateWritableOnlyByAdmin([string]$Path) { if(-not (Test-Path -LiteralPath $Path)){throw 'Mock trust path missing.'} }
    function Assert-UpdateTrust([string]$Root,[string]$Lab,$Config) {
        if($script:trustFailure){throw 'Injected trust drift.'}
        if((Get-UpdateHash (Read-UpdateBytes $Lab (Join-Path $Lab 'policy.json'))) -cne $Config.policySha256){throw 'Policy drift.'}
    }
    function Get-UpdateWorkerActivity {
        if($script:gameRunning){return 'game_running'}
        if($script:busy){return 'worker_running'}
    }
    function Get-ScheduledTask {
        param($TaskName,$TaskPath)
        if($TaskName -ceq 'GsoClientLab-Expire'){return [pscustomobject]@{State='Disabled'}}
        if($script:startOnMarker -and (Test-Path -LiteralPath (Join-Path $script:pollFixture.lab 'maintenance-revision-06.json'))){
            $script:startOnMarker=$false
            $script:task.State='Running'
            $script:busy=$true
        }
        return ($script:task|ConvertTo-Json -Depth 10|ConvertFrom-Json)
    }
    function Disable-ScheduledTask {
        param($TaskName,$TaskPath,$ErrorAction)
        $script:disables++
        $script:task.Settings.Enabled=$false
        $script:task.State='Disabled'
        if($script:busyAfterDisable){
            $script:busy=$true
            $script:task.State='Running'
        }
    }
    function Enable-ScheduledTask {
        param($TaskName,$TaskPath)
        if($script:failEnable){throw 'Injected enablement failure.'}
        $script:task.State=$(if($script:busy){'Running'}else{'Ready'})
        $script:task.Settings.Enabled=$true
    }
    function Set-ScheduledTask {
        param($TaskName,$TaskPath,$Action,$Settings)
        if($script:failEveryBudget){throw 'Injected persistent task update failure.'}
        if($script:failBudget){$script:failBudget=$false;throw 'Injected one-time task update failure.'}
        $script:task.Actions=@($Action);$script:task.Settings=$Settings
    }
    function New-EngineFixture([string]$Name) {
        $directory=Join-Path $sandbox $Name
        $root=Join-Path $directory 'updater';$lab=Join-Path $directory 'lab'
        foreach($relative in @('updater\bin','updater\private','updater\public','updater\inbox','lab\code','lab\queue','lab\results','lab\before-revision-10\requests')){New-Item -ItemType Directory -Path (Join-Path $directory $relative) -Force|Out-Null}
        foreach($name in (Get-UpdateNames)){[IO.File]::WriteAllBytes((Join-Path $lab ('code\'+$name)),$script:bytesByName[$name])}
        Write-UpdateJson (Join-Path $lab 'code-hashes.json') @{files=@(Get-UpdateNames|ForEach-Object{@{name=$_;sha256=$hashes[$_]}})}
        Write-UpdateJson (Join-Path $lab 'policy.json') @{test='unchanged'}
        $script:task=[pscustomobject]@{TaskName='GsoClientLab-Worker';TaskPath='\';State='Ready';Actions=@([pscustomobject]@{Execute='C:\Windows\System32\wscript.exe';Arguments=$state.workerArguments;WorkingDirectory=''});Settings=[pscustomobject]@{Enabled=$true;ExecutionTimeLimit='PT10M';MultipleInstances='IgnoreNew'};Principal=[pscustomobject]@{UserId='limited-user';RunLevel='Limited'};Triggers=@([pscustomobject]@{StartBoundary='fixed'})}
        $localConfig=$config|ConvertTo-Json -Depth 8|ConvertFrom-Json
        $localConfig|Add-Member -NotePropertyName workerInvariant -NotePropertyValue (Get-LabWorkerInvariant $script:task)
        $localConfig|Add-Member -NotePropertyName policySha256 -NotePropertyValue (Get-UpdateHash (Read-UpdateBytes $lab (Join-Path $lab 'policy.json')))
        Write-UpdateJson (Join-Path $root 'bin\config.json') $localConfig
        Write-UpdateJson (Join-Path $root 'private\state.json') $state
        $script:trustFailure=$false;$script:busy=$false;$script:gameRunning=$false
        $script:busyAfterDisable=$false;$script:disables=0;$script:failEnable=$false
        $script:failBudget=$false;$script:failEveryBudget=$false
        $script:pollFixture=$null;$script:pollManifest=$null;$script:pollAction=$null
        $script:pollClock=[pscustomobject]@{ElapsedMilliseconds=0L}
        $script:pollCalls=0;$script:startOnMarker=$false
        return @{root=$root;lab=$lab;config=$localConfig}
    }
    function Stage-Test($Fixture,$Manifest){$data=New-TestEnvelope $Manifest;[IO.File]::WriteAllBytes((Join-Path $Fixture.root ('inbox\'+$Manifest.id+'.json')),$data)}
    $fixture=New-EngineFixture 'success'
    $test=New-TestManifest
    Stage-Test $fixture $test
    Invoke-UpdateTick $fixture.root $fixture.lab
    $result=Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))
    Check ($result.status -ceq 'installed') 'engine commits valid update'
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'private\state.json')).sequence -eq 1) 'sequence committed'
    Check ($script:task.State -ceq 'Ready') 'worker enabled after commit'
    Check (-not (Test-Path -LiteralPath (Join-Path $fixture.root 'private\active.json'))) 'active claim removed on success'
    $reportHash=Get-UpdateHash (Read-UpdateBytes $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json')))
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Get-UpdateHash (Read-UpdateBytes $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json')))) -ceq $reportHash) 'completed identity not executed twice'
    $retainedPath=Join-Path $fixture.root ('private\completed-packages\'+$test.id+'.json')
    Check (Test-Path -LiteralPath $retainedPath) 'successful package is retained outside inbox'
    Check ((Get-UpdateHash (Read-UpdateBytes $fixture.root $retainedPath)) -ceq $result.sha256) 'retained bytes match trusted receipt'
    Check (-not (Test-Path -LiteralPath (Join-Path $fixture.root ('inbox\'+$test.id+'.json')))) 'verified inbox copy retired'
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')).inbox.entries -eq 0) 'fresh public inbox count'

    function Add-TerminalPackage($Fixture,[string]$Mode='installed'){
        $manifest=New-TestManifest;$bytes=New-TestEnvelope $manifest
        $path=Join-Path $Fixture.root ('inbox\'+$manifest.id+'.json')
        [IO.File]::WriteAllBytes($path,$bytes)
        $report=@{id=$manifest.id;status=$Mode;sha256=(Get-UpdateHash $bytes);sequence=1;revision=10;gameLaunched=$false;utc=[DateTime]::UtcNow.ToString('o')}
        Write-UpdateJson (Join-Path $Fixture.root ('public\'+$manifest.id+'.json')) $report
        return $manifest.id
    }
    $fixture=New-EngineFixture 'full-inbox'
    $retireState=$state|ConvertTo-Json -Depth 6|ConvertFrom-Json;$retireState.sequence=1
    $ids=@(1..16|ForEach-Object {Add-TerminalPackage $fixture})
    $snapshot=Get-UpdateInboxInventory $fixture.root $config $retireState
    Check ($snapshot.entries -eq 16 -and $snapshot.eligible -eq 16) 'exact full inbox inventory'
    Move-UpdateCompletedPackages $fixture.root $config $retireState
    $snapshot=Get-UpdateInboxInventory $fixture.root $config $retireState
    Check ($snapshot.entries -eq 8 -and $snapshot.retained -eq 8) 'at most eight retirements per tick'
    Check (@(Get-ChildItem (Join-Path $fixture.root 'public') -Filter '*.json').Count -eq 16) 'all used-ID reports remain'
    Move-UpdateCompletedPackages $fixture.root $config $retireState
    Check ((Get-UpdateInboxInventory $fixture.root $config $retireState).entries -eq 0) 'second bounded tick frees remaining terminal slots'
    Move-UpdateCompletedPackages $fixture.root $config $retireState
    Check ((Get-UpdateInboxInventory $fixture.root $config $retireState).retained -eq 16) 'completed packages are never overwritten'
    $fixture=New-EngineFixture 'expired-history'
    $historical=New-TestManifest
    $historical.createdUtc=[DateTime]::UtcNow.AddDays(-3).ToString('o');$historical.expiresUtc=[DateTime]::UtcNow.AddDays(-2).ToString('o')
    $historicalBytes=New-TestEnvelope $historical
    [IO.File]::WriteAllBytes((Join-Path $fixture.root ('inbox\'+$historical.id+'.json')),$historicalBytes)
    Write-UpdateJson (Join-Path $fixture.root ('public\'+$historical.id+'.json')) @{id=$historical.id;status='installed';sha256=(Get-UpdateHash $historicalBytes);sequence=1;revision=10;gameLaunched=$false;utc=[DateTime]::UtcNow.AddDays(-3).ToString('o')}
    $script:busy=$true;Move-UpdateCompletedPackages $fixture.root $config $retireState
    Check ((Get-UpdateInboxInventory $fixture.root $config $retireState).entries -eq 1) 'busy worker defers without mutation or permanent block'
    $script:busy=$false;Move-UpdateCompletedPackages $fixture.root $config $retireState
    Check ((Get-UpdateInboxInventory $fixture.root $config $retireState).retained -eq 1) 'expired successful signed package can be retained without execution'
    $fixture=New-EngineFixture 'protected-inbox'
    $rejectedId=Add-TerminalPackage $fixture 'rejected_preflight'
    $pending=New-TestManifest;Stage-Test $fixture $pending
    $tamperedId=Add-TerminalPackage $fixture
    [IO.File]::AppendAllText((Join-Path $fixture.root ('inbox\'+$tamperedId+'.json')),' ')
    $futureId=Add-TerminalPackage $fixture
    $testReceiptPath=Join-Path $fixture.root ('public\'+$futureId+'.json')
    $receipt=Read-UpdateJson $fixture.root $testReceiptPath;$receipt.utc=[DateTime]::UtcNow.AddHours(1).ToString('o');Write-UpdateJson $testReceiptPath $receipt
    $snapshot=Get-UpdateInboxInventory $fixture.root $config $retireState
    Check ($snapshot.protected -eq 4 -and $snapshot.eligible -eq 0) 'failed pending changed and future entries retained'
    Move-UpdateCompletedPackages $fixture.root $config $retireState
    Check (@(Get-ChildItem (Join-Path $fixture.root 'inbox') -File).Count -eq 4) 'no protected entry is retired'
    $legacyId=Add-TerminalPackage $fixture
    Write-UpdateJson (Join-Path $fixture.root ('public\'+$legacyId+'.json')) @{id=$legacyId;status='installed';utc=[DateTime]::UtcNow.ToString('o')}
    Check ((Get-UpdateInboxInventory $fixture.root $config $retireState).protected -eq 5) 'legacy receipt without digest remains protected'
    $invalidId=Add-TerminalPackage $fixture
    $path=Join-Path $fixture.root ('inbox\'+$invalidId+'.json')
    $envelope=Read-UpdateJson $fixture.root $path 1048576;$envelope.signatureBase64=[Convert]::ToBase64String((New-Object byte[] 384));Write-UpdateJson $path $envelope
    $testReceiptPath=Join-Path $fixture.root ('public\'+$invalidId+'.json');$receipt=Read-UpdateJson $fixture.root $testReceiptPath
    $receipt.sha256=Get-UpdateHash (Read-UpdateBytes $fixture.root $path);Write-UpdateJson $testReceiptPath $receipt
    Check ((Get-UpdateInboxInventory $fixture.root $config $retireState).protected -eq 6) 'receipt digest alone cannot retire an invalid signature'
    $fixture=New-EngineFixture 'archive-collision'
    $collisionId=Add-TerminalPackage $fixture
    $archive=New-Item -ItemType Directory (Join-Path $fixture.root 'private\completed-packages')
    $collisionPath=Join-Path $archive.FullName ($collisionId+'.json')
    [IO.File]::WriteAllText($collisionPath,'retained')
    Reject {Move-UpdateCompletedPackages $fixture.root $config $retireState} 'archive collision rejects without overwrite'
    Check ([IO.File]::ReadAllText($collisionPath) -ceq 'retained') 'previous archive bytes preserved'
    Write-UpdateJson (Join-Path $fixture.root 'private\state.json') $retireState
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check (Test-Path (Join-Path $fixture.root 'private\inbox-retirement-blocked.json')) 'uncertain retirement blocks future ticks'
    $blockedHash=Get-UpdateHash (Read-UpdateBytes $fixture.root (Join-Path $fixture.root 'private\inbox-retirement-blocked.json'))
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Get-UpdateHash (Read-UpdateBytes $fixture.root (Join-Path $fixture.root 'private\inbox-retirement-blocked.json'))) -ceq $blockedHash) 'blocked retirement is not retried'
    function Check-Waiting($Fixture,$Manifest,[string]$Reason) {
        $public=Read-UpdateJson $Fixture.root (Join-Path $Fixture.root 'public\state.json')
        Check ($public.pendingUpdate.status -ceq 'waiting_worker_idle' -and $public.pendingUpdate.id -ceq $Manifest.id -and $public.pendingUpdate.reason -ceq $Reason) ('wait reason '+$Reason)
        Check (-not $public.blocked -and $public.sequence -eq 0 -and $script:task.Settings.Enabled) 'waiting leaves worker enabled and sequence unchanged'
        foreach($path in @('private\active.json',('private\'+$Manifest.id),('public\'+$Manifest.id+'.json'))){
            Check (-not (Test-Path -LiteralPath (Join-Path $Fixture.root $path))) ('waiting did not create '+$path)
        }
        Check (-not (Test-Path -LiteralPath (Join-Path $Fixture.lab 'maintenance-revision-06.json'))) 'waiting released maintenance marker'
    }
    foreach($case in @('task-running','task-queued','active-instance','game','idle-race','incomplete-job')){
        $fixture=New-EngineFixture $case
        $test=New-TestManifest;Stage-Test $fixture $test
        $signedPath=Join-Path $fixture.root ('inbox\'+$test.id+'.json')
        $signedHash=Get-UpdateHash (Read-UpdateBytes $fixture.root $signedPath)
        $reason='worker_running'
        switch($case){
            'task-running' {$script:task.State='Running'}
            'task-queued' {$script:task.State='Queued'}
            'active-instance' {$script:busy=$true}
            'game' {$script:gameRunning=$true;$reason='game_running'}
            'idle-race' {$script:busyAfterDisable=$true}
            'incomplete-job' {
                $reason='queued_job_unfinished'
                $jobId=[guid]::NewGuid().ToString('D')
                Write-UpdateJson (Join-Path $fixture.lab ('queue\'+$jobId+'.json')) @{id=$jobId;action='verify-rules'}
            }
        }
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check-Waiting $fixture $test $reason
        Check ((Get-UpdateHash (Read-UpdateBytes $fixture.root $signedPath)) -ceq $signedHash) 'waiting preserves original signed bytes'
        Check ($script:disables -eq $(if($case -ceq 'idle-race'){1}else{0})) 'occupied worker not disabled except the simulated race'
        if($case -ceq 'incomplete-job'){
            New-Item -ItemType Directory (Join-Path $fixture.lab ('results\'+$jobId))|Out-Null
            $jobResult=Join-Path $fixture.lab ('results\'+$jobId+'\result.json')
            Write-UpdateJson $jobResult @{id=$jobId;status='claimed'}
            Invoke-UpdateTick $fixture.root $fixture.lab
            Check-Waiting $fixture $test $reason
            Write-UpdateJson $jobResult @{id=$jobId;status='captured_unreviewed';completedUtc=[DateTime]::UtcNow.ToString('o')}
        }
        $script:task.State='Ready';$script:busy=$false;$script:gameRunning=$false;$script:busyAfterDisable=$false
        Invoke-UpdateTick $fixture.root $fixture.lab
        $receipt=Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))
        Check ($receipt.status -ceq 'installed' -and $receipt.sha256 -ceq $signedHash -and $receipt.sequence -eq 1) 'same signed package installed automatically after idle'
        Check (-not (Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')).PSObject.Properties['pendingUpdate']) 'installed package no longer waiting'
        $beforeDisables=$script:disables
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check ($script:disables -eq $beforeDisables) 'subsequent tick does not replay install'
    }
    foreach($case in @('same-start','pre-disable-race','post-disable-race','busy-past-budget','game-during-wait','changed-package')){
        $fixture=New-EngineFixture $case
        $test=New-TestManifest;Stage-Test $fixture $test
        $script:pollFixture=$fixture
        $script:pollManifest=$test
        $path=Join-Path $fixture.root ('inbox\'+$test.id+'.json')
        $sha=Get-UpdateHash (Read-UpdateBytes $fixture.root $path)
        $reportPath=Join-Path $fixture.root ('public\'+$test.id+'.json')
        if($case -ceq 'pre-disable-race'){$script:startOnMarker=$true}
        elseif($case -ceq 'post-disable-race'){$script:busyAfterDisable=$true}
        else{$script:task.State='Running';$script:busy=$true}

        $script:pollAction={
            if($script:pollCalls -ne 3 -or $case -ceq 'busy-past-budget'){return}
            $script:task.State='Ready'
            $script:busy=$false
            $script:busyAfterDisable=$false
            if($case -ceq 'game-during-wait'){$script:gameRunning=$true}
            if($case -ceq 'changed-package'){[IO.File]::AppendAllText($path,' ')}
        }
        Invoke-UpdateTick $fixture.root $fixture.lab

        if($case -ceq 'busy-past-budget'){
            Check-Waiting $fixture $test 'worker_running'
            Check ($script:pollClock.ElapsedMilliseconds -eq 20000 -and $script:disables -eq 0) 'long worker stays unclaimed at the 20-second deadline'
            continue
        }
        Check ($script:pollCalls -eq 3) 'three observations within the same tick'
        if($case -ceq 'game-during-wait'){
            Check-Waiting $fixture $test 'game_running'
            Check ($script:disables -eq 0) 'idle worker with running game remains enabled'
            continue
        }
        $receipt=Read-UpdateJson $fixture.root $reportPath
        if($case -ceq 'changed-package'){
            Check ($receipt.status -ceq 'rejected_preflight' -and $script:task.Settings.Enabled) 'changed bytes are rejected before claiming'
            Check (-not (Test-Path -LiteralPath (Join-Path $fixture.root ('private\'+$test.id)))) 'changed package transaction was not created'
            continue
        }
        Check ($receipt.status -ceq 'installed' -and $receipt.sha256 -ceq $sha -and $receipt.sequence -eq 1) ('installed during original tick: '+$case)
        Check ($script:task.State -ceq 'Ready' -and -not (Test-Path -LiteralPath (Join-Path $fixture.root 'private\active.json'))) 'worker resumed and claim released after commit'
        Check ($script:disables -eq $(if($case -ceq 'post-disable-race'){2}else{1})) 'only the known safe handoff is reattempted'
        $beforeDisables=$script:disables
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check ($script:disables -eq $beforeDisables) 'subsequent tick cannot repeat the commit'
    }
    $fixture=New-EngineFixture 'upload-open'
    $test=New-TestManifest;Stage-Test $fixture $test
    $path=Join-Path $fixture.root ('inbox\'+$test.id+'.json')
    $reportPath=Join-Path $fixture.root ('public\'+$test.id+'.json')
    $exclusive=[IO.File]::Open($path,[IO.FileMode]::Open,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try{
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check (-not (Test-Path -LiteralPath $reportPath) -and $script:disables -eq 0) 'upload open for writing has no terminal receipt or worker change'
    }finally{$exclusive.Dispose()}
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root $reportPath).status -ceq 'installed') 'closed upload installs on the next idle tick'
    $fixture=New-EngineFixture 'unrestored-idle-race'
    $test=New-TestManifest;Stage-Test $fixture $test
    $script:busyAfterDisable=$true;$script:failEnable=$true
    Invoke-UpdateTick $fixture.root $fixture.lab
    $result=Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))
    Check ($result.status -ceq 'blocked_reconciliation' -and -not $result.automaticRetryAllowed) 'failed idle handoff restoration is terminal'
    Check (Test-Path -LiteralPath (Join-Path $fixture.root 'private\active.json')) 'uncertain handoff keeps reconciliation record'
    $fixture=New-EngineFixture 'migration-interrupted'
    $test=New-TestManifest;Stage-Test $fixture $test
    $marker=Join-Path $fixture.lab 'maintenance-revision-06.json'
    Write-UpdateJson $marker @{id=$test.id;revision='signed-update'}
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')).blocked) 'orphan maintenance marker blocks execution'
    Check ($script:disables -eq 0 -and -not (Test-Path -LiteralPath (Join-Path $fixture.root ('public\'+$test.id+'.json')))) 'orphan marker retains a pristine staged package'
    $fixture=New-EngineFixture 'rollback'
    $test=New-TestManifest
    $script:bytesByName['Worker.ps1']=[Text.Encoding]::UTF8.GetBytes('# Updated limited worker')
    $test.files=@($test.files|ForEach-Object{if($_.name -ceq 'Worker.ps1'){@{name=$_.name;bytes=$script:bytesByName[$_.name].Length;sha256=(Get-UpdateHash $script:bytesByName[$_.name])}}else{$_}})
    Stage-Test $fixture $test
    $script:failBudget=$true
    Invoke-UpdateTick $fixture.root $fixture.lab
    $result=Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))
    Check ($result.status -ceq 'rolled_back') 'partial failure rolled back'
    Check ((Get-UpdateHash (Read-UpdateBytes $fixture.lab (Join-Path $fixture.lab 'code\Worker.ps1'))) -ceq $hashes['Worker.ps1']) 'old worker restored'
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'private\state.json')).sequence -eq 0) 'sequence restored'
    Check ($script:task.State -ceq 'Ready') 'rollback returns limited worker'
    $script:bytesByName['Worker.ps1']=[Text.Encoding]::UTF8.GetBytes("# Worker.ps1`r`n")
    $fixture=New-EngineFixture 'failed-rollback'
    $test=New-TestManifest;Stage-Test $fixture $test
    $script:failEveryBudget=$true
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))).status -ceq 'blocked_reconciliation') 'uncertain rollback reported'
    Check ($script:task.State -ceq 'Disabled') 'uncertain rollback leaves worker disabled'
    Check (Test-Path -LiteralPath (Join-Path $fixture.root 'private\active.json')) 'uncertain rollback retains claim'
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')).blocked) 'uncertain rollback blocks future updates'
    $fixture=New-EngineFixture 'interrupted'
    Write-UpdateJson (Join-Path $fixture.root 'private\active.json') @{id=[guid]::NewGuid().ToString();status='claimed'}
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')).blocked) 'interrupted update blocks forward progress'
    $fixture=New-EngineFixture 'archive'
    $test=New-TestManifest;$jobId=[guid]::NewGuid().ToString()
    Write-UpdateJson (Join-Path $fixture.lab ('queue\'+$jobId+'.json')) @{id=$jobId;action='verify-rules'}
    New-Item -ItemType Directory -Path (Join-Path $fixture.lab ('results\'+$jobId))|Out-Null
    Write-UpdateJson (Join-Path $fixture.lab ('results\'+$jobId+'\result.json')) @{id=$jobId;status='uncertain_error';cleanupVerified=$true;configCleanupVerified=$true;completedUtc=[DateTime]::UtcNow.ToString('o')}
    $requestHash=Get-UpdateHash (Read-UpdateBytes $fixture.lab (Join-Path $fixture.lab ('queue\'+$jobId+'.json')))
    $test.archive=@(@{id=$jobId;sha256=$requestHash});Stage-Test $fixture $test
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))).status -ceq 'installed') 'terminal request maintenance succeeds'
    Check (-not (Test-Path -LiteralPath (Join-Path $fixture.lab ('queue\'+$jobId+'.json')))) 'request leaves active queue'
    Check ((Get-UpdateHash (Read-UpdateBytes $fixture.lab (Join-Path $fixture.lab ('before-revision-10\requests\'+$jobId+'.json')))) -ceq $requestHash) 'archived request bytes preserved'
    Check (Test-Path -LiteralPath (Join-Path $fixture.lab ('results\'+$jobId+'\result.json'))) 'terminal evidence retained'
    foreach($terminal in @('interaction_captured_unreviewed','autonomous_captured_unreviewed')){
        $fixture=New-EngineFixture $terminal
        $test=New-TestManifest;$jobId=[guid]::NewGuid().ToString()
        Write-UpdateJson (Join-Path $fixture.lab ('queue\'+$jobId+'.json')) @{id=$jobId;action='auto-rules'}
        New-Item -ItemType Directory -Path (Join-Path $fixture.lab ('results\'+$jobId))|Out-Null
        $evidence=Join-Path $fixture.lab ('results\'+$jobId+'\result.json')
        Write-UpdateJson $evidence @{id=$jobId;status=$terminal;cleanupVerified=$true;configCleanupVerified=$true;completedUtc=[DateTime]::UtcNow.ToString('o')}
        $evidenceHash=Get-UpdateHash (Read-UpdateBytes $fixture.lab $evidence)
        $test.archive=@(@{id=$jobId;sha256=(Get-UpdateHash (Read-UpdateBytes $fixture.lab (Join-Path $fixture.lab ('queue\'+$jobId+'.json'))))})
        Stage-Test $fixture $test
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))).status -ceq 'installed') 'unreviewed completed request can leave active queue'
        Check ((Get-UpdateHash (Read-UpdateBytes $fixture.lab $evidence)) -ceq $evidenceHash) 'maintenance never edits acceptance evidence'
    }
    foreach($invalidFlag in @('false','true',0,1,$false)){
        $fixture=New-EngineFixture ('cleanup-flag-'+[guid]::NewGuid().ToString('N'))
        $test=New-TestManifest;$jobId=[guid]::NewGuid().ToString()
        $requestPath=Join-Path $fixture.lab ('queue\'+$jobId+'.json')
        Write-UpdateJson $requestPath @{id=$jobId;action='auto-rules'}
        New-Item -ItemType Directory -Path (Join-Path $fixture.lab ('results\'+$jobId))|Out-Null
        Write-UpdateJson (Join-Path $fixture.lab ('results\'+$jobId+'\result.json')) @{id=$jobId;status='autonomous_captured_unreviewed';cleanupVerified=$invalidFlag;configCleanupVerified=$true;completedUtc=[DateTime]::UtcNow.ToString('o')}
        $test.archive=@(@{id=$jobId;sha256=(Get-UpdateHash (Read-UpdateBytes $fixture.lab $requestPath))})
        Stage-Test $fixture $test
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))).status -ceq 'rejected_preflight') 'only boolean true confirms cleanup'
        Check (Test-Path -LiteralPath $requestPath) 'unconfirmed cleanup request remains queued'
    }
    $fixture=New-EngineFixture 'invalid-signature'
    $test=New-TestManifest;Stage-Test $fixture $test
    $path=Join-Path $fixture.root ('inbox\'+$test.id+'.json')
    $bad=Read-UpdateJson $fixture.root $path 1048576
    $bad.signatureBase64=[Convert]::ToBase64String((New-Object byte[] 384))
    Write-UpdateJson $path $bad
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\'+$test.id+'.json'))).status -ceq 'rejected_preflight') 'engine rejects wrong signature before task mutation'
    Check ($script:task.State -ceq 'Ready') 'signature failure leaves task untouched'
    $state.sequence=142
    $fixture=New-EngineFixture 'remote-archive-maintenance'
    $archive=Join-Path $fixture.root 'private\completed-packages'
    $inbox=Join-Path $fixture.root 'inbox'
    $slot=Join-Path $inbox '_archive-maintenance.json'
    $null=New-Item -ItemType Directory -Path $archive
    $oldReceipts=@{}
    for($sequence=1;$sequence -le 144;$sequence++){
        $terminal=New-TestManifest
        $terminal.sequence=[Math]::Min($sequence,142)
        $payload=New-TestEnvelope $terminal
        $directory=if($sequence -le 128){$archive}else{$inbox}
        [IO.File]::WriteAllBytes((Join-Path $directory ($terminal.id+'.json')),$payload)
        $status=if($sequence -le 142){'installed'}else{'rejected_preflight'}
        $receipt=Join-Path $fixture.root ('public\'+$terminal.id+'.json')
        Write-UpdateJson $receipt @{id=$terminal.id;status=$status;sha256=(Get-UpdateHash $payload);gameLaunched=$false;
            utc=[DateTime]::UtcNow.ToString('o');sequence=$terminal.sequence;revision=$terminal.revision}
        $oldReceipts[$receipt]=Get-UpdateHash (Read-UpdateBytes $fixture.root $receipt)
    }
    function New-MaintenanceTestRequest([string]$Operation,$Plan) {
        $now=[DateTime]::UtcNow
        $request=@{schema=1;purpose='gso-archive-maintenance-v1';id=[guid]::NewGuid().ToString();
            target=$config.target;sessionId=$config.sessionId;sequence=$state.sequence;operation=$Operation;
            createdUtc=$now.ToString('o');expiresUtc=$now.AddMinutes(15).ToString('o');
            planId=$null;planSha256=$null}
        if($Plan){$request.planId=$Plan.id;$request.planSha256=$Plan.planSha256}
        return $request
    }
    function New-MaintenanceTestFrame($Request,[bool]$Tampered=$false) {
        $body=[Text.Encoding]::UTF8.GetBytes(($Request|ConvertTo-Json -Compress))
        $signature=if($Tampered){New-Object byte[] 384}else{$rsa.SignData($body,'SHA256')}
        return ,([Text.Encoding]::UTF8.GetBytes((@{schema=1;manifestBase64=[Convert]::ToBase64String($body);
            signatureBase64=[Convert]::ToBase64String($signature)}|ConvertTo-Json -Compress)))
    }
    function Read-MaintenanceTestResult($Request) {
        return Read-UpdateJson $fixture.root (Join-Path $fixture.root ('public\maintenance-'+$Request.id+'.json'))
    }
    function Initialize-TestGateway($Fixture) {
        $gateway=Get-Content -LiteralPath (Join-Path $Workspace 'kit\updater\Gateway.ps1') -Raw
        $gateway=$gateway.Replace('$root=''C:\ProgramData\GsoClientLabUpdater''','$root=$env:GSO_FIXTURE_UPDATER')
        $gateway=$gateway.Replace('$lab=''C:\ProgramData\GsoClientLab''','$lab=$env:GSO_FIXTURE_LAB')
        $bin=Join-Path $Fixture.root 'bin'
        foreach($name in 'Update.Common.ps1','Update.Engine.ps1','Gateway.Input.ps1'){
            Copy-Item -LiteralPath (Join-Path $Workspace ('kit\updater\'+$name)) -Destination $bin
        }
        $path=Join-Path $bin 'Fixture-Gateway.ps1'
        [IO.File]::WriteAllText($path,$gateway)
        $Fixture.config|Add-Member -NotePropertyName transportSid -NotePropertyValue ([Security.Principal.WindowsIdentity]::GetCurrent().User.Value)
        Write-UpdateJson (Join-Path $bin 'config.json') $Fixture.config
        return $path
    }
    function Invoke-MaintenanceTestGateway([string]$Command,[byte[]]$Frame) {
        $start=[Diagnostics.ProcessStartInfo]::new((Get-Process -Id $PID).Path)
        $start.Arguments='-NoProfile -File "'+$gatewayPath+'"'
        $start.UseShellExecute=$false
        $start.RedirectStandardInput=$true
        $start.RedirectStandardOutput=$true
        $start.EnvironmentVariables['GSO_FIXTURE_UPDATER']=$fixture.root
        $start.EnvironmentVariables['GSO_FIXTURE_LAB']=$fixture.lab
        $start.EnvironmentVariables['SSH_ORIGINAL_COMMAND']=$Command
        $child=[Diagnostics.Process]::Start($start)
        try{
            if($Frame){$child.StandardInput.Write([Text.Encoding]::ASCII.GetString($Frame))}
            $child.StandardInput.Close()
            $output=$child.StandardOutput.ReadToEndAsync()
            if(-not $child.WaitForExit(15000)){throw 'Gateway fixture exceeded timeout.'}
            return @{code=$child.ExitCode;result=($output.GetAwaiter().GetResult()|ConvertFrom-Json)}
        }finally{
            if(-not $child.HasExited){$child.Kill()}
            $child.Dispose()
        }
    }
    function Test-InboxGatewayStatus {
        $fixture=New-EngineFixture 'inbox-gateway-status'
        $gatewayPath=Initialize-TestGateway $fixture
        $id=[guid]::NewGuid().ToString()
        $missingId=[guid]::NewGuid().ToString()
        $command='update-status '+$id
        $path=Join-Path $fixture.root ('inbox\'+$id+'.json')
        $publicStatePath=Join-Path $fixture.root 'public\state.json'
        $bytes=[byte[]](49,50,51)
        $hash=Get-UpdateHash $bytes

        Write-UpdateJson $publicStatePath @{utc=[DateTime]::UtcNow.ToString('o')}
        $legacy=Invoke-MaintenanceTestGateway $command
        Check ($legacy.code -eq 0 -and $legacy.result.status -ceq 'not_reported' -and $legacy.result.inbox.status -ceq 'unknown') 'legacy state never implies absent'
        Publish-UpdateState $fixture.root $fixture.config $state
        $empty=Invoke-MaintenanceTestGateway $command
        Check ($empty.code -eq 0 -and $empty.result.inbox.status -ceq 'absent' -and (Get-UpdateUtc $empty.result.inbox.observedUtc) -le [DateTime]::UtcNow) 'fresh empty snapshot confirms absence at observation time'

        $exclusive=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
        try{
            $exclusive.Write($bytes,0,1)
            Publish-UpdateState $fixture.root $fixture.config $state
            $busy=Invoke-MaintenanceTestGateway $command
            Check ($busy.code -eq 0 -and $busy.result.inbox.status -ceq 'writing_or_busy' -and -not $busy.result.inbox.PSObject.Properties['sha256']) 'open upload has no digest or terminal result'
            $exclusive.Write($bytes,1,2)
        }finally{$exclusive.Dispose()}
        Publish-UpdateState $fixture.root $fixture.config $state
        $present=Invoke-MaintenanceTestGateway $command
        Check ($present.code -eq 0 -and $present.result.status -ceq 'not_reported' -and $present.result.inbox.status -ceq 'present' -and $present.result.inbox.bytes -eq 3 -and $present.result.inbox.sha256 -ceq $hash) 'closed upload reports exact bytes and SHA-256 without a terminal receipt'

        $other=Invoke-MaintenanceTestGateway ('update-status '+$missingId)
        Check ($other.code -eq 0 -and $other.result.id -ceq $missingId -and $other.result.inbox.status -ceq 'absent' -and -not $other.result.inbox.PSObject.Properties['sha256']) 'another ID does not receive package metadata'
        $summary=Invoke-MaintenanceTestGateway 'update-status'
        Check ($summary.code -eq 0 -and $summary.result.inbox.entries -eq 1 -and -not $summary.result.PSObject.Properties['inboxSnapshot']) 'general status preserves aggregate shape'

        $snapshot=Read-UpdateJson $fixture.root $publicStatePath
        foreach($offset in -121,30){
            $snapshot.inboxSnapshot.observedUtc=[DateTime]::UtcNow.AddSeconds($offset).ToString('o')
            Write-UpdateJson $publicStatePath $snapshot
            $invalidTime=Invoke-MaintenanceTestGateway $command
            Check ($invalidTime.code -eq 0 -and $invalidTime.result.inbox.status -ceq 'unknown') 'stale and future snapshots cannot confirm presence'
        }
        $snapshot.inboxSnapshot.observedUtc=[DateTime]::UtcNow.ToString('o')
        $snapshot.inboxSnapshot.packages=@(@{status='present'})
        Write-UpdateJson $publicStatePath $snapshot
        $invalidSnapshot=Invoke-MaintenanceTestGateway ('update-status '+$missingId)
        Check ($invalidSnapshot.code -eq 0 -and $invalidSnapshot.result.inbox.status -ceq 'unknown') 'malformed snapshot cannot confirm absence'

        Publish-UpdateState $fixture.root $fixture.config $state
        Write-UpdateJson (Join-Path $fixture.root ('public\'+$id+'.json')) @{id=$id;status='installed';sha256=$hash}
        $installed=Invoke-MaintenanceTestGateway $command
        Check ($installed.code -eq 0 -and $installed.result.status -ceq 'installed' -and $installed.result.sha256 -ceq $hash -and -not $installed.result.PSObject.Properties['inbox']) 'terminal receipt takes precedence and retains its shape'
    }
    $gatewayPath=Initialize-TestGateway $fixture
    Publish-UpdateState $fixture.root $fixture.config $state
    $request=New-MaintenanceTestRequest 'Plan' $null
    $badFrame=New-MaintenanceTestFrame $request $true
    $stage='update-maintenance-stage '+$request.id
    Check ((Invoke-MaintenanceTestGateway ($stage+' '+$badFrame.Length) $badFrame).code -eq 1) 'gateway rejects invalid signature despite reserved capacity'
    [IO.File]::WriteAllBytes($slot,$badFrame)
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check (!(Test-Path -LiteralPath $slot) -and (Test-Path -LiteralPath $archive)) 'invalid signature cannot select an archive operation'
    $invalid=New-MaintenanceTestRequest 'Execute' $null
    Reject { Test-ArchiveMaintenanceEnvelope (New-MaintenanceTestFrame $invalid) $fixture.config $state } 'arbitrary operations rejected'
    $invalid=New-MaintenanceTestRequest 'Plan' $null
    $invalid.target='another-machine'
    Reject { Test-ArchiveMaintenanceEnvelope (New-MaintenanceTestFrame $invalid) $fixture.config $state } 'another target rejected'
    $invalid=New-MaintenanceTestRequest 'Plan' $null
    $invalid.expiresUtc=[DateTime]::UtcNow.AddMinutes(-1).ToString('o')
    $expiredFrame=New-MaintenanceTestFrame $invalid
    $null=Test-ArchiveMaintenanceEnvelope $expiredFrame $fixture.config $state
    [IO.File]::WriteAllBytes($slot,$expiredFrame)
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-MaintenanceTestResult $invalid).status -ceq 'rejected') 'expired signature cannot execute'
    $frame=New-MaintenanceTestFrame $request
    $staged=Invoke-MaintenanceTestGateway ($stage+' '+$frame.Length) $frame
    Check ($staged.code -eq 0 -and $staged.result.sha256 -ceq (Get-UpdateHash $frame)) 'gateway stages a signed request with the normal inbox full'
    Check ((Invoke-MaintenanceTestGateway ($stage+' '+$frame.Length) $frame).code -eq 1) 'gateway will not overwrite a staged request'
    Check ((Get-UpdateInboxInventory $fixture.root $fixture.config $state).entries -eq 16) 'maintenance slot is independent at full inbox capacity'
    $script:busy=$true
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check (Test-Path -LiteralPath $slot) 'busy worker leaves authorized request pending'
    $script:busy=$false
    $watch=[Diagnostics.Stopwatch]::StartNew()
    Invoke-UpdateTick $fixture.root $fixture.lab
    $planMilliseconds=$watch.ElapsedMilliseconds
    $plan=Read-MaintenanceTestResult $request
    Check ($plan.status -ceq 'planned' -and $plan.archived -eq 128 -and $plan.inboxEntries -eq 16 -and $plan.eligible -eq 14) 'plan verifies exact capacity without moving packages'
    $remotePlan=Invoke-MaintenanceTestGateway ('update-maintenance-status '+$request.id)
    Check ($remotePlan.code -eq 0 -and $remotePlan.result.planSha256 -ceq $plan.planSha256) 'gateway returns a digest-bound plan receipt'
    Check (@(Get-ChildItem -LiteralPath $archive -File).Count -eq 128) 'plan keeps the active archive'
    $wrongHash=New-MaintenanceTestRequest 'ApplyArchiveCapacity' $plan
    $wrongHash.planSha256='F'*64
    [IO.File]::WriteAllBytes($slot,(New-MaintenanceTestFrame $wrongHash))
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-MaintenanceTestResult $wrongHash).status -ceq 'rejected') 'signed apply with wrong plan hash is rejected'
    Check (Test-Path -LiteralPath $archive) 'wrong plan hash leaves the archive in place'
    $changed=New-MaintenanceTestRequest 'ApplyArchiveCapacity' $plan
    $archivedItem=Get-ChildItem -LiteralPath $archive -File|Select-Object -First 1
    $before=[IO.File]::ReadAllBytes($archivedItem.FullName)
    [IO.File]::AppendAllText($archivedItem.FullName,' ')
    try{
        [IO.File]::WriteAllBytes($slot,(New-MaintenanceTestFrame $changed))
        Invoke-UpdateTick $fixture.root $fixture.lab
        Check ((Read-MaintenanceTestResult $changed).status -ceq 'rejected') 'changed archive cannot be applied'
    }finally{[IO.File]::WriteAllBytes($archivedItem.FullName,$before)}
    . (Join-Path $PSScriptRoot 'Test-ArchiveRotation.ps1')
    Test-ArchiveRotation $fixture
    $interrupted=Join-Path $sandbox 'archive-interrupt'
    $null=New-Item -ItemType Directory -Path $interrupted
    Copy-Item -LiteralPath $fixture.root -Destination $interrupted -Recurse
    Copy-Item -LiteralPath $fixture.lab -Destination $interrupted -Recurse
    $interruptedRoot=Join-Path $interrupted 'updater'
    $interruptedLab=Join-Path $interrupted 'lab'
    $interruptedApply=New-MaintenanceTestRequest 'ApplyArchiveCapacity' $plan
    $interruptedResult=@{}
    Invoke-ArchiveMaintenanceApply $interruptedRoot $interruptedLab $fixture.config $state $interruptedApply $interruptedResult
    # Stop at the boundary between the move and the durable public receipt.
    $missingReceipt=Join-Path $interruptedRoot ('public\maintenance-'+$interruptedApply.id+'.json')
    Check ($interruptedResult.status -ceq 'applied' -and !(Test-Path -LiteralPath $missingReceipt)) 'interruption fixture reaches verified move before receipt'
    Invoke-UpdateTick $interruptedRoot $interruptedLab
    $interruptedState=Read-UpdateJson $interruptedRoot (Join-Path $interruptedRoot 'public\state.json')
    $interruptedHeld=Join-Path $interruptedRoot ('private\completed-packages-held-'+$interruptedApply.id)
    Check ($interruptedState.blocked -and $interruptedState.inbox.entries -eq 16) 'restart blocks without retiring inbox after a lost receipt'
    Check (@(Get-ChildItem -LiteralPath $interruptedHeld -File).Count -eq 128 -and !(Test-Path -LiteralPath $missingReceipt)) 'restart preserves the held archive and does not invent a receipt'
    $apply=New-MaintenanceTestRequest 'ApplyArchiveCapacity' $plan
    $applyBytes=New-MaintenanceTestFrame $apply
    [IO.File]::WriteAllBytes($slot,$applyBytes)
    $watch.Restart()
    Invoke-UpdateTick $fixture.root $fixture.lab
    $applyMilliseconds=$watch.ElapsedMilliseconds
    $held=Join-Path $fixture.root ('private\completed-packages-held-'+$apply.id)
    Check ((Read-MaintenanceTestResult $apply).status -ceq 'applied') 'matching signed plan is applied once'
    Check (!(Test-Path -LiteralPath $archive) -and @(Get-ChildItem -LiteralPath $held -File).Count -eq 128) 'archive is held intact'
    Check (@(Get-ChildItem -LiteralPath $inbox -File).Count -eq 16) 'apply keeps inbox untouched until the standard tick'
    [IO.File]::WriteAllBytes($slot,$applyBytes)
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check (!(Test-Path -LiteralPath $slot) -and !(Test-Path -LiteralPath $archive)) 'replay is consumed without repeating the apply'
    Invoke-UpdateTick $fixture.root $fixture.lab
    Invoke-UpdateTick $fixture.root $fixture.lab
    $current=Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')
    Check ($current.sequence -eq 142 -and $current.inbox.entries -eq 2 -and $current.inbox.retained -eq 14) 'ordinary ticks free fourteen slots and preserve sequence'
    Check (@($oldReceipts.Keys|Where-Object{(Get-UpdateHash (Read-UpdateBytes $fixture.root $_)) -cne $oldReceipts[$_]}).Count -eq 0) 'all prior receipts unchanged'
    Write-UpdateJson (Join-Path $fixture.root 'private\archive-maintenance-active.json') @{id=$apply.id}
    Invoke-UpdateTick $fixture.root $fixture.lab
    Check ((Read-UpdateJson $fixture.root (Join-Path $fixture.root 'public\state.json')).blocked) 'an interrupted archive transaction blocks further ticks'
    Check (@(Get-ChildItem -LiteralPath $held -File).Count -eq 128) 'interruption preserves the held archive'
    Test-InboxGatewayStatus
    $report=@{passed=$true;checks=$script:checks;runtime=$PSVersionTable.PSVersion.ToString();sandbox=$sandbox;realTasksChanged=$false;
        networkUsed=$false;nativeInputSent=$false;maintenancePlanMilliseconds=$planMilliseconds;maintenanceApplyMilliseconds=$applyMilliseconds}
    if($ReportPath){$report|ConvertTo-Json|Set-Content -LiteralPath $ReportPath -Encoding UTF8}
    $report|ConvertTo-Json
}finally{$rsa.Dispose()}
