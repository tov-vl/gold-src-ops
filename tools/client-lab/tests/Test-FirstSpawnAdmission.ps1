#requires -Version 5.1
param([Parameter(Mandatory)][string]$Workspace,[Parameter(Mandatory)][string]$JobId)
$ErrorActionPreference='Stop'
foreach($name in 'Lab.Common.ps1','Diagnostics.ps1','Interaction.ps1'){
    . (Join-Path $Workspace "kit/code/$name")
}
Initialize-LabInteractionTypes (Join-Path $Workspace 'kit/code/Rules.Input.cs')

function Read-FirstSpawnFixture([string]$Name,[string]$Sha256) {
    $path=Join-Path $PSScriptRoot ('fixtures/'+$Name)
    $source=[IO.File]::OpenRead($path)
    $stream=New-Object IO.Compression.GZipStream($source,[IO.Compression.CompressionMode]::Decompress)
    $bytes=[byte[]]::new(6912054)
    try {
        $count=0
        while($count -lt $bytes.Length){
            $size=$stream.Read($bytes,$count,$bytes.Length-$count)
            if($size -eq 0){throw "Truncated first-spawn fixture: $Name"}
            $count+=$size
        }
        if($stream.ReadByte() -ne -1){throw "Trailing uncompressed fixture bytes: $Name"}
    }finally{$stream.Dispose();$source.Dispose()}
    if((Get-LabRendererHash $bytes) -ine $Sha256){
        throw "The sanitized screenshot differs: $Name"
    }
    return ,$bytes
}

$russian=Read-FirstSpawnFixture 'russian-first-spawn-menu.bmp.gz' 'a51b84a4863e64f60ae11f08889413fb0647f3bd477e6c2cc53544f55069fe3e'
$spawn=Get-LabInitialSelectionFrame $russian
if(!$spawn.spawn -or $spawn.language -cne 'ru' -or $spawn.team -or $spawn.class){
    throw 'The retained Russian menu must confirm first spawn.'
}
$admission=[ordered]@{phase='await-spawn';actions=@()}
if((Get-LabInitialSelectionPhase $admission $spawn.team $spawn.class $spawn.spawn) -or $admission.phase -cne 'spawn-confirmed'){
    throw 'A recognized Russian spawn must close initial menu admission.'
}

$missingRow=[byte[]]$russian.Clone()
foreach($y in 463..486){
    $offset=54+((1199-$y)*1920+45)*3
    [Array]::Clear($missingRow,$offset,62*3)
}
if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($missingRow)){throw 'The Russian title alone cannot prove spawn.'}

$extraInk=[byte[]]$russian.Clone()
foreach($y in 371..372){
    $offset=54+((1199-$y)*1920+215)*3
    for($x=0;$x -lt 263;$x++){
        $extraInk[$offset++]=60
        $extraInk[$offset++]=192
        $extraInk[$offset++]=248
    }
}
if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($extraInk)){throw 'A noisy title region cannot prove spawn.'}
Write-Host 'The retained Russian first-spawn frame passed, while missing and noisy regions stayed blocked.'

$bright=Read-FirstSpawnFixture 'russian-first-spawn-bright-background.bmp.gz' 'ee4fdc7b552ccae437bb64b2468b2f14535aa6fd6d5741e1cd2917b2ad1d47e3'
$brightSpawn=Get-LabInitialSelectionFrame $bright
if(!$brightSpawn.spawn -or $brightSpawn.language -cne 'ru' -or $brightSpawn.team -or $brightSpawn.class){
    throw 'The Russian weapons menu must confirm spawn through localized glare.'
}
$brightAdmission=[ordered]@{phase='await-spawn';actions=@()}
if((Get-LabInitialSelectionPhase $brightAdmission $brightSpawn.team $brightSpawn.class $brightSpawn.spawn) -or
    $brightAdmission.phase -cne 'spawn-confirmed'){throw 'Glare must not leave the initial selection gate open.'}

$oneSidedGlare=[byte[]]$bright.Clone()
foreach($y in 371..378){
    $offset=54+((1199-$y)*1920+215)*3
    [Array]::Clear($oneSidedGlare,$offset,263*3)
}
if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($oneSidedGlare)){throw 'One bright margin cannot justify excluding title strokes.'}

$wideGlare=[byte[]]$bright.Clone()
foreach($y in (371..378)+(399..406)){
    $offset=54+((1199-$y)*1920+215)*3
    for($i=0;$i -lt 263*3;$i++){$wideGlare[$offset+$i]=255}
}
if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($wideGlare)){throw 'Glare across the whole title cannot prove spawn.'}

$brightMissingRow=[byte[]]$bright.Clone()
foreach($y in 463..486){
    $offset=54+((1199-$y)*1920+45)*3
    [Array]::Clear($brightMissingRow,$offset,62*3)
}
if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($brightMissingRow)){throw 'Glare must not hide a missing weapon label.'}
Write-Host 'The bright-background frame passed, while one-sided glare, wide glare and missing text stayed blocked.'

$ak47=Read-FirstSpawnFixture 'russian-first-spawn-ak47.bmp.gz' '45a73fd4957d5c1ac9641de75e746719d36950b71eafcb84d6b1d86080e1f1e7'
$ak47Spawn=Get-LabInitialSelectionFrame $ak47
if(![GsoLab.Interaction.RussianWeaponMenuGate]::Matches($ak47) -or !$ak47Spawn.spawn -or
    $ak47Spawn.language -cne 'ru' -or $ak47Spawn.team -or $ak47Spawn.class){
    throw 'The retained AK-47 menu must confirm first spawn.'
}
$ak47Admission=[ordered]@{phase='await-spawn';actions=@()}
if((Get-LabInitialSelectionPhase $ak47Admission $ak47Spawn.team $ak47Spawn.class $ak47Spawn.spawn) -or
    $ak47Admission.phase -cne 'spawn-confirmed'){throw 'The recognized AK-47 menu must close initial selection admission.'}

$dimAk47=[byte[]]$ak47.Clone()
$noisyAk47=[byte[]]$ak47.Clone()
$dimMp5=[byte[]]$ak47.Clone()
foreach($y in 463..486){
    $offset=54+((1199-$y)*1920+45)*3
    for($i=0;$i -lt 62*3;$i++){
        if($dimAk47[$offset+$i] -ne 0){$dimAk47[$offset+$i]=250}
        $noisyAk47[$offset+$i]=251
    }
}
foreach($y in 431..457){
    $offset=54+((1199-$y)*1920+45)*3
    for($i=0;$i -lt 42*3;$i++){
        if($dimMp5[$offset+$i] -ne 0){$dimMp5[$offset+$i]=251}
    }
}
if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($dimAk47) -or
    [GsoLab.Interaction.RussianWeaponMenuGate]::Matches($noisyAk47) -or
    [GsoLab.Interaction.RussianWeaponMenuGate]::Matches($dimMp5)){
    throw 'Dim text, a bright background or a dimmed adjacent label cannot prove first spawn.'
}
Write-Host 'The retained AK-47 frame passed. Dim text, bright background and an adjacent dim label stayed blocked.'

$exitBefore=Read-FirstSpawnFixture 'russian-first-spawn-exit.bmp.gz' '0bb34eaf97413f79ffa8ab87bf2a198ffac0baa61c6211a525300dfd9d327bb4'
$exitAfter=Read-FirstSpawnFixture 'russian-first-spawn-exit-after-step.bmp.gz' 'c5e6d71ee8daa055f800eafe73768535628a9a12a23a5e5d7d8e8a2ad49f1c02'
foreach($frame in $exitBefore,$exitAfter){
    $seen=Get-LabInitialSelectionFrame $frame
    if(![GsoLab.Interaction.RussianWeaponMenuGate]::Matches($frame) -or !$seen.spawn -or
        $seen.language -cne 'ru' -or $seen.team -or $seen.class){
        throw 'The Russian menu with a bright exit label must confirm spawn before and after the first step.'
    }
    $gate=[ordered]@{phase='await-class';actions=@()}
    if((Get-LabInitialSelectionPhase $gate $seen.team $seen.class $seen.spawn) -or $gate.phase -cne 'spawn-confirmed'){
        throw 'The bright exit label left class selection open.'
    }
}

# On the first letter, x=48 is a core pixel and x=56 is a reviewed edge.
# Moving the edge to x=47 keeps the number of white pixels and touches the same letter.
$rowOffset=54+((1199-671)*1920)*3
$missingCore=[byte[]]$exitBefore.Clone()
[Array]::Clear($missingCore,$rowOffset+48*3,3)
$shiftedEdge=[byte[]]$exitBefore.Clone()
[Array]::Copy($exitBefore,$rowOffset+56*3,$shiftedEdge,$rowOffset+47*3,3)
[Array]::Clear($shiftedEdge,$rowOffset+56*3,3)
$missingWeapon=[byte[]]$exitAfter.Clone()
foreach($y in 431..457){[Array]::Clear($missingWeapon,54+((1199-$y)*1920+45)*3,42*3)}
foreach($invalid in $missingCore,$shiftedEdge,$missingWeapon){
    if([GsoLab.Interaction.RussianWeaponMenuGate]::Matches($invalid)){
        throw 'A partial exit label, unreviewed edge or missing weapon row was accepted.'
    }
}
Write-Host 'Russian exit edges passed on Nuke. Missing strokes, shifted ink and a missing weapon stayed blocked.'

$late=Read-FirstSpawnFixture 'late-class-menu.bmp.gz' 'bca29a3b9121a9751ed26ceeda24b5266ed753a52c20c819fb3ebee263cf1f70'
$observed=Get-LabInitialSelectionFrame $late
if(!$observed.class -or $observed.team -or !$observed.spawn -or !(Test-LabInitialSelectionButton $late 'public-initial-class')){
    throw 'The real late class frame must resemble a valid class choice and show a spawned player.'
}

# Mask out only the live weapons text to make a positive control for the same button.
$classOnly=[byte[]]$late.Clone()
foreach($region in @(@(18,371,460,36),@(45,431,62,87),@(46,666,84,28))){
    for($row=$region[1];$row -lt $region[1]+$region[3];$row++){
        $offset=54+((1199-$row)*1920+$region[0])*3
        [Array]::Clear($classOnly,$offset,$region[2]*3)
    }
}
$control=Get-LabInitialSelectionFrame $classOnly
if(!$control.class -or $control.spawn){throw 'Positive control has no eligible initial class menu.'}

# Replay through the real selection dispatcher with an inert window and local claims.
$script:serverProbeReads=0
function Get-LabPublicServerInfo([int]$Players,[string]$Map,[hashtable]$Diagnostic){$script:serverProbeReads++;return @{map=$Map;players=$Players}}
function Assert-LabAutoContext([string]$Root,$Policy,$Job,$Clock,[switch]$BeforeInput,[hashtable]$Diagnostic){}
function Assert-LabInteractionOwner($Policy,$Result,[hashtable]$Diagnostic){}
$window=[pscustomobject]@{Bytes=$late;Reads=0;Clicks=0}
$window|Add-Member -MemberType ScriptMethod -Name CaptureFrame -Value {$this.Reads++;return ,$this.Bytes}
$window|Add-Member -MemberType ScriptMethod -Name ChooseInitialAdmissionItem -Value {$this.Clicks++}
$clock=[pscustomobject]@{ElapsedMilliseconds=8500L}
$job=[pscustomobject]@{id=$JobId;action='public-first-spawn';createdUtc=[DateTime]::UtcNow.ToString('o')}
$directory=Join-Path $Workspace 'mock-evidence'
$null=New-Item -ItemType Directory -Path $directory
$arguments=@{Root=$Workspace;Policy=@{};Job=$job;Result=@{};Clock=$clock;Window=$window;Destination=$directory;
    Map='de_dust2';Diagnostic=@{};Admission=[ordered]@{phase='await-class';actions=@()}}

Invoke-LabInitialSelection @arguments -Phase 'public-initial-class'
if($arguments.Admission.phase -cne 'spawn-confirmed' -or $window.Reads -ne 1 -or $window.Clicks -ne 0 -or
    $arguments.Admission.actions.Count -ne 0 -or @(Get-ChildItem -LiteralPath $directory).Count){
    throw 'A late actual class frame was allowed to claim or send input.'
}

$window.Bytes=$classOnly
foreach($phase in 'public-initial-team','public-initial-class'){Invoke-LabInitialSelection @arguments -Phase $phase}
if($window.Reads -ne 1 -or $window.Clicks -ne 0 -or $script:serverProbeReads -ne 1 -or
    @(Get-ChildItem -LiteralPath $directory).Count){throw 'A later frame reopened selection after the spawn latch.'}

$arguments.Admission.phase='await-class'
Invoke-LabInitialSelection @arguments -Phase 'public-initial-class'
Invoke-LabInitialSelection @arguments -Phase 'public-initial-class'
if($window.Clicks -ne 1 -or $arguments.Admission.phase -cne 'await-spawn' -or
    $arguments.Admission.actions.Count -ne 1 -or @(Get-ChildItem -LiteralPath $directory).Count -ne 1){
    throw 'The positive control must admit one class choice and refuse a duplicate.'
}

$window.Bytes=$late
$failure=@{}
$rejected=$false
try { $null=Wait-LabPublicFrame $Workspace @{} $job @{} $clock $window 'guns' 'ru' $failure }
catch { $rejected=$true }
if(!$rejected -or $failure.code -cne 'late_overlay_observed' -or $window.Clicks -ne 1){
    throw 'The post-spawn capture path did not stop on the late class overlay.'
}
Write-Host 'Captured late CHOOSE A CLASS blocked. The initial class control clicked once; post-spawn team and class inputs stayed blocked.'

$steamPolicy = @{steamRoot='C:\FixtureSteam';gameSessionId=7;gameUserSid='S-1-5-21-100-200-300-1001'}
$steamBusy = @{code='desktop_busy';ownerCategory='steam_web_helper'}
$parentStart = [DateTime]::UtcNow.AddMinutes(-20)
function New-SteamRows {
    $cef = Join-Path $steamPolicy.steamRoot 'bin\cef\cef.win64\steamwebhelper.exe'
    return @(
        [pscustomobject]@{Name='steamwebhelper.exe';ProcessId=103;ParentProcessId=102;SessionId=7;ExecutablePath=$cef;CreationDate=$parentStart.AddMinutes(2)}
        [pscustomobject]@{Name='steamwebhelper.exe';ProcessId=102;ParentProcessId=101;SessionId=7;ExecutablePath=$cef;CreationDate=$parentStart.AddMinutes(1)}
        [pscustomobject]@{Name='steam.exe';ProcessId=101;ParentProcessId=500;SessionId=7;ExecutablePath=(Join-Path $steamPolicy.steamRoot 'steam.exe');CreationDate=$parentStart}
    )
}
function Get-LabDesktopLaunchObservation([string]$Root,$Policy){return $steamBusy}
function Read-LabSteamWebForeground($Policy) {
    $script:foregroundSamples++
    if ($case -ceq 'recent-input') { return }
    if ($case -ceq 'input-changed' -and $script:foregroundSamples -eq 2) { return @(99L,103L,14L) }
    if ($case -ceq 'focus-changed' -and $script:foregroundSamples -eq 2) { return @(98L,103L,13L) }
    return @(99L,103L,13L)
}
function Get-LabSteamProcessRows {
    $rows = @(New-SteamRows)
    switch ($case) {
        'wrong-session' { $rows[1].SessionId=17 }
        'reused-parent' { $rows[2].CreationDate=$parentStart.AddMinutes(3) }
        'wrong-parent' { $rows[0].ParentProcessId=500 }
        'wrong-path' { $rows[0].ExecutablePath='C:\FixtureSteamElse\bin\cef\cef.win64\steamwebhelper.exe' }
        'ambiguous-steam' { $rows+=@($rows[2]) }
        'unavailable-ancestry' { throw 'Mock provider unavailable' }
    }
    return $rows
}
function Test-LabSteamChainIdentity($Record,$Policy) {
    $script:identitySamples++
    return ($case -cne 'wrong-owner' -and ($case -cne 'identity-changed' -or $script:identitySamples -le 3))
}
function Test-LabValveSignature([string]$Path) { return $case -cne 'invalid-signature' }
$expectedProof = [ordered]@{
    installed='valve_lineage_window_verified';'recent-input'='window_or_idle_unverified';
    'wrong-session'='steam_parent_chain_unverified';'wrong-parent'='steam_parent_chain_unverified';
    'reused-parent'='steam_parent_chain_unverified';'wrong-path'='steam_parent_chain_unverified';
    'ambiguous-steam'='steam_parent_chain_unverified';'unavailable-ancestry'='steam_parent_chain_unverified';
    'wrong-owner'='steam_process_identity_unverified';'invalid-signature'='valve_signature_unverified';
    'identity-changed'='steam_process_identity_changed';'input-changed'='foreground_or_input_changed';
    'focus-changed'='foreground_or_input_changed'
}
foreach ($case in $expectedProof.Keys) {
    $script:foregroundSamples=0
    $script:identitySamples=0
    $desktop=Get-LabJobDesktopObservation $Workspace $steamPolicy $job
    if ($desktop.proof -cne $expectedProof[$case] -or ($desktop.code -ceq 'ready') -ne ($case -ceq 'installed') -or
        ($desktop.ownerCategory -ceq 'verified_steam_web_helper') -ne ($case -ceq 'installed')) { throw "Steam window case failed: $case" }
}
$case='installed'
$script:foregroundSamples=0
$otherJob=@{action='verify-rules';id=$JobId}
$wrongJob=@{action='public-first-spawn';id=[guid]::NewGuid().ToString('D')}
if ((Get-LabJobDesktopObservation $Workspace $steamPolicy $otherJob).code -cne 'desktop_busy' -or
    (Get-LabJobDesktopObservation $Workspace $steamPolicy $wrongJob).code -cne 'desktop_foreground_unverified') {
    throw 'Steam WebHelper admission escaped the signed first-spawn job.'
}
$script:LabPublicFirstSpawn.expiresUtc=[DateTime]::UtcNow.AddSeconds(-1).ToString('o')
if ((Get-LabJobDesktopObservation $Workspace $steamPolicy $job).code -cne 'desktop_foreground_unverified' -or $script:foregroundSamples) {
    throw 'An expired plan reached Steam WebHelper verification.'
}
Write-Host 'Steam WebHelper admission passed 16 isolated cases.'
