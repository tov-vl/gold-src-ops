#requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory)][ValidateSet('Plan','ApplyArchiveCapacity','PlanPackages','ApplyPackages','PlanRequests','ApplyRequests','Result')][string]$Operation,
    [string]$Id,
    [string]$PlanId,
    [string]$SigningKeyDirectory,
    [string]$ReceiptDirectory,
    [ValidateRange(0,2147483647)][int]$ExpectedSequence,
    [string]$ExpectedPlanSha256
)
$ErrorActionPreference='Stop'
. ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'templates/updater/Update.Common.ps1.in'))))
. ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $PSScriptRoot 'templates/updater/Update.Engine.ps1.in'))))
Import-Module (Join-Path $PSScriptRoot 'Lab.Tooling.psm1') -Force

function Get-ArchiveApplyPlanHash($Plan,[string]$Operation,[string]$PlanId,[int]$Sequence,[string]$ExpectedHash) {
    $legacy=$Operation -ceq 'ApplyArchiveCapacity'
    $expected=if($legacy){'Plan'}else{$Operation.Replace('Apply','Plan')}
    if($Plan.id -isnot [string] -or $Plan.id -cne $PlanId -or
       $Plan.operation -isnot [string] -or $Plan.operation -cne $expected -or
       $Plan.status -isnot [string] -or $Plan.status -cne 'planned' -or
       !(Test-UpdateInteger $Plan.sequence) -or $Plan.sequence -ne $Sequence -or
       (Get-UpdateUtc $Plan.expiresUtc) -le [DateTime]::UtcNow -or
       $Plan.planSha256 -isnot [string] -or $Plan.planSha256 -cnotmatch '\A[0-9A-F]{64}\z'){
        throw 'A fresh verified Plan receipt is required.'
    }
    if((!$legacy -or $ExpectedHash) -and $Plan.planSha256 -cne $ExpectedHash){
        throw 'The reviewed plan hash is missing or changed. Reconcile before signing.'
    }
    return $Plan.planSha256
}

$private=Join-Path $env:USERPROFILE '.ssh\gso-client-lab'
$pairing=Read-UpdateJson $private (Join-Path $private 'pairing.json')
Assert-UpdateId $pairing.sessionId
if($pairing.targetName -cnotmatch '\A[A-Z][A-Z0-9-]{1,62}[A-Z0-9]\z' -or
   $pairing.user -cne 'gso-lab-link' -or $pairing.port -ne 2222 -or $pairing.sourceAddress -ceq $pairing.targetAddress){
    throw 'Existing client-lab pairing required.'
}
foreach($address in @($pairing.sourceAddress,$pairing.targetAddress)){
    Assert-LabPrivateIPv4 $address
}
function Invoke-ArchiveMaintenanceSsh([string]$Command,[byte[]]$Bytes) {
    $start=[Diagnostics.ProcessStartInfo]::new('C:\Windows\System32\OpenSSH\ssh.exe')
    $start.UseShellExecute=$false
    $start.CreateNoWindow=$true
    $start.RedirectStandardOutput=$true
    $start.RedirectStandardError=$true
    $start.RedirectStandardInput=$true
    $start.StandardInputEncoding=[Text.UTF8Encoding]::new($false)
    foreach($argument in @('-F',(Join-Path $private 'ssh_config'),'-T','-b',$pairing.sourceAddress,'-p','2222',
        '-i',(Join-Path $private 'id_ed25519'),'-o','BatchMode=yes','-o','IdentitiesOnly=yes','-o','IdentityAgent=none',
        '-o','StrictHostKeyChecking=yes','-o',('UserKnownHostsFile='+(Join-Path $private 'known_hosts')),
        '-o',('GlobalKnownHostsFile='+(Join-Path $private 'ssh_config')),'-o','ClearAllForwardings=yes',
        '-o','ConnectTimeout=5','-o','ConnectionAttempts=1','-o','ServerAliveInterval=5','-o','ServerAliveCountMax=2',
        ($pairing.user+'@'+$pairing.targetAddress),$Command)){
        $start.ArgumentList.Add($argument)
    }
    $process=[Diagnostics.Process]::Start($start)
    try{
        $output=$process.StandardOutput.ReadToEndAsync()
        $null=$process.StandardError.ReadToEndAsync()
        if($Bytes){
            $write=$process.StandardInput.WriteAsync([Text.Encoding]::ASCII.GetString($Bytes))
            if(-not $write.Wait(15000)){throw 'Upload timed out. Reconcile by ID.'}
        }
        $process.StandardInput.Close()
        if(-not $process.WaitForExit(20000)){throw 'SSH timed out. Reconcile by ID.'}
        $response=$output.GetAwaiter().GetResult()
        if($process.ExitCode -ne 0 -or $response.Length -gt 65536){
            throw 'SSH operation rejected or its outcome is unavailable. Reconcile by ID.'
        }
        return ($response|ConvertFrom-Json)
    }finally{
        if(-not $process.HasExited){$process.Kill($true)}
        $process.Dispose()
    }
}

if($Operation -ceq 'Result'){
    Assert-UpdateId $Id
    $result=Invoke-ArchiveMaintenanceSsh ('update-maintenance-status '+$Id)
    if($result.id -cne $Id){throw 'Receipt identity differs.'}
    $result|ConvertTo-Json -Depth 8
    return
}
Assert-UpdateId $Id
if(-not $SigningKeyDirectory -or -not $ReceiptDirectory){throw 'Signing key and local receipt directory required.'}
$receiptRoot=Assert-LabOutputPath $ReceiptDirectory
$state=Invoke-ArchiveMaintenanceSsh 'update-status'
if($PSBoundParameters.ContainsKey('ExpectedSequence') -and $state.sequence -ne $ExpectedSequence){throw 'Unexpected runner sequence.'}
if(-not $state.PSObject.Properties['archiveMaintenanceProtocol'] -or $state.archiveMaintenanceProtocol -cne 'signed-archive-v1' -or
   -not $state.enabled -or $state.blocked -or -not $state.cryptoVerifierReady){throw 'Archive maintenance is unavailable.'}
if($Operation -cnotin @('Plan','ApplyArchiveCapacity') -and
   (-not $state.PSObject.Properties['archiveRotation'] -or $state.archiveRotation -cne 'signed-rotation-v1' -or
    (Get-UpdateUtc $state.utc) -lt [DateTime]::UtcNow.AddSeconds(-120) -or (Get-UpdateUtc $state.utc) -gt [DateTime]::UtcNow.AddSeconds(10))){
    throw 'Signed rotation is unavailable.'
}
$planHash=$null
if($Operation -cin @('ApplyArchiveCapacity','ApplyPackages','ApplyRequests')){
    Assert-UpdateId $PlanId
    $plan=Invoke-ArchiveMaintenanceSsh ('update-maintenance-status '+$PlanId)
    $planHash=Get-ArchiveApplyPlanHash $plan $Operation $PlanId $state.sequence $ExpectedPlanSha256
}elseif($PlanId -or $ExpectedPlanSha256){
    throw 'Plan does not take a previous request ID.'
}
$public=[Text.Encoding]::UTF8.GetString((Read-UpdateBytes $SigningKeyDirectory (Join-Path $SigningKeyDirectory 'public-key.xml') 8192))
$encrypted=Read-UpdateBytes $SigningKeyDirectory (Join-Path $SigningKeyDirectory 'signing-key.dpapi') 16384
$now=[DateTime]::UtcNow
$manifest=@{schema=1;purpose='gso-archive-maintenance-v1';id=$Id;target=$pairing.targetName;sessionId=$pairing.sessionId;
    sequence=$state.sequence;operation=$Operation;createdUtc=$now.ToString('o');expiresUtc=$now.AddMinutes(15).ToString('o');
    planId=$null;planSha256=$planHash}
if($PlanId){$manifest.planId=$PlanId}
$manifestBytes=[Text.Encoding]::UTF8.GetBytes(($manifest|ConvertTo-Json -Compress))
Add-Type -AssemblyName System.Security
$keyBytes=$null
$rsa=New-UpdateVerifier
try{
    $keyBytes=[Security.Cryptography.ProtectedData]::Unprotect($encrypted,$null,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    $rsa.ImportCspBlob($keyBytes)
    if($rsa.ToXmlString($false) -cne $public){throw 'Signing key pin differs.'}
    $signature=$rsa.SignData($manifestBytes,'SHA256')
}finally{
    if($keyBytes){[Array]::Clear($keyBytes,0,$keyBytes.Length)}
    $rsa.Dispose()
}
$frame=@{schema=1;manifestBase64=[Convert]::ToBase64String($manifestBytes);signatureBase64=[Convert]::ToBase64String($signature)}
$bytes=[Text.Encoding]::ASCII.GetBytes(($frame|ConvertTo-Json -Compress))
$config=[pscustomobject]@{target=$pairing.targetName;sessionId=$pairing.sessionId;publicKeyXml=$public}
$null=Test-ArchiveMaintenanceEnvelope $bytes $config $state
$sha=Get-UpdateHash $bytes
$null=New-Item -ItemType Directory -Path $receiptRoot -Force
$claim=Join-Path $receiptRoot ($Id+'.claim.json')
$record=@{id=$Id;operation=$Operation;planId=$PlanId;sha256=$sha;utc=$now.ToString('o')}
if($Operation -cin @('ApplyPackages','ApplyRequests')){$record.planSha256=$planHash}
Write-ArchiveMaintenanceRecord $claim $record
$response=Invoke-ArchiveMaintenanceSsh ('update-maintenance-stage '+$Id+' '+$bytes.Length) $bytes
if($response.id -cne $Id -or $response.status -cne 'staged' -or $response.sha256 -cne $sha){throw 'Stage receipt differs. Reconcile by ID.'}
Write-ArchiveMaintenanceRecord (Join-Path $receiptRoot ($Id+'.staged.json')) $response
$response|ConvertTo-Json
