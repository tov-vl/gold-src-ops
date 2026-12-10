#Requires -Version 7.0

<#
.SYNOPSIS
Builds and smoke-tests the production GoldSrcOps container image.

.DESCRIPTION
Creates isolated Docker resources, verifies the runtime image and fail-fast
configuration behavior, applies the image-contained EF Core migration bundle
twice through its production entrypoint, and checks alert-delivery startup, log
safety, API liveness, PostgreSQL-backed readiness, and an encrypted backup and
restore rehearsal. Temporary containers, network, secret files, backup data,
and image tag are removed even when the test fails.

.PARAMETER StartupTimeoutSeconds
How long to wait for PostgreSQL and the API health endpoints.

.PARAMETER KeepImage
Keeps the uniquely tagged API image after cleanup for troubleshooting.

.PARAMETER ImageReference
Pulls and tests an existing production image instead of building one. The
reference must use an immutable sha256 digest.

.PARAMETER BuildCacheDirectory
Uses a local BuildKit cache when building the smoke-test image.

.PARAMETER ExpectedImageSource
Expected org.opencontainers.image.source label for an existing image.

.PARAMETER ExpectedImageRevision
Expected org.opencontainers.image.revision label for an existing image.

.PARAMETER ExpectedImageVersion
Expected org.opencontainers.image.version label for an existing image.
#>

[CmdletBinding()]
param(
    [ValidateRange(10, 300)]
    [int]$StartupTimeoutSeconds = 60,

    [switch]$KeepImage,

    [string]$ImageReference,
    [string]$BuildCacheDirectory,

    [string]$ExpectedImageSource,

    [string]$ExpectedImageRevision,

    [string]$ExpectedImageVersion
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($null -ne (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue)) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../..")).Path
$runId = [Guid]::NewGuid().ToString("N").Substring(0, 12)
$buildImageLocally = [string]::IsNullOrWhiteSpace($ImageReference)
$imageTag = if ($buildImageLocally) { "goldsrcops:smoke-$runId" } else { $ImageReference }
$networkName = "goldsrcops-smoke-$runId"
$postgresContainer = "goldsrcops-smoke-postgres-$runId"
$apiContainer = "goldsrcops-smoke-api-$runId"
$collectorContainer = "goldsrcops-smoke-otel-collector-$runId"
$prometheusContainer = "goldsrcops-smoke-prometheus-$runId"
$grafanaContainer = "goldsrcops-smoke-grafana-$runId"
$failFastContainer = "goldsrcops-smoke-failfast-$runId"
$alertFailFastContainer = "goldsrcops-smoke-alert-failfast-$runId"
$databaseName = "goldsrcops"
$databaseUser = "goldsrcops"
$databasePassword = "goldsrcops-smoke"
$testIssuer = "goldsrcops-container-smoke"
$alertWebhookUrl = "https://alerts.example.invalid/goldsrcops"
$alertAuthorizationMarker = "Bearer goldsrcops-smoke-secret-$runId"
$migrationSecretFile = Join-Path ([IO.Path]::GetTempPath()) "goldsrcops-smoke-$runId-database-connection"
$postgresPasswordFile = Join-Path ([IO.Path]::GetTempPath()) "goldsrcops-smoke-$runId-postgres-password"
$grafanaPasswordFile = Join-Path ([IO.Path]::GetTempPath()) "goldsrcops-smoke-$runId-grafana-password"
$backupSmokeDirectory = Join-Path ([IO.Path]::GetTempPath()) "goldsrcops-smoke-$runId-backup"
$resticRepositoryDirectory = Join-Path $backupSmokeDirectory "repository"
$resticPasswordFile = Join-Path $backupSmokeDirectory "restic-password"
$resticEnvironmentFile = Join-Path $backupSmokeDirectory "restic-environment"
$backupEnvironmentFile = Join-Path $backupSmokeDirectory "deployment.env"
$backupEvidenceFile = Join-Path $backupSmokeDirectory "backup-evidence.json"
$backupStatusFile = Join-Path $backupSmokeDirectory "backup-status.json"
$retentionPreviewFile = Join-Path $backupSmokeDirectory "retention-preview.json"
$restoreEvidenceFile = Join-Path $backupSmokeDirectory "restore-evidence.json"
$imageBuilt = $false
$succeeded = $false

if (-not $buildImageLocally -and
    $ImageReference -notmatch '\A[^@\s]+@sha256:[0-9a-f]{64}\z') {
    throw "ImageReference must use an immutable sha256 digest."
}

$buildCommand = @("build")
if (-not [string]::IsNullOrWhiteSpace($BuildCacheDirectory)) {
    if (-not $buildImageLocally) {
        throw "BuildCacheDirectory requires a locally built smoke-test image."
    }

    $cachePath = (Resolve-Path -LiteralPath $BuildCacheDirectory).Path
    if ($cachePath.Contains(",") -or -not (Test-Path -LiteralPath (Join-Path $cachePath "index.json") -PathType Leaf)) {
        throw "BuildCacheDirectory must point to a local BuildKit cache with index.json."
    }

    $buildCommand = @("buildx", "build", "--load", "--platform=linux/amd64", "--cache-from", "type=local,src=$cachePath")
}

function Write-Step {
    param([string]$Name)

    Write-Host ""
    Write-Host "==> $Name"
}

function Set-OwnerOnlyFilePermissions {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    if (-not $IsWindows) {
        [IO.File]::SetUnixFileMode(
            $Path,
            [IO.UnixFileMode]::UserRead)
    }
}

function Set-ContainerReadableFilePermissions {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    if (-not $IsWindows) {
        [IO.File]::SetUnixFileMode(
            $Path,
            [IO.UnixFileMode]::UserRead -bor
            [IO.UnixFileMode]::GroupRead -bor
            [IO.UnixFileMode]::OtherRead)
    }
}

function Get-EnvironmentFileValue {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [string]$Name
    )

    $prefix = "$Name="
    $matches = @([IO.File]::ReadAllLines($Path) | Where-Object {
            $_.StartsWith($prefix, [StringComparison]::Ordinal)
        })
    if ($matches.Count -ne 1) {
        throw "Expected exactly one '$Name' setting in '$Path'."
    }

    $value = $matches[0].Substring($prefix.Length).Trim()
    if ([string]::IsNullOrWhiteSpace($value)) {
        throw "Setting '$Name' in '$Path' is empty."
    }

    return $value
}

function Invoke-External {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command '$FilePath' failed with exit code $LASTEXITCODE."
    }
}

function Invoke-ExternalCapture {
    param(
        [Parameter(Mandatory = $true)]
        [string]$FilePath,

        [Parameter(Mandatory = $true)]
        [string[]]$Arguments
    )

    $output = @(& $FilePath @Arguments 2>&1)
    $exitCode = $LASTEXITCODE
    $outputText = (($output | ForEach-Object { [string]$_ }) -join [Environment]::NewLine).Trim()
    if ($exitCode -ne 0) {
        $details = if ([string]::IsNullOrWhiteSpace($outputText)) { "No output." } else { $outputText }
        throw "Command '$FilePath' failed with exit code $exitCode. $details"
    }

    return $outputText
}

function Wait-ContainerHealthy {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ContainerName,

        [Parameter(Mandatory = $true)]
        [int]$TimeoutSeconds
    )

    $deadline = [DateTimeOffset]::UtcNow.AddSeconds($TimeoutSeconds)

    while ([DateTimeOffset]::UtcNow -lt $deadline) {
        $state = (& docker inspect `
            --format "{{.State.Status}}|{{if .State.Health}}{{.State.Health.Status}}{{end}}" `
            $ContainerName 2>$null) -join ""

        if ($LASTEXITCODE -eq 0) {
            if ($state -eq "running|healthy") {
                return
            }

            if ($state.StartsWith("exited|", [StringComparison]::Ordinal) -or
                $state.StartsWith("dead|", [StringComparison]::Ordinal)) {
                throw "Container '$ContainerName' stopped before becoming healthy."
            }
        }

        Start-Sleep -Seconds 1
    }

    throw "Container '$ContainerName' did not become healthy within $TimeoutSeconds seconds."
}

function Get-PublishedPort {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ContainerName,

        [Parameter(Mandatory = $true)]
        [int]$ContainerPort
    )

    $deadline = [DateTimeOffset]::UtcNow.AddSeconds(10)
    while ([DateTimeOffset]::UtcNow -lt $deadline) {
        $mapping = ((@(& docker port $ContainerName "$ContainerPort/tcp" 2>$null) |
                    ForEach-Object { [string]$_ }) -join [Environment]::NewLine).Trim()
        if ($LASTEXITCODE -eq 0 -and
            $mapping -match '\A127\.0\.0\.1:(?<port>[0-9]+)\s*\z') {
            return [int]$Matches["port"]
        }

        Start-Sleep -Milliseconds 200
    }

    throw "Docker did not publish container port $ContainerPort for '$ContainerName'."
}

function Wait-HttpHealth {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ContainerName,

        [Parameter(Mandatory = $true)]
        [Uri]$Uri,

        [Parameter(Mandatory = $true)]
        [int]$TimeoutSeconds
    )

    $deadline = [DateTimeOffset]::UtcNow.AddSeconds($TimeoutSeconds)
    $lastError = "No response received."

    while ([DateTimeOffset]::UtcNow -lt $deadline) {
        $running = (& docker inspect --format "{{.State.Running}}" $ContainerName 2>$null) -join ""
        if ($LASTEXITCODE -ne 0 -or $running -ne "true") {
            throw "API container '$ContainerName' stopped before $($Uri.AbsolutePath) became healthy."
        }

        try {
            $response = Invoke-WebRequest `
                -UseBasicParsing `
                -Uri $Uri `
                -MaximumRedirection 0 `
                -TimeoutSec 5

            if ($response.StatusCode -eq 200 -and $response.Content.Trim() -eq "Healthy") {
                return
            }

            $lastError = "HTTP $($response.StatusCode) with body '$($response.Content.Trim())'."
        }
        catch {
            $lastError = $_.Exception.Message
        }

        Start-Sleep -Seconds 1
    }

    throw "Health endpoint '$Uri' did not become healthy within $TimeoutSeconds seconds. Last error: $lastError"
}

function Wait-HttpStatus {
    param(
        [Parameter(Mandatory = $true)]
        [string]$ContainerName,

        [Parameter(Mandatory = $true)]
        [Uri]$Uri,

        [Parameter(Mandatory = $true)]
        [int]$TimeoutSeconds
    )

    $deadline = [DateTimeOffset]::UtcNow.AddSeconds($TimeoutSeconds)
    $lastError = "No response received."

    while ([DateTimeOffset]::UtcNow -lt $deadline) {
        $running = (& docker inspect --format "{{.State.Running}}" $ContainerName 2>$null) -join ""
        if ($LASTEXITCODE -ne 0 -or $running -ne "true") {
            throw "Container '$ContainerName' stopped before $($Uri.AbsolutePath) became available."
        }

        try {
            $response = Invoke-WebRequest `
                -UseBasicParsing `
                -Uri $Uri `
                -MaximumRedirection 0 `
                -TimeoutSec 5
            if ($response.StatusCode -eq 200) {
                return
            }

            $lastError = "HTTP $($response.StatusCode)."
        }
        catch {
            $lastError = $_.Exception.Message
        }

        Start-Sleep -Seconds 1
    }

    throw "Endpoint '$Uri' did not return HTTP 200 within $TimeoutSeconds seconds. Last error: $lastError"
}

function Wait-PrometheusQuery {
    param(
        [Parameter(Mandatory = $true)]
        [Uri]$BaseUri,

        [Parameter(Mandatory = $true)]
        [string]$Query,

        [Parameter(Mandatory = $true)]
        [int]$TimeoutSeconds
    )

    $encodedQuery = [Uri]::EscapeDataString($Query)
    $uri = [Uri]::new($BaseUri, "/api/v1/query?query=$encodedQuery")
    $deadline = [DateTimeOffset]::UtcNow.AddSeconds($TimeoutSeconds)
    $lastError = "No successful query response received."

    while ([DateTimeOffset]::UtcNow -lt $deadline) {
        try {
            $response = Invoke-RestMethod -Uri $uri -TimeoutSec 5
            if ($response.status -eq "success" -and @($response.data.result).Count -gt 0) {
                return
            }

            $lastError = "Query succeeded without a matching time series."
        }
        catch {
            $lastError = $_.Exception.Message
        }

        Start-Sleep -Seconds 1
    }

    throw "Prometheus query '$Query' returned no series within $TimeoutSeconds seconds. Last error: $lastError"
}

function Wait-GrafanaProvisioning {
    param(
        [Parameter(Mandatory = $true)]
        [Uri]$BaseUri,

        [Parameter(Mandatory = $true)]
        [string]$Password,

        [Parameter(Mandatory = $true)]
        [int]$TimeoutSeconds
    )

    $credentialBytes = [Text.Encoding]::UTF8.GetBytes("admin:$Password")
    $headers = @{ Authorization = "Basic $([Convert]::ToBase64String($credentialBytes))" }
    $datasourceUri = [Uri]::new($BaseUri, "/api/datasources/uid/goldsrcops-prometheus")
    $dashboardUri = [Uri]::new($BaseUri, "/api/dashboards/uid/goldsrcops-operations")
    $deadline = [DateTimeOffset]::UtcNow.AddSeconds($TimeoutSeconds)
    $lastError = "Provisioned resources were not returned."

    while ([DateTimeOffset]::UtcNow -lt $deadline) {
        try {
            $datasource = Invoke-RestMethod -Uri $datasourceUri -Headers $headers -TimeoutSec 5
            $dashboard = Invoke-RestMethod -Uri $dashboardUri -Headers $headers -TimeoutSec 5
            if ($datasource.uid -eq "goldsrcops-prometheus" -and
                $datasource.url -eq "http://prometheus:9090" -and
                $dashboard.dashboard.uid -eq "goldsrcops-operations") {
                return
            }

            $lastError = "Grafana returned unexpected datasource or dashboard metadata."
        }
        catch {
            $lastError = $_.Exception.Message
        }

        Start-Sleep -Seconds 1
    }

    throw "Grafana provisioning did not become ready within $TimeoutSeconds seconds. Last error: $lastError"
}

function Invoke-MigrationBundle {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Image,

        [Parameter(Mandatory = $true)]
        [string]$Network,

        [Parameter(Mandatory = $true)]
        [string]$ConnectionFile
    )

    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--rm",
        "--network",
        $Network,
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--env",
        "ASPNETCORE_ENVIRONMENT=Production",
        "--env",
        "DOTNET_BUNDLE_EXTRACT_BASE_DIR=/tmp/.net",
        "--mount",
        "type=bind,source=$ConnectionFile,target=/run/secrets/database-connection,readonly",
        "--entrypoint",
        "/bin/sh",
        $Image,
        "/app/api-entrypoint.sh",
        "migrate",
        "--no-color",
        "--prefix-output")
}

function Remove-ContainerIfPresent {
    param([string]$ContainerName)

    & docker container inspect $ContainerName *> $null
    if ($LASTEXITCODE -ne 0) {
        return
    }

    & docker container rm --force $ContainerName *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Could not remove container '$ContainerName'."
    }
}

function Remove-NetworkIfPresent {
    param([string]$Name)

    & docker network inspect $Name *> $null
    if ($LASTEXITCODE -ne 0) {
        return
    }

    & docker network rm $Name *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Could not remove network '$Name'."
    }
}

function Remove-ImageIfPresent {
    param([string]$Tag)

    & docker image inspect $Tag *> $null
    if ($LASTEXITCODE -ne 0) {
        return
    }

    & docker image rm --force $Tag *> $null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Could not remove image '$Tag'."
    }
}

Push-Location -LiteralPath $repoRoot
try {
    Write-Step "Check Docker"
    $dockerVersion = Invoke-ExternalCapture -FilePath "docker" -Arguments @(
        "info",
        "--format",
        "{{.ServerVersion}}")
    Write-Host "Docker server: $dockerVersion"

    $deploymentEnvironmentPath = Join-Path $repoRoot "ops/production/deployment.env.example"
    $collectorImage = Get-EnvironmentFileValue `
        -Path $deploymentEnvironmentPath `
        -Name "GOLDSRCOPS_OTEL_COLLECTOR_IMAGE"
    $prometheusImage = Get-EnvironmentFileValue `
        -Path $deploymentEnvironmentPath `
        -Name "GOLDSRCOPS_PROMETHEUS_IMAGE"
    $grafanaImage = Get-EnvironmentFileValue `
        -Path $deploymentEnvironmentPath `
        -Name "GOLDSRCOPS_GRAFANA_IMAGE"

    if ($buildImageLocally) {
        Write-Step "Build production image"
        $localImageSource = "https://github.com/tov-vl/gold-src-ops"
        $localImageRevision = Invoke-ExternalCapture -FilePath "git" -Arguments @(
            "rev-parse",
            "HEAD")
        $localImageVersion = "smoke-$runId"

        $imageBuildTimer = [Diagnostics.Stopwatch]::StartNew()
        Invoke-External -FilePath "docker" -Arguments ($buildCommand + @(
            "--progress=plain",
            "--label",
            "org.opencontainers.image.source=$localImageSource",
            "--label",
            "org.opencontainers.image.revision=$localImageRevision",
            "--label",
            "org.opencontainers.image.version=$localImageVersion",
            "--label",
            "org.opencontainers.image.licenses=MIT",
            "--tag",
            $imageTag,
            $repoRoot))
        Write-Host "API_SMOKE_IMAGE_BUILD_MS=$($imageBuildTimer.ElapsedMilliseconds)"
        $imageBuilt = $true
        $ExpectedImageSource = $localImageSource
        $ExpectedImageRevision = $localImageRevision
        $ExpectedImageVersion = $localImageVersion
    }
    else {
        Write-Step "Pull production image by digest"
        Invoke-External -FilePath "docker" -Arguments @(
            "pull",
            $imageTag)

        $repoDigestsJson = Invoke-ExternalCapture -FilePath "docker" -Arguments @(
            "image",
            "inspect",
            "--format",
            "{{json .RepoDigests}}",
            $imageTag)
        $repoDigests = @($repoDigestsJson | ConvertFrom-Json)
        $expectedDigest = ($ImageReference -split "@", 2)[1]
        $matchingDigest = $repoDigests | Where-Object {
            $_.EndsWith("@$expectedDigest", [StringComparison]::Ordinal)
        }

        if ($null -eq $matchingDigest) {
            throw "Docker did not retain the requested image digest after pull."
        }
    }

    Write-Step "Verify runtime image"
    $runtimeUser = Invoke-ExternalCapture -FilePath "docker" -Arguments @(
        "image",
        "inspect",
        "--format",
        "{{.Config.User}}",
        $imageTag)

    if ([string]::IsNullOrWhiteSpace($runtimeUser) -or $runtimeUser -in @("0", "root")) {
        throw "Runtime image must configure a non-root user."
    }

    $labelsJson = Invoke-ExternalCapture -FilePath "docker" -Arguments @(
        "image",
        "inspect",
        "--format",
        "{{json .Config.Labels}}",
        $imageTag)
    $labels = $labelsJson | ConvertFrom-Json -AsHashtable

    if ($null -eq $labels) {
        throw "Runtime image does not contain OCI labels."
    }

    $requiredLabels = @(
        "org.opencontainers.image.source",
        "org.opencontainers.image.revision",
        "org.opencontainers.image.version",
        "org.opencontainers.image.licenses")

    foreach ($labelName in $requiredLabels) {
        if (-not $labels.ContainsKey($labelName) -or
            [string]::IsNullOrWhiteSpace([string]$labels[$labelName])) {
            throw "Runtime image is missing required OCI label '$labelName'."
        }
    }

    $sourceUri = $null
    if (-not [Uri]::TryCreate(
        [string]$labels["org.opencontainers.image.source"],
        [UriKind]::Absolute,
        [ref]$sourceUri) -or
        $sourceUri.Scheme -ne [Uri]::UriSchemeHttps) {
        throw "OCI source label must be an absolute HTTPS URL."
    }

    if ([string]$labels["org.opencontainers.image.revision"] -notmatch '\A[0-9a-f]{40}\z') {
        throw "OCI revision label must contain a full Git commit SHA."
    }

    if ([string]$labels["org.opencontainers.image.licenses"] -ne "MIT") {
        throw "OCI license label must be 'MIT'."
    }

    $expectedLabels = @{
        "org.opencontainers.image.source" = $ExpectedImageSource
        "org.opencontainers.image.revision" = $ExpectedImageRevision
        "org.opencontainers.image.version" = $ExpectedImageVersion
    }

    foreach ($entry in $expectedLabels.GetEnumerator()) {
        if (-not [string]::IsNullOrWhiteSpace([string]$entry.Value) -and
            [string]$labels[$entry.Key] -cne [string]$entry.Value) {
            throw "OCI label '$($entry.Key)' does not match the expected value."
        }
    }

    $runtimeCheck = 'test "$(id -u)" -ne 0 && ' +
        'test ! -d /usr/share/dotnet/sdk && ' +
        'test -f /app/appsettings.json && ' +
        'test ! -e /app/appsettings.Development.json && ' +
        'test ! -e /app/appsettings.Local.json && ' +
        'test ! -e /app/.env && ' +
        'test ! -e /app/.git && ' +
        'test ! -e /.git'
    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--rm",
        "--read-only",
        "--network",
        "none",
        "--entrypoint",
        "/bin/sh",
        $imageTag,
        "-c",
        $runtimeCheck)
    Write-Host "Runtime user: $runtimeUser; OCI metadata is valid; SDK, repository metadata, and local configuration are absent."

    Write-Step "Verify missing-configuration fail-fast"
    $failFastOutput = @(& docker run `
        --rm `
        --name $failFastContainer `
        --read-only `
        --network none `
        $imageTag 2>&1)
    $failFastExitCode = $LASTEXITCODE
    $failFastText = ($failFastOutput | ForEach-Object { [string]$_ }) -join [Environment]::NewLine

    if ($failFastExitCode -eq 0) {
        throw "API container unexpectedly started without its required connection string."
    }

    if (-not $failFastText.Contains(
        "Connection string 'GoldSrcOps' is not configured.",
        [StringComparison]::Ordinal)) {
        throw "API container failed for an unexpected reason when required configuration was omitted."
    }

    Write-Host "Missing connection string produced the expected non-zero exit."

    Write-Step "Verify Production webhook HTTPS validation"
    $alertFailFastOutput = @(& docker run `
        --rm `
        --name $alertFailFastContainer `
        --read-only `
        --network none `
        --env "ASPNETCORE_ENVIRONMENT=Production" `
        --env "ConnectionStrings__GoldSrcOps=Host=localhost;Database=$databaseName;Username=$databaseUser;Password=$databasePassword" `
        --env "Authentication__Schemes__Bearer__ValidIssuer=$testIssuer" `
        --env "Authentication__Schemes__Bearer__ValidAudiences__0=$testIssuer" `
        --env "Polling__Enabled=false" `
        --env "CommandDispatcher__Enabled=false" `
        --env "SnapshotRetention__Enabled=false" `
        --env "AlertDelivery__Enabled=true" `
        --env "AlertDelivery__WebhookUrl=http://alerts.example.invalid/goldsrcops" `
        $imageTag 2>&1)
    $alertFailFastExitCode = $LASTEXITCODE
    $alertFailFastText =
        ($alertFailFastOutput | ForEach-Object { [string]$_ }) -join [Environment]::NewLine

    if ($alertFailFastExitCode -eq 0) {
        throw "API container unexpectedly accepted an HTTP webhook in Production."
    }

    if (-not $alertFailFastText.Contains(
        "Configuration value 'AlertDelivery:WebhookUrl' must be an absolute HTTPS URL without user information.",
        [StringComparison]::Ordinal)) {
        throw "API container failed for an unexpected reason when an HTTP webhook was configured in Production."
    }

    Write-Host "Production rejected the HTTP webhook with the expected non-zero exit."

    Write-Step "Pull observability images by digest"
    foreach ($observabilityImage in @($collectorImage, $prometheusImage, $grafanaImage)) {
        if ($observabilityImage -notmatch '\A[^@\s]+@sha256:[0-9a-f]{64}\z') {
            throw "Observability smoke images must use immutable sha256 references."
        }

        Invoke-External -FilePath "docker" -Arguments @("pull", $observabilityImage)
        $imageUser = Invoke-ExternalCapture -FilePath "docker" -Arguments @(
            "image",
            "inspect",
            "--format",
            "{{.Config.User}}",
            $observabilityImage)
        if ([string]::IsNullOrWhiteSpace($imageUser) -or
            $imageUser -match '\A(?:root|0)(?::|\z)') {
            throw "Observability smoke images must configure a non-root runtime user."
        }
    }

    Write-Step "Start private observability stack"
    $collectorConfigPath = Join-Path $repoRoot "ops/production/observability/otel-collector.yml"
    $prometheusConfigPath = Join-Path $repoRoot "ops/production/observability/prometheus.yml"
    $prometheusRulesPath = Join-Path $repoRoot "ops/production/observability/rules"
    $grafanaDatasourceProvisioningPath = Join-Path $repoRoot "ops/production/observability/grafana/provisioning/datasources"
    $grafanaDashboardProvisioningPath = Join-Path $repoRoot "ops/production/observability/grafana/provisioning/dashboards"
    $grafanaDashboardsPath = Join-Path $repoRoot "ops/production/observability/grafana/dashboards"
    $grafanaPassword = "goldsrcops-smoke-grafana-$runId"

    [IO.File]::WriteAllText(
        $postgresPasswordFile,
        $databasePassword,
        [System.Text.UTF8Encoding]::new($false))
    [IO.File]::WriteAllText(
        $grafanaPasswordFile,
        $grafanaPassword,
        [System.Text.UTF8Encoding]::new($false))
    Set-ContainerReadableFilePermissions -Path $grafanaPasswordFile

    Invoke-External -FilePath "docker" -Arguments @("network", "create", $networkName)
    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--detach",
        "--name",
        $collectorContainer,
        "--network",
        $networkName,
        "--network-alias",
        "otel-collector",
        "--publish",
        "127.0.0.1::13133",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--mount",
        "type=bind,source=$collectorConfigPath,target=/etc/otelcol-contrib/config.yaml,readonly",
        $collectorImage,
        "--config=/etc/otelcol-contrib/config.yaml")
    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--detach",
        "--name",
        $prometheusContainer,
        "--network",
        $networkName,
        "--network-alias",
        "prometheus",
        "--publish",
        "127.0.0.1::9090",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--tmpfs",
        "/prometheus:rw,noexec,nosuid,uid=65534,gid=65534,mode=0700,size=128m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--mount",
        "type=bind,source=$prometheusConfigPath,target=/etc/prometheus/prometheus.yml,readonly",
        "--mount",
        "type=bind,source=$prometheusRulesPath,target=/etc/prometheus/rules,readonly",
        $prometheusImage,
        "--config.file=/etc/prometheus/prometheus.yml",
        "--storage.tsdb.path=/prometheus",
        "--storage.tsdb.retention.time=1h",
        "--storage.tsdb.retention.size=64MB")
    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--detach",
        "--name",
        $grafanaContainer,
        "--network",
        $networkName,
        "--publish",
        "127.0.0.1::3000",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=32m",
        "--tmpfs",
        "/var/lib/grafana:rw,noexec,nosuid,size=128m",
        "--tmpfs",
        "/var/log/grafana:rw,noexec,nosuid,size=16m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--env",
        "GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES=false",
        "--env",
        "GF_ANALYTICS_CHECK_FOR_UPDATES=false",
        "--env",
        "GF_ANALYTICS_REPORTING_ENABLED=false",
        "--env",
        "GF_AUTH_ANONYMOUS_ENABLED=false",
        "--env",
        "GF_PLUGINS_PREINSTALL_DISABLED=true",
        "--env",
        "GF_SECURITY_ADMIN_PASSWORD__FILE=/run/secrets/grafana-admin-password",
        "--env",
        "GF_SECURITY_ADMIN_USER=admin",
        "--env",
        "GF_SECURITY_DISABLE_GRAVATAR=true",
        "--env",
        "GF_USERS_ALLOW_SIGN_UP=false",
        "--mount",
        "type=bind,source=$grafanaPasswordFile,target=/run/secrets/grafana-admin-password,readonly",
        "--mount",
        "type=bind,source=$grafanaDatasourceProvisioningPath,target=/etc/grafana/provisioning/datasources,readonly",
        "--mount",
        "type=bind,source=$grafanaDashboardProvisioningPath,target=/etc/grafana/provisioning/dashboards,readonly",
        "--mount",
        "type=bind,source=$grafanaDashboardsPath,target=/etc/grafana/dashboards,readonly",
        $grafanaImage)

    $collectorHostPort = Get-PublishedPort `
        -ContainerName $collectorContainer `
        -ContainerPort 13133
    $prometheusHostPort = Get-PublishedPort `
        -ContainerName $prometheusContainer `
        -ContainerPort 9090
    $grafanaHostPort = Get-PublishedPort `
        -ContainerName $grafanaContainer `
        -ContainerPort 3000
    $collectorHealthUri = [Uri]"http://127.0.0.1:$collectorHostPort/"
    $prometheusBaseUri = [Uri]"http://127.0.0.1:$prometheusHostPort"
    $prometheusReadyUri = [Uri]::new($prometheusBaseUri, "/-/ready")
    $grafanaBaseUri = [Uri]"http://127.0.0.1:$grafanaHostPort"
    $grafanaHealthUri = [Uri]::new($grafanaBaseUri, "/api/health")

    Wait-HttpStatus `
        -ContainerName $collectorContainer `
        -Uri $collectorHealthUri `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-HttpStatus `
        -ContainerName $prometheusContainer `
        -Uri $prometheusReadyUri `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-HttpStatus `
        -ContainerName $grafanaContainer `
        -Uri $grafanaHealthUri `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-GrafanaProvisioning `
        -BaseUri $grafanaBaseUri `
        -Password $grafanaPassword `
        -TimeoutSeconds $StartupTimeoutSeconds
    Write-Host "Collector, Prometheus, and provisioned Grafana are ready on loopback-only smoke ports."

    Write-Step "Start isolated PostgreSQL"
    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--rm",
        "--detach",
        "--name",
        $postgresContainer,
        "--network",
        $networkName,
        "--tmpfs",
        "/var/lib/postgresql/data:rw,nosuid,size=256m",
        "--env",
        "POSTGRES_DB=$databaseName",
        "--env",
        "POSTGRES_USER=$databaseUser",
        "--env",
        "POSTGRES_PASSWORD_FILE=/run/secrets/postgres-password",
        "--mount",
        "type=bind,source=$postgresPasswordFile,target=/run/secrets/postgres-password,readonly",
        "--health-cmd",
        "pg_isready -U $databaseUser -d $databaseName",
        "--health-interval",
        "1s",
        "--health-timeout",
        "5s",
        "--health-retries",
        "30",
        "postgres:16-alpine")
    Wait-ContainerHealthy -ContainerName $postgresContainer -TimeoutSeconds $StartupTimeoutSeconds

    $containerConnectionString =
        "Host=$postgresContainer;Port=5432;Database=$databaseName;" +
        "Username=$databaseUser;Password=$databasePassword;SSL Mode=Disable;GSS Encryption Mode=Disable"
    [IO.File]::WriteAllText(
        $migrationSecretFile,
        $containerConnectionString,
        [System.Text.UTF8Encoding]::new($false))

    Write-Step "Apply EF Core migration bundle"
    Invoke-MigrationBundle `
        -Image $imageTag `
        -Network $networkName `
        -ConnectionFile $migrationSecretFile

    Write-Step "Reapply EF Core migration bundle"
    Invoke-MigrationBundle `
        -Image $imageTag `
        -Network $networkName `
        -ConnectionFile $migrationSecretFile

    Write-Step "Start hardened API container"
    Invoke-External -FilePath "docker" -Arguments @(
        "run",
        "--rm",
        "--detach",
        "--name",
        $apiContainer,
        "--network",
        $networkName,
        "--publish",
        "127.0.0.1::8080",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,size=16m",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--env",
        "ASPNETCORE_ENVIRONMENT=Production",
        "--env",
        "ConnectionStrings__GoldSrcOps=$containerConnectionString",
        "--env",
        "Authentication__Schemes__Bearer__ValidIssuer=$testIssuer",
        "--env",
        "Authentication__Schemes__Bearer__ValidAudiences__0=$testIssuer",
        "--env",
        "Polling__Enabled=false",
        "--env",
        "CommandDispatcher__Enabled=false",
        "--env",
        "SnapshotRetention__Enabled=false",
        "--env",
        "AlertDelivery__Enabled=true",
        "--env",
        "AlertDelivery__WebhookUrl=$alertWebhookUrl",
        "--env",
        "AlertDelivery__Authorization=$alertAuthorizationMarker",
        "--env",
        "Telemetry__Otlp__Enabled=true",
        "--env",
        "Telemetry__Otlp__Endpoint=http://otel-collector:4317",
        "--env",
        "Telemetry__Otlp__Protocol=grpc",
        "--env",
        "Telemetry__Otlp__ExportIntervalMilliseconds=1000",
        "--env",
        "Telemetry__Otlp__ExportTimeoutMilliseconds=500",
        $imageTag)

    $apiHostPort = Get-PublishedPort -ContainerName $apiContainer -ContainerPort 8080
    $liveUri = [Uri]"http://127.0.0.1:$apiHostPort/health/live"
    $readyUri = [Uri]"http://127.0.0.1:$apiHostPort/health/ready"

    Write-Step "Verify health endpoints"
    Wait-HttpHealth `
        -ContainerName $apiContainer `
        -Uri $liveUri `
        -TimeoutSeconds $StartupTimeoutSeconds
    Write-Host "Liveness: 200 Healthy"

    Wait-HttpHealth `
        -ContainerName $apiContainer `
        -Uri $readyUri `
        -TimeoutSeconds $StartupTimeoutSeconds
    Write-Host "Readiness: 200 Healthy"

    Write-Step "Verify API to Collector to Prometheus metrics path"
    foreach ($iteration in 1..3) {
        Invoke-WebRequest -UseBasicParsing -Uri $liveUri -TimeoutSec 5 | Out-Null
    }
    Wait-PrometheusQuery `
        -BaseUri $prometheusBaseUri `
        -Query 'up{job="goldsrcops"} == 1' `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-PrometheusQuery `
        -BaseUri $prometheusBaseUri `
        -Query 'up{job="otel-collector"} == 1' `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-PrometheusQuery `
        -BaseUri $prometheusBaseUri `
        -Query 'goldsrcops_alerts_pending{service_name="GoldSrcOps"}' `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-PrometheusQuery `
        -BaseUri $prometheusBaseUri `
        -Query 'http_server_request_duration_seconds_count{service_name="GoldSrcOps"}' `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-PrometheusQuery `
        -BaseUri $prometheusBaseUri `
        -Query 'goldsrcops_leaderboard_enabled{service_name="GoldSrcOps"} == 0' `
        -TimeoutSeconds $StartupTimeoutSeconds
    Wait-PrometheusQuery `
        -BaseUri $prometheusBaseUri `
        -Query 'goldsrcops_leaderboard_observed_timestamp_seconds{service_name="GoldSrcOps"} > 0' `
        -TimeoutSeconds $StartupTimeoutSeconds
    Write-Host "Application and ASP.NET Core metrics crossed the private OTLP boundary."

    Write-Step "Verify alert delivery startup and log safety"
    $apiLogs = Invoke-ExternalCapture -FilePath "docker" -Arguments @(
        "logs",
        $apiContainer)

    if (-not $apiLogs.Contains(
        "Alert delivery service started",
        [StringComparison]::Ordinal)) {
        throw "API container did not start the enabled alert delivery service."
    }

    foreach ($forbiddenValue in @($alertWebhookUrl, $alertAuthorizationMarker)) {
        if ($apiLogs.Contains($forbiddenValue, [StringComparison]::Ordinal)) {
            throw "API container logs exposed alert delivery configuration."
        }
    }

    Write-Host "Alert delivery started without logging its endpoint or authorization value."

    Write-Step "Create encrypted PostgreSQL backup"
    Invoke-External -FilePath "docker" -Arguments @(
        "exec",
        "--env",
        "PGPASSWORD=$databasePassword",
        $postgresContainer,
        "psql",
        "--host=/var/run/postgresql",
        "--username=$databaseUser",
        "--dbname=$databaseName",
        "--set",
        "ON_ERROR_STOP=1",
        "--command",
        @'
INSERT INTO goldsrcops.servers
    ("Id", "Name", "Game", host, query_port, rcon_port, "IsEnabled", "PollIntervalSeconds", "Notes", "CreatedAtUtc")
VALUES
    ('00000000-0000-0000-0000-000000000001', 'backup-smoke', 'GoldSrc', '127.0.0.1', 27015, NULL, false, 60, NULL, now());
'@)

    New-Item -ItemType Directory -Path $resticRepositoryDirectory -Force | Out-Null
    [IO.File]::WriteAllText(
        $resticPasswordFile,
        "goldsrcops-smoke-restic-password-$runId",
        [System.Text.UTF8Encoding]::new($false))
    Set-OwnerOnlyFilePermissions -Path $resticPasswordFile
    [IO.File]::WriteAllLines(
        $resticEnvironmentFile,
        @(
            "AWS_ACCESS_KEY_ID=local-smoke",
            "AWS_SECRET_ACCESS_KEY=local-smoke"
        ),
        [System.Text.UTF8Encoding]::new($false))
    Set-OwnerOnlyFilePermissions -Path $resticEnvironmentFile
    [IO.File]::WriteAllLines(
        $backupEnvironmentFile,
        @(
            "GOLDSRCOPS_IMAGE=$imageTag",
            "GOLDSRCOPS_POSTGRES_IMAGE=postgres:16-alpine",
            "GOLDSRCOPS_RESTIC_IMAGE=restic/restic:0.19.1",
            "GOLDSRCOPS_BACKUP_HOST=goldsrcops-smoke",
            "GOLDSRCOPS_BACKUP_REPOSITORY=/repository",
            "GOLDSRCOPS_RESTIC_PASSWORD_FILE=$resticPasswordFile",
            "GOLDSRCOPS_RESTIC_ENVIRONMENT_FILE=$resticEnvironmentFile"
        ),
        [System.Text.UTF8Encoding]::new($false))

    & ./ops/production/postgres-backup.ps1 `
        -Action Initialize `
        -EnvironmentFile $backupEnvironmentFile `
        -LocalRepositoryPath $resticRepositoryDirectory `
        -AllowLocalTestResources
    & ./ops/production/postgres-backup.ps1 `
        -Action Create `
        -EnvironmentFile $backupEnvironmentFile `
        -SourceContainer $postgresContainer `
        -LocalRepositoryPath $resticRepositoryDirectory `
        -EvidenceFile $backupEvidenceFile `
        -AllowLocalTestResources
    & ./ops/production/postgres-backup.ps1 `
        -Action Check `
        -EnvironmentFile $backupEnvironmentFile `
        -ReadDataSubset 100% `
        -LocalRepositoryPath $resticRepositoryDirectory `
        -AllowLocalTestResources

    Write-Step "Validate scheduled backup retention and freshness"
    & ./ops/production/postgres-backup.ps1 `
        -Action Retain `
        -EnvironmentFile $backupEnvironmentFile `
        -LocalRepositoryPath $resticRepositoryDirectory `
        -StatusFile $retentionPreviewFile `
        -AllowLocalTestResources
    & ./ops/production/postgres-backup-status.ps1 `
        -EnvironmentFile $backupEnvironmentFile `
        -StatusFile $retentionPreviewFile `
        -Kind RetentionPreview `
        -AllowLocalTestResources

    foreach ($iteration in 1..3) {
        Start-Sleep -Seconds 1
        & ./ops/production/postgres-backup.ps1 `
            -Action Create `
            -EnvironmentFile $backupEnvironmentFile `
            -SourceContainer $postgresContainer `
            -LocalRepositoryPath $resticRepositoryDirectory `
            -AllowLocalTestResources
    }

    Start-Sleep -Seconds 1
    & ./ops/production/postgres-backup.ps1 `
        -Action Scheduled `
        -ApplyRetention `
        -EnvironmentFile $backupEnvironmentFile `
        -SourceContainer $postgresContainer `
        -LocalRepositoryPath $resticRepositoryDirectory `
        -EvidenceFile $backupEvidenceFile `
        -StatusFile $backupStatusFile `
        -AllowLocalTestResources
    & ./ops/production/postgres-backup-status.ps1 `
        -EnvironmentFile $backupEnvironmentFile `
        -StatusFile $backupStatusFile `
        -AllowLocalTestResources

    if (-not $IsWindows) {
        $forbiddenEvidenceMode =
            [IO.UnixFileMode]::GroupRead -bor
            [IO.UnixFileMode]::GroupWrite -bor
            [IO.UnixFileMode]::GroupExecute -bor
            [IO.UnixFileMode]::OtherRead -bor
            [IO.UnixFileMode]::OtherWrite -bor
            [IO.UnixFileMode]::OtherExecute
        foreach ($evidencePath in @($backupEvidenceFile, $backupStatusFile, $retentionPreviewFile)) {
            $evidenceMode = [IO.File]::GetUnixFileMode($evidencePath)
            if (($evidenceMode -band $forbiddenEvidenceMode) -ne 0) {
                throw "Backup evidence is accessible by group or other users."
            }
        }
    }

    $snapshotArguments = @(
        "run",
        "--rm")
    if (-not $IsWindows) {
        $userId = Invoke-ExternalCapture -FilePath "id" -Arguments @("-u")
        $groupId = Invoke-ExternalCapture -FilePath "id" -Arguments @("-g")
        if ($userId -notmatch '\A[0-9]+\z' -or $groupId -notmatch '\A[0-9]+\z') {
            throw "Unable to determine the current Unix user for the Restic snapshot check."
        }

        $snapshotArguments += @("--user", "${userId}:${groupId}")
    }

    $snapshotArguments += @(
        "--network", "none",
        "--read-only",
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--env", "RESTIC_REPOSITORY=/repository",
        "--env", "RESTIC_PASSWORD_FILE=/run/secrets/restic-password",
        "--env", "RESTIC_CACHE_DIR=/tmp/restic-cache",
        "--mount", "type=bind,source=$resticRepositoryDirectory,target=/repository",
        "--mount", "type=bind,source=$resticPasswordFile,target=/run/secrets/restic-password,readonly",
        "restic/restic:0.19.1",
        "snapshots",
        "--json",
        "--host", "goldsrcops-smoke",
        "--tag", "goldsrcops-postgresql-recoverable")
    $snapshotOutput = Invoke-ExternalCapture -FilePath "docker" -Arguments $snapshotArguments
    $recoverableSnapshots = @($snapshotOutput | ConvertFrom-Json -Depth 20)
    if ($recoverableSnapshots.Count -ne 4) {
        throw "Scheduled retention kept $($recoverableSnapshots.Count) snapshots instead of 4."
    }

    Write-Step "Rehearse encrypted PostgreSQL restore"
    & ./ops/production/postgres-restore-rehearsal.ps1 `
        -EnvironmentFile $backupEnvironmentFile `
        -ExpectedMinimumServerCount 1 `
        -ReapplyMigration `
        -PreviousApiImage $imageTag `
        -LocalRepositoryPath $resticRepositoryDirectory `
        -EvidenceFile $restoreEvidenceFile `
        -AllowLocalTestResources

    $backupEvidence = Get-Content -LiteralPath $backupEvidenceFile -Raw | ConvertFrom-Json
    $restoreEvidence = Get-Content -LiteralPath $restoreEvidenceFile -Raw | ConvertFrom-Json
    if ($backupEvidence.SnapshotId -ne $restoreEvidence.SnapshotId) {
        throw "Restore rehearsal used a different snapshot than the smoke backup."
    }

    if ([int]$restoreEvidence.ServerCount -lt 1) {
        throw "Restore rehearsal did not recover the smoke server record."
    }

    $requiredTables = @($restoreEvidence.RequiredTables)
    if ($requiredTables -notcontains "game_event_inbox") {
        throw "Restore rehearsal did not require the game-event inbox table."
    }

    if (-not [bool]$restoreEvidence.MigrationReapplicationVerified) {
        throw "Restore rehearsal did not verify migration reapplication."
    }

    if (-not [bool]$restoreEvidence.PreviousApiDatabaseReadOnly -or
        -not [bool]$restoreEvidence.PreviousApiStartupVerified) {
        throw "Restore rehearsal did not verify read-only API startup."
    }

    Write-Host "Encrypted backup and restore rehearsal recovered snapshot $($restoreEvidence.SnapshotId)."

    Write-Step "Verify Collector outage does not affect API readiness"
    Invoke-External -FilePath "docker" -Arguments @(
        "stop",
        "--timeout",
        "5",
        $collectorContainer)
    Wait-HttpHealth `
        -ContainerName $apiContainer `
        -Uri $readyUri `
        -TimeoutSeconds $StartupTimeoutSeconds
    Write-Host "Readiness remained healthy after the Collector stopped."

    $succeeded = $true
    Write-Step "Container smoke test passed"
}
finally {
    if (-not $succeeded) {
        foreach ($diagnosticContainer in @(
                @{ Name = "API"; Container = $apiContainer },
                @{ Name = "OpenTelemetry Collector"; Container = $collectorContainer },
                @{ Name = "Prometheus"; Container = $prometheusContainer },
                @{ Name = "Grafana"; Container = $grafanaContainer }
            )) {
            & docker container inspect $diagnosticContainer.Container *> $null
            if ($LASTEXITCODE -eq 0) {
                Write-Host ""
                Write-Host "$($diagnosticContainer.Name) container logs:"
                & docker logs --tail 100 $diagnosticContainer.Container 2>&1 |
                    ForEach-Object { Write-Host $_ }
            }
        }
    }

    Remove-ContainerIfPresent -ContainerName $apiContainer
    Remove-ContainerIfPresent -ContainerName $grafanaContainer
    Remove-ContainerIfPresent -ContainerName $prometheusContainer
    Remove-ContainerIfPresent -ContainerName $collectorContainer
    Remove-ContainerIfPresent -ContainerName $failFastContainer
    Remove-ContainerIfPresent -ContainerName $alertFailFastContainer
    Remove-ContainerIfPresent -ContainerName $postgresContainer
    Remove-NetworkIfPresent -Name $networkName

    if (Test-Path -LiteralPath $migrationSecretFile) {
        Remove-Item -LiteralPath $migrationSecretFile -Force
    }

    if (Test-Path -LiteralPath $postgresPasswordFile) {
        Remove-Item -LiteralPath $postgresPasswordFile -Force
    }

    if (Test-Path -LiteralPath $grafanaPasswordFile) {
        Remove-Item -LiteralPath $grafanaPasswordFile -Force
    }

    if (Test-Path -LiteralPath $backupSmokeDirectory) {
        $resolvedTemporaryRoot = [IO.Path]::GetFullPath([IO.Path]::GetTempPath())
        $resolvedBackupDirectory = [IO.Path]::GetFullPath($backupSmokeDirectory)
        if (-not $resolvedBackupDirectory.StartsWith(
                $resolvedTemporaryRoot,
                [StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to remove a backup smoke directory outside the system temporary path."
        }

        Remove-Item -LiteralPath $resolvedBackupDirectory -Recurse -Force
    }

    if ($imageBuilt -and -not $KeepImage) {
        Remove-ImageIfPresent -Tag $imageTag
    }
    elseif ($imageBuilt) {
        Write-Host "Kept smoke-test image: $imageTag"
    }

    Pop-Location
}
