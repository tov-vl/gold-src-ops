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
function Get-LabPublicServerInfo([int]$Players,[string]$Map){$script:serverProbeReads++;return @{map=$Map;players=$Players}}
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
