#requires -Version 5.1
param([Parameter(Mandatory)][string]$Workspace)
$ErrorActionPreference='Stop'
. (Join-Path $Workspace 'kit/code/Lab.Common.ps1')
. (Join-Path $Workspace 'kit/code/Diagnostics.ps1')
. (Join-Path $Workspace 'kit/code/Interaction.ps1')

$id='11049dae-c8b0-4de6-9c60-98cc847fa873'
$token=$id.Replace('-','')
$job=[pscustomobject]@{id=$id;action='verify-panel';panel='guns';language='en';rejoinPhase='map-cycle';createdUtc=[DateTime]::UtcNow.ToString('o')}
Assert-LabRunnerJob $job
if ((ConvertFrom-LabRunnerCommand "map-cycle $id").operation -cne 'map-cycle' -or
    (Get-LabRunnerImageLimit $job) -ne 3 -or
    ((Get-LabRunnerCaptureLabels $job) -join ',') -cne 'maps,timeleft,moved-on-next-map') { throw 'Map cycle contract differs.' }

function Assert-Rejected([scriptblock]$Action) {
    try { & $Action } catch { return }
    throw 'Expected map cycle rejection.'
}
Assert-Rejected { ConvertFrom-LabRunnerCommand "map-cycle $id arbitrary" }
$gameRoot=Join-Path $Workspace ('map-cycle-bindings-'+[guid]::NewGuid().ToString('N'))
$config=Join-Path (New-Item -ItemType Directory -Path (Join-Path $gameRoot 'cstrike')).FullName 'config.cfg'
$available=@('unbindall','bind "u" "messagemode2"','bind "s" "+back"','bind "a" "+moveleft"','bind "0" "slot10"','bind "2" "slot2"','bind "3" "slot3"')
[IO.File]::WriteAllLines($config,[string[]]$available)
$diagnostic=@{}
Assert-LabInteractionBindings $gameRoot -MapCycle -Diagnostic $diagnostic
if($diagnostic.binding -cne 'verified'){throw 'Map cycle needs only its fixed native keys.'}
Assert-Rejected { Assert-LabInteractionBindings $gameRoot }
[IO.File]::WriteAllLines($config,[string[]]($available+@('unbind "3"')))
Assert-Rejected { Assert-LabInteractionBindings $gameRoot -MapCycle -Diagnostic $diagnostic }
if($diagnostic.binding -cne 'missing' -or $diagnostic.key -cne '3'){throw 'Unbound map-cycle key was not identified.'}
[IO.File]::WriteAllLines($config,[string[]]($available+@('bind "0" "slot1"')))
Assert-Rejected { Assert-LabInteractionBindings $gameRoot -MapCycle -Diagnostic $diagnostic }
if($diagnostic.binding -cne 'different-action' -or $diagnostic.key -cne '0'){throw 'Changed map-cycle binding was not identified.'}
$marker="GSO_RENDERER_END_$token"
$old="GSO_MAP_CYCLE spawn de_dust2 01000100 1"
$fresh="GSO_MAP_CYCLE spawn de_dust2 34000000 1"
$log="$old`r`n$marker`r`n$fresh`r`n"
$spawn=Get-LabMapCycleEvent $log $id 'de_dust2' spawn
if ($spawn.weaponMask -cne '34000000' -or $spawn.value -ne 1 -or
    (Get-LabMapCycleEvent "$old`r`n" $id 'de_dust2' spawn)) { throw 'Old console evidence was accepted.' }
Assert-Rejected { Get-LabMapCycleEvent ($log + $fresh) $id 'de_dust2' spawn }
Assert-Rejected { Get-LabMapCycleEvent $log $id 'de_nuke' spawn }
$echo="GSO_MAP_ACK_$token spawn de_dust2"
$diagnostic=@{}
$observed=Get-LabMapCycleEvent "$old`r`n$marker`r`nGSO_MAP_CYCLE spawn de_dust2 invalid`r`n$echo`r`n" $id 'de_dust2' spawn $diagnostic
if($observed.source -cne 'console-echo' -or $diagnostic.detailedBefore -ne 1 -or $diagnostic.detailedAfter -ne 0 -or
   $diagnostic.detailedMalformed -ne 1 -or $diagnostic.echoAfter -ne 1 -or $diagnostic.rendererAnchors -ne 1){throw 'Scoped marker diagnostics differ.'}
if((Get-LabMapCycleEvent "$echo`n$marker`n" $id 'de_dust2' spawn) -or
   (Get-LabMapCycleEvent "$marker`nGSO_MAP_ACK_$('e' * 32) spawn de_dust2`n" $id 'de_dust2' spawn)){
    throw 'Pre-boundary or other-job acknowledgement was accepted.'
}
Assert-Rejected {Get-LabMapCycleEvent "$marker`n$echo`n$echo`n" $id 'de_dust2' spawn}
$attached=@{}
$observed=Get-LabMapCycleEvent "$old`nGL Extensions: GL_EXT_example $marker`n$echo`n" $id 'de_dust2' spawn $attached
if($observed.source -cne 'console-echo' -or $attached.rendererAnchors -ne 1 -or $attached.detailedBefore -ne 1 -or $attached.echoAfter -ne 1){
    throw 'Renderer marker appended to GL extensions was not recognized.'
}
$unbound=@{}
if((Get-LabMapCycleEvent "$old`n$echo`n" $id 'de_dust2' spawn $unbound) -or $unbound.echoBefore -ne 0 -or $unbound.echoUnbound -ne 1){
    throw 'An echo with no renderer boundary was accepted or classified as ordered.'
}
$gameProgram=New-LabRunnerInteractionProgram $job
foreach($definition in @(
    'alias gso_lab_join "alias gso_lab_join gso_lab_cycle_join_next; jointeam 1; wait; joinclass 1"',
    'alias gso_lab_cycle_join_next "alias gso_lab_join; alias gso_lab_cycle_join_next; jointeam 1; wait; joinclass 1"')){
    if([regex]::Matches($gameProgram,[regex]::Escape($definition)).Count -ne 1){
        throw 'Map cycle must arm exactly one initial and one destination join without weapon selection.'
    }
}
if([regex]::Matches($gameProgram,('GSO_MAP_ACK_'+$token)).Count -ne 5 -or $gameProgram -notmatch 'alias gso_lab_cycle_first'){
    throw 'Fixed scenario aliases differ.'
}

# Exercise the compiled scenario's order with fixture evidence and a simulated owned window.
function Assert-LabAutoContext { }
function Assert-LabInteractionOwner { }
function Wait-LabAutoTick { }
function Write-LabJson { }
function Save-LabOwnedWindowFrame { $script:actions += 'frame' }
function Get-LabPublicGunsLanguage { return 'en' }
function Get-LabGunsAssessment { return @{} }
function Wait-LabMapCycleEvent($Context,$Map,$Event,$Deadline) {
    $script:actions += "$Map-$Event"
    if ($Event -ceq 'spawn' -and $Map -ceq 'de_dust2' -and $script:missingSpawn) { return }
    return @{event=$Event;map=$Map;source='console-detail';weaponMask='34000000';value=@{spawn=1;maps=5;timeleft=250;moved=24}[$Event]}
}

$window=[pscustomobject]@{}
$window | Add-Member ScriptMethod CheckReady {}
$window | Add-Member ScriptMethod CaptureFrame { return ,([byte[]]@(1,2,3)) }
$window | Add-Member ScriptMethod OpenMapCycleMenu { $script:actions += 'open-maps' }
$window | Add-Member ScriptMethod QueryMapCycleTimeLeft { $script:actions += 'query-timeleft' }
$window | Add-Member ScriptMethod ReopenGuns { $script:actions += 'open-guns' }
$window | Add-Member ScriptMethod SelectGunsItem { $script:actions += [string]$args[0] }
$window | Add-Member ScriptMethod MoveControls { $script:actions += 'move' }
$readiness=@{window=$window;clock=[Diagnostics.Stopwatch]::StartNew()}
$script:actions=@()
$script:missingSpawn=$false
$result=@{images=@()}
$receipt=Join-Path $Workspace 'unused-map-cycle-result.json'
Invoke-LabMapCycle $Workspace @{} $job $result $readiness @{enabled=$true} ([DateTime]::UtcNow) $receipt
$expected='de_inferno-spawn,open-maps,de_inferno-maps,frame,exit-primary,query-timeleft,de_inferno-timeleft,frame,open-guns,select-primary,select-pistol,de_dust2-spawn,exit-primary,move,de_dust2-moved,frame'
if (($script:actions -join ',') -cne $expected -or $result.mapCycle.phase -cne 'complete' -or $result.mapCycle.nextSpawn.weaponMask -cne '34000000') {
    throw 'Map cycle action order or inventory evidence differs.'
}
$script:missingSpawn=$true
$script:actions=@()
Assert-Rejected { Invoke-LabMapCycle $Workspace @{} $job @{} $readiness @{enabled=$true} ([DateTime]::UtcNow) $receipt }
if ($script:actions -ccontains 'move') { throw 'Movement was attempted without a confirmed new-map spawn.' }
'Map cycle protocol, bound evidence, control order and missing-spawn refusal passed.'
