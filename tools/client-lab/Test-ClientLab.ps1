#Requires -Version 7.0
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$OutputDirectory,
    [string]$TimingReportPath
)
$ErrorActionPreference = 'Stop'

function Invoke-TimedLabCheck {
    param([string]$Scenario, [string]$Runtime, [scriptblock]$Command)
    if (!$TimingReportPath) {
        & $Command
        return
    }

    $timer = [Diagnostics.Stopwatch]::StartNew()
    $passed = $false
    try {
        & $Command
        $passed = $true
    }
    finally {
        $timing = @{
            scenario = $Scenario
            runtime = $Runtime
            elapsedMs = $timer.ElapsedMilliseconds
            passed = $passed
        } | ConvertTo-Json -Compress
        Add-Content -LiteralPath $TimingReportPath -Value $timing -Encoding utf8
    }
}

Import-Module (Join-Path $PSScriptRoot 'Lab.Tooling.psm1') -Force
$output = Assert-LabOutputPath $OutputDirectory
Invoke-TimedLabCheck 'New-LabBundle.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'New-LabBundle.ps1') -ProfilePath (Join-Path $PSScriptRoot 'examples/profile.example.json') -OutputDirectory $output | Out-Host
}
New-Item -ItemType Directory -Path (Join-Path $output 'checks') | Out-Null
Invoke-TimedLabCheck 'Parse generated PowerShell' 'pwsh' {
    foreach ($file in @(Get-ChildItem -LiteralPath (Join-Path $output 'kit') -Recurse -Filter '*.ps1')) {
        $tokens = $null; $errors = $null
        [void][Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$tokens, [ref]$errors)
        if ($errors.Count) { throw ('Generated PowerShell parser failure: ' + $file.Name) }
    }
}
Invoke-TimedLabCheck 'Test-ProfileAndArchive.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-ProfileAndArchive.ps1') -Workspace $output -ToolRoot $PSScriptRoot
}
Invoke-TimedLabCheck 'Test-Campaign.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-Campaign.ps1') -Workspace $output -ToolRoot $PSScriptRoot
}
Invoke-TimedLabCheck 'Test-CampaignRuntime.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-CampaignRuntime.ps1') -Workspace $output -ToolRoot $PSScriptRoot
}
Invoke-TimedLabCheck 'Test-LanRejoinController.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-LanRejoinController.ps1') -Workspace $output -ToolRoot $PSScriptRoot
}
Invoke-TimedLabCheck 'Test-SteamRejoinController.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-SteamRejoinController.ps1') -Workspace $output
}
Invoke-TimedLabCheck 'Test-RendererReview.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-RendererReview.ps1') -Workspace $output -ToolRoot $PSScriptRoot
}
Invoke-TimedLabCheck 'Test-FirstSpawnRunner.ps1' 'pwsh' {
    & (Join-Path $PSScriptRoot 'tests/Test-FirstSpawnRunner.ps1') -Workspace $output -ToolRoot $PSScriptRoot
}
$tests = @('Test-SessionBootstrap.ps1','Test-SessionPolicy.ps1','Test-Protocol.ps1','Test-Autonomous.ps1','Test-Guns.ps1','Test-GunsReadiness.ps1','Test-ReadinessFrames.ps1','Test-GunsBaseline.ps1','Test-LanRejoinRunner.ps1','Test-MapCycle.ps1','Test-Workflow.ps1','Test-WorkerCleanup.ps1','Test-ShellLaunch.ps1','Test-DesktopShow.ps1','Test-Renderer.ps1','Test-RendererRecovery.ps1','Test-FocusProjection.ps1','Test-QueueInventory.ps1','Test-Updater.ps1','Test-EngineRelease.ps1','Test-Recovery.ps1')
foreach ($name in $tests) {
    Invoke-TimedLabCheck $name 'pwsh' { & (Join-Path $PSScriptRoot ('tests/' + $name)) -Workspace $output }
}
if (-not $IsWindows) { throw 'Windows PowerShell and native policy checks require a Windows verification host.' }
$legacy = Join-Path $env:WINDIR 'System32/WindowsPowerShell/v1.0/powershell.exe'
foreach ($name in ($tests + @('Test-NativeCompilation.ps1'))) {
    Invoke-TimedLabCheck $name 'Windows PowerShell 5.1' {
        & $legacy -NoLogo -NoProfile -NonInteractive -File (Join-Path $PSScriptRoot ('tests/' + $name)) -Workspace $output
        if ($LASTEXITCODE -ne 0) { throw ('Windows PowerShell check failed: ' + $name) }
    }
}
$desktop = Join-Path ${env:ProgramFiles} ('dotnet/shared/Microsoft.WindowsDesktop.App/' + [Environment]::Version.ToString())
$modernCompilation = Test-Path -LiteralPath $desktop
if ($modernCompilation) {
    Invoke-TimedLabCheck 'Test-NativeCompilation.ps1' 'pwsh' {
        & (Join-Path $PSScriptRoot 'tests/Test-NativeCompilation.ps1') -Workspace $output
    }
}
else { Write-Host 'Optional PowerShell 7 native compilation skipped: matching Windows Desktop runtime absent; target PowerShell 5.1 compilation remains mandatory.' }
Invoke-TimedLabCheck 'Native policy harness' 'dotnet' {
    & dotnet run --project (Join-Path $PSScriptRoot 'Native.Checks.csproj') --configuration Release
    if ($LASTEXITCODE -ne 0) { throw 'Native policy harness failed.' }
}
Invoke-TimedLabCheck 'Native source formatting' 'dotnet' {
    & dotnet format whitespace (Join-Path $PSScriptRoot 'Native.Checks.csproj') --verify-no-changes --no-restore --verbosity minimal
    if ($LASTEXITCODE -ne 0) { throw 'Native source formatting differs.' }
}
$summary = @{passed=$true;runtimeChanges=$false;targetNetworkUsed=$false;nativeInputSent=$false;targetNativeCompilation=$true;modernNativeCompilation=$modernCompilation;tests=$tests;controllerTests=@('Test-Campaign.ps1','Test-CampaignRuntime.ps1','Test-LanRejoinController.ps1','Test-SteamRejoinController.ps1','Test-FirstSpawnRunner.ps1');utc=[DateTime]::UtcNow.ToString('o')}
[IO.File]::WriteAllText((Join-Path $output 'checks/summary.json'), ($summary | ConvertTo-Json -Depth 4))
$summary | ConvertTo-Json
