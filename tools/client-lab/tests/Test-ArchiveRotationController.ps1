#Requires -Version 7.0
param([string]$Workspace,[string]$ToolRoot)
$ErrorActionPreference='Stop'
$root=Join-Path $Workspace ('checks/rotation-'+[guid]::NewGuid().ToString('N'))
$directory=Join-Path $root 'mock/tools/client-lab'
$null=New-Item -ItemType Directory -Path $directory -Force
foreach($name in 'Invoke-ArchiveRotation.ps1','Lab.Tooling.psm1'){
    Copy-Item -LiteralPath (Join-Path $ToolRoot $name) -Destination $directory
}
# The test transport only writes fixture records. No pairing or signing key is loaded.
@'
param($Operation,$Id,$PlanId,$ExpectedSequence,$SigningKeyDirectory,$ReceiptDirectory)
if($Operation -eq 'Result'){
    Get-Content -LiteralPath (Join-Path $PSScriptRoot ($Id+'.json')) -Raw
    return
}
$apply=$Operation.StartsWith('Apply')
$row=@{sequence=$ExpectedSequence;id=$Id;operation=$Operation;planId=$PlanId;archiveSha256='A'*64;
       receiptsSha256='B'*64;snapshotSha256='C'*64;planSha256='D'*64;archived=128;preserved=128;status='planned';originalClaims=0}
if($apply){$row.status='applied'}
switch($SigningKeyDirectory){
    'missing' {$row.Remove('archiveSha256')}
    'drift' {if($apply){$row.receiptsSha256='E'*64}}
    'partial' {$row.archived=127}
    'legacy' {$row.originalClaims=3}
    'unplanned' {$row.originalClaims=1}
    'reject' {$row.status='rejected'}
    'mismatch' {if($apply){$row.planId=$Id}}
}
$row|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $PSScriptRoot ($Id+'.json'))
Add-Content -LiteralPath (Join-Path $ReceiptDirectory 'staged.txt') -Value $Operation
if($SigningKeyDirectory -eq 'timeout' -and $apply){throw 'Unknown stage outcome.'}
'@|Set-Content -LiteralPath (Join-Path $directory 'Invoke-ArchiveCapacityMaintenance.ps1')
$run=Join-Path $directory 'Invoke-ArchiveRotation.ps1'
foreach($case in 'Requests','Packages','missing','partial','reject','drift','mismatch','timeout','legacy','unplanned'){
    $dest=Join-Path $root $case
    $archive=if($case -eq 'Packages'){'Packages'}else{'Requests'}
    $parameters=@{Archive=$archive;ExpectedSequence=8;SigningKeyDirectory=$case;ReceiptDirectory=$dest}
    if($case -eq 'legacy'){$parameters.ExpectedOriginalClaims=3}
    $passed=$false
    $success=$case -in @('Requests','Packages','legacy')
    try{$result=& $run @parameters|ConvertFrom-Json;$passed=$result.status -ceq 'applied'}catch{if($success){throw}}
    if($passed -ne $success){throw "Unexpected rotation outcome for $case."}
    $rejected=$false
    try{& $run @parameters|Out-Null}catch{$rejected=$true}
    $expected='Plan'+$archive
    if($case -notin @('missing','partial','reject','unplanned')){$expected+=',Apply'+$archive}
    if(!$rejected -or ((Get-Content -LiteralPath (Join-Path $dest 'staged.txt')) -join ',') -cne $expected){
        throw "Unexpected re-dispatch for $case."
    }
}
'Archive rotation controller passed 10 cases without SSH or signing keys.'
