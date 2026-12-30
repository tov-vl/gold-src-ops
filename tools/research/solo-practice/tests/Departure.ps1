#requires -Version 5.1
# Controller for the two visits. All inputs are deserialized lab records.
function Assert-SameLabSession($Result, $Owner) {
    if ($Result.id -cne $Owner.id -or
        ($Result.gamePid -isnot [int] -and $Result.gamePid -isnot [long]) -or
        ($Result.gameSessionId -isnot [int] -and $Result.gameSessionId -isnot [long]) -or
        $Result.gamePid -le 0 -or $Result.gameSessionId -le 0 -or
        !$Result.gameStartedUtc -or $Result.gamePid -ne $Owner.gamePid -or
        $Result.gameSessionId -ne $Owner.gameSessionId -or $Result.gameStartedUtc -ne $Owner.gameStartedUtc) {
        throw 'Wrong game instance.'
    }
}

function Assert-CaptureReady($Result, [string]$Job, [int]$Index) {
    $record = $Result.practice
    $d = $record.departure
    if ($Index -notin @(0, 1)) { throw 'Unexpected visit.' }
    $frames = @(9, 1)[$Index]
    if ([guid]::ParseExact($Job, 'D') -eq [guid]::Empty -or $Result.id -cne $Job -or
        $Result.stage -cne 'interaction' -or $Result.status -cne 'launch_requested' -or
        !$true.Equals($Result.launchCommandDispatched) -or !$true.Equals($Result.readiness.setupAcknowledged) -or
        $Result.readiness.status -cne 'ready' -or $record.schema -ne 13 -or $record.phase -cne 'await-disconnect' -or
        !$false.Equals($d.marker) -or $d.sequence -ne 0 -or $d.elapsed -ne 0 -or $d.afterFrames -ne $frames -or
        @($d.psobject.Properties).Count -ne 5 -or !$false.Equals($d.automaticRetryAllowed) -or
        !$false.Equals($record.automaticRetryAllowed) -or !$false.Equals($Result.automaticRetryAllowed) -or
        ($Result.psobject.Properties['completedUtc'] -and $Result.completedUtc) -or
        @($Result.images).Count -ne @(5, 1)[$Index] -or @($record.frames.psobject.Properties).Count -ne $frames) {
        throw 'Exit was not requested after all captures.'
    }
    if ($Index -eq 0 -and ($record.confirmedOrder.dr_moved -ne 8 -or @($Result.interaction.checkpoints).Count -ne 4)) {
        throw 'Incomplete practice motion.'
    }
    if ($Index -eq 1 -and ($record.visit -cne 'return' -or !$record.frames.psobject.Properties['return-panel'])) {
        throw 'Missing ordinary panel.'
    }
    Assert-SameLabSession $Result $Result
}

function Write-DepartureRecord($Step, $Name, $Record) {
    $ErrorActionPreference = 'Stop'
    $path = Join-Path $Step $Name
    $bytes = [Text.Encoding]::UTF8.GetBytes(($Record | ConvertTo-Json -Depth 20 -Compress))
    $stream = [IO.File]::Open($path, 'CreateNew', 'Write', 'None')
    try { $stream.Write($bytes, 0, $bytes.Length); $stream.Flush($true) }
    finally { $stream.Dispose() }
}

function New-PracticeDepartureClaim($Result, [string]$Job, [int]$Index, [string]$Step) {
    Assert-CaptureReady $Result $Job $Index
    # Signal the verified private container only after this exclusive write succeeds.
    # An existing or incomplete claim always requires reconciliation.
    Write-DepartureRecord $Step 'exit-claim.json' $Result
    return @{owner=$Result; visit=$Index+1; step=$Step; checks=@()}
}

function Read-EmptyProof([string]$Log, [int]$Visit) {
    if ($Visit -notin @(1, 2) -or $Log.Length -gt 2MB -or
        $Log -match 'Traceback|Host_Error|Run time error|FATAL ERROR|Timed out') {
        throw 'Invalid server transcript.'
    }
    # The observer also prints score and round events between state and fence.
    $rows = @($Log -split '\r?\n' -cmatch '^(B40_STATE|CHECK_LEAVE|B63_DEPART|B77_EMPTY|B40_NORMAL_VERIFIED|B63_REFUSED)' |
        ForEach-Object { $_.TrimEnd() })
    $proofs = @($rows -clike "B77_EMPTY visit=$Visit *")
    if (!$proofs.Count) { return $null }
    if ($proofs.Count -ne 1 -or $proofs[0] -cnotmatch
        "^B77_EMPTY visit=$Visit drop=1 slots=0 samples=2 elapsedMs=(\d+) verifiedMs=(\d+)$") {
        throw 'Invalid empty-server confirmation.'
    }
    $elapsed = [int]$Matches[1]
    $verified = [int]$Matches[2]
    $end = [array]::IndexOf($rows, $proofs[0])
    $events = @($rows[0..$end] -cmatch '^(?:B63_DEPART|CHECK_LEAVE|B77_EMPTY)')
    if ($elapsed -lt 1 -or $elapsed -gt 7000 -or $verified -lt ($elapsed + 450) -or $verified -gt 14000 -or
        $events.Count -ne (5 * $Visit)) { throw 'Wrong event count or time.' }
    if ($Visit -eq 2 -and !(Read-EmptyProof $Log 1)) { throw 'Missing first departure.' }
    $offset = ($Visit - 1) * 5
    $marks = @("CHECK_LEAVE$($Visit)_BEFORE", 'B63_DEPART', "CHECK_LEAVE$($Visit)_FIRST", "CHECK_LEAVE$($Visit)_SECOND")
    for ($i = 0; $i -lt 4; $i++) {
        if ($events[$offset + $i] -cne $marks[$i]) { throw 'Wrong exit event order.' }
        if ($i -eq 1) { continue }
        $pos = [array]::IndexOf($rows, $marks[$i])
        $prior = @('B40_NORMAL_VERIFIED', 'B63_REFUSED reason=consumed authorized=1 spawned=1 scoring=1 bots=0')[$Visit - 1]
        if ($i -gt 0) { $prior = $marks[$i - 1] }
        if ($pos -lt 2 -or $rows[$pos - 2] -cne $prior) { throw 'Stale or ambiguous roster.' }
        $humans = [int]($i -eq 0)
        $owner = [int]($i -eq 0 -and $Visit -eq 1)
        if ($rows[$pos - 1] -cnotmatch
            "^B40_STATE t=[0-9]+\.[0-9]+ humans=$humans bots=0 walls=0 quota=0 gate=0 owner=$owner menu=[01]$") {
            throw 'Missing roster at the console fence.'
        }
    }
    return [ordered]@{visit=$Visit; engineMs=$elapsed; emptyMs=$verified; samples=2; cause='explicit'}
}

function Test-DeparturePulse($d, $Owner, $Last) {
    if (!$true.Equals($d.marker) -or !$false.Equals($d.automaticRetryAllowed) -or
        ($d.sequence -isnot [int] -and $d.sequence -isnot [long]) -or $d.sequence -lt 1 -or
        $d.afterFrames -ne $Owner.practice.departure.afterFrames -or $d.latency -gt 28) {
        throw 'Invalid process witness.'
    }
    # ConvertFrom-Json returns Decimal on Windows PowerShell and Double on PowerShell 7.
    foreach ($seconds in $d.elapsed, $d.latency) {
        if (($seconds -isnot [double] -and $seconds -isnot [decimal] -and $seconds -isnot [int] -and $seconds -isnot [long]) -or
            [double]::IsNaN($seconds) -or $seconds -le 0 -or $seconds -gt 28) { throw 'Invalid pulse time.' }
    }
    if ($Last) {
        if ($d.sequence -eq $Last.sequence -and $d.elapsed -eq $Last.elapsed -and $d.latency -eq $Last.latency) {
            return $false
        }
        if ($d.sequence -le $Last.sequence -or $d.elapsed -le $Last.elapsed -or $d.latency -ne $Last.latency) {
            throw 'Regressing or inconsistent process witness.'
        }
    }
    return $true
}

function Test-ProcessWitness($Result, $Owner, $Last) {
    Assert-SameLabSession $Result $Owner
    if (($Result.psobject.Properties['completedUtc'] -and $Result.completedUtc) -or
        $Result.practice.phase -cne 'left-server') { throw 'Expected a running game after disconnect.' }
    # The worker may publish the edge itself before any time has elapsed.
    if (!$Last -and $Result.practice.departure.elapsed -eq 0) { return $false }
    return Test-DeparturePulse $Result.practice.departure $Owner $Last
}

function Add-PracticeDepartureWitness($Claim, [string]$Log, [scriptblock]$ReadCurrentResult) {
    if ($Claim.checks.Count -ge 2) { throw 'Departure already witnessed.' }
    $proof = Read-EmptyProof $Log $Claim.visit
    if (!$proof) { return $false }
    # Fetch a fresh record only after the server confirmation. Repeated polls
    # of the same heartbeat cannot complete the pair.
    $current = & $ReadCurrentResult
    Assert-SameLabSession $current $Claim.owner
    if ($current.psobject.Properties['completedUtc'] -and $current.completedUtc) {
        throw 'Client closed before both process observations.'
    }
    if ($current.practice.phase -ceq 'await-disconnect' -and !$Claim.checks.Count) { return $false }
    $last = if ($Claim.checks.Count) { $Claim.checks[-1] }
    if (!(Test-ProcessWitness $current $Claim.owner $last)) { return $false }
    $Claim.checks += @($current.practice.departure)
    if ($Claim.checks.Count -lt 2) { return $false }
    Write-DepartureRecord $Claim.step 'exit-live.json' ([ordered]@{
        job=$current.id; empty=$proof; checks=$Claim.checks; pid=$current.gamePid
        session=$current.gameSessionId; start=$current.gameStartedUtc
    })
    return $true
}
