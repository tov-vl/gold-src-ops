# GoldSrcOps

GoldSrcOps is a .NET control plane for Counter-Strike 1.6 and GoldSrc dedicated
servers. It records server reachability through A2S, detects incidents and
tracks operator actions through RCON. The community server gives players a
quick return to play with saved preferences and progression.

## Where to start

[Documentation by task](docs/README.md) | [Release index](docs/release-index.md)

| Goal | Start here |
| --- | --- |
| Join a game | Open `/play` on the public site. Use Steam or copy the connection command. In game, try `/rules` and `/menu`. |
| Understand the product | [Project brief](docs/project-brief.md), [roadmap](docs/roadmap.md) and [active backlog](docs/backlog.md) |
| Prepare a session | [Two-player protocol](docs/gameplay-pilot.md), [participant guide in Russian](docs/gameplay-pilot-participants-ru.md) and [community sessions](docs/community-growth.md) |
| Develop locally | [Quick start](#quick-local-start), [manual setup](docs/local-development.md) and [smoke tests](docs/smoke-test.md) |
| Review the design | [Architecture](docs/architecture.md), [decisions](docs/architecture-decisions.md) and [access policies](docs/security.md#endpoint-policy-matrix) |
| Operate a deployment | [Deployment](docs/deployment.md), [warning triage](docs/game-host-warning-triage.md) and [recovery](docs/postgresql-backup.md) |

## Release Status

Web v2.142.0 shipped on 2026-12-29. API remains on
[v2.138.0](docs/v2.138-public-counts.md). The game server stays bot-free.

| Component | Stable publication | Evidence |
| --- | --- | --- |
| Application | [v2.142.0](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.142.0) | [Mobile invitations and navigation](docs/v2.142-mobile-layout.md) |
| Archive trigger | [archive-trigger-v2.132.1](https://github.com/tov-vl/gold-src-ops/releases/tag/archive-trigger-v2.132.1) | [Accepted package and promotion](docs/archive-trigger-publication.md#stable-release-on-2026-12-08) |
| Player storage | [player-storage-v0.43.0](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.43.0) | [Player interface and production acceptance](docs/player-interface-0.43.0.md) |
| Team Spawns | [team-spawns-v0.1.1](https://github.com/tov-vl/gold-src-ops/releases/tag/team-spawns-v0.1.1) | [Starting directions and five-map acceptance](docs/team-spawns-0.1.1.md) |
| Adaptive Rounds | [adaptive-rounds-v0.1.0](https://github.com/tov-vl/gold-src-ops/releases/tag/adaptive-rounds-v0.1.0) | [Round transitions and production acceptance](docs/adaptive-rounds-0.1.0.md) |

The public pages show humans, bots and free slots next to total occupancy.
The published images retain their candidate version labels. See the [release process](docs/release-process.md) and [milestone history](docs/milestone-history.md).

## How it works

The ASP.NET Core API owns polling, command processing and incident delivery.
PostgreSQL stores server state, history and audit records. A separate Blazor
Web host serves public projections and keeps protected Reader and Operator
calls on the server. An optional [game event agent](docs/game-events.md)
delivers bounded events from a local outbox.

Server reachability, API availability and human activity answer different
questions. A successful poll cannot establish that a person played. See the
[monitoring design](docs/observability.md) and [acceptance evidence](docs/technical-acceptance.md).

## Prerequisites

- .NET 10 SDK compatible with the repository `global.json`.
- Docker Desktop or another Docker Engine with Compose support.
- PowerShell 7 for the development and verification commands below.
- Network access to a GoldSrc server only when running a live A2S demo.

## Quick Local Start

```powershell
.\tools\dev\new-local-jwt.ps1
.\tools\dev\start-local.ps1
```

The first command configures the Development bearer scheme and prints a local
Operator token. Keep the token for the smoke flow, but do not store it in the
repository. Local Bearer issuer/audience settings are written to ignored
`appsettings.Local.json`; the signing key remains in the project's User Secrets
store.

The second command starts PostgreSQL, waits for the container healthcheck, restores
solution packages and local .NET tools, applies EF Core migrations, and runs the
API on `http://localhost:5142`.
It prefers the repository-local SDK under `.\.dotnet\dotnet.exe` when present.

If dependencies are ready, choose the appropriate variant.

```powershell
.\tools\dev\start-local.ps1 -NoRun
.\tools\dev\start-local.ps1 -SkipDocker -SkipRestore -SkipToolRestore -SkipMigrations
```

Use `-NoRun` to prepare local dependencies and migrations without starting the API.
Use the skip flags when Docker, solution packages, tools, or migrations are already prepared.

Check `http://localhost:5142/health/ready`. To start Web, open a second terminal
at the repository root.

```powershell
dotnet run --project .\src\GoldSrcOps.Web --launch-profile http
```

Open `http://localhost:5123`. Public features depend on local configuration.
The [manual guide](docs/local-development.md) covers individual services,
local authentication and the sandbox game-event producer.

## Run Tests

```powershell
dotnet test
```

The full suite includes PostgreSQL Testcontainers tests and requires a running
Docker engine. The following filter excludes PostgreSQL integration tests.

```powershell
dotnet test --filter "Category!=PostgreSqlIntegration"
```

## Code Quality

The solution uses .NET analyzers, Meziantou.Analyzer, and `.editorconfig` rules through `Directory.Build.props`.

```powershell
dotnet restore GoldSrcOps.sln -p:AuditPipeline=true
dotnet format GoldSrcOps.sln --verify-no-changes --verbosity minimal --no-restore
dotnet build GoldSrcOps.sln --no-restore
dotnet test GoldSrcOps.sln --no-build
dotnet list GoldSrcOps.sln package --vulnerable --include-transitive
```

For job selection and dependencies see [CI](.github/workflows/ci.yml).
Use [release acceptance](docs/release-acceptance.md) for additional evidence
required at the delivery boundary.

## License

GoldSrcOps is licensed under the [MIT License](LICENSE).
