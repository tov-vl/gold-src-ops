#requires -Version 5.1
# Synthetic private observer. No desktop, Steam, SSH or game process.
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. "$PSScriptRoot/PracticeDeparture.ps1"
. "$PSScriptRoot/Departure.ps1"

$script:checks = 0
function Check($Ok, $Reason) {
    $script:checks++
    if (!$Ok) { throw $Reason }
}
function Reject([scriptblock]$Action, $Reason) {
    $failed = $false
    try { $null = & $Action } catch { $failed = $true }
    Check $failed $Reason
}
function Copy-Record($Record) { $Record | ConvertTo-Json -Depth 20 -Compress | ConvertFrom-Json }

$jobs = @([guid]::NewGuid().ToString(), [guid]::NewGuid().ToString())
function Test-LabPracticeJob($Job) { return $Job.id -cin $jobs }
function Assert-LabPracticeOwner($Context) {
    if ($script:fault -eq 'focus') { throw 'Lost practice window.' }
}
function Assert-LabAutoContext($Root, $Policy, $Job, $Clock, [switch]$BeforeInput) {
    if (!$BeforeInput -or $script:fault -eq 'expired') { throw 'Expired trial.' }
}
function Assert-LabInteractionOwner($Policy, $Result) {
    if ($script:fault -eq 'lost' -and $script:ms -ge 1200) { throw 'Lost game process.' }
}
function Get-LabAutoElapsed($Clock) { return $script:ms / 1000.0 }
function Wait-LabAutoTick($Milliseconds) { $script:ms += $Milliseconds }
function Write-LabJson($Path, $Result) {
    if ($Result.practice.phase -ceq 'await-disconnect') { $script:claim = Copy-Record $Result }
    elseif ($Result.practice.departure.sequence -in @(2, 4)) { $script:pulses += @(Copy-Record $Result) }
}
function Read-LabPublicConsole($Probe, $Launched, $Diagnostic) {
    $token = ([guid]$Probe).ToString('N')
    $prefix = "GL Extensions: fixture GSO_RENDERER_END_$token`r`n"
    if ($script:fault -eq 'anchor') { $prefix += $prefix }
    if ($script:fault -eq 'missing' -or ($script:ms -lt 150 -and $script:fault -ne 'early')) { return $prefix }
    $edge = "G7_EDGE`r`nG6_$($token)_dr_leave`r`nG8_END`r`n"
    switch ($script:fault) {
        'foreign'   { $edge = $edge.Replace($token, ('f' * 32)) }
        'partial'   { $edge = $edge.Replace('G8_END', 'G8_') }
        'duplicate' { $edge += $edge }
        'late'      { if ($script:ms -gt 3000) { $edge += $edge } }
        'gone'      { if ($script:ms -gt 3000) { $edge = '' } }
        'before'    { return $edge + $prefix }
    }
    return $prefix + $edge
}

function Invoke-Visit([int]$Index, [string]$Fault = '') {
    $script:fault = $Fault
    $script:ms = 0
    $script:pulses = @()
    $script:claim = $null
    $job = @{id=$jobs[$Index]}
    $frameNames = @('welcome', 'train-ready', 'train-moving', 'walk', 'train-after', 'ordinary',
                    'ordinary-late', 'ordinary-before', 'stop')
    $record = [ordered]@{schema=13; frames=@{}; confirmedOrder=@{dr_moved=8}; phase='capture'; automaticRetryAllowed=$false}
    if ($Index) { $frameNames = @('return-panel'); $record['visit'] = 'return' }
    foreach ($name in $frameNames) { $record.frames[$name] = 1 }
    if ($Fault -eq 'incomplete') { $record.frames.Clear() }
    $result = @{
        id=$job.id; gamePid=42; gameStartedUtc="2026-01-01T10:0$($Index):00Z"; gameSessionId=1
        status='launch_requested'; stage='interaction'; launchCommandDispatched=$true; automaticRetryAllowed=$false
        images=@(1..@(5, 1)[$Index]); interaction=@{checkpoints=@(1..4)}
        readiness=@{status='ready'; setupAcknowledged=$true}; practice=$record
    }
    $ctx = @{job=$job; result=$result; record=$record; probe=$job.id; launched=0;
             root=''; clock=0; path=''; policy=@{}}
    Confirm-LabPracticeDeparture $ctx
    if ($Fault) { return }
    Check ($script:ms -eq 18150 -and $record.departure.sequence -eq 36) 'Short observation.'
    Reject { Confirm-LabPracticeDeparture $ctx } 'Replayed worker.'
    return $result
}

function Save-Fixture($Name, $Object) {
    $data = $Object | ConvertTo-Json -Depth 20 -Compress
    [IO.File]::WriteAllText((Join-Path $trial $Name), $data)
}
$trial = Join-Path ([IO.Path]::GetTempPath()) ('practice-exit-' + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $trial
$review = Join-Path $PSScriptRoot 'Review-PracticeDeparture.ps1'
try {
    Reject { New-LabPracticeExitAlias @{id=[guid]::NewGuid().ToString()} } 'Foreign alias.'
    foreach ($faultCase in 'early','partial','missing','before','foreign','duplicate','late','gone','lost',
                            'expired','focus','incomplete','anchor') {
        Reject { Invoke-Visit 0 $faultCase } "Accepted $faultCase."
        if ($faultCase -in @('partial', 'missing')) {
            Check ($script:ms -ge 28000 -and $script:ms -lt 28150) 'Marker timeout drift.'
        }
    }
    Save-Fixture 'plan.json' @{map='de_train'; id=$jobs[0]; visits=$jobs}
    $log = @('B63_MATCH approved=1 same_account=1 new_connection=1', 'B40_NORMAL_VERIFIED')
    $state = 'B40_STATE t=2.1 humans=0 bots=0 walls=0 quota=0 gate=0 owner=0 menu=1'
    foreach ($index in 0, 1) {
        $id = $jobs[$index]
        $visit = $index + 1
        $program = New-LabPracticeExitAlias @{id=$id}
        $token = $id.Replace('-', '')
        Check ($program -ceq ('alias g6_dr_leave "alias g6_dr_leave;echo G7_EDGE;echo G6_' +
            $token + '_dr_leave;echo G8_END;disconnect"')) 'Unscoped exit.'
        $result = Invoke-Visit $index
        $step = Join-Path $trial "step$index"
        $null = New-Item -ItemType Directory -Path $step
        $null = New-Item -ItemType Directory -Path "$trial/kit/controller-results/$id" -Force
        $watch = New-PracticeDepartureClaim $claim $id $index $step
        Reject { New-PracticeDepartureClaim $claim $id $index $step } 'Existing claim replaced.'
        Reject { Assert-CaptureReady $claim $jobs[1-$index] $index } 'Foreign claim.'
        $bad = Copy-Record $claim
        $bad.images = @()
        Reject { Assert-CaptureReady $bad $id $index } 'Missing frames.'
        $bad = Copy-Record $claim
        $bad.automaticRetryAllowed = $true
        Reject { Assert-CaptureReady $bad $id $index } 'Retry allowed.'
        if ($index) {
            $log += @('B63_REJOIN same_account=1 new_connection=1 same_map=1','B63_ORDINARY kind=4 stable=4',
                      'B63_REFUSED reason=consumed authorized=1 spawned=1 scoring=1 bots=0')
        }
        $log += @($state.Replace('humans=0','humans=1').Replace('owner=0',"owner=$(1-$index)"),
                  'B40_SCORE frags=0', "CHECK_LEAVE$($visit)_BEFORE", 'B63_DEPART',
                  'B70_END timeout=1', $state, "CHECK_LEAVE$($visit)_FIRST", $state, "CHECK_LEAVE$($visit)_SECOND")
        Check (!(Add-PracticeDepartureWitness $watch ($log -join "`n") { throw 'Read before server confirmation.' })) 'Accepted partial server proof.'
        $log += @("B77_EMPTY visit=$visit drop=1 slots=0 samples=2 elapsedMs=200 verifiedMs=750", "B64_EMPTY prior=$visit")
        $proof = Read-EmptyProof ($log -join "`n") $visit
        Check ($proof.emptyMs -eq 750 -and $proof.engineMs -eq 200) 'Wrong timing.'
        Check (Test-ProcessWitness $pulses[0] $claim $null) 'Missing first pulse.'
        $first = $pulses[0].practice.departure
        Check (!(Test-ProcessWitness $pulses[0] $claim $first)) 'Counted duplicate.'
        Check (Test-ProcessWitness $pulses[1] $claim $first) 'Missing second pulse.'
        Reject { Test-ProcessWitness $pulses[0] $claim $pulses[1].practice.departure } 'Regressing heartbeat.'
        $bad = Copy-Record $pulses[1]
        $bad.gameSessionId++
        Reject { Test-ProcessWitness $bad $claim $first } 'Changed desktop session.'
        $bad = Copy-Record $pulses[1]
        $bad.practice.departure.elapsed = [decimal]1.5
        Check (Test-ProcessWitness $bad $claim $first) 'Lost decimal latency compatibility.'
        $bad.practice.departure.elapsed = '1.5'
        Reject { Test-ProcessWitness $bad $claim $first } 'Accepted a string instead of a time.'
        $text = $log -join "`n"
        Check (!(Add-PracticeDepartureWitness $watch $text { $pulses[0] })) 'One sample counted twice.'
        Check (!(Add-PracticeDepartureWitness $watch $text { $pulses[0] })) 'Duplicate sample counted twice.'
        Check (Add-PracticeDepartureWitness $watch $text { $pulses[1] }) 'Missing live proof.'
        Reject { Add-PracticeDepartureWitness $watch $text { $pulses[1] } } 'Replaced existing proof.'
        $live = Get-Content -LiteralPath "$step/exit-live.json" -Raw | ConvertFrom-Json
        $result.practice.phase = 'complete'
        $result.status = 'autonomous_captured_unreviewed'
        $result.completedUtc = "2026-01-01T10:0$($index):30Z"
        $result.cleanupVerified = $result.configCleanupVerified = $true
        $result.rendererEvidence = @{identity=@{backend='OpenGL'}; cleanupVerified=$true; status='identified'
                                     observedUtc="2026-01-01T10:0$($index):02Z"; jobId=$id
                                     gamePid=42; gameStartedUtc=$claim.gameStartedUtc}
        Save-Fixture "step$index/terminal.json" $result
        Save-Fixture "kit/controller-results/$id/result.json" $result
        $hash = (Get-FileHash "$trial/kit/controller-results/$id/result.json" -Algorithm SHA256).Hash
        Save-Fixture "step$index/receipt.json" @{verified=$true; clean=$true; phase='complete'; renderer='OpenGL'
            job=$id; started=$claim.gameStartedUtc; completed=$result.completedUtc; resultHash=$hash
            exit=$visit; serverExit=$proof; aliveSamples=2}
    }
    $log += 'B40_PASS live=1'
    $text = $log -join "`n"
    foreach ($replacement in @(@('samples=2','samples=1'), @('elapsedMs=200','elapsedMs=0'),
            @('verifiedMs=750','verifiedMs=600'), @('slots=0','slots=1'), @('bots=0','bots=1'),
            @('B63_DEPART','B63_OTHER'), @('CHECK_LEAVE2_FIRST','CHECK_LEAVE2_SECOND'),
            @('consumed','not_armed'), @('B40_SCORE','Host_Error'))) {
        $broken = $text.Replace($replacement[0], $replacement[1])
        Reject { Read-EmptyProof $broken 2 } 'Accepted incorrect roster or event.'
    }
    [IO.File]::WriteAllText("$trial/live.log", $text)
    $reports = @(& $review $trial)
    Check ($reports.Count -eq 2 -and $reports[1].ownedSamples -eq 2) 'Incomplete replay.'
    $changed = Copy-Record $claim
    $changed.practice.frames.'return-panel' = 12
    Save-Fixture 'step1/exit-claim.json' $changed
    Reject { & $review $trial } 'Changed capture time accepted.'
    Save-Fixture 'step1/exit-claim.json' $claim
    [IO.File]::WriteAllText("$trial/live.log", $text.Replace('new_connection=1', 'new_connection=0'))
    Reject { & $review $trial } 'Reused connection accepted.'
    [IO.File]::WriteAllText("$trial/live.log", $text)
    $live.pid++
    Save-Fixture 'step1/exit-live.json' $live
    Reject { & $review $trial } 'Foreign live process.'
    $live.pid--
    $live.checks[1] = $live.checks[0]
    Save-Fixture 'step1/exit-live.json' $live
    Reject { & $review $trial } 'Duplicate replay pulse.'
    $live.checks[1] = $pulses[1].practice.departure
    $live.empty.emptyMs++
    Save-Fixture 'step1/exit-live.json' $live
    Reject { & $review $trial } 'Different server timings accepted.'
    $live.empty.emptyMs--
    Save-Fixture 'step1/exit-live.json' $live
    Check (@(& $review $trial).Count -eq 2) 'Failed to restore valid evidence.'
    [IO.File]::AppendAllText("$trial/kit/controller-results/$id/result.json", ' ')
    Reject { & $review $trial } 'Changed result digest.'
    Write-Output "Practice departure checks passed: $script:checks"
} finally {
    # Only remove files below the unique fixture directory created above.
    $actual = Get-Item -LiteralPath $trial -Force
    if ($actual.FullName -ne [IO.Path]::GetFullPath($trial) -or
        ($actual.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'Fixture directory changed.' }
    foreach ($directory in 'step0', 'step1', "kit/controller-results/$($jobs[0])",
             "kit/controller-results/$($jobs[1])", 'kit/controller-results', 'kit', '.') {
        $path = Join-Path $actual.FullName $directory
        if (!(Test-Path -LiteralPath $path)) { continue }
        $folder = Get-Item -LiteralPath $path -Force
        if ($folder.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected fixture link.' }
        foreach ($file in Get-ChildItem -LiteralPath $path -File) {
            if ($file.Name -cin @('result.json','exit-claim.json','exit-live.json','receipt.json','terminal.json','plan.json','live.log')) {
                [IO.File]::Delete($file.FullName)
            }
        }
        [IO.Directory]::Delete($folder.FullName)
    }
}
