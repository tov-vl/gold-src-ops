#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Requests','Packages',IgnoreCase=$false)][string]$Archive,
    [Parameter(Mandatory)][ValidateRange(0,2147483647)][int]$ExpectedSequence,
    [Parameter(Mandatory)][string]$SigningKeyDirectory,
    [Parameter(Mandatory)][string]$ReceiptDirectory,
    [ValidateRange(0,8)][int]$ExpectedOriginalClaims=0
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if($Archive -ceq 'Packages' -and $ExpectedOriginalClaims){throw 'Original request claims are only valid for job rotation.'}
Import-Module (Join-Path $PSScriptRoot 'Lab.Tooling.psm1') -Force
$sender=Join-Path $PSScriptRoot 'Invoke-ArchiveCapacityMaintenance.ps1'
$destination=Assert-LabOutputPath $ReceiptDirectory
# Reserve a unique local attempt before the first SSH call. A restart is read-only by ID.
$null=New-Item -ItemType Directory -Path $destination -ErrorAction Stop
$planId=[guid]::NewGuid().ToString()
$applyId=[guid]::NewGuid().ToString()
$attempt=@{schema=2;archive=$Archive;sequence=$ExpectedSequence;planId=$planId;applyId=$applyId;originalClaims=$ExpectedOriginalClaims}
$attempt|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $destination 'rotation.json') -Encoding utf8NoBOM
$sign=@{ExpectedSequence=$ExpectedSequence;SigningKeyDirectory=$SigningKeyDirectory;ReceiptDirectory=$destination}
function Test-RotationCount($Value,[int]$Expected) {
    return ($Value -is [int] -or $Value -is [long]) -and $Value -eq $Expected
}
function Wait-RotationReceipt([string]$Id,[string]$Operation,[string]$Status) {
    $clock=[Diagnostics.Stopwatch]::StartNew()
    do{
        $result=& $sender -Operation Result -Id $Id|ConvertFrom-Json
        if($result.id -isnot [string] -or $result.id -cne $Id -or $result.status -isnot [string]){
            throw 'Maintenance receipt identity or status differs.'
        }
        if($result.status -cne 'not_reported'){
            $result|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $destination ($Id+'.result.json')) -Encoding utf8NoBOM
            if($result.operation -isnot [string] -or $result.operation -cne $Operation -or
               !(Test-RotationCount $result.sequence $ExpectedSequence) -or $result.status -cne $Status){
                throw 'Unexpected rotation result. Reconcile the saved receipt.'
            }
            return $result
        }
        Start-Sleep -Seconds 8
    }while($clock.Elapsed.TotalMinutes -lt 4)
    throw 'Missing receipt. Read the recorded IDs without sending a second request.'
}
$null=& $sender @sign -Operation ('Plan'+$Archive) -Id $planId
$plan=Wait-RotationReceipt $planId ('Plan'+$Archive) 'planned'
if($Archive -ceq 'Requests' -and !(Test-RotationCount $plan.originalClaims $ExpectedOriginalClaims)){
    throw 'Unexpected original claims. Review the saved plan before applying.'
}
$digests=@('archiveSha256','receiptsSha256','snapshotSha256')
if(!(Test-RotationCount $plan.archived 128) -or $plan.planSha256 -isnot [string] -or $plan.planSha256 -cnotmatch '\A[0-9A-F]{64}\z' -or
   @($digests|Where-Object {$plan.$_ -isnot [string] -or $plan.$_ -cnotmatch '\A[0-9A-F]{64}\z'}).Count){throw 'Incomplete plan. Apply was not sent.'}
$null=& $sender @sign -Operation ('Apply'+$Archive) -Id $applyId -PlanId $planId -ExpectedPlanSha256 $plan.planSha256
$result=Wait-RotationReceipt $applyId ('Apply'+$Archive) 'applied'
if($result.planId -isnot [string] -or $result.planId -cne $planId -or !(Test-RotationCount $result.preserved $plan.archived) -or
   ($Archive -ceq 'Requests' -and !(Test-RotationCount $result.originalClaims $ExpectedOriginalClaims)) -or
   @($digests|Where-Object {$result.$_ -isnot [string] -or $result.$_ -cne $plan.$_}).Count){
    throw 'Archive preservation was not confirmed. Reconcile without replay.'
}
$result|ConvertTo-Json -Depth 8
