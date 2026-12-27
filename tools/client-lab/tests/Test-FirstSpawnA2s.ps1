#requires -Version 5.1
param([Parameter(Mandatory)][string]$Workspace, [Parameter(Mandatory)][string]$LanWorkspace)
$ErrorActionPreference = 'Stop'
foreach ($name in 'Lab.Common.ps1','Diagnostics.ps1','Interaction.ps1') {
    . (Join-Path $Workspace "kit/code/$name")
}
$publicPlan = $script:LabPublicFirstSpawn
. (Join-Path $LanWorkspace 'kit/code/Interaction.ps1')
$lanPlan = $script:LabPublicFirstSpawn
if ($publicPlan.port -ne 27015 -or $publicPlan.maxPlayers -ne 32 -or
    $lanPlan.port -ne 27025 -or $lanPlan.maxPlayers -ne 4) {
    throw 'Generated first-spawn routes have unexpected capacities.'
}

$cases = @(
    @{id='empty-before-launch';datagrams=1;expected=0}
    @{id='direct-success';datagrams=1}
    @{id='challenge-success';datagrams=2}
    @{id='initial-timeout';datagrams=1;reason='socket_timeout';step='initial_response'}
    @{id='challenge-timeout';datagrams=2;reason='socket_timeout';step='challenge_response'}
    @{id='invalid-response';datagrams=1;reason='invalid_response';step='decode'}
    @{id='wrong-name';datagrams=1;reason='identity_mismatch';step='validate'}
    @{id='wrong-app';datagrams=1;reason='identity_mismatch';step='validate'}
    @{id='wrong-folder';datagrams=1;reason='identity_mismatch';step='validate'}
    @{id='changed-map';datagrams=1;reason='map_mismatch';step='validate'}
    @{id='unapproved-map';datagrams=1;reason='map_mismatch';step='validate'}
    @{id='extra-player';datagrams=1;reason='occupancy_mismatch';step='validate';players=2}
    @{id='occupied-before-launch';datagrams=1;reason='occupancy_mismatch';step='validate';expected=0;players=1}
    @{id='bot-present';datagrams=1;reason='occupancy_mismatch';step='validate';bots=1}
    @{id='old-public-capacity';datagrams=1;reason='occupancy_mismatch';step='validate';capacity=4}
    @{id='short-capacity';datagrams=1;reason='occupancy_mismatch';step='validate';capacity=31}
    @{id='excess-capacity';datagrams=1;reason='occupancy_mismatch';step='validate';capacity=33}
    @{id='lan-success';datagrams=1;lan=$true;capacity=4}
    @{id='wrong-capacity';datagrams=1;lan=$true;reason='occupancy_mismatch';step='validate';capacity=5}
    @{id='public-limit-on-lan';datagrams=1;lan=$true;reason='occupancy_mismatch';step='validate';capacity=32}
)
$clock = [Diagnostics.Stopwatch]::StartNew()
foreach ($test in $cases) {
    $plan = if ($test.ContainsKey('lan')) { $lanPlan } else { $publicPlan }
    $serverName = if ($test.id -ceq 'wrong-name') { 'SYNTHETIC_REPLY_NAME' } else { $plan.name }
    $map = switch ($test.id) {
        'changed-map' { 'de_nuke' }
        'unapproved-map' { 'synthetic_map_name' }
        default { 'de_dust2' }
    }
    $expectedPlayers = if ($test.ContainsKey('expected')) { $test.expected } else { 1 }
    $players = if ($test.ContainsKey('players')) { $test.players } else { $expectedPlayers }
    $bots = if ($test.ContainsKey('bots')) { $test.bots } else { 0 }
    $capacity = if ($test.ContainsKey('capacity')) { $test.capacity } else { 32 }
    $folder = if ($test.id -ceq 'wrong-folder') { 'valve' } else { 'cstrike' }
    $app = if ($test.id -ceq 'wrong-app') { 70 } else { 10 }
    [byte[]]$reply = @(255,255,255,255,73,48)
    foreach ($field in $serverName,$map,$folder,'Synthetic A2S fixture') {
        $reply += [Text.Encoding]::ASCII.GetBytes("$field`0")
    }
    $reply += @($app,0,$players,$capacity,$bots,100,119,0,0) + [Text.Encoding]::ASCII.GetBytes("1.0`0")
    if ($test.id -ceq 'invalid-response') { $reply = @(255,255,255,255,73,48) }

    $server = [Net.Sockets.UdpClient]::new([Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0))
    $responder = [PowerShell]::Create()
    try {
        $server.Client.ReceiveTimeout = 5000
        # Keep the generated policy and redirect only the socket to the local responder.
        $script:LabPublicFirstSpawn = $plan.PSObject.Copy()
        $script:LabPublicFirstSpawn.address = '127.0.0.1'
        $script:LabPublicFirstSpawn.port = $server.Client.LocalEndPoint.Port
        $null = $responder.AddScript({
            param($Server,[string]$Id,[byte[]]$Reply)
            $ErrorActionPreference = 'Stop'
            $peer = [Net.IPEndPoint]::new([Net.IPAddress]::Loopback,0)
            [byte[]]$request = @(255,255,255,255,84) + [Text.Encoding]::ASCII.GetBytes("Source Engine Query`0")
            $received = $Server.Receive([ref]$peer)
            if ([BitConverter]::ToString($received) -cne [BitConverter]::ToString($request)) {
                throw 'Expected the fixed A2S_INFO query.'
            }
            if ($Id -ceq 'initial-timeout') { return 1 }
            if ($Id -cin @('challenge-success','challenge-timeout')) {
                [byte[]]$token = @(1,2,3,4)
                [byte[]]$challenge = @(255,255,255,255,65) + $token
                $null = $Server.Send($challenge,$challenge.Length,$peer)
                [byte[]]$expected = $request + $token
                $challenged = $Server.Receive([ref]$peer)
                if ([BitConverter]::ToString($challenged) -cne [BitConverter]::ToString($expected)) {
                    throw 'Expected the query with the returned challenge.'
                }
                if ($Id -ceq 'challenge-success') { $null = $Server.Send($Reply,$Reply.Length,$peer) }
                return 2
            }
            $null = $Server.Send($Reply,$Reply.Length,$peer)
            return 1
        }).AddArgument($server).AddArgument($test.id).AddArgument($reply)
        $running = $responder.BeginInvoke()
        $diagnostic = @{}
        Set-LabPublicPhase $diagnostic $clock 'server_admission' 'server_admission_failed'
        $info = $null
        $failed = $false
        try { $info = Get-LabPublicServerInfo $expectedPlayers 'de_dust2' $diagnostic }
        catch { $failed = $true }
        $exchange = @($responder.EndInvoke($running))
        if ($responder.HadErrors -or $exchange.Count -ne 1 -or $exchange[0] -ne $test.datagrams -or $server.Available -ne 0) {
            throw ("A2S fixture exchange differed for {0}: count={1}, datagrams={2}, unread={3}, responder={4}, probe={5}." -f
                $test.id,$exchange.Count,($exchange -join ','),$server.Available,
                ($responder.Streams.Error -join ' | '),$diagnostic['serverAdmission'])
        }
        if (!$test.ContainsKey('reason')) {
            if ($failed -or $info.map -cne 'de_dust2' -or $info.players -ne $expectedPlayers -or $diagnostic.ContainsKey('serverAdmission')) {
                throw "A valid reply was not admitted cleanly: $($test.id)."
            }
            continue
        }
        $json = New-LabPublicObservationReport $diagnostic $clock 'rules' $null | ConvertTo-Json -Depth 5
        $report = $json | ConvertFrom-Json
        $probe = $report.serverAdmission
        if (!$failed -or $null -ne $script:LabFirstSpawnSocket -or $report.panel -cne 'rules' -or
            $report.phase -cne 'server_admission' -or $report.code -cne 'server_admission_failed' -or
            $probe.reason -cne $test.reason -or $probe.step -cne $test.step -or $probe.expectedPlayers -ne $expectedPlayers) {
            throw "Unexpected A2S failure projection: $($test.id)."
        }
        $expectedFields = @('expectedPlayers','reason','step')
        if ($test.step -ceq 'validate') {
            $expectedFields += 'observedBots','observedMaxPlayers','observedPlayers'
            if ($probe.observedPlayers -ne $players -or $probe.observedBots -ne $bots -or $probe.observedMaxPlayers -ne $capacity) {
                throw "Unexpected A2S occupancy projection: $($test.id)."
            }
        }
        if ($test.reason -ceq 'socket_timeout') {
            $expectedFields += 'socketError'
            if ($probe.socketError -cne 'TimedOut') { throw "Windows socket error was lost: $($test.id)." }
        }
        if ((($probe.PSObject.Properties.Name | Sort-Object) -join ',') -cne (($expectedFields | Sort-Object) -join ',')) {
            throw "A2S report contains unexpected fields: $($test.id)."
        }
        Set-LabPublicPhase $diagnostic $clock 'context' 'context_check_failed'
        if ((New-LabPublicObservationReport $diagnostic $clock 'rules' $null).Contains('serverAdmission')) {
            throw 'An earlier A2S failure leaked into a different phase.'
        }
    } finally {
        Close-LabFirstSpawnSocket
        $server.Dispose()
        $responder.Dispose()
    }
}
Write-Host "First-spawn A2S loopback: $($cases.Count) cases passed."
