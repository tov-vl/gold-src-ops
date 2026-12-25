#requires -Version 5.1
# Uses the disposable signer, task mocks and gateway child process in Test-Updater.
function Test-ArchiveRotation($Source) {
    $fixture=New-EngineFixture 'rotate'
    $root=$fixture.root
    $lab=$fixture.lab
    $private=Join-Path $root 'private'
    $archive=Join-Path $private 'completed-packages'
    $slot=Join-Path $root 'inbox\_archive-maintenance.json'
    $gatewayPath=Initialize-TestGateway $fixture
    Copy-Item -LiteralPath (Join-Path $Source.root 'private\completed-packages') -Destination $private -Recurse
    $receipts=@{}
    foreach($file in (Get-ChildItem -LiteralPath $archive -File)){
        $receipt=Join-Path $root ('public\'+$file.Name)
        Copy-Item -LiteralPath (Join-Path $Source.root ('public\'+$file.Name)) -Destination $receipt
        $receipts[$receipt]=(Get-FileHash -LiteralPath $receipt).Hash
    }
    foreach($index in 1..4){
        $test=New-TestManifest
        Stage-Test $fixture $test
        $receipt=Join-Path $root ('public\'+$test.id+'.json')
        Write-UpdateJson $receipt @{id=$test.id;status='rejected_preflight';automaticRetryAllowed=$false}
        $receipts[$receipt]=(Get-FileHash -LiteralPath $receipt).Hash
    }
    function Invoke-RotationFixture([string]$Operation,$Plan) {
        $request=New-MaintenanceTestRequest $Operation $Plan
        [IO.File]::WriteAllBytes($slot,(New-MaintenanceTestFrame $request))
        Invoke-UpdateTick $root $lab
        return Read-MaintenanceTestResult $request
    }
    Publish-UpdateState $root $fixture.config $state
    Check ((Invoke-MaintenanceTestGateway 'update-status').result.archiveRotation -ceq 'signed-rotation-v1') 'rotation advertised through the pinned gateway'
    Check ((Invoke-RotationFixture 'Plan').status -ceq 'rejected') 'original plan still requires a full inbox'
    $request=New-MaintenanceTestRequest 'PlanPackages' $null
    $frame=New-MaintenanceTestFrame $request
    $command='update-maintenance-stage '+$request.id+' '+$frame.Length
    Check ((Invoke-MaintenanceTestGateway $command $frame).code -eq 0) 'signed partial-inbox rotation staged'
    $script:gameRunning=$true
    Invoke-UpdateTick $root $lab
    Check (Test-Path -LiteralPath $slot) 'a running game defers rotation'
    $script:gameRunning=$false
    $script:busy=$true
    $script:pollFixture=$fixture
    $script:pollManifest=$request
    $script:pollAction={$script:busy=$false}
    Invoke-UpdateTick $root $lab
    $script:pollFixture=$null
    $script:pollAction=$null
    $plan=Read-MaintenanceTestResult $request
    Check ($script:pollCalls -eq 1 -and $plan.status -ceq 'planned' -and $plan.archived -eq 128 -and $plan.inboxEntries -eq 4 -and $plan.eligible -eq 0) 'same tick plans a full archive with four protected entries'
    Check ((Invoke-MaintenanceTestGateway $command $frame).code -eq 1) 'gateway rejects a replayed plan ID'
    Check ((Invoke-RotationFixture 'ApplyRequests' $plan).status -ceq 'rejected') 'package plan cannot rotate requests'
    Check ((Invoke-RotationFixture 'ApplyArchiveCapacity' $plan).status -ceq 'rejected') 'partial plan cannot use original apply'
    $protected=Get-ChildItem -LiteralPath (Join-Path $root 'inbox') -File|Select-Object -First 1
    $before=[IO.File]::ReadAllBytes($protected.FullName)
    [IO.File]::AppendAllText($protected.FullName,' ')
    Check ((Invoke-RotationFixture 'ApplyPackages' $plan).status -ceq 'rejected') 'protected package drift invalidates plan'
    [IO.File]::WriteAllBytes($protected.FullName,$before)
    $savedPackage=Get-ChildItem -LiteralPath $archive -File|Select-Object -First 1
    $packageFrame=[IO.File]::ReadAllBytes($savedPackage.FullName)
    $apply=Invoke-RotationFixture 'ApplyPackages' $plan
    Check ($apply.status -ceq 'applied' -and $apply.preserved -eq 128 -and $apply.receiptsSha256 -ceq $plan.receiptsSha256 -and $apply.archiveSha256 -ceq $plan.archiveSha256) 'rotated packages and receipts unchanged'
    Check ((Invoke-RotationFixture 'ApplyPackages' $plan).status -ceq 'rejected') 'a fresh ID cannot reuse the package plan'
    Check ((Invoke-MaintenanceTestGateway ('update-stage '+$savedPackage.BaseName+' '+$packageFrame.Length) $packageFrame).code -eq 1) 'old package ID remains reserved'
    # Rule out the stale sequence alone explaining the rejection.
    $forUsedId=New-TestManifest
    $forUsedId.sequence=$state.sequence+1
    $forUsedId.id=$savedPackage.BaseName
    $currentFrame=[byte[]](New-TestEnvelope $forUsedId)
    $valid=Test-UpdateEnvelope $currentFrame $fixture.config $state
    Check ($valid.manifest.id -ceq $savedPackage.BaseName -and $valid.manifest.sequence -eq 143) 'freshly signed replay has the correct next sequence'
    $again=Invoke-MaintenanceTestGateway ('update-stage '+$savedPackage.BaseName+' '+$currentFrame.Length) $currentFrame
    Check ($again.code -eq 1 -and !(Test-Path -LiteralPath (Join-Path $root ('inbox\'+$savedPackage.Name)))) 'gateway also rejects a valid fresh signature for a used package ID'
    Check (@($receipts.Keys|Where-Object{(Get-FileHash -LiteralPath $_).Hash -cne $receipts[$_]}).Count -eq 0) 'all retained and protected package receipts unchanged'

    $jobs=Join-Path $lab 'before-revision-10\requests'
    $legacy=Join-Path $lab 'before-revision-06\requests'
    $null=[IO.Directory]::CreateDirectory($legacy)
    Check ((Invoke-RotationFixture 'PlanRequests').reason -ceq 'reader_required') 'an old broker cannot strand rotated jobs'
    $localState=Read-UpdateJson $root (Join-Path $private 'state.json')
    $reader=Join-Path $lab 'code\Broker.ps1'
    [IO.File]::Copy((Join-Path $Workspace 'kit\code\Broker.ps1'),$reader,$true)
    $localState.codeHashes.'Broker.ps1'=(Get-FileHash -LiteralPath $reader).Hash
    Write-UpdateJson (Join-Path $private 'state.json') $localState
    Check ((Invoke-RotationFixture 'PlanRequests').status -ceq 'rejected') 'empty request generation is not rotated'
    $records=@{}
    foreach($index in 1..128){
        $id=[guid]::NewGuid().ToString()
        $job=Join-Path $jobs ($id+'.json')
        $claim=Join-Path $lab ('queue\'+$id+'.json.claim')
        $receipt=Join-Path $lab ('results\'+$id+'\result.json')
        $null=[IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($receipt))
        if($index -eq 1){
            # The first capture broker used the job itself as the reservation.
            $earlyId=$id
            $earlyJob=$job
            $earlyReceipt=$receipt
            $earlyClaim=$claim
            $frames=@(foreach($number in 1,2){
                $imagePath=Join-Path ([IO.Path]::GetDirectoryName($receipt)) ('image-'+$number+'.bin')
                [IO.File]::WriteAllBytes($imagePath,([byte[]](@($number)*64)))
                @{number=$number;bytes=64;sha256=(Get-FileHash -LiteralPath $imagePath).Hash}
            })
            Write-UpdateJson $job @{id=$id;action='capture-panel';panel='rules';language='en';createdUtc=[DateTime]::UtcNow.AddMinutes(-11).ToString('o')}
            Write-UpdateJson $receipt @{id=$id;action='capture-panel';status='captured_unreviewed';images=$frames;automaticRetryAllowed=$false
                cleanupVerified=$true;configCleanupVerified=$true;completedUtc=[DateTime]::UtcNow.AddMinutes(-10).ToString('o')}
        }else{
            [IO.File]::Create($claim).Dispose()
            Write-UpdateJson $job @{id=$id;action='launch-local-smoke'}
            Write-UpdateJson $receipt @{id=$id;status='rejected_preflight';completedUtc=[DateTime]::UtcNow.ToString('o')}
        }
        $records[$receipt]=(Get-FileHash -LiteralPath $receipt).Hash
    }
    $duplicate=Join-Path $legacy ($id+'.json')
    Copy-Item -LiteralPath $job -Destination $duplicate
    Check ((Invoke-RotationFixture 'PlanRequests').status -ceq 'rejected') 'duplicate legacy job fails closed'
    [IO.File]::Move($duplicate,(Join-Path $legacy ([guid]::NewGuid().ToString()+'.json')))
    $missing=$claim+'.saved'
    [IO.File]::Move($claim,$missing)
    Check ((Invoke-RotationFixture 'PlanRequests').reason -ceq 'claim_missing') 'missing replay claim fails closed'
    $migrationDir=Join-Path $lab 'before-revision-10'
    $transactionFile=Join-Path $migrationDir 'transaction.json'
    $inventory=Join-Path $migrationDir 'archive-plan.json'
    $transaction=@{revision=10;utc=[DateTime]::UtcNow.ToString('o');status='installed'}
    $prefix='results\'+$earlyId+'\'
    $proof=@(@{path=$prefix+'result.json';sha256=$records[$earlyReceipt]})
    foreach($frame in $frames){$proof+=@{path=$prefix+'image-'+$frame.number+'.bin';sha256=$frame.sha256}}
    $earlyHash=(Get-FileHash -LiteralPath $earlyJob).Hash
    $entry=@{id=$earlyId;terminalStatus='captured_unreviewed';requestSha256=$earlyHash;evidence=$proof}
    Write-UpdateJson $transactionFile $transaction
    Write-UpdateJson $inventory @{entries=@($entry)}
    Check ((Invoke-RotationFixture 'PlanRequests').reason -ceq 'claim_missing') 'original capture evidence never substitutes for a modern claim'
    [IO.File]::Move($missing,$claim)
    $earlyRequest=Read-UpdateJson $lab $earlyJob
    $earlyResult=Read-UpdateJson $lab $earlyReceipt
    $earlyProof={Get-OriginalCaptureClaim $lab $earlyRequest $earlyResult $earlyHash $records[$earlyReceipt]}
    Check ((& $earlyProof) -cmatch '^[0-9A-F]{64}$') 'an original capture is attested by its complete migration evidence'
    $transaction.status='rolled_back'
    Write-UpdateJson $transactionFile $transaction
    Reject $earlyProof 'rolled back migration cannot attest a claim'
    $transaction.status='installed'
    Write-UpdateJson $transactionFile $transaction
    $earlyResult.automaticRetryAllowed=$true
    Reject $earlyProof 'early receipt must forbid another attempt'
    $earlyResult.automaticRetryAllowed=$false
    $proof[1].path='..\other.bin'
    Write-UpdateJson $inventory @{entries=@($entry)}
    Reject $earlyProof 'migration evidence cannot redirect file reads'
    $proof[1].path=$prefix+'image-1.bin'
    Write-UpdateJson $inventory @{entries=@($entry,$entry)}
    Reject $earlyProof 'duplicate migration entries are ambiguous'
    Write-UpdateJson $inventory @{entries=@($entry)}
    $earlyImage=[IO.File]::ReadAllBytes($imagePath)
    [IO.File]::WriteAllBytes($imagePath,([byte[]](@(7)*64)))
    Reject $earlyProof 'legacy image substitution of identical length refused'
    [IO.File]::WriteAllBytes($imagePath,$earlyImage)
    $plan=Invoke-RotationFixture 'PlanRequests'
    Check ($plan.status -ceq 'planned' -and $plan.archived -eq 128 -and $plan.originalClaims -eq 1) 'complete request generation planned'
    $queuedId=[guid]::NewGuid().ToString()
    $queued=Join-Path $lab ('queue\'+$queuedId+'.json')
    Write-UpdateJson $queued @{id=$queuedId;action='launch-local-smoke'}
    Check ((Invoke-RotationFixture 'ApplyRequests' $plan).reason -ceq 'unfinished_job') 'queued job cannot be bypassed by maintenance'
    [IO.File]::Move($queued,($queued+'.fixture'))
    Check ((Invoke-RotationFixture 'ApplyPackages' $plan).status -ceq 'rejected') 'request plan cannot rotate packages'
    foreach($file in @($job,$receipt,$earlyJob,$earlyReceipt,$transactionFile,$inventory)){
        $before=[IO.File]::ReadAllBytes($file)
        [IO.File]::AppendAllText($file,' ')
        Check ((Invoke-RotationFixture 'ApplyRequests' $plan).status -ceq 'rejected') 'job or receipt drift cancels rotation'
        [IO.File]::WriteAllBytes($file,$before)
    }
    $applyRequest=New-MaintenanceTestRequest 'ApplyRequests' $plan
    $frame=New-MaintenanceTestFrame $applyRequest
    [IO.File]::WriteAllBytes($slot,$frame)
    Invoke-UpdateTick $root $lab
    $apply=Read-MaintenanceTestResult $applyRequest
    $held=$jobs+'-held-'+$apply.id
    Check ($apply.status -ceq 'applied' -and $apply.preserved -eq 128 -and $plan.archiveSha256 -ceq $apply.archiveSha256 -and $plan.receiptsSha256 -ceq $apply.receiptsSha256 -and $plan.snapshotSha256 -ceq $apply.snapshotSha256) 'request bytes, claims and receipts match both sides'
    Check (@(Get-ChildItem -LiteralPath $jobs -Force).Count -eq 0 -and @(Get-ChildItem -LiteralPath $held -Force).Count -eq 128 -and @(Get-ChildItem -LiteralPath $legacy).Count -eq 1) 'only the full active generation moved'
    $applyReceipt=Join-Path $root ('public\maintenance-'+$apply.id+'.json')
    $applyDigest=(Get-FileHash -LiteralPath $applyReceipt).Hash
    [IO.File]::WriteAllBytes($slot,$frame)
    Invoke-UpdateTick $root $lab
    Check ((Get-FileHash -LiteralPath $applyReceipt).Hash -ceq $applyDigest -and !(Test-Path -LiteralPath $slot)) 'replayed apply cannot rewrite its receipt'
    Check ((Invoke-RotationFixture 'ApplyRequests' $plan).status -ceq 'rejected') 'one-time request plan consumed'
    Check (@($records.Keys|Where-Object{(Get-FileHash -LiteralPath $_).Hash -cne $records[$_]}).Count -eq 0 -and @(Get-ChildItem -LiteralPath (Join-Path $lab 'queue') -Filter '*.claim').Count -eq 127) 'all job receipts and claims retained'
    Check ($apply.originalClaims -eq 1 -and !(Test-Path -LiteralPath $earlyClaim) -and (Get-FileHash -LiteralPath $imagePath).Hash -ceq $frames[1].sha256) 'original claim and frames retained without a synthetic marker'
    Reject { Assert-RequestArchiveReader $script:bytesByName['Broker.ps1'] } 'a future runner cannot silently remove the held archive reader'
    Invoke-UpdateTick $root $lab
    $current=Read-UpdateJson $root (Join-Path $root 'public\state.json')
    Check (!$current.blocked -and $current.sequence -eq 142 -and $current.inbox.entries -eq 4 -and $current.inbox.protected -eq 4 -and $current.inbox.retained -eq 0 -and $script:disables -eq 0) 'rotation leaves protected entries and worker alone'
    # A worker starting on the same minute must not starve ordinary package retirement.
    $installed=New-TestManifest
    $installed.sequence=142
    Stage-Test $fixture $installed
    $package=Join-Path $root ('inbox\'+$installed.id+'.json')
    $hash=(Get-FileHash -LiteralPath $package).Hash
    $receipt=Join-Path $root ('public\'+$installed.id+'.json')
    Write-UpdateJson $receipt @{id=$installed.id;status='installed';sha256=$hash;gameLaunched=$false;
        utc=[DateTime]::UtcNow.ToString('o');sequence=142;revision=$installed.revision}
    $receiptHash=(Get-FileHash -LiteralPath $receipt).Hash
    $script:task.State='Running'
    $script:busy=$true
    $script:pollFixture=$fixture
    $script:pollManifest=New-TestManifest
    $script:pollAction={$script:busy=$false;$script:task.State='Ready'}
    Invoke-UpdateTick $root $lab
    $script:pollFixture=$null
    $script:pollAction=$null
    Check (!(Test-Path -LiteralPath $package) -and (Get-FileHash -LiteralPath (Join-Path $archive ($installed.id+'.json'))).Hash -ceq $hash -and (Get-FileHash -LiteralPath $receipt).Hash -ceq $receiptHash) 'idle handoff retires the next package without changing its receipt'
    $blockedId=[guid]::NewGuid().ToString()
    Write-UpdateJson (Join-Path $private 'archive-maintenance-active.json') @{id=$blockedId}
    [IO.Directory]::Move($jobs,($jobs+'-empty-'+$blockedId))
    Invoke-UpdateTick $root $lab
    Check ((Read-UpdateJson $root (Join-Path $root 'public\state.json')).blocked -and
        !(Test-Path -LiteralPath $jobs) -and !(Test-Path -LiteralPath (Join-Path $root ('public\maintenance-'+$blockedId+'.json')))) 'restart cannot finish an interrupted directory swap or invent a receipt'
}
