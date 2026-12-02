#Requires -Version 7.0
[CmdletBinding(DefaultParameterSetName='RawFixture')]
param(
    [Parameter(Mandatory)][string]$EvidenceDirectory,
    [Parameter(Mandatory)][string]$JobId,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ReceiptSha256,
    [Parameter(Mandatory,ParameterSetName='RawFixture')][string]$FixtureEvidenceDirectory,
    [Parameter(Mandatory,ParameterSetName='RawFixture')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ServerLogSha256,
    [Parameter(Mandatory,ParameterSetName='RawFixture')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$AmxxErrorsSha256,
    [Parameter(Mandatory,ParameterSetName='Projection')][ValidatePattern('^[0-9a-fA-F]{64}$')][string]$ServerObservationSha256
)

$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
Import-Module (Join-Path $PSScriptRoot 'Lab.RendererReview.psm1') -Force

$clientDirectory=(Resolve-Path -LiteralPath $EvidenceDirectory).ProviderPath
$python=(Get-Command -Name python -CommandType Application | Select-Object -First 1).Source
$verifier=Join-Path $PSScriptRoot 'verify_first_spawn.py'
$options=@($clientDirectory,'--job-id',$JobId,'--receipt-sha256',$ReceiptSha256)
if($PSCmdlet.ParameterSetName -ceq 'RawFixture'){
    $fixtureDirectory=(Resolve-Path -LiteralPath $FixtureEvidenceDirectory).ProviderPath
    $options+=@('--fixture-evidence',$fixtureDirectory,'--server-log-sha256',$ServerLogSha256,
        '--amxx-errors-sha256',$AmxxErrorsSha256)
}else{
    $options+=@('--server-observation-sha256',$ServerObservationSha256)
}
$result=& $python -B $verifier @options
if($LASTEXITCODE -ne 0){throw 'First-spawn frame or server evidence did not verify.'}
$evidence=$result|ConvertFrom-Json -AsHashtable
$review=Get-LabRendererReview (Join-Path $clientDirectory 'result.json') $JobId
$expectedHash=$ReceiptSha256.ToLowerInvariant()
if($evidence.jobId -cne $JobId -or $review.jobId -cne $JobId -or $evidence.receiptSha256 -cne $expectedHash -or
   $review.sourceResultSha256 -cne $expectedHash -or -not $review.rendererIdentified -or
   $review.identity.backend -cne 'OpenGL'){
    throw 'Frame, server and OpenGL evidence must refer to the same pinned client receipt.'
}
$evidence.rendererEvidence=[ordered]@{
    identified=$true
    backend=$review.identity.backend
    sourceResultSha256=$review.sourceResultSha256
    frameSha256=$review.frameSha256
}
$evidence|ConvertTo-Json -Depth 8
