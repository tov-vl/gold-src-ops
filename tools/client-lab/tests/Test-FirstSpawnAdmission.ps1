#requires -Version 5.1
param([Parameter(Mandatory)][string]$Workspace,[Parameter(Mandatory)][string]$JobId)
$ErrorActionPreference='Stop'
foreach($name in 'Lab.Common.ps1','Diagnostics.ps1','Interaction.ps1'){
    . (Join-Path $Workspace "kit/code/$name")
}
Initialize-LabInteractionTypes (Join-Path $Workspace 'kit/code/Rules.Input.cs')

$path=Join-Path $PSScriptRoot 'fixtures/late-class-menu.bmp.gz'
$source=[IO.File]::OpenRead($path)
$stream=New-Object IO.Compression.GZipStream($source,[IO.Compression.CompressionMode]::Decompress)
$late=[byte[]]::new(6912054)
try {
    $count=0
    while($count -lt $late.Length){
        $size=$stream.Read($late,$count,$late.Length-$count)
        if($size -eq 0){throw 'Truncated late-menu fixture.'}
        $count+=$size
    }
    if($stream.ReadByte() -ne -1){throw 'Trailing uncompressed fixture bytes.'}
}finally{$stream.Dispose();$source.Dispose()}
if((Get-LabRendererHash $late) -ine 'bca29a3b9121a9751ed26ceeda24b5266ed753a52c20c819fb3ebee263cf1f70'){
    throw 'The sanitized screenshot differs.'
}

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
