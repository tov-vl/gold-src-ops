#requires -Version 5.1
# Only for the signed private observer. The caller supplies its job allowlist,
# console reader, monotonic clock, ownership guards and atomic receipt writer.
function New-LabPracticeExitAlias($Job) {
    if (!(Test-LabPracticeJob $Job)) { throw 'Refuse foreign practice job.' }
    $token = [guid]::ParseExact($Job.id, 'D').ToString('N')
    return 'alias g6_dr_leave "alias g6_dr_leave;echo G7_EDGE;echo G6_' + $token + '_dr_leave;echo G8_END;disconnect"'
}

function Test-LabExitMarker([string]$Text, [string]$Id) {
    $token = [guid]::ParseExact($Id, 'D').ToString('N')
    if (!$Text -or $Text.Length -gt 1MB) { throw 'Missing or oversized practice console.' }
    $anchor = [regex]::Match($Text, "(?m)^(?:GL Extensions: [\x20-\x7E]*)?GSO_RENDERER_END_$token[ \t]*\r?$")
    if (!$anchor.Success -or [regex]::Matches($Text, 'GSO_RENDERER_END_').Count -ne 1) {
        throw 'Missing, foreign or duplicate renderer boundary.'
    }
    $marks = [regex]::Matches($Text, 'G6_[0-9A-Fa-f]{32}_dr_leave')
    if (!$marks.Count) { return $false }
    if ($marks.Count -ne 1 -or $marks[0].Index -lt ($anchor.Index + $anchor.Length) -or
        $marks[0].Value -cne ('G6_' + $token + '_dr_leave')) { throw 'Unexpected exit identity or order.' }
    # The last write may end halfway through the terminator. Never accept it early.
    return $Text -cmatch ("(?m)^G6_" + $token + "_dr_leave[ \t]*\r?\nG8_END[ \t]*\r?$")
}

function Confirm-LabPracticeDeparture($Context) {
    $record = $Context.record
    if (!(Test-LabPracticeJob $Context.job) -or $record.Contains('departure') -or
        $record.schema -ne 13 -or $record.automaticRetryAllowed -ne $false -or
        $Context.result.id -cne $Context.job.id) { throw 'Refuse duplicate or foreign departure.' }
    if ($record.Contains('visit') -and $record.visit -ceq 'return') {
        if ($record.frames.Count -ne 1 -or !$record.frames.Contains('return-panel')) { throw 'Missing return panel.' }
    } elseif ($record.frames.Count -ne 9 -or $record.confirmedOrder.dr_moved -ne 8) {
        throw 'Incomplete practice captures.'
    }
    Assert-LabPracticeOwner $Context
    $text = Read-LabPublicConsole $Context.probe $Context.launched @{}
    if ((Test-LabExitMarker $text $Context.job.id) -or $text -cmatch 'G6_[0-9A-Fa-f]{32}_dr_leave') {
        throw 'Exit marker before readiness.'
    }
    $initial = Get-LabAutoElapsed $Context.clock
    $record.phase = 'await-disconnect'
    $record.departure = [ordered]@{
        marker = $false
        sequence = 0
        elapsed = 0
        afterFrames = $record.frames.Count
        automaticRetryAllowed = $false
    }
    Write-LabJson $Context.path $Context.result
    do {
        Assert-LabPracticeOwner $Context
        $text = Read-LabPublicConsole $Context.probe $Context.launched @{}
        $edge = Get-LabAutoElapsed $Context.clock
        if ($edge - $initial -ge 28) { throw 'Exit marker not received in time.' }
        if (Test-LabExitMarker $text $Context.job.id) { break }
        Wait-LabAutoTick 150
    } while ($true)

    $record.departure.marker = $true
    $record.departure['latency'] = [Math]::Round(($edge - $initial), 3)
    $record.phase = 'left-server'
    do {
        Assert-LabAutoContext $Context.root $Context.policy $Context.job $Context.clock -BeforeInput
        Assert-LabInteractionOwner $Context.policy $Context.result
        $text = Read-LabPublicConsole $Context.probe $Context.launched @{}
        if (!(Test-LabExitMarker $text $Context.job.id)) { throw 'Exit marker changed.' }
        $record.departure.sequence++
        $record.departure.elapsed = [Math]::Round(((Get-LabAutoElapsed $Context.clock) - $edge), 3)
        Write-LabJson $Context.path $Context.result
        Wait-LabAutoTick 500
    } while (((Get-LabAutoElapsed $Context.clock) - $edge) -lt 18)
    if ($record.departure.sequence -lt 5) { throw 'Insufficient owned observations.' }
}
