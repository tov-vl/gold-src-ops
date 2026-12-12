# Local development

Run these examples from the repository root with the [prerequisites](../README.md#prerequisites)
installed. For the standard API setup use [Quick Local Start](../README.md#quick-local-start).
Use disposable development data and a server you control for live checks.
The [smoke guide](smoke-test.md) describes the isolated verification flows.

## Manual Local Start

### 1. Start Local Infrastructure

```powershell
docker compose -f .\ops\docker-compose.yml up -d postgres
```

PostgreSQL listens on `localhost:5432`. See [local Compose settings](../ops/docker-compose.yml) for the disposable credentials.
If you also want pgAdmin, run `docker compose -f .\ops\docker-compose.yml up -d pgadmin`.
pgAdmin is then available on `http://localhost:5050`.

These credentials are intentionally weak local Development defaults. Never
reuse them outside the disposable Docker environment.

The matching connection string exists only in `appsettings.Development.json`.
Every non-Development deployment must provide `ConnectionStrings__GoldSrcOps`
through its deployment configuration or secret store.

### 2. Apply Database Migrations

```powershell
dotnet tool restore
dotnet tool run dotnet-ef -- database update `
  --project .\src\GoldSrcOps.Infrastructure `
  --startup-project .\src\GoldSrcOps.Api `
  -- --environment Development
```

### 3. Create A Local Operator Token

```powershell
.\tools\dev\new-local-jwt.ps1 `
  -Name local-operator `
  -Role Operator `
  -ValidFor 1d
```

Keep the emitted token for authenticated local requests. This command is for
Development only; production deployments must use an external OAuth 2.0 or
OpenID Connect provider.

### 4. Run The API

```powershell
dotnet run --project .\src\GoldSrcOps.Api --launch-profile http
```

The HTTP launch profile listens on `http://localhost:5142`.
Polling runs inside the API host by default. Configuration lives under `Polling` in `appsettings.json`:

- `Enabled`
- `LoopDelaySeconds`
- `QueryTimeoutMilliseconds`
- `BatchSize`
- `IncidentFailureThreshold`

Run exactly one process with `Polling:Enabled=true`. When running
multiple API instances, set `Polling__Enabled=false` on every HTTP-only replica.
Command dispatch does not share this restriction because PostgreSQL coordinates
its claims independently.

Pending commands are executed by a background worker. Configuration lives under
`CommandDispatcher`:

- `Enabled`
- `LoopDelayMilliseconds`
- `MaxConcurrency`
- `InterruptedAfterSeconds`
- `RecoveryIntervalSeconds`

Expired poll snapshots are removed by a separate bounded background worker.
Configuration lives under `SnapshotRetention`:

- `Enabled`
- `RetentionDays`
- `CleanupIntervalSeconds`
- `BatchSize`

Each pass deletes at most one batch and never modifies current server state or
incident history. See [docs/snapshot-retention.md](snapshot-retention.md)
for validated ranges, cutoff semantics, metrics, and deployment guidance.

RCON dispatch configuration lives under `Rcon`:

- `TimeoutMilliseconds`
- `MaxResponseLength`
- `ResponseDrainMilliseconds`
- `MaxResponseDatagrams`
- `MaxResponseBytes`

See [docs/rcon.md](rcon.md) for secret-reference formats, dispatch flow,
validated receive bounds, and current RCON limits.

Check the [endpoint policy matrix](security.md#endpoint-policy-matrix)
for anonymous projections, feature switches, probe access and protected
operations. See [route registration](../src/GoldSrcOps.Api/Program.cs) for the
API surface. Register the server paused (`isEnabled: false`) to review its
configuration before polling. Server creation accepts an optional UUID
`Idempotency-Key`.

Per-server incident history defaults to 50 records and accepts an explicit
`limit` from 1 through 200.
Recent Activity accepts limits from 1 through 100. Its opaque pagination
cursors are bound to the selected limit, server, event type, and time window;
clients must return a cursor unchanged and use the response's `previousCursor`
or `nextCursor` value for bounded navigation.
The authenticated Alert Delivery view reports whether the worker is enabled,
current pending, processing, and dead-letter counts, the oldest pending event,
and the snapshot time. Pending work has a separate bounded Reader view with an
opaque cursor and linked incident state. Manual replay remains in the existing
Operator-only dead-letter workflow.

After registering an enabled server, the background poller will update
`/api/servers/{id}/status` once the next polling pass succeeds. A paused
registration remains out of polling and incident evaluation until an Operator
enables it separately.
After repeated failed polls, the poller opens an availability incident. A later successful poll closes it.
Queued commands are claimed and executed automatically. Workers may process
different servers in parallel, but PostgreSQL serialization permits only one
`Running` command per server. Interrupted commands are failed without an
automatic retry because RCON commands are not idempotent.

`/metrics` exposes ASP.NET Core, runtime, and GoldSrcOps application metrics in
Prometheus format. Application metrics cover polling runs, server poll attempts
by result, incident transitions, alert enqueueing, delivery, retry, dead-letter,
backlog, and replay outcomes, queued, dispatched, completed, and recovered
commands, plus snapshot-retention runs, deletions, failures, and duration.
Dead-letter replay uses only the bounded `accepted`, `idempotent`, `conflict`,
and `invalid` result labels; request IDs, event IDs, subjects, and reasons never
become metric dimensions.

See the [API project](../src/GoldSrcOps.Api/GoldSrcOps.Api.csproj) for package versions. OTLP metrics export is
disabled by default for development and tests and enabled by the production
Compose contract with validated endpoint, protocol, export interval, and
timeout settings. Production Prometheus scrapes only the Collector; the
authenticated `/metrics` contract remains available for authenticated diagnostics. The accepted prerelease risk and migration
path are recorded in Architecture Decisions 12 and 17.

For a private gRPC Collector endpoint, enable the exporter with:

```text
Telemetry__Otlp__Enabled=true
Telemetry__Otlp__Endpoint=http://otel-collector:4317
Telemetry__Otlp__Protocol=grpc
Telemetry__Otlp__ExportIntervalMilliseconds=60000
Telemetry__Otlp__ExportTimeoutMilliseconds=30000
```

`http/protobuf` is also supported. The endpoint must be an absolute HTTP or
HTTPS URL without user information, query, or fragment. Export timeout cannot
exceed the export interval.

### 5. Run The Public Dashboard

With the API running, start the Blazor Web App in a second terminal:

```powershell
dotnet run --project .\src\GoldSrcOps.Web --launch-profile http
```

The public dashboard is available at `http://localhost:5123`. Development uses
`http://localhost:5142` as its API base URL. The browser receives only the
sanitized public projection; API access happens from the server-rendered web
host. Its production image and hardened runtime contract are exercised with
`pwsh -NoProfile -File .\tools\smoke\web-container.ps1`.

The public page offers a 24-hour view with hourly buckets and a seven-day view
with six-hour buckets. Percentages use only recorded A2S probes; missing buckets
remain visible as unknown and are excluded from the percentage. This game-server
reachability history is separate from external API uptime and does not activate
or prove an SLO.

The Reader portal is disabled by default. To exercise OIDC locally, configure
a confidential Web client whose callback is
`http://localhost:5123/signin-oidc`, configure the API to accept the same
issuer and audience, then store the development-only Web settings in User
Secrets:

```powershell
dotnet user-secrets set --project .\src\GoldSrcOps.Web "Authentication:Enabled" "true"
dotnet user-secrets set --project .\src\GoldSrcOps.Web "Authentication:Authority" "https://identity.example.com/"
dotnet user-secrets set --project .\src\GoldSrcOps.Web "Authentication:Audience" "goldsrcops-api"
dotnet user-secrets set --project .\src\GoldSrcOps.Web "Authentication:ClientId" "goldsrcops-web"
dotnet user-secrets set --project .\src\GoldSrcOps.Web "Authentication:RoleClaimType" "https://identity.example.com/claims/roles"
```

Supply `Authentication:ClientSecret` separately through the development
secret store. Keep the value out of commands, history and tracked files.
The identity provider must put the configured role claim in both the ID token
used by Web and the access token validated by API. See
[docs/v2.4-reader-portal.md](v2.4-reader-portal.md).

An account with the `Operator` role and a stable `sub` claim can open the
command-history action for a controlled server and queue one `say` message.
The Web host validates antiforgery state and consumes a subject- and
server-bound confirmation once before forwarding the request. Because RCON
cannot prove whether an uncertain transport outcome executed, the Web host
never retries the submission automatically; inspect command history first.

## Local Smoke Flow

After the API is running:

```powershell
$baseUrl = "http://localhost:5142"
$token = Read-Host "Local development token" -MaskInput
$headers = @{ Authorization = "Bearer $token" }

Invoke-RestMethod "$baseUrl/health/live"
Invoke-RestMethod "$baseUrl/health/ready"
((Invoke-WebRequest "$baseUrl/metrics" -Headers $headers).Content -split "`n") |
  Select-Object -First 10
```

For the remaining steps use a test server you control. Replace `game.example.invalid`
with its host before registration.

```powershell
$body = @{
  name = "Local test server"
  host = "game.example.invalid"
  queryPort = 27015
  rconPort = $null
  pollIntervalSeconds = 30
  notes = "Live smoke test target"
  isEnabled = $false
} | ConvertTo-Json

$server = Invoke-RestMethod `
  -Method Post `
  -Uri "$baseUrl/api/servers" `
  -ContentType "application/json" `
  -Headers $headers `
  -Body $body

Invoke-RestMethod "$baseUrl/api/servers/$($server.id)" -Headers $headers

$patch = @{
  expectedRevision = $server.revision
  name = "Local test server"
  host = "game.example.invalid"
  queryPort = 27015
  rconPort = $null
  pollIntervalSeconds = 45
  notes = "Updated smoke test target"
} | ConvertTo-Json

$server = Invoke-RestMethod `
  -Method Patch `
  -Uri "$baseUrl/api/servers/$($server.id)" `
  -ContentType "application/json" `
  -Headers $headers `
  -Body $patch

```

Bind an RCON alias while monitoring is paused, then enable monitoring and queue
a command without a local secret. The background dispatcher fails it safely
unless both an RCON port and a resolvable secret reference are configured:

```powershell
$credential = @{
  expectedServerRevision = $server.revision
  expectedCredentialRevision = 0
  secretAlias = "server_rcon"
} | ConvertTo-Json

$boundCredential = Invoke-RestMethod `
  -Method Put `
  -Uri "$baseUrl/api/servers/$($server.id)/credentials/rcon" `
  -ContentType "application/json" `
  -Headers $headers `
  -Body $credential

Invoke-RestMethod -Method Post -Uri "$baseUrl/api/servers/$($server.id)/enable" `
  -Headers $headers

$command = @{
  message = "hello from GoldSrcOps"
} | ConvertTo-Json

$queued = Invoke-RestMethod `
  -Method Post `
  -Uri "$baseUrl/api/servers/$($server.id)/commands/say" `
  -ContentType "application/json" `
  -Headers $headers `
  -Body $command

$deadline = (Get-Date).AddSeconds(10)
do {
  Start-Sleep -Milliseconds 500
  $execution = Invoke-RestMethod "$baseUrl/api/commands/$($queued.id)" -Headers $headers
} while ($execution.status -in @("Pending", "Running") -and (Get-Date) -lt $deadline)

$execution
Invoke-RestMethod "$baseUrl/api/servers/$($server.id)/commands?limit=10" -Headers $headers
```

To execute a real RCON command, use a server you control, set `rconPort`, and
store its password under the dedicated `RconSecrets:server_rcon` configuration
key. Supply it privately through Development User Secrets or the equivalent
`RconSecrets__server_rcon` environment setting before startup. Do not paste
credentials into shell history or tracked settings.

Both sources resolve the API alias `server_rcon` to the internal canonical
reference `rcon-secret://server_rcon`. Arbitrary `env://`, `config://`, and
`dev-secrets://` references are intentionally rejected.

For real dispatch, use the guarded helper and run `-WhatIf` before removing it:

```powershell
.\tools\smoke\rcon-live.ps1 `
  -ServerId $server.id `
  -AcknowledgeOwnedServer `
  -WhatIf
```

Never run the command dispatch smoke against a public server you do not own.

Continue with monitoring reads:

```powershell
Start-Sleep -Seconds 10

Invoke-RestMethod "$baseUrl/api/servers/$($server.id)/status" -Headers $headers
Invoke-RestMethod "$baseUrl/api/servers/$($server.id)/snapshots?limit=10" -Headers $headers
Invoke-RestMethod "$baseUrl/api/dashboard/overview" -Headers $headers
Invoke-RestMethod "$baseUrl/api/servers/$($server.id)/incidents" -Headers $headers
```

## Sandbox Game-Event Agent

The v2.10 companion Worker keeps source identity, sequence allocation, and
exact request bytes in a bounded local SQLite outbox. Its local file spool lets
the sandbox AMX Mod X/ReAPI sample publish bounded source events without owning
OAuth credentials or HTTP retry state. The plugin, delivery, and spool import
are disabled by default, and no real machine credentials are included.

Exercise the producer/import boundary with the repository fixture:

```powershell
dotnet run --project .\src\GoldSrcOps.GameEventAgent -- spool-write --file "$PWD\samples\game-event-agent\round-ended.json"
dotnet run --project .\src\GoldSrcOps.GameEventAgent -- import-spool
dotnet run --project .\src\GoldSrcOps.GameEventAgent -- status
```

`enqueue --file` remains available as a direct SQLite-outbox smoke command.

Compile the sandbox game plugin with the pinned, hash-verified AMX Mod X and
ReAPI toolchain:

```powershell
pwsh -NoProfile -File .\tools\smoke\amxx-game-event-producer.ps1
```

Prepare the dormant Linux pilot bundle, first as a no-write plan and then from
a tracked-clean revision:

```powershell
pwsh -NoProfile -File .\tools\release\build-game-event-pilot-bundle.ps1 -Plan
pwsh -NoProfile -File .\tools\release\build-game-event-pilot-bundle.ps1 `
  -BundleVersion 2.11.0-pilot.1
```

The output remains under ignored `artifacts/` and is not installed. The bundle
contains no machine credential and all producer, spool-import, and delivery
gates remain false. See
`samples/amxmodx-game-event-producer/README.md` for its default-off
configuration, event semantics, and filesystem limitations, and
`docs/v2.11-game-event-pilot.md` for bundle verification, plan-only host
installation, and the separate activation boundary.

An authenticated Reader can inspect the bounded local product projection at
`GET /api/servers/{serverId}/game-events?limit=50` or through the server's
`Events` view. It contains only completed-round time, map, and aggregate
player/bot counts; ingestion identities and raw inbox metadata remain internal.
This view does not imply that the producer or delivery path is enabled in
production.

See `docs/game-events.md` for delivery classification, bounded configuration,
spool crash recovery, and the boundary between this local sandbox and later
production provisioning.


## Run The Spike

Use the [A2S spike](a2s-spike.md) against an authorized test server. Replace
the example hostname. The host and port can be combined or passed separately.

```powershell
dotnet run --project .\src\GoldSrcOps.A2SSpike -- game.example.invalid:27015 --timeout 5000 --encoding windows-1251
dotnet run --project .\src\GoldSrcOps.A2SSpike -- game.example.invalid 27015
```

A successful query reports the server, endpoint, engine, map, player and bot
counts, game folder, protocol, environment, visibility, VAC flag, version and
latency. See the [protocol reference](https://developer.valvesoftware.com/wiki/Server_queries?uselang=en).
