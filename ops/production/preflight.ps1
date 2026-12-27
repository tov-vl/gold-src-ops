#Requires -Version 7.0

<#
.SYNOPSIS
Validates the provider-independent GoldSrcOps production Compose contract.

.DESCRIPTION
Renders the tracked Compose file with a deployment environment file and checks
the immutable image, one-shot migration, backup, network, proxy, secret, and
port boundaries without printing secret values. ContractOnly validates the
tracked example in CI while skipping target-host files and non-placeholder
deployment values.
#>

[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateNotNullOrEmpty()]
    [string]$EnvironmentFile,

    [switch]$ContractOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($null -ne (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue)) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$repoRoot = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot "../..")).Path
$composeFile = Join-Path $PSScriptRoot "compose.yml"
$environmentPath = (Resolve-Path -LiteralPath $EnvironmentFile).Path

function Assert-Condition {
    param(
        [Parameter(Mandatory = $true)]
        [bool]$Condition,

        [Parameter(Mandatory = $true)]
        [string]$Message
    )

    if (-not $Condition) {
        throw $Message
    }
}

function Get-PropertyValue {
    param(
        [Parameter(Mandatory = $true)]
        [object]$InputObject,

        [Parameter(Mandatory = $true)]
        [string]$Name
    )

    $property = $InputObject.PSObject.Properties[$Name]
    if ($null -eq $property) {
        return $null
    }

    return $property.Value
}

function Assert-BoundedLogging {
    param(
        [Parameter(Mandatory = $true)]
        [object]$Service,

        [Parameter(Mandatory = $true)]
        [string]$ServiceName
    )

    $logging = Get-PropertyValue -InputObject $Service -Name "logging"
    Assert-Condition `
        -Condition ($null -ne $logging -and [string]$logging.driver -eq "local") `
        -Message "Service '$ServiceName' must use the bounded local log driver."
    Assert-Condition `
        -Condition ([string]$logging.options."max-file" -eq "5" -and
            [string]$logging.options."max-size" -eq "10m") `
        -Message "Service '$ServiceName' must retain at most five 10 MiB log files."
}

function Assert-HardenedPrivateRuntimeService {
    param(
        [Parameter(Mandatory = $true)]
        [object]$Service,

        [Parameter(Mandatory = $true)]
        [string]$ServiceName
    )

    Assert-Condition `
        -Condition ($null -eq (Get-PropertyValue -InputObject $Service -Name "ports")) `
        -Message "Service '$ServiceName' must not publish host ports."
    Assert-Condition `
        -Condition ([bool]$Service.read_only) `
        -Message "Service '$ServiceName' must use a read-only root filesystem."
    Assert-Condition `
        -Condition (@($Service.cap_drop) -contains "ALL") `
        -Message "Service '$ServiceName' must drop all Linux capabilities."
    Assert-Condition `
        -Condition (@($Service.security_opt) -contains "no-new-privileges:true") `
        -Message "Service '$ServiceName' must enable no-new-privileges."
    Assert-Condition `
        -Condition (@($Service.profiles).Count -eq 1 -and
            @($Service.profiles) -contains "runtime") `
        -Message "Service '$ServiceName' must exist only in the runtime profile."

    $networkNames = @($Service.networks.PSObject.Properties.Name)
    Assert-Condition `
        -Condition ($networkNames.Count -eq 1 -and $networkNames[0] -eq "telemetry") `
        -Message "Service '$ServiceName' must attach only to the private telemetry network."
}

function Read-EnvironmentValues {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    $values = [Collections.Generic.Dictionary[string, string]]::new(
        [StringComparer]::Ordinal)

    foreach ($line in [IO.File]::ReadAllLines($Path)) {
        $trimmed = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed) -or $trimmed.StartsWith('#')) {
            continue
        }

        $separator = $trimmed.IndexOf('=')
        Assert-Condition `
            -Condition ($separator -gt 0) `
            -Message "Deployment environment entries must use NAME=VALUE syntax."

        $name = $trimmed.Substring(0, $separator).Trim()
        $value = $trimmed.Substring($separator + 1).Trim()
        Assert-Condition `
            -Condition ($name -match '\A[A-Z][A-Z0-9_]*\z') `
            -Message "Deployment environment contains an invalid setting name."
        Assert-Condition `
            -Condition (-not $values.ContainsKey($name)) `
            -Message "Deployment environment contains a duplicate '$name' setting."

        $values.Add($name, $value)
    }

    return $values
}

function Get-RequiredEnvironmentValue {
    param(
        [Parameter(Mandatory = $true)]
        [Collections.Generic.Dictionary[string, string]]$Values,

        [Parameter(Mandatory = $true)]
        [string]$Name
    )

    $value = $null
    Assert-Condition `
        -Condition ($Values.TryGetValue($Name, [ref]$value) -and
            -not [string]::IsNullOrWhiteSpace($value)) `
        -Message "Deployment environment is missing '$Name'."

    return $value
}

function Assert-ImmutableImage {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Image,

        [Parameter(Mandatory = $true)]
        [string]$ServiceName
    )

    Assert-Condition `
        -Condition ($Image -match '\A[^@\s]+@sha256:(?<digest>[0-9a-f]{64})\z') `
        -Message "Service '$ServiceName' must use an immutable sha256 image reference."

    if (-not $ContractOnly) {
        Assert-Condition `
            -Condition ($Matches["digest"] -notmatch '\A([0-9a-f])\1{63}\z') `
            -Message "Service '$ServiceName' still uses a placeholder image digest."
    }
}

function Assert-IPv4Address {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Address,

        [Parameter(Mandatory = $true)]
        [string]$Name
    )

    $parsed = $null
    Assert-Condition `
        -Condition ([System.Net.IPAddress]::TryParse($Address, [ref]$parsed) -and
            $parsed.AddressFamily -eq [System.Net.Sockets.AddressFamily]::InterNetwork) `
        -Message "$Name must be a valid IPv4 address."
}

function Assert-OffHostResticRepository {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Repository,

        [Parameter(Mandatory = $true)]
        [string]$ControlPlaneHost,

        [switch]$AllowPlaceholder
    )

    Assert-Condition `
        -Condition ($Repository.StartsWith("s3:https://", [StringComparison]::OrdinalIgnoreCase)) `
        -Message "The backup repository must use an S3-compatible HTTPS endpoint."

    $endpointAndPath = $Repository.Substring(3)
    $endpoint = $null
    Assert-Condition `
        -Condition ([Uri]::TryCreate($endpointAndPath, [UriKind]::Absolute, [ref]$endpoint) -and
            $endpoint.Scheme -eq [Uri]::UriSchemeHttps -and
            [string]::IsNullOrEmpty($endpoint.UserInfo)) `
        -Message "The backup repository must be an absolute S3 HTTPS URI without embedded credentials."
    Assert-Condition `
        -Condition ($endpoint.Host -notin @("localhost", "127.0.0.1", "::1")) `
        -Message "The backup repository must be outside the control-plane host."
    Assert-Condition `
        -Condition (-not $endpoint.Host.Equals(
                $ControlPlaneHost,
                [StringComparison]::OrdinalIgnoreCase)) `
        -Message "The backup repository must not resolve to the control-plane hostname."
    Assert-Condition `
        -Condition ($endpoint.AbsolutePath.Trim('/').Length -gt 0) `
        -Message "The backup repository must include a bucket and repository path."

    if (-not $AllowPlaceholder) {
        Assert-Condition `
            -Condition ($endpoint.Host -notmatch '(?i)(^|\.)example\.(com|net|org)$') `
            -Message "The backup repository still uses a placeholder endpoint."
    }
}

function Test-AddressInCidr {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Address,

        [Parameter(Mandatory = $true)]
        [string]$Cidr
    )

    $parts = $Cidr.Split('/', [StringSplitOptions]::RemoveEmptyEntries)
    if ($parts.Count -ne 2) {
        return $false
    }

    $networkAddress = $null
    $addressValue = $null
    $prefixLength = 0
    if (-not [System.Net.IPAddress]::TryParse($parts[0], [ref]$networkAddress) -or
        $networkAddress.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or
        -not [int]::TryParse($parts[1], [ref]$prefixLength) -or
        $prefixLength -lt 1 -or
        $prefixLength -gt 30 -or
        -not [System.Net.IPAddress]::TryParse($Address, [ref]$addressValue) -or
        $addressValue.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork) {
        return $false
    }

    $networkBytes = $networkAddress.GetAddressBytes()
    $addressBytes = $addressValue.GetAddressBytes()
    $wholeBytes = [Math]::Floor($prefixLength / 8)
    $remainingBits = $prefixLength % 8

    for ($index = 0; $index -lt $wholeBytes; $index++) {
        if ($networkBytes[$index] -ne $addressBytes[$index]) {
            return $false
        }
    }

    if ($remainingBits -eq 0) {
        return $true
    }

    $mask = 256 - [Math]::Pow(2, 8 - $remainingBits)
    return (($networkBytes[$wholeBytes] -band $mask) -eq
        ($addressBytes[$wholeBytes] -band $mask))
}

function Get-VolumeSource {
    param(
        [Parameter(Mandatory = $true)]
        [object]$Service,

        [Parameter(Mandatory = $true)]
        [string]$Target
    )

    $mount = @($Service.volumes | Where-Object { $_.target -eq $Target })
    Assert-Condition `
        -Condition ($mount.Count -eq 1) `
        -Message "Expected one '$Target' mount."

    return [string]$mount[0].source
}

function Assert-TrackedBindMount {
    param(
        [Parameter(Mandatory = $true)]
        [object]$Service,

        [Parameter(Mandatory = $true)]
        [string]$ServiceName,

        [Parameter(Mandatory = $true)]
        [string]$Target,

        [Parameter(Mandatory = $true)]
        [string]$ExpectedPath
    )

    $mount = @($Service.volumes | Where-Object { $_.target -eq $Target })
    Assert-Condition `
        -Condition ($mount.Count -eq 1 -and
            [string]$mount[0].type -eq "bind" -and
            [bool]$mount[0].read_only) `
        -Message "Service '$ServiceName' must read '$Target' from one read-only bind mount."

    $actualPath = [IO.Path]::GetFullPath([string]$mount[0].source)
    $expectedFullPath = [IO.Path]::GetFullPath($ExpectedPath)
    Assert-Condition `
        -Condition ($actualPath.Equals($expectedFullPath, [StringComparison]::OrdinalIgnoreCase)) `
        -Message "Service '$ServiceName' must mount the tracked '$ExpectedPath' path at '$Target'."
}

function Test-PathInsideRepository {
    param([Parameter(Mandatory = $true)][string]$Path)

    $fullPath = [System.IO.Path]::GetFullPath($Path)
    $rootWithSeparator = $repoRoot.TrimEnd(
        [System.IO.Path]::DirectorySeparatorChar,
        [System.IO.Path]::AltDirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar

    return $fullPath.StartsWith(
        $rootWithSeparator,
        [StringComparison]::OrdinalIgnoreCase)
}

function Assert-SecretFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [string]$Name,

        [int]$RequiredOwnerId = -1
    )

    Assert-Condition `
        -Condition (-not (Test-PathInsideRepository -Path $Path)) `
        -Message "$Name secret must live outside the repository."
    Assert-Condition `
        -Condition (Test-Path -LiteralPath $Path -PathType Leaf) `
        -Message "$Name secret file does not exist."
    Assert-Condition `
        -Condition ((Get-Item -LiteralPath $Path).Length -gt 0) `
        -Message "$Name secret file is empty."

    if (-not $IsWindows) {
        $mode = [System.IO.File]::GetUnixFileMode($Path)
        $forbiddenMode =
            [System.IO.UnixFileMode]::GroupRead -bor
            [System.IO.UnixFileMode]::GroupWrite -bor
            [System.IO.UnixFileMode]::GroupExecute -bor
            [System.IO.UnixFileMode]::OtherRead -bor
            [System.IO.UnixFileMode]::OtherWrite -bor
            [System.IO.UnixFileMode]::OtherExecute

        Assert-Condition `
            -Condition (($mode -band $forbiddenMode) -eq 0) `
            -Message "$Name secret file must not be accessible by group or other users."

        if ($RequiredOwnerId -ge 0) {
            $ownerId = ((& stat --format=%u -- $Path) -join "").Trim()
            if ($LASTEXITCODE -ne 0) {
                throw "Could not determine the owner of the $Name secret file."
            }

            Assert-Condition `
                -Condition ($ownerId -eq $RequiredOwnerId.ToString([Globalization.CultureInfo]::InvariantCulture)) `
                -Message "$Name secret file must be owned by Unix UID $RequiredOwnerId."
        }
    }
}

function Assert-SecureDirectory {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path,

        [Parameter(Mandatory = $true)]
        [string]$Name,

        [int]$RequiredOwnerId = -1
    )

    Assert-Condition `
        -Condition (-not (Test-PathInsideRepository -Path $Path)) `
        -Message "$Name directory must live outside the repository."
    Assert-Condition `
        -Condition (Test-Path -LiteralPath $Path -PathType Container) `
        -Message "$Name directory does not exist."

    if (-not $IsWindows) {
        $mode = [System.IO.File]::GetUnixFileMode($Path)
        $forbiddenMode =
            [System.IO.UnixFileMode]::GroupRead -bor
            [System.IO.UnixFileMode]::GroupWrite -bor
            [System.IO.UnixFileMode]::GroupExecute -bor
            [System.IO.UnixFileMode]::OtherRead -bor
            [System.IO.UnixFileMode]::OtherWrite -bor
            [System.IO.UnixFileMode]::OtherExecute

        Assert-Condition `
            -Condition (($mode -band $forbiddenMode) -eq 0) `
            -Message "$Name directory must not be accessible by group or other users."

        if ($RequiredOwnerId -ge 0) {
            $ownerId = ((& stat --format=%u -- $Path) -join "").Trim()
            if ($LASTEXITCODE -ne 0) {
                throw "Could not determine the owner of the $Name directory."
            }

            Assert-Condition `
                -Condition ($ownerId -eq $RequiredOwnerId.ToString([Globalization.CultureInfo]::InvariantCulture)) `
                -Message "$Name directory must be owned by Unix UID $RequiredOwnerId."
        }
    }
}

function Assert-ResticEnvironmentFile {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Path
    )

    Assert-SecretFile -Path $Path -Name "Restic backend environment" -RequiredOwnerId 0

    $forbiddenNames = @(
        "RESTIC_PASSWORD",
        "RESTIC_PASSWORD_COMMAND",
        "RESTIC_PASSWORD_FILE",
        "RESTIC_REPOSITORY",
        "RESTIC_REPOSITORY_FILE"
    )
    $names = [Collections.Generic.HashSet[string]]::new([StringComparer]::Ordinal)

    foreach ($line in [IO.File]::ReadAllLines($Path)) {
        $trimmed = $line.Trim()
        if ([string]::IsNullOrWhiteSpace($trimmed) -or $trimmed.StartsWith('#')) {
            continue
        }

        $separator = $trimmed.IndexOf('=')
        Assert-Condition `
            -Condition ($separator -gt 0) `
            -Message "Restic backend environment entries must use NAME=VALUE syntax."

        $name = $trimmed.Substring(0, $separator).Trim()
        Assert-Condition `
            -Condition ($name -match '\A[A-Z][A-Z0-9_]*\z') `
            -Message "Restic backend environment contains an invalid setting name."
        Assert-Condition `
            -Condition ($names.Add($name)) `
            -Message "Restic backend environment contains a duplicate '$name' setting."
        Assert-Condition `
            -Condition ($name -notin $forbiddenNames) `
            -Message "Restic backend environment must not override repository or password settings."
    }

    Assert-Condition `
        -Condition ($names.Contains("AWS_ACCESS_KEY_ID") -and
            $names.Contains("AWS_SECRET_ACCESS_KEY")) `
        -Message "The S3 backup backend requires scoped AWS access-key settings."
}

$environmentValues = Read-EnvironmentValues -Path $environmentPath
$resticImage = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_RESTIC_IMAGE"
$backupRepository = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_BACKUP_REPOSITORY"
$backupHost = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_BACKUP_HOST"
$controlPlaneHost = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_HOSTNAME"
$webHost = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_WEB_HOSTNAME"
$alertReceiverHost = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_ALERT_RECEIVER_HOSTNAME"
$resticPasswordFile = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_RESTIC_PASSWORD_FILE"
$resticEnvironmentFile = Get-RequiredEnvironmentValue `
    -Values $environmentValues `
    -Name "GOLDSRCOPS_RESTIC_ENVIRONMENT_FILE"

Assert-ImmutableImage -Image $resticImage -ServiceName "restic"
Assert-OffHostResticRepository `
    -Repository $backupRepository `
    -ControlPlaneHost $controlPlaneHost `
    -AllowPlaceholder:$ContractOnly
Assert-Condition `
    -Condition ($backupHost -match '\A[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?\z') `
    -Message "GOLDSRCOPS_BACKUP_HOST must be a stable, bounded host identifier."

$composeOutput = @(& docker --log-level error compose `
    --env-file $environmentPath `
    --file $composeFile `
    --profile runtime `
    --profile operations `
    config `
    --format json)

if ($LASTEXITCODE -ne 0) {
    throw "docker compose config failed with exit code $LASTEXITCODE."
}

$configuration = ($composeOutput -join [Environment]::NewLine) | ConvertFrom-Json -Depth 100
$postgres = $configuration.services.postgres
$api = $configuration.services.api
$web = $configuration.services.web
$migration = $configuration.services.migration
$caddy = $configuration.services.caddy
$collector = $configuration.services.'otel-collector'
$prometheus = $configuration.services.prometheus
$grafana = $configuration.services.grafana

Assert-ImmutableImage -Image $postgres.image -ServiceName "postgres"
Assert-ImmutableImage -Image $api.image -ServiceName "api"
Assert-ImmutableImage -Image $web.image -ServiceName "web"
Assert-ImmutableImage -Image $migration.image -ServiceName "migration"
Assert-ImmutableImage -Image $caddy.image -ServiceName "caddy"
Assert-ImmutableImage -Image $collector.image -ServiceName "otel-collector"
Assert-ImmutableImage -Image $prometheus.image -ServiceName "prometheus"
Assert-ImmutableImage -Image $grafana.image -ServiceName "grafana"
Assert-Condition `
    -Condition ($migration.image -eq $api.image) `
    -Message "The migration action must use the exact API image digest."

foreach ($runtimeService in @(
        @{ Name = "postgres"; Service = $postgres },
        @{ Name = "api"; Service = $api },
        @{ Name = "web"; Service = $web },
        @{ Name = "caddy"; Service = $caddy },
        @{ Name = "otel-collector"; Service = $collector },
        @{ Name = "prometheus"; Service = $prometheus },
        @{ Name = "grafana"; Service = $grafana }
    )) {
    Assert-Condition `
        -Condition ([string]$runtimeService.Service.restart -eq "unless-stopped") `
        -Message "Service '$($runtimeService.Name)' must restart unless explicitly stopped."
}

foreach ($loggedService in @(
        @{ Name = "postgres"; Service = $postgres },
        @{ Name = "api"; Service = $api },
        @{ Name = "web"; Service = $web },
        @{ Name = "migration"; Service = $migration },
        @{ Name = "caddy"; Service = $caddy },
        @{ Name = "otel-collector"; Service = $collector },
        @{ Name = "prometheus"; Service = $prometheus },
        @{ Name = "grafana"; Service = $grafana }
    )) {
    Assert-BoundedLogging `
        -Service $loggedService.Service `
        -ServiceName $loggedService.Name
}

Assert-Condition `
    -Condition ($postgres.network_mode -eq "none") `
    -Message "PostgreSQL must run without a network interface."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $postgres -Name "ports")) `
    -Message "PostgreSQL must not publish ports."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $api -Name "ports")) `
    -Message "The API must not publish ports."
Assert-Condition `
    -Condition ([bool]$api.read_only) `
    -Message "The API root filesystem must be read-only."
Assert-Condition `
    -Condition (@($api.cap_drop) -contains "ALL") `
    -Message "The API must drop all Linux capabilities."
Assert-Condition `
    -Condition (@($api.security_opt) -contains "no-new-privileges:true") `
    -Message "The API must enable no-new-privileges."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $web -Name "ports")) `
    -Message "The Web host must not publish ports."
Assert-Condition `
    -Condition ([bool]$web.read_only) `
    -Message "The Web host root filesystem must be read-only."
Assert-Condition `
    -Condition (@($web.cap_drop) -contains "ALL") `
    -Message "The Web host must drop all Linux capabilities."
Assert-Condition `
    -Condition (@($web.security_opt) -contains "no-new-privileges:true") `
    -Message "The Web host must enable no-new-privileges."
Assert-Condition `
    -Condition (@($web.profiles).Count -eq 1 -and @($web.profiles) -contains "runtime") `
    -Message "The Web host must exist only in the runtime profile."
foreach ($privateService in @(
        @{ Name = "otel-collector"; Service = $collector },
        @{ Name = "prometheus"; Service = $prometheus },
        @{ Name = "grafana"; Service = $grafana }
    )) {
    Assert-HardenedPrivateRuntimeService `
        -Service $privateService.Service `
        -ServiceName $privateService.Name
}
Assert-Condition `
    -Condition ($migration.network_mode -eq "none") `
    -Message "The migration action must run without a network interface."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $migration -Name "ports")) `
    -Message "The migration action must not publish ports."
Assert-Condition `
    -Condition ([bool]$migration.read_only) `
    -Message "The migration action root filesystem must be read-only."
Assert-Condition `
    -Condition (@($migration.cap_drop) -contains "ALL") `
    -Message "The migration action must drop all Linux capabilities."
Assert-Condition `
    -Condition (@($migration.security_opt) -contains "no-new-privileges:true") `
    -Message "The migration action must enable no-new-privileges."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $migration -Name "restart")) `
    -Message "The one-shot migration action must not have a restart policy."

$migrationCommand = @($migration.command)
Assert-Condition `
    -Condition ($migrationCommand.Count -eq 3 -and
        $migrationCommand[0] -eq "migrate" -and
        $migrationCommand[1] -eq "--no-color" -and
        $migrationCommand[2] -eq "--prefix-output") `
    -Message "The migration action must invoke the tracked migrate entrypoint mode."
Assert-Condition `
    -Condition (@($migration.profiles) -contains "operations" -and
        @($migration.profiles) -notcontains "runtime") `
    -Message "The migration action must be isolated in the operations profile."
$apiEntrypoint = @($api.entrypoint)
$migrationEntrypoint = @($migration.entrypoint)
Assert-Condition `
    -Condition ($apiEntrypoint.Count -eq 2 -and
        $apiEntrypoint[0] -eq "/bin/sh" -and
        $apiEntrypoint[1] -eq "/app/api-entrypoint.sh") `
    -Message "The secret-loading entrypoint must come from the immutable API image."
Assert-Condition `
    -Condition ($migrationEntrypoint.Count -eq $apiEntrypoint.Count -and
        $migrationEntrypoint[0] -eq $apiEntrypoint[0] -and
        $migrationEntrypoint[1] -eq $apiEntrypoint[1]) `
    -Message "The API and migration action must use the same secret-loading entrypoint."
Assert-Condition `
    -Condition ([string]$migration.environment.DOTNET_BUNDLE_EXTRACT_BASE_DIR -eq "/tmp/.net") `
    -Message "The migration bundle must extract only into the bounded writable tmpfs."

$migrationSecretSources = @($migration.secrets | ForEach-Object { $_.source })
Assert-Condition `
    -Condition ($migrationSecretSources.Count -eq 1 -and
        $migrationSecretSources[0] -eq "database-connection") `
    -Message "The migration action must receive only the database connection secret."

$postgresSocketSource = Get-VolumeSource -Service $postgres -Target "/var/run/postgresql"
$apiSocketSource = Get-VolumeSource -Service $api -Target "/var/run/postgresql"
$migrationSocketSource = Get-VolumeSource -Service $migration -Target "/var/run/postgresql"
Assert-Condition `
    -Condition ($postgresSocketSource -eq $apiSocketSource) `
    -Message "PostgreSQL and the API must share the same Unix socket volume."
Assert-Condition `
    -Condition ($postgresSocketSource -eq $migrationSocketSource) `
    -Message "PostgreSQL and the migration action must share the same Unix socket volume."

$proxyAddress = [string]$api.environment.ReverseProxy__KnownProxy
$roleClaimType = [string]$api.environment.Authentication__Schemes__Bearer__RoleClaimType
$validAudience = [string](Get-PropertyValue `
    -InputObject $api.environment `
    -Name "Authentication__Schemes__Bearer__ValidAudiences__0")
$audiencePropertyNames = @($api.environment.PSObject.Properties.Name | Where-Object {
        $_ -like "Authentication__Schemes__Bearer__ValidAudiences__*"
    })
$apiAddress = [string]$api.networks.edge.ipv4_address
$webAddress = [string]$web.networks.edge.ipv4_address
$apiTelemetryAddress = [string]$api.networks.telemetry.ipv4_address
$webTelemetryAddress = [string]$web.networks.telemetry.ipv4_address
$caddyAddress = [string]$caddy.networks.edge.ipv4_address
$collectorAddress = [string]$collector.networks.telemetry.ipv4_address
$prometheusAddress = [string]$prometheus.networks.telemetry.ipv4_address
$grafanaAddress = [string]$grafana.networks.telemetry.ipv4_address
$edgeSubnet = [string]$configuration.networks.edge.ipam.config[0].subnet
$telemetrySubnet = [string]$configuration.networks.telemetry.ipam.config[0].subnet

Assert-IPv4Address -Address $proxyAddress -Name "ReverseProxy__KnownProxy"
Assert-Condition `
    -Condition (-not [string]::IsNullOrWhiteSpace($roleClaimType) -and
        $roleClaimType -eq $roleClaimType.Trim()) `
    -Message "The authentication role claim type must be non-empty and have no surrounding whitespace."
Assert-Condition `
    -Condition ($audiencePropertyNames.Count -eq 1 -and
        $audiencePropertyNames[0] -eq "Authentication__Schemes__Bearer__ValidAudiences__0" -and
        -not [string]::IsNullOrWhiteSpace($validAudience) -and
        $validAudience -eq $validAudience.Trim()) `
    -Message "The API must configure exactly one non-empty bearer ValidAudiences entry at index 0."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue `
            -InputObject $api.environment `
            -Name "Authentication__Schemes__Bearer__Audience")) `
    -Message "Use ValidAudiences__0 for automatic bearer scheme configuration; Audience is not part of this deployment contract."
Assert-Condition `
    -Condition ([string]$api.environment.AllowedHosts -eq "$controlPlaneHost;api") `
    -Message "The API must accept only its public hostname and the private Compose service alias."
Assert-IPv4Address -Address $apiAddress -Name "API edge address"
Assert-IPv4Address -Address $webAddress -Name "Web edge address"
Assert-IPv4Address -Address $apiTelemetryAddress -Name "API telemetry address"
Assert-IPv4Address -Address $webTelemetryAddress -Name "Web telemetry address"
Assert-IPv4Address -Address $caddyAddress -Name "Caddy edge address"
Assert-IPv4Address -Address $collectorAddress -Name "Collector telemetry address"
Assert-IPv4Address -Address $prometheusAddress -Name "Prometheus telemetry address"
Assert-IPv4Address -Address $grafanaAddress -Name "Grafana telemetry address"
Assert-Condition `
    -Condition ($proxyAddress -eq $caddyAddress) `
    -Message "The API must trust only the configured Caddy address."
Assert-Condition `
    -Condition ($apiAddress -ne $caddyAddress) `
    -Message "The API and Caddy must use different edge addresses."
Assert-Condition `
    -Condition (@(@($apiAddress, $webAddress, $caddyAddress) | Sort-Object -Unique).Count -eq 3) `
    -Message "The API, Web host, and Caddy must use distinct edge addresses."
Assert-Condition `
    -Condition (Test-AddressInCidr -Address $apiAddress -Cidr $edgeSubnet) `
    -Message "The API address must belong to the edge subnet."
Assert-Condition `
    -Condition (Test-AddressInCidr -Address $webAddress -Cidr $edgeSubnet) `
    -Message "The Web address must belong to the edge subnet."
Assert-Condition `
    -Condition (Test-AddressInCidr -Address $caddyAddress -Cidr $edgeSubnet) `
    -Message "The Caddy address must belong to the edge subnet."
Assert-Condition `
    -Condition ([bool]$configuration.networks.telemetry.internal) `
    -Message "The telemetry network must be internal."
Assert-Condition `
    -Condition ([int]$api.networks.edge.gw_priority -eq 1) `
    -Message "The API edge network must remain its preferred egress gateway."
$apiNetworkNames = @($api.networks.PSObject.Properties.Name | Sort-Object)
Assert-Condition `
    -Condition (@(Compare-Object @("edge", "telemetry") $apiNetworkNames).Count -eq 0) `
    -Message "The API must attach only to the edge and telemetry networks."
$webNetworkNames = @($web.networks.PSObject.Properties.Name)
Assert-Condition `
    -Condition (@(Compare-Object @("edge", "telemetry") $webNetworkNames).Count -eq 0 -and [int]$web.networks.edge.gw_priority -eq 1) `
    -Message "The Web host must attach only to edge and internal telemetry, preferring edge egress."
Assert-Condition `
    -Condition ([string]$web.environment.GoldSrcOpsApi__BaseUrl -eq "http://api:8080/") `
    -Message "The Web host must use the private API service endpoint."
$actionSetting = "GOLDSRCOPS_PUBLIC_PLAY_ACTIONS_WEB_ENABLED"
$actionValue = if ($environmentValues.ContainsKey($actionSetting)) { $environmentValues[$actionSetting] } else { "false" }
Assert-Condition `
    -Condition ($actionValue -cin @("false", "true") -and
        (Get-PropertyValue -InputObject $web.environment -Name "PublicPlayActions__Enabled") -ceq $actionValue) `
    -Message "Public play actions require an explicit true or false matching the Web setting."

# Keep the exclusion on rollback because existing tabs can still report.
$caddyFile = Join-Path $PSScriptRoot "Caddyfile"
Assert-TrackedBindMount `
    -Service $caddy `
    -ServiceName "caddy" `
    -Target "/etc/caddy/Caddyfile" `
    -ExpectedPath $caddyFile
$proxyLines = [IO.File]::ReadAllLines($caddyFile).ForEach({ $_.Trim() }) -join "`n"
$webBlock = @(
    '{$GOLDSRCOPS_WEB_HOSTNAME} {'
    'import common'
    '@play_actions path /play/action /play/action/'
    'log_skip @play_actions'
    'log_name @play_actions play_actions'
    'reverse_proxy web:8080'
    '}'
) -join "`n"
Assert-Condition `
    -Condition ($proxyLines.Contains($webBlock) -and
        $proxyLines.Contains("`nlog default {`nexclude http.log.error.play_actions`n}`n}`n")) `
    -Message "Caddy must omit public play action requests from access and error logs."

Assert-Condition `
    -Condition ([string]$web.environment.ProviderOperations__Enabled -eq "false" -and
        $null -eq (Get-PropertyValue -InputObject $web.environment -Name "ProviderOperations__BaseUrl") -and
        $null -eq (Get-PropertyValue -InputObject $web.environment -Name "ProviderOperations__Authorization") -and
        $null -eq (Get-PropertyValue -InputObject $web.environment -Name "ProviderOperations__AuthorizationFile")) `
    -Message "The base Web deployment must keep provider operations disabled and unconfigured."
Assert-Condition `
    -Condition ([string]$web.environment.ReverseProxy__KnownProxy -eq $caddyAddress) `
    -Message "The Web host must trust only the configured Caddy address."
Assert-Condition `
    -Condition ([string]$web.environment.AllowedHosts -eq "$webHost;localhost") `
    -Message "The Web host must accept only its public hostname and the local image health-check host."
$webSecretSources = @($web.secrets | ForEach-Object { $_.source } | Sort-Object)
Assert-Condition `
    -Condition (@(Compare-Object @(
                "web-data-protection-certificate",
                "web-data-protection-certificate-password",
                "web-oidc-client-secret") $webSecretSources).Count -eq 0) `
    -Message "The Web host must receive only its OIDC and Data Protection secrets."
Assert-Condition `
    -Condition ([string]$web.environment.Authentication__Enabled -eq "true" -and
        [string]$web.environment.Authentication__Authority -eq
            [string]$api.environment.Authentication__Schemes__Bearer__Authority -and
        [string]$web.environment.Authentication__Audience -eq $validAudience -and
        [string]$web.environment.Authentication__RoleClaimType -eq $roleClaimType -and
        -not [string]::IsNullOrWhiteSpace([string]$web.environment.Authentication__ClientId) -and
        [string]$web.environment.Authentication__ClientSecretFile -eq
            "/run/secrets/web-oidc-client-secret") `
    -Message "The Web OIDC client must share the API authority, audience, and role contract and use its file-backed secret."
Assert-Condition `
    -Condition ([string]$web.environment.DataProtection__PersistKeys -eq "true" -and
        [string]$web.environment.DataProtection__KeysPath -eq
            "/var/lib/goldsrcops/data-protection" -and
        [string]$web.environment.DataProtection__CertificatePath -eq
            "/run/secrets/web-data-protection-certificate" -and
        [string]$web.environment.DataProtection__CertificatePasswordFile -eq
            "/run/secrets/web-data-protection-certificate-password") `
    -Message "The authenticated Web host must persist an X.509-protected Data Protection key ring."
$webDataProtectionMount = @($web.volumes | Where-Object {
        $_.target -eq "/var/lib/goldsrcops/data-protection"
    })
Assert-Condition `
    -Condition ($webDataProtectionMount.Count -eq 1 -and
        [string]$webDataProtectionMount[0].type -eq "bind" -and
        -not [bool](Get-PropertyValue `
            -InputObject $webDataProtectionMount[0] `
            -Name "read_only") -and
        [string]$webDataProtectionMount[0].source -eq
            "/var/lib/goldsrcops/data-protection") `
    -Message "The Web host must have exactly one writable bind mount for its Data Protection key ring."
Assert-Condition `
    -Condition ([string]$caddy.environment.GOLDSRCOPS_WEB_HOSTNAME -eq $webHost) `
    -Message "Caddy and the Web host must use the same public hostname."
Assert-Condition `
    -Condition ([string]$caddy.environment.GOLDSRCOPS_ALERT_RECEIVER_HOSTNAME -eq $alertReceiverHost) `
    -Message "Caddy and the AlertReceiver deployment must use the same public hostname."
Assert-Condition `
    -Condition (@(@($controlPlaneHost, $webHost, $alertReceiverHost) | Sort-Object -Unique).Count -eq 3) `
    -Message "The API, Web, and AlertReceiver public hostnames must be distinct."

$telemetryAddresses = @(
    $apiTelemetryAddress,
    $webTelemetryAddress,
    $collectorAddress,
    $prometheusAddress,
    $grafanaAddress
)
foreach ($telemetryAddress in $telemetryAddresses) {
    Assert-Condition `
        -Condition (Test-AddressInCidr -Address $telemetryAddress -Cidr $telemetrySubnet) `
        -Message "Every telemetry service address must belong to the telemetry subnet."
    Assert-Condition `
        -Condition (-not (Test-AddressInCidr -Address $telemetryAddress -Cidr $edgeSubnet)) `
        -Message "Telemetry service addresses must not belong to the edge subnet."
}
Assert-Condition `
    -Condition (@($telemetryAddresses | Sort-Object -Unique).Count -eq $telemetryAddresses.Count) `
    -Message "Telemetry service addresses must be unique."

$otlpEndpoint = [string]$api.environment.Telemetry__Otlp__Endpoint
Assert-Condition `
    -Condition ([string]$api.environment.Telemetry__Otlp__Enabled -eq "true" -and
        $otlpEndpoint -eq "http://otel-collector:4317" -and
        [string]$api.environment.Telemetry__Otlp__Protocol -eq "grpc" -and
        [string]$api.environment.Telemetry__Otlp__ExportIntervalMilliseconds -eq "60000" -and
        [string]$api.environment.Telemetry__Otlp__ExportTimeoutMilliseconds -eq "30000") `
    -Message "The production API must use the bounded private OTLP metrics contract."

Assert-Condition `
    -Condition ([string]$web.environment.Telemetry__Otlp__Enabled -eq "true" -and
        [string]$web.environment.Telemetry__Otlp__Endpoint -eq "http://otel-collector:4317") `
    -Message "The Web host must export metrics only to the private OTLP collector."
$apiDependencyNames = @($api.depends_on.PSObject.Properties.Name)
Assert-Condition `
    -Condition ($apiDependencyNames.Count -eq 1 -and $apiDependencyNames[0] -eq "postgres") `
    -Message "Collector availability must not gate API startup."
$webDependencyNames = @($web.depends_on.PSObject.Properties.Name)
Assert-Condition `
    -Condition ($webDependencyNames.Count -eq 1 -and $webDependencyNames[0] -eq "api") `
    -Message "The Web host must depend only on API startup."
$caddyDependencyNames = @($caddy.depends_on.PSObject.Properties.Name)
Assert-Condition `
    -Condition ($caddyDependencyNames.Count -eq 1 -and $caddyDependencyNames[0] -eq "api") `
    -Message "Web availability must not gate the shared Caddy ingress."

Assert-TrackedBindMount `
    -Service $collector `
    -ServiceName "otel-collector" `
    -Target "/etc/otelcol-contrib/config.yaml" `
    -ExpectedPath (Join-Path $PSScriptRoot "observability/otel-collector.yml")
Assert-TrackedBindMount `
    -Service $prometheus `
    -ServiceName "prometheus" `
    -Target "/etc/prometheus/prometheus.yml" `
    -ExpectedPath (Join-Path $PSScriptRoot "observability/prometheus.yml")
Assert-TrackedBindMount `
    -Service $prometheus `
    -ServiceName "prometheus" `
    -Target "/etc/prometheus/rules" `
    -ExpectedPath (Join-Path $PSScriptRoot "observability/rules")
Assert-TrackedBindMount `
    -Service $grafana `
    -ServiceName "grafana" `
    -Target "/etc/grafana/provisioning/datasources" `
    -ExpectedPath (Join-Path $PSScriptRoot "observability/grafana/provisioning/datasources")
Assert-TrackedBindMount `
    -Service $grafana `
    -ServiceName "grafana" `
    -Target "/etc/grafana/provisioning/dashboards" `
    -ExpectedPath (Join-Path $PSScriptRoot "observability/grafana/provisioning/dashboards")
Assert-TrackedBindMount `
    -Service $grafana `
    -ServiceName "grafana" `
    -Target "/etc/grafana/dashboards" `
    -ExpectedPath (Join-Path $PSScriptRoot "observability/grafana/dashboards")

$grafanaSecretSources = @($grafana.secrets | ForEach-Object { $_.source })
Assert-Condition `
    -Condition ($grafanaSecretSources.Count -eq 1 -and
        $grafanaSecretSources[0] -eq "grafana-admin-password" -and
        [string]$grafana.environment.GF_SECURITY_ADMIN_PASSWORD__FILE -eq "/run/secrets/grafana-admin-password" -and
        $null -eq (Get-PropertyValue -InputObject $grafana.environment -Name "GF_SECURITY_ADMIN_PASSWORD")) `
    -Message "Grafana must receive only its file-backed admin password."
Assert-Condition `
    -Condition ([string]$grafana.environment.GF_ANALYTICS_CHECK_FOR_PLUGIN_UPDATES -eq "false" -and
        [string]$grafana.environment.GF_ANALYTICS_CHECK_FOR_UPDATES -eq "false" -and
        [string]$grafana.environment.GF_ANALYTICS_REPORTING_ENABLED -eq "false" -and
        [string]$grafana.environment.GF_AUTH_ANONYMOUS_ENABLED -eq "false" -and
        [string]$grafana.environment.GF_USERS_ALLOW_SIGN_UP -eq "false" -and
        [string]$grafana.environment.GF_PLUGINS_PREINSTALL_DISABLED -eq "true") `
    -Message "Grafana analytics, update checks, anonymous access, self-registration, and startup plugin downloads must remain disabled."

$dashboardPath = Join-Path $PSScriptRoot "observability/grafana/dashboards/goldsrcops-operations.json"
$dashboard = Get-Content -LiteralPath $dashboardPath -Raw | ConvertFrom-Json -Depth 100
Assert-Condition `
    -Condition ([string]$dashboard.uid -eq "goldsrcops-operations" -and
        [string]$dashboard.title -eq "GoldSrcOps Operations" -and
        @($dashboard.panels).Count -ge 5) `
    -Message "The provisioned GoldSrcOps dashboard contract is incomplete."

Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $api.environment -Name "ASPNETCORE_FORWARDEDHEADERS_ENABLED")) `
    -Message "Do not enable unrestricted ASP.NET Core forwarded headers."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $api.environment -Name "ConnectionStrings__GoldSrcOps")) `
    -Message "The database connection string must not be stored in Compose environment values."
Assert-Condition `
    -Condition (@($api.environment.PSObject.Properties.Name | Where-Object { $_ -like "RconSecrets__*" }).Count -eq 0) `
    -Message "RCON passwords must not be stored in Compose environment values."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $migration.environment -Name "ConnectionStrings__GoldSrcOps")) `
    -Message "The migration connection string must not be stored in Compose environment values."
Assert-Condition `
    -Condition ($null -eq (Get-PropertyValue -InputObject $migration.environment -Name "GOLDSRCOPS_RCON_SECRET_ALIAS") -and
        @($migration.environment.PSObject.Properties.Name | Where-Object { $_ -like "RconSecrets__*" }).Count -eq 0) `
    -Message "The migration action must not receive RCON configuration."

$expectedPorts = @(
    "80/tcp",
    "443/tcp",
    "443/udp"
)
$actualPorts = @($caddy.ports | ForEach-Object { "$($_.published)/$($_.protocol)" } | Sort-Object)
Assert-Condition `
    -Condition (@(Compare-Object ($expectedPorts | Sort-Object) $actualPorts).Count -eq 0) `
    -Message "Caddy must be the only service publishing TCP 80 and TCP/UDP 443."

if (-not $ContractOnly) {
    Assert-Condition `
        -Condition (-not (Test-PathInsideRepository -Path $environmentPath)) `
        -Message "The deployment environment file must live outside the repository."

    $hostName = [string]$caddy.environment.GOLDSRCOPS_HOSTNAME
    $configuredWebHost = [string]$caddy.environment.GOLDSRCOPS_WEB_HOSTNAME
    $configuredAlertReceiverHost = [string]$caddy.environment.GOLDSRCOPS_ALERT_RECEIVER_HOSTNAME
    $authorityValue = [string]$api.environment.Authentication__Schemes__Bearer__Authority
    $authority = $null
    Assert-Condition `
        -Condition ([Uri]::TryCreate($authorityValue, [UriKind]::Absolute, [ref]$authority) -and
            $authority.Scheme -eq [Uri]::UriSchemeHttps) `
        -Message "The authentication authority must be an absolute HTTPS URI."
    Assert-Condition `
        -Condition ($hostName -notmatch '(?i)(^|\.)example\.(com|net|org)$' -and
            $hostName -notin @("localhost", "127.0.0.1")) `
        -Message "GOLDSRCOPS_HOSTNAME still uses a placeholder or local value."
    Assert-Condition `
        -Condition ($configuredWebHost -eq $webHost -and
            $configuredWebHost -ne $hostName -and
            $configuredWebHost -notmatch '(?i)(^|\.)example\.(com|net|org)$' -and
            $configuredWebHost -notin @("localhost", "127.0.0.1")) `
        -Message "GOLDSRCOPS_WEB_HOSTNAME must be a distinct non-placeholder public hostname."
    Assert-Condition `
        -Condition ($configuredAlertReceiverHost -eq $alertReceiverHost -and
            $configuredAlertReceiverHost -notin @($hostName, $configuredWebHost) -and
            $configuredAlertReceiverHost -notmatch '(?i)(^|\.)example\.(com|net|org)$' -and
            $configuredAlertReceiverHost -notin @("localhost", "127.0.0.1")) `
        -Message "GOLDSRCOPS_ALERT_RECEIVER_HOSTNAME must be a distinct non-placeholder public hostname."
    Assert-Condition `
        -Condition ($authority.Host -notmatch '(?i)(^|\.)example\.(com|net|org)$') `
        -Message "The authentication authority still uses a placeholder host."
    Assert-Condition `
        -Condition ($backupHost -notmatch '(?i)(^|\.)example\.(com|net|org)$') `
        -Message "GOLDSRCOPS_BACKUP_HOST still uses a placeholder host."

    $postgresPasswordFile = [string]$configuration.secrets.'postgres-password'.file
    $databaseConnectionFile = [string]$configuration.secrets.'database-connection'.file
    $rconPasswordFile = [string]$configuration.secrets.'rcon-password'.file
    $grafanaAdminPasswordFile = [string]$configuration.secrets.'grafana-admin-password'.file
    $webOidcClientSecretFile = [string]$configuration.secrets.'web-oidc-client-secret'.file
    $webDataProtectionCertificateFile =
        [string]$configuration.secrets.'web-data-protection-certificate'.file
    $webDataProtectionCertificatePasswordFile =
        [string]$configuration.secrets.'web-data-protection-certificate-password'.file

    Assert-SecretFile `
        -Path $postgresPasswordFile `
        -Name "PostgreSQL password" `
        -RequiredOwnerId 0
    Assert-SecretFile `
        -Path $databaseConnectionFile `
        -Name "Database connection" `
        -RequiredOwnerId 1654
    Assert-SecretFile `
        -Path $rconPasswordFile `
        -Name "RCON password" `
        -RequiredOwnerId 1654
    Assert-SecretFile `
        -Path $grafanaAdminPasswordFile `
        -Name "Grafana admin password" `
        -RequiredOwnerId 472
    Assert-SecretFile `
        -Path $webOidcClientSecretFile `
        -Name "Web OIDC client" `
        -RequiredOwnerId 1654
    Assert-SecretFile `
        -Path $webDataProtectionCertificateFile `
        -Name "Web Data Protection certificate" `
        -RequiredOwnerId 1654
    Assert-SecretFile `
        -Path $webDataProtectionCertificatePasswordFile `
        -Name "Web Data Protection certificate password" `
        -RequiredOwnerId 1654
    Assert-SecureDirectory `
        -Path "/var/lib/goldsrcops/data-protection" `
        -Name "Web Data Protection" `
        -RequiredOwnerId 1654
    Assert-SecretFile `
        -Path $resticPasswordFile `
        -Name "Restic password" `
        -RequiredOwnerId 0
    Assert-ResticEnvironmentFile -Path $resticEnvironmentFile

    $databaseConnection = [System.IO.File]::ReadAllText($databaseConnectionFile).Trim()
    $rconPassword = [System.IO.File]::ReadAllText($rconPasswordFile).Trim()
    Assert-Condition `
        -Condition ($databaseConnection -notmatch '[\r\n]' -and
            $databaseConnection -match '(?i)(^|;)\s*Host\s*=\s*/var/run/postgresql\s*(;|$)' -and
            $databaseConnection -match '(?i)(^|;)\s*Password\s*=') `
        -Message "The database connection secret must be single-line, use the PostgreSQL Unix socket, and contain a password."
    Assert-Condition `
        -Condition (-not [string]::IsNullOrWhiteSpace($rconPassword) -and
            $rconPassword -notmatch '[\r\n"]') `
        -Message "The RCON password must be non-empty, single-line, and contain no double quote."

    & docker pull $api.image
    if ($LASTEXITCODE -ne 0) {
        throw "The digest-pinned API image could not be pulled."
    }

    & docker pull $web.image
    if ($LASTEXITCODE -ne 0) {
        throw "The digest-pinned Web image could not be pulled."
    }

    & docker pull $resticImage
    if ($LASTEXITCODE -ne 0) {
        throw "The digest-pinned restic image could not be pulled."
    }

    foreach ($observabilityImage in @(
            @{ Name = "otel-collector"; Image = [string]$collector.image },
            @{ Name = "prometheus"; Image = [string]$prometheus.image },
            @{ Name = "grafana"; Image = [string]$grafana.image }
        )) {
        & docker pull $observabilityImage.Image
        if ($LASTEXITCODE -ne 0) {
            throw "The digest-pinned $($observabilityImage.Name) image could not be pulled."
        }

        $imageUser = ((& docker image inspect `
                    --format "{{.Config.User}}" `
                    $observabilityImage.Image) -join "").Trim()
        if ($LASTEXITCODE -ne 0) {
            throw "The $($observabilityImage.Name) runtime user could not be inspected."
        }

        Assert-Condition `
            -Condition (-not [string]::IsNullOrWhiteSpace($imageUser) -and
                $imageUser -notmatch '\A(?:root|0)(?::|\z)') `
            -Message "The $($observabilityImage.Name) image must configure a non-root runtime user."
    }

    & docker run `
        --rm `
        --network none `
        --read-only `
        --cap-drop ALL `
        --security-opt no-new-privileges `
        $resticImage `
        version

    if ($LASTEXITCODE -ne 0) {
        throw "The restic image could not execute its version check."
    }

    $apiUser = ((& docker image inspect --format "{{.Config.User}}" $api.image) -join "").Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "The API image runtime user could not be inspected."
    }

    Assert-Condition `
        -Condition ($apiUser -eq "1654") `
        -Message "The API image must run as Unix UID 1654 for file-secret ownership."

    $webUser = ((& docker image inspect --format "{{.Config.User}}" $web.image) -join "").Trim()
    if ($LASTEXITCODE -ne 0) {
        throw "The Web image runtime user could not be inspected."
    }

    Assert-Condition `
        -Condition ($webUser -eq "1654") `
        -Message "The Web image must run as Unix UID 1654."

    & docker run `
        --rm `
        --network none `
        --read-only `
        --cap-drop ALL `
        --security-opt no-new-privileges `
        --entrypoint /bin/sh `
        $web.image `
        -c "test -f /app/GoldSrcOps.Web.dll && test ! -e /app/appsettings.Development.json && test ! -e /app/appsettings.Local.json"

    if ($LASTEXITCODE -ne 0) {
        throw "The Web image does not match its minimal production runtime contract."
    }

    & docker run `
        --rm `
        --entrypoint /bin/sh `
        $api.image `
        -c "test -x /app/goldsrcops-migrate && test -x /app/api-entrypoint.sh"

    if ($LASTEXITCODE -ne 0) {
        throw "The API image does not contain its migration bundle and secret-loading entrypoint."
    }

    & docker run `
        --rm `
        --env "GOLDSRCOPS_ACME_EMAIL=$($caddy.environment.GOLDSRCOPS_ACME_EMAIL)" `
        --env "GOLDSRCOPS_ALERT_RECEIVER_HOSTNAME=$configuredAlertReceiverHost" `
        --env "GOLDSRCOPS_HOSTNAME=$hostName" `
        --env "GOLDSRCOPS_WEB_HOSTNAME=$configuredWebHost" `
        --volume "${PSScriptRoot}/Caddyfile:/etc/caddy/Caddyfile:ro" `
        $caddy.image `
        caddy validate --config /etc/caddy/Caddyfile

    if ($LASTEXITCODE -ne 0) {
        throw "Caddy configuration validation failed with exit code $LASTEXITCODE."
    }

    & docker run `
        --rm `
        --network none `
        --read-only `
        --cap-drop ALL `
        --security-opt no-new-privileges `
        --volume "${PSScriptRoot}/observability/otel-collector.yml:/etc/otelcol-contrib/config.yaml:ro" `
        $collector.image `
        validate `
        --config=/etc/otelcol-contrib/config.yaml

    if ($LASTEXITCODE -ne 0) {
        throw "OpenTelemetry Collector configuration validation failed with exit code $LASTEXITCODE."
    }

    & docker run `
        --rm `
        --network none `
        --read-only `
        --cap-drop ALL `
        --security-opt no-new-privileges `
        --entrypoint /bin/promtool `
        --volume "${PSScriptRoot}/observability/prometheus.yml:/etc/prometheus/prometheus.yml:ro" `
        --volume "${PSScriptRoot}/observability/rules:/etc/prometheus/rules:ro" `
        $prometheus.image `
        check `
        config `
        /etc/prometheus/prometheus.yml

    if ($LASTEXITCODE -ne 0) {
        throw "Prometheus configuration validation failed with exit code $LASTEXITCODE."
    }
}

$mode = if ($ContractOnly) { "contract" } else { "deployment" }
Write-Host "Production Compose $mode preflight passed."
