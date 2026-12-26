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
param($Operation,$Id,$PlanId,$ExpectedSequence,$SigningKeyDirectory,$ReceiptDirectory,$ExpectedPlanSha256)
if($Operation -eq 'Result'){
    Get-Content -LiteralPath (Join-Path $PSScriptRoot ($Id+'.json')) -Raw
    return
}
$apply=$Operation.StartsWith('Apply')
if(($apply -and $ExpectedPlanSha256 -cne ('D'*64)) -or (!$apply -and $ExpectedPlanSha256)){
    throw 'Only apply may carry the exact first plan digest.'
}
$row=@{sequence=$ExpectedSequence;id=$Id;operation=$Operation;planId=$PlanId;archiveSha256='A'*64;
       receiptsSha256='B'*64;snapshotSha256='C'*64;planSha256='D'*64;archived=128;preserved=128;status='planned';originalClaims=0}
if($apply){$row.status='applied'}
switch($SigningKeyDirectory){
    'missing' {$row.Remove('archiveSha256')}
    'drift' {if($apply){$row.receiptsSha256='E'*64}}
    'partial' {$row.archived=127}
    'array' {$row.planSha256=@('D'*64)}
    'count-text' {$row.archived='128'}
    'claims-text' {$row.originalClaims='0'}
    'sequence-list' {$row.sequence=@($ExpectedSequence)}
    'result-list' {if($apply){$row.preserved=@(128)}}
    'result-type' {if($apply){$row.archiveSha256=@('A'*64)}}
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
$stopBeforeApply=@('missing','partial','array','reject','unplanned','count-text','claims-text','sequence-list')
foreach($case in ($stopBeforeApply+@('Requests','Packages','drift','mismatch','timeout','legacy','result-list','result-type'))){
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
    if($case -notin $stopBeforeApply){$expected+=',Apply'+$archive}
    if(!$rejected -or ((Get-Content -LiteralPath (Join-Path $dest 'staged.txt')) -join ',') -cne $expected){
        throw "Unexpected re-dispatch for $case."
    }
}
# Load only the sender's plan check. The sender itself would access the paired machine.
$errors=$null
$tokens=$null
$source=Join-Path $ToolRoot 'Invoke-ArchiveCapacityMaintenance.ps1'
$ast=[Management.Automation.Language.Parser]::ParseFile($source,[ref]$tokens,[ref]$errors)
if($errors){throw $errors[0].Message}
$check=$ast.Find({
    param($node)
    $node -is [Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -ceq 'Get-ArchiveApplyPlanHash'
},$false)
if(!$check){throw 'Missing sender plan validation.'}
. ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $ToolRoot 'templates/updater/Update.Common.ps1.in'))))
. ([scriptblock]::Create($check.Extent.Text))
$pin='A'*64
$id=[guid]::NewGuid().ToString()
$proof=[pscustomobject]@{id=$id;operation='Plan';sequence=8;status='planned';planSha256=$pin;expiresUtc=[DateTime]::UtcNow.AddMinutes(2)}
if((Get-ArchiveApplyPlanHash $proof 'ApplyArchiveCapacity' $id 8 '') -cne $pin){throw 'Legacy full-inbox plan refused.'}
foreach($archive in 'Requests','Packages'){
    $proof.operation='Plan'+$archive
    $apply='Apply'+$archive
    if((Get-ArchiveApplyPlanHash $proof $apply $id 8 $pin) -cne $pin){throw 'Matching plan refused.'}
    foreach($changed in '',('B'*64),('A'*63)){
        $refused=$false
        try{$null=Get-ArchiveApplyPlanHash $proof $apply $id 8 $changed}catch{$refused=$true}
        if(!$refused){throw 'A missing or changed plan pin was accepted.'}
    }
}
'Archive rotation controller and reviewed plan binding passed without SSH or signing keys.'
