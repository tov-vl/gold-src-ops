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
$attempt=@{archive=$Archive;sequence=$ExpectedSequence;planId=$planId;applyId=$applyId;originalClaims=$ExpectedOriginalClaims}
$attempt|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $destination 'rotation.json') -Encoding utf8NoBOM
$sign=@{ExpectedSequence=$ExpectedSequence;SigningKeyDirectory=$SigningKeyDirectory;ReceiptDirectory=$destination}
function Wait-RotationReceipt([string]$Id,[string]$Operation,[string]$Status) {
    $clock=[Diagnostics.Stopwatch]::StartNew()
    do{
        $result=& $sender -Operation Result -Id $Id|ConvertFrom-Json
        if($result.id -cne $Id){throw 'Maintenance receipt identity differs.'}
        if($result.status -cne 'not_reported'){
            $result|ConvertTo-Json -Depth 8|Set-Content -LiteralPath (Join-Path $destination ($Id+'.result.json')) -Encoding utf8NoBOM
            if($result.operation -cne $Operation -or $result.sequence -ne $ExpectedSequence -or $result.status -cne $Status){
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
if($Archive -ceq 'Requests' -and $plan.originalClaims -ne $ExpectedOriginalClaims){throw 'Unexpected original claims. Review the saved plan before applying.'}
$digests=@('archiveSha256','receiptsSha256','snapshotSha256')
if($plan.archived -ne 128 -or $plan.planSha256 -cnotmatch '\A[0-9A-F]{64}\z' -or
   @($digests|Where-Object {$plan.$_ -cnotmatch '\A[0-9A-F]{64}\z'}).Count){throw 'Incomplete plan. Apply was not sent.'}
$null=& $sender @sign -Operation ('Apply'+$Archive) -Id $applyId -PlanId $planId
$result=Wait-RotationReceipt $applyId ('Apply'+$Archive) 'applied'
if($result.planId -cne $planId -or $result.preserved -ne $plan.archived -or
   ($Archive -ceq 'Requests' -and $result.originalClaims -ne $ExpectedOriginalClaims) -or
   @($digests|Where-Object {$plan.$_ -cne $result.$_}).Count){throw 'Archive preservation was not confirmed. Reconcile without replay.'}
$result|ConvertTo-Json -Depth 8
