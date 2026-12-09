#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Workspace)
$ErrorActionPreference='Stop'
. (Join-Path $Workspace 'kit/code/Lab.Common.ps1')
. (Join-Path $Workspace 'kit/code/Diagnostics.ps1')
. (Join-Path $Workspace 'kit/code/Interaction.ps1')

function Assert-DesktopTest([bool]$Condition,[string]$Message) {
    if(!$Condition){throw $Message}
}

$root=Join-Path $Workspace ('desktop-show-test-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path (Join-Path $root 'queue/steps'),(Join-Path $root 'results') -Force | Out-Null
$policy=@{gameSessionId=1;steamRoot='C:\FixtureSteam'}
$busy=@{code='desktop_busy';ownerCategory='windows_terminal'}
$ready=@{code='ready';ownerCategory='shell_desktop'}
$script:issued=0
$script:reading=0
$script:changed=$false
$script:authorizedOwner=$true
$script:steamRows=@()
$script:steamSignature=$true
$script:steamIdentity=$true
$script:steamProcess=$null
function Get-LabSteamProcessRows { return $script:steamRows }
function Test-LabSteamChainIdentity($Record,$Policy) { return $script:steamIdentity }
function Test-LabValveSignature($Path) { return $script:steamSignature }
function Get-Process { param($Name,$Id,$ErrorAction) if($Id){return $script:steamProcess} }
$steamPath=Join-Path $policy.steamRoot 'steam.exe'
$start=[DateTime]::UtcNow
$steamRow=[pscustomobject]@{Name='steam.exe';ExecutablePath=$steamPath;ProcessId=137;CreationDate=$start;SessionId=1}
$script:steamRows=@($steamRow)
$script:steamProcess=[pscustomobject]@{Path=$steamPath;Id=137;SessionId=1;StartTime=$start;MainWindowHandle=[IntPtr]303}
$script:steamProcess | Add-Member ScriptMethod Dispose {}
Assert-DesktopTest ((Get-LabDesktopSteamWindow $policy).window -eq 303) 'Configured Steam window was not returned.'
$script:steamSignature=$false
Assert-DesktopTest (!$((Get-LabDesktopSteamWindow $policy))) 'An unsigned Steam window was admitted.'
$script:steamSignature=$true
$script:steamIdentity=$false
Assert-DesktopTest (!$((Get-LabDesktopSteamWindow $policy))) 'An unverified Steam owner was admitted.'
$script:steamIdentity=$true
$script:steamRows=@($steamRow,$steamRow)
Assert-DesktopTest (!$((Get-LabDesktopSteamWindow $policy))) 'An ambiguous Steam process was admitted.'
$script:steamRows=@($steamRow)
$script:steamProcess.MainWindowHandle=[IntPtr]::Zero
Assert-DesktopTest (!$((Get-LabDesktopSteamWindow $policy))) 'An absent Steam window was admitted.'
$script:steamProcess.MainWindowHandle=[IntPtr]303
$script:steamProcess.StartTime=$start.AddSeconds(1)
Assert-DesktopTest (!$((Get-LabDesktopSteamWindow $policy))) 'A reused Steam process ID was admitted.'

$script:nativeGate='native_gate_passed'
function Read-LabDesktopShowNativeGate($Policy,[ref]$Snapshot){
    if($script:nativeGate -ceq 'native_gate_passed'){$Snapshot.Value=[long[]]@(17,51,200)}
    return $script:nativeGate
}
$script:minimized=$false
function Read-LabIdleDesktopForeground($Policy) { if(!$script:minimized){17; 51; 200+([int]$script:changed*(++$script:reading))} }
function Test-LabDesktopShowForegroundOwner($Policy,[int]$ProcessId) { return ($script:authorizedOwner -and $ProcessId -eq 51) }
function Invoke-LabDesktopShowWindow($Policy,[long[]]$Expected) { $script:issued++; return ($Expected[0] -eq 17) }
$script:afterAction=$ready
function Get-LabDesktopLaunchObservation($Root,$Policy) { return $script:afterAction }

foreach($gate in 'gui_caret_present','input_idle_below_minimum','native_gate_passed'){
    $script:nativeGate=$gate
    $expected=if($gate -ceq 'native_gate_passed'){'foreground_owner_verified'}else{$gate}
    $diagnosis=Get-LabDesktopShowDiagnosis $policy $busy
    $keys=($diagnosis.Keys | Sort-Object) -join ','
    Assert-DesktopTest ($diagnosis.code -ceq $expected -and $keys -ceq 'code,ownerCategory,schema') 'Diagnosis changed or exposed the snapshot.'
}
$script:authorizedOwner=$false
Assert-DesktopTest ((Get-LabDesktopShowDiagnosis $policy $busy).code -ceq 'foreground_owner_unverified') 'Owner refusal was not distinguished.'
Assert-DesktopTest ((Get-LabDesktopShowDiagnosis $policy $ready).code -ceq 'ready' -and !$script:issued) 'Read-only diagnosis changed window state.'
$script:authorizedOwner=$true

$id=[guid]::NewGuid().ToString('D')
Assert-DesktopTest ((ConvertFrom-LabRunnerCommand "desktop-show $id").operation -ceq 'desktop-show') 'Fixed command was rejected.'
Assert-DesktopTest ((ConvertFrom-LabRunnerCommand "desktop-show-steam $id").operation -ceq 'desktop-show-steam') 'Fixed Steam command was rejected.'
foreach($invalid in "desktop-show $id arbitrary","desktop-show-status $id arbitrary","desktop-show shell","desktop-show-steam $id arbitrary"){
    $rejected=$false
    try { $null=ConvertFrom-LabRunnerCommand $invalid } catch { $rejected=$true }
    Assert-DesktopTest $rejected 'The operation accepted another command or argument.'
}
New-LabDesktopShowRequest $root $id
$conflict=$false
try { New-LabDesktopShowRequest $root ([guid]::NewGuid().ToString('D')) } catch { $conflict=$true }
Assert-DesktopTest $conflict 'A second pending request replaced the first.'
$after=Invoke-LabDesktopShowRequest $root $policy $busy
$receipt=Read-LabJson (Get-LabDesktopShowReceiptPath $root $id)
Assert-DesktopTest ($script:issued -eq 1 -and $after.code -ceq 'ready' -and $receipt.status -ceq 'ready' -and
    $receipt.before -ceq 'windows_terminal' -and $receipt.after -ceq 'shell_desktop') 'The idle foreground did not produce verified readiness.'
$replay=$false
try { New-LabDesktopShowRequest $root $id } catch { $replay=$true }
Assert-DesktopTest $replay 'A terminal ID was accepted twice.'

$path=Get-LabDesktopShowRequestPath $root
Invoke-LabDesktopShowRequest $root $policy $busy
Assert-DesktopTest ($script:issued -eq 1 -and (Read-LabJson $path).id -ceq $id) 'An idle worker repeated or deleted the broker request.'
foreach($case in 'already_ready','desktop_unavailable','foreground_or_input_changed','foreground_or_idle_unverified','expired','game_or_queue_active','claimed'){
    $caseId=[guid]::NewGuid().ToString('D')
    $resultPath=Get-LabDesktopShowReceiptPath $root $caseId
    New-LabDesktopShowRequest $root $caseId
    $initial=$busy
    $script:changed=$case -ceq 'foreground_or_input_changed'
    $script:authorizedOwner=$case -cne 'foreground_or_idle_unverified'
    $queuePath=Join-Path $root ("queue/$caseId.json")
    switch($case) {
        'already_ready' {$initial=$ready}
        'desktop_unavailable' {$initial=@{code='desktop_unavailable';ownerCategory='not_observed'}}
        'expired' {Write-LabJson $path @{id=$caseId;createdUtc=[DateTime]::UtcNow.AddMinutes(-4).ToString('o')}}
        'game_or_queue_active' {Write-LabJson $queuePath @{id=$caseId;createdUtc=[DateTime]::UtcNow.ToString('o')}}
        'claimed' {Write-LabJson $resultPath @{id=$caseId;status='claimed'}}
    }
    $null=Invoke-LabDesktopShowRequest $root $policy $initial
    $actual=Read-LabJson $resultPath
    Assert-DesktopTest ($actual.status -ceq $case -and $script:issued -eq 1 -and (Read-LabJson $path).id -ceq $caseId) "Desktop guard failed: $case."
    if(Test-Path -LiteralPath $queuePath){[IO.File]::Delete($queuePath)}
}
$uncertain=$false
try { New-LabDesktopShowRequest $root ([guid]::NewGuid().ToString('D')) } catch { $uncertain=$true }
Assert-DesktopTest $uncertain 'A claimed request without a terminal receipt released the slot.'

$secondRoot=Join-Path $Workspace ('desktop-steam-test-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path (Join-Path $secondRoot 'queue/steps'),(Join-Path $secondRoot 'results') -Force | Out-Null
$script:minimized=$true
$script:authorizedOwner=$true
$script:steamCalls=0
function Read-LabIdleMinimizedDesktopForeground($Policy){if($case -cne 'input_recent'){17;51;200}}
function Get-LabDesktopSteamWindow($Policy,[switch]$AllowWebHelper){
    if($case -cne 'steam_window_unavailable'){
        @{window=303;processId=137;startedUtcTicks=100;webHelper=($AllowWebHelper -and $case -cin @('web_helper_ready','web_helper_unverified'))}
    }
}
function Invoke-LabDesktopSteamWindow($Policy,[long[]]$Expected,$Target){
    Assert-DesktopTest ($Expected[0] -eq 17 -and $Target.window -eq 303) 'Unexpected source or target window.'
    $script:steamCalls++
    return ($case -cne 'steam_activation_denied')
}
foreach($case in 'input_recent','foreign_owner','steam_window_unavailable','steam_activation_denied','desktop_not_ready','ready'){
    $script:authorizedOwner=$case -cne 'foreign_owner'
    $script:afterAction=if($case -ceq 'ready'){@{code='ready';ownerCategory='configured_steam'}}else{$ready}
    $attemptsBefore=$script:steamCalls
    $expected=if($case -cin @('input_recent','foreign_owner')){'foreground_or_idle_unverified'}else{$case}
    $id=[guid]::NewGuid().ToString('D')
    New-LabDesktopShowRequest $secondRoot $id
    $null=Invoke-LabDesktopShowRequest $secondRoot $policy $busy
    $receipt=Read-LabJson (Get-LabDesktopShowReceiptPath $secondRoot $id)
    $shouldAttempt=$case -cin @('steam_activation_denied','desktop_not_ready','ready')
    Assert-DesktopTest ($receipt.status -ceq $expected -and ($script:steamCalls - $attemptsBefore) -eq [int]$shouldAttempt -and
        $receipt.ready -eq ($case -ceq 'ready') -and $script:issued -eq 1) "Steam foreground check failed: $case."
}

$shellRoot=Join-Path $Workspace ('desktop-shell-steam-test-'+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path (Join-Path $shellRoot 'queue/steps'),(Join-Path $shellRoot 'results') -Force | Out-Null
$steamReady=@{code='ready';ownerCategory='configured_steam'}
$script:shellSteamCalls=0
$script:receiptHandle=$null
$script:receiptBeforeWrite=$null
function Read-LabSteamActivationSource($Policy,[string]$Method){
    switch -CaseSensitive ($Method){
        'CaptureIdleTerminalForeground' { Read-LabIdleTerminalForeground $Policy }
        'CaptureIdleTaskbarForeground' { Read-LabIdleTaskbarForeground $Policy }
        'CaptureIdleShellDesktopForeground' { Read-LabIdleShellDesktopForeground $Policy }
        default { throw 'Unexpected native capture method.' }
    }
}
function Invoke-LabSteamActivation($Policy,[long[]]$Expected,$Target,[string]$Method){
    switch -CaseSensitive ($Method){
        'RequestSteamFocusFromIdleTerminal' { Invoke-LabTerminalSteamWindow $Policy $Expected $Target }
        'RequestSteamFocusFromIdleTaskbar' { Invoke-LabTaskbarSteamWindow $Policy $Expected $Target }
        'RequestSteamFocusFromShellDesktop' { Invoke-LabShellDesktopSteamWindow $Policy $Expected $Target }
        default { throw 'Unexpected native activation method.' }
    }
}
function Read-LabIdleShellDesktopForeground($Policy){if($case -cne 'input_recent'){29;51;200}}
function Invoke-LabShellDesktopSteamWindow($Policy,[long[]]$Expected,$Target){
    Assert-DesktopTest ($Expected[0] -eq 29 -and $Target.window -eq 303) 'Unexpected shell desktop or target.'
    $script:shellSteamCalls++
    if($case -ceq 'steam_activation_denied'){return 'windows_foreground_denied'}
    if($case -ceq 'native_exception'){throw 'Simulated failure during Windows activation.'}
    if($case -ceq 'receipt_write_failed'){
        $script:receiptBeforeWrite=[IO.File]::ReadAllText($failureReceiptPath)
        $script:receiptHandle=[IO.File]::Open($failureReceiptPath,[IO.FileMode]::Open,
            [IO.FileAccess]::Read,[IO.FileShare]::ReadWrite)
    }
    return 'accepted'
}
function Get-LabFirstSpawnDesktopObservation($Policy,$Ordinary){
    if($case -ceq 'web_helper_ready'){return @{code='ready';ownerCategory='verified_steam_web_helper'}}
    return $Ordinary
}
foreach($case in 'other_window','locked_desktop','input_recent','foreign_owner','steam_window_unavailable',
    'steam_activation_denied','desktop_not_ready','ready','already_steam','web_helper_ready','web_helper_unverified'){
    $script:authorizedOwner=$case -cne 'foreign_owner'
    $initial=switch($case){
        'other_window' {@{code='desktop_busy';ownerCategory='other_application'}}
        'locked_desktop' {@{code='desktop_unavailable';ownerCategory='not_observed'}}
        'already_steam' {$steamReady}
        default {$ready}
    }
    $script:afterAction=if($case -ceq 'ready'){$steamReady}
        elseif($case -cin @('web_helper_ready','web_helper_unverified')){@{code='desktop_busy';ownerCategory='steam_web_helper'}}
        else{$ready}
    $expected=switch($case){
        {$_ -cin @('other_window','locked_desktop')} {'shell_desktop_required'}
        {$_ -cin @('input_recent','foreign_owner')} {'shell_desktop_or_idle_unverified'}
        'already_steam' {'already_ready'}
        'web_helper_ready' {'ready'}
        'web_helper_unverified' {'desktop_not_ready'}
        default {$case}
    }
    $attemptsBefore=$script:shellSteamCalls
    $id=[guid]::NewGuid().ToString('D')
    New-LabDesktopShowRequest $shellRoot $id -Steam
    $null=Invoke-LabDesktopShowRequest $shellRoot $policy $initial
    $receipt=Read-LabJson (Get-LabDesktopShowReceiptPath $shellRoot $id)
    $shouldAttempt=$case -cin @('steam_activation_denied','desktop_not_ready','ready','web_helper_ready','web_helper_unverified')
    Assert-DesktopTest ($receipt.status -ceq $expected -and ($script:shellSteamCalls - $attemptsBefore) -eq [int]$shouldAttempt -and
        $receipt.ready -eq ($case -cin @('ready','already_steam','web_helper_ready'))) "Shell desktop activation check failed: $case."
    if($case -ceq 'web_helper_ready'){
        Assert-DesktopTest ($receipt.method -ceq 'activate_steam_web_helper_from_desktop' -and
            $receipt.after -ceq 'verified_steam_web_helper') 'The receipt did not verify focus on the Steam WebHelper.'
    }
    if($case -ceq 'steam_activation_denied'){
        Assert-DesktopTest ($receipt.nativeResult -ceq 'windows_foreground_denied') 'Native refusal cause was lost.'
    }
}
$taskbar=@{code='ready';ownerCategory='idle_taskbar'}
$script:taskbarSteamCalls=0
function Read-LabIdleTaskbarForeground($Policy){
    if($case -cnotin @('taskbar_menu','input_recent')){31;51;210}
}
function Invoke-LabTaskbarSteamWindow($Policy,[long[]]$Expected,$Target){
    Assert-DesktopTest ($Expected[0] -eq 31 -and $Target.window -eq 303) 'Unexpected taskbar or target window.'
    $script:taskbarSteamCalls++
    if($case -ceq 'source_changed'){return 'source_or_input_changed'}
    return 'restore_requested'
}
foreach($case in 'web_helper_ready','taskbar_menu','input_recent','foreign_owner','source_changed','web_helper_unverified'){
    $script:authorizedOwner=$case -cne 'foreign_owner'
    $script:afterAction=@{code='desktop_busy';ownerCategory='steam_web_helper'}
    $attemptsBefore=$script:taskbarSteamCalls
    $id=[guid]::NewGuid().ToString('D')
    New-LabDesktopShowRequest $shellRoot $id -Steam
    $null=Invoke-LabDesktopShowRequest $shellRoot $policy $taskbar
    $receipt=Read-LabJson (Get-LabDesktopShowReceiptPath $shellRoot $id)
    $expected=switch($case){
        {$_ -cin @('taskbar_menu','input_recent','foreign_owner')} {'shell_desktop_or_idle_unverified'}
        'source_changed' {'steam_activation_denied'}
        'web_helper_ready' {'ready'}
        'web_helper_unverified' {'desktop_not_ready'}
    }
    $shouldAttempt=$case -cin @('web_helper_ready','source_changed','web_helper_unverified')
    Assert-DesktopTest ($receipt.id -ceq $id -and $receipt.before -ceq 'idle_taskbar' -and
        $receipt.status -ceq $expected -and ($script:taskbarSteamCalls - $attemptsBefore) -eq [int]$shouldAttempt -and
        $receipt.ready -eq ($case -ceq 'web_helper_ready')) "Taskbar activation check failed: $case, expected $expected, got $($receipt.status)."
    if($case -ceq 'web_helper_ready'){
        Assert-DesktopTest ($receipt.method -ceq 'activate_steam_web_helper_from_desktop' -and
            $receipt.after -ceq 'verified_steam_web_helper' -and $receipt.nativeResult -ceq 'restore_requested') 'The taskbar receipt did not verify Steam WebHelper focus.'
    }
    if($case -ceq 'source_changed'){
        Assert-DesktopTest (!$receipt.actionIssued -and $receipt.nativeResult -ceq 'source_or_input_changed') 'Changing input or focus must not issue an action.'
    }
}
$script:terminalSteamCalls=0
function Read-LabIdleTerminalForeground($Policy){
    if($case -cne 'input_recent'){37;51;220}
}
function Invoke-LabTerminalSteamWindow($Policy,[long[]]$Expected,$Target){
    Assert-DesktopTest (($Expected -join ',') -ceq '37,51,220' -and $Target.window -eq 303) 'Unexpected Terminal source or Steam window.'
    $script:terminalSteamCalls++
    switch -CaseSensitive ($case){
        'source_changed' { return 'source_or_input_changed' }
        'windows_denied' { return 'windows_foreground_denied' }
        'web_helper_ready' { return 'restore_requested' }
        default { return 'accepted' }
    }
}
foreach($case in 'ready','input_recent','foreign_owner','steam_window_unavailable','source_changed','windows_denied','desktop_not_ready','web_helper_ready'){
    $script:authorizedOwner=$case -cne 'foreign_owner'
    $script:afterAction=switch -CaseSensitive ($case){
        'ready' { $steamReady }
        'web_helper_ready' { @{code='desktop_busy';ownerCategory='steam_web_helper'} }
        default { $busy }
    }
    $expected=switch -CaseSensitive ($case){
        {$_ -cin @('input_recent','foreign_owner')} { 'foreground_or_idle_unverified' }
        {$_ -cin @('source_changed','windows_denied')} { 'steam_activation_denied' }
        'web_helper_ready' { 'ready' }
        default { $case }
    }
    $attemptsBefore=$script:terminalSteamCalls
    $minimizedBefore=$script:issued
    $id=[guid]::NewGuid().ToString('D')
    New-LabDesktopShowRequest $shellRoot $id -Steam
    $null=Invoke-LabDesktopShowRequest $shellRoot $policy $busy
    $receipt=Read-LabJson (Get-LabDesktopShowReceiptPath $shellRoot $id)
    $shouldAttempt=$case -cin @('ready','source_changed','windows_denied','desktop_not_ready','web_helper_ready')
    Assert-DesktopTest ($receipt.id -ceq $id -and $receipt.before -ceq 'windows_terminal' -and
        $receipt.status -ceq $expected -and ($script:terminalSteamCalls - $attemptsBefore) -eq [int]$shouldAttempt -and
        $script:issued -eq $minimizedBefore -and $receipt.ready -eq ($case -cin @('ready','web_helper_ready'))) "Terminal focus check failed: $case."
    if($shouldAttempt){
        Assert-DesktopTest ($receipt.method -ceq 'activate_steam_from_terminal') 'Terminal activation method was not recorded.'
    }
    if($case -ceq 'source_changed' -or $case -ceq 'windows_denied'){
        $reason=if($case -ceq 'source_changed'){'source_or_input_changed'}else{'windows_foreground_denied'}
        Assert-DesktopTest (!$receipt.actionIssued -and $receipt.nativeResult -ceq $reason) 'Native Terminal refusal was lost.'
    }
}
foreach($case in 'native_exception','receipt_write_failed'){
    $failureRoot=Join-Path $Workspace ('desktop-failure-test-'+[guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path (Join-Path $failureRoot 'queue/steps'),(Join-Path $failureRoot 'results') -Force | Out-Null
    $failureId=[guid]::NewGuid().ToString('D')
    $failureReceiptPath=Get-LabDesktopShowReceiptPath $failureRoot $failureId
    $script:afterAction=$steamReady
    $script:authorizedOwner=$true
    $attemptsBefore=$script:shellSteamCalls
    New-LabDesktopShowRequest $failureRoot $failureId -Steam
    $writeFailed=$false
    try {
        $null=Invoke-LabDesktopShowRequest $failureRoot $policy $ready
    } catch {
        if($case -cne 'receipt_write_failed' -or
            $_.Exception.GetBaseException() -isnot [IO.IOException]){throw}
        $writeFailed=$true
    } finally {
        if($null -ne $script:receiptHandle){$script:receiptHandle.Dispose();$script:receiptHandle=$null}
    }
    $expected=if($case -ceq 'receipt_write_failed'){'claimed'}else{'desktop_show_uncertain'}
    $receipt=Read-LabJson $failureReceiptPath
    Assert-DesktopTest ($writeFailed -eq ($case -ceq 'receipt_write_failed') -and
        $receipt.id -ceq $failureId -and $receipt.status -ceq $expected -and !$receipt.ready) "Failure receipt differs: $case."
    $saved=[IO.File]::ReadAllText($failureReceiptPath)
    if($writeFailed){
        Assert-DesktopTest ($saved -ceq $script:receiptBeforeWrite) 'Final write failure replaced the original claim.'
    }
    $null=Invoke-LabDesktopShowRequest $failureRoot $policy $ready
    $blocked=$false
    try { New-LabDesktopShowRequest $failureRoot ([guid]::NewGuid().ToString('D')) -Steam } catch { $blocked=$true }
    Assert-DesktopTest ($blocked -and $script:shellSteamCalls -eq ($attemptsBefore+1) -and
        [IO.File]::ReadAllText($failureReceiptPath) -ceq $saved) "Uncertain request was repeated or released: $case."
}
'Steam activation, native refusal, durable claim and failed receipt write checks passed.'
