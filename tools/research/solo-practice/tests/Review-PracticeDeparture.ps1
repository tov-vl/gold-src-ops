#requires -Version 5.1
# Read-only replay. No SSH, client input, secrets or network are needed.
param([Parameter(Mandatory)][string]$TrialDirectory)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
. "$PSScriptRoot/Departure.ps1"

function Read-TrialFile([string]$Relative, [string]$ExpectedHash) {
    $path = $TrialDirectory
    foreach ($part in $Relative.Split('/')) {
        $path = Join-Path $path $part
        $file = Get-Item -LiteralPath $path -Force
        if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected evidence link.' }
    }
    if ($file.PSIsContainer -or $file.Length -le 0 -or $file.Length -gt 2MB) { throw 'Invalid evidence size.' }
    $bytes = [IO.File]::ReadAllBytes($file.FullName)
    if ($PSBoundParameters.ContainsKey('ExpectedHash')) {
        $stream = [IO.MemoryStream]::new($bytes, $false)
        try { $hash = (Get-FileHash -InputStream $stream -Algorithm SHA256).Hash }
        finally { $stream.Dispose() }
        if ($hash -ne $ExpectedHash) { throw 'Changed result digest.' }
    }
    $text = [Text.UTF8Encoding]::new($false, $true).GetString($bytes).TrimStart([char]0xfeff)
    if ($Relative -eq 'live.log') { return $text }
    return ($text | ConvertFrom-Json)
}

function Read-UtcStamp($Value) {
    if ($Value -is [datetime] -and $Value.Kind -eq 'Utc') { return [datetimeoffset]$Value }
    if ($Value -isnot [string] -or $Value -cnotmatch '^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,7})?Z$') {
        throw 'Invalid UTC timestamp.'
    }
    return [datetimeoffset]$Value
}

function Assert-Unchanged($First, $Last) {
    if ((ConvertTo-Json -InputObject $First -Compress -Depth 20) -cne
        (ConvertTo-Json -InputObject $Last -Compress -Depth 20)) { throw 'Evidence changed after capture.' }
}

$TrialDirectory = (Get-Item -LiteralPath $TrialDirectory).FullName
$plan = Read-TrialFile 'plan.json'
$log = Read-TrialFile 'live.log'
if ($plan.map -cnotin @('de_train', 'de_dust2') -or $plan.visits.Count -ne 2 -or
    $plan.visits[0] -eq $plan.visits[1] -or $plan.id -cne $plan.visits[0]) { throw 'Wrong trial scope.' }

$order = @($log -split '\r?\n' -cmatch '^(B63_MATCH|B63_DEPART|B64_EMPTY|B63_REJOIN|B63_ORDINARY|B40_PASS|B77_EMPTY)')
$expected = @('B63_MATCH approved=1 same_account=1 new_connection=1', 'B63_DEPART', 'B77_EMPTY visit=1 *',
    'B64_EMPTY prior=1', 'B63_REJOIN same_account=1 new_connection=1 same_map=1',
    'B63_ORDINARY kind=4 stable=4', 'B63_DEPART', 'B77_EMPTY visit=2 *', 'B64_EMPTY prior=2', 'B40_PASS live=1')
if ($order.Count -ne $expected.Count) { throw 'Missing or duplicate trial event.' }
for ($i = 0; $i -lt $order.Count; $i++) {
    if ($order[$i] -cnotlike $expected[$i]) { throw 'Trial event order changed.' }
}

$previousEnd = $null
$reports = foreach ($index in 0, 1) {
    $job = $plan.visits[$index]
    $claim = Read-TrialFile "step$index/exit-claim.json"
    Assert-CaptureReady $claim $job $index
    $proof = Read-EmptyProof $log ($index + 1)
    $live = Read-TrialFile "step$index/exit-live.json"
    $receipt = Read-TrialFile "step$index/receipt.json"
    $end = Read-TrialFile "step$index/terminal.json"
    Assert-SameLabSession $end $claim
    $resultPath = "kit/controller-results/$job/result.json"
    $result = Read-TrialFile $resultPath $receipt.resultHash
    if (!$proof -or $live.checks.Count -ne 2 -or $receipt.aliveSamples -ne 2 -or
        $receipt.job -cne $job -or !$true.Equals($receipt.verified) -or $receipt.exit -ne ($index + 1) -or
        $receipt.started -ne $claim.gameStartedUtc -or $receipt.completed -ne $end.completedUtc -or
        $receipt.phase -cne 'complete' -or !$true.Equals($receipt.clean) -or $receipt.renderer -cne 'OpenGL') {
        throw 'Evidence does not match the retained result.'
    }
    Assert-Unchanged $result $end
    Assert-Unchanged $claim.images $end.images
    Assert-Unchanged $claim.interaction.checkpoints $end.interaction.checkpoints
    Assert-Unchanged $claim.practice.frames $end.practice.frames
    foreach ($key in $proof.Keys) {
        if ($live.empty.$key -cne $proof[$key] -or $receipt.serverExit.$key -cne $proof[$key]) {
            throw 'Server and controller disagree.'
        }
    }
    $last = $null
    foreach ($check in $live.checks) {
        $pulse = [pscustomobject]@{
            id=$live.job; gamePid=$live.pid; gameSessionId=$live.session; gameStartedUtc=$live.start
            practice=[pscustomobject]@{phase='left-server'; departure=$check}
        }
        if (!(Test-ProcessWitness $pulse $claim $last)) { throw 'Reused process witness.' }
        $last = $check
    }
    $renderer = $end.rendererEvidence
    $tail = $end.practice.departure
    $began = Read-UtcStamp $claim.gameStartedUtc
    $observed = Read-UtcStamp $renderer.observedUtc
    $closed = Read-UtcStamp $end.completedUtc
    $lastFrame = ($claim.practice.frames.psobject.Properties.Value | Measure-Object -Maximum).Maximum
    if ($end.status -cne 'autonomous_captured_unreviewed' -or $end.practice.phase -cne 'complete' -or
        !$false.Equals($end.automaticRetryAllowed) -or !$false.Equals($end.practice.automaticRetryAllowed) -or
        !(Test-DeparturePulse $tail $claim $last) -or $tail.sequence -lt 5 -or
        $tail.elapsed -lt 16 -or $tail.elapsed -ge 25 -or
        !$true.Equals($end.cleanupVerified) -or !$true.Equals($end.configCleanupVerified) -or
        !$true.Equals($renderer.cleanupVerified) -or $renderer.status -cne 'identified' -or
        $renderer.identity.backend -cne 'OpenGL' -or $renderer.jobId -cne $job -or
        $renderer.gamePid -ne $end.gamePid -or $renderer.gameStartedUtc -ne $end.gameStartedUtc -or
        $began -ge $observed -or $observed -ge $closed -or ($previousEnd -and $began -le $previousEnd) -or
        ($closed - $began).TotalSeconds -lt ($lastFrame + $tail.elapsed)) {
        throw 'Incomplete or overlapping client sessions.'
    }
    $previousEnd = $closed
    [pscustomobject]@{
        visit=$index+1; cause=$proof.cause; engineMs=$proof.engineMs; emptyMs=$proof.emptyMs
        ownedSamples=$live.checks.Count; lastObservedSeconds=$tail.elapsed
    }
}
$reports
