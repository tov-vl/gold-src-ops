# GoldSrcOps Backlog

This backlog tracks completed milestones and the next reviewable development or
release steps.

## Next Priorities

The 2026-12-09 planning baseline is `main` at `d2a8f4e`, which includes the
isolated Steam map-cycle acceptance. The
[current roadmap](roadmap.md) owns scope, dependencies and completion criteria.
The records below retain historical release evidence.

1. When two independent human participants/accounts are available: run one
   controlled gameplay pilot, then select at most one map/spawn or mechanic
   improvement from its findings. The [session protocol](gameplay-pilot.md) and
   [result template](templates/gameplay-pilot-result.md) and
   [Russian participant brief](gameplay-pilot-participants-ru.md) are prepared; no human
   acceptance is claimed until a session is actually recorded.
2. Keep the [manual first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
   and the Steam map-cycle regression in the client-lab suite. Run the relevant
   signed one-attempt scenario when a change affects public entry, first-spawn
   hints or map re-entry. See the
   [client-lab roadmap](roadmap.md#client-lab-evidence-and-updater-recovery).
3. Use the accepted [engine release channel](client-updater-recovery.md#engine-release-target-acceptance-on-2026-12-09)
   and offline updater recovery procedures during relevant client maintenance.
   Maintain hourly Archive, daily PostgreSQL backups and weekly
   player-data backups. Follow their runbooks when a new slot or recovery
   check fails.

Further monitoring UI, plugins and infrastructure need a concrete operator
or player problem. Bots and 24-hour human activity aggregation remain deferred.

## Current Status

Accepted: CI changes in
[PR #633](https://github.com/tov-vl/gold-src-ops/pull/633),
[PR #634](https://github.com/tov-vl/gold-src-ops/pull/634) and
[PR #635](https://github.com/tov-vl/gold-src-ops/pull/635). Full CI on `main`
took 21m 09s before #633 and 11m 11s, 11m 23s and 12m 25s after the three
merges. The paired addon/nVault step fell from 100 s to 58 s after #634.
Engine Smoke failure checks fell from 123 s to 100 s after #635. The
[roadmap timing record](roadmap.md#ci-timing-after-prs-633-635) has the per-run
results and the next comparison.

[PR #602](https://github.com/tov-vl/gold-src-ops/pull/602) added
[offline first-spawn evidence verification](../tools/client-lab/README.md#offline-first-spawn-evidence)
to `main`.
The isolated 0.40.0 auto-team scenario has retained frame and server evidence.
On 2026-12-04 the manual-join scenario also passed on the isolated 0.40.0
profile and in one public `de_dust2` run. The isolated observer confirmed both
selections before spawn and stable team, class and loadout afterwards. The
public run verified OpenGL, first spawn, `/rules` and `/guns`, with no late
class overlay in 67 frames over 22 seconds. The one-attempt runner and a
redacted late-menu replay are covered by the Windows policy suite.
The 2026-12-05 public run also passed with the updated Russian title classifier.
The [roadmap records the public confirmation and frame regressions](roadmap.md#client-lab-evidence-and-updater-recovery).
The [2026-12-07 single-client run](roadmap.md#single-client-public-acceptance-on-2026-12-07)
verified OpenGL, first spawn, `/rules` and `/guns` in Russian on `7256b4a`,
with zero team or class choices after spawn. The two-player pilot remains open.

[PR #622](https://github.com/tov-vl/gold-src-ops/pull/622) accepted the
[isolated map-cycle Steam re-entry](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09).
The first spawn on `de_dust2` restored AK-47 and Desert Eagle with no repeat
weapon selection. First spawn and movement followed map load by 3.441 and
7.303 seconds. Full PR and main CI passed.

[PR #604](https://github.com/tov-vl/gold-src-ops/pull/604) and
[PR #605](https://github.com/tov-vl/gold-src-ops/pull/605) completed the
[offline updater archive procedure](client-updater-recovery.md#offline-reconciliation-after-interruption).
The 69 client-lab tests, eight disposable interruption rehearsals and the
real Plan-expiry checks passed. The [push CI on `1e3c610`](https://github.com/tov-vl/gold-src-ops/actions/runs/47154674125)
passed all nine applicable jobs.

Accepted: [private Steam rejoin in the client lab](client-lab.md#live-steam-acceptance-on-2026-11-22).
Two owned client launches had server-confirmed Steam authorization for one
account and independently verified OpenGL. The first authorized spawn after
reconnect restored AK-47 and Desert Eagle before any repeat selection.
The paired run used the isolated 0.40.0 addon and nVault. The two-player
gameplay pilot remains a separate milestone.

[Player storage 0.40.0](player-storage-0.40.0-release.md) completed production
R3 acceptance and same-byte stable promotion. The paired addon and i386
nVault passed full PR/main CI, a host storage probe, independent runtime
acceptance and independent Recover of both closed backups. The
[process durability implementation](player-data-durability-implementation.md)
retains the original seven-assertion failure and SIGKILL recovery evidence.
The weekly backup policy, Archive observation and human gameplay pilot have
their own scope and acceptance gates.

The [local 0.40.0 recovery check](game-player-data-backup.md#проверка-восстановленного-tar-одной-командой)
uses the stable addon and nVault to check a previously recovered TAR in an
isolated engine. Synthetic engine acceptance covers a valid copy and a
deliberate mismatch. Fast CI tests cover TAR admission and closed-vault bounds.

Prepared: [two-player gameplay pilot](gameplay-pilot.md), with a
30-45 minute sequence, fresh installed-baseline gate, seventeen scenarios,
explicit conditional cases, result form and one-follow-up decision rule.
This preparation is ready for two independent players. The
[Archive observation](archive-trigger-progress.md#seven-day-assessment-on-2026-11-22)
and stable publication are complete.

Accepted: [parallel server telemetry acceptance](telemetry-server-isolation-acceptance.md)
through [PR #561](https://github.com/tov-vl/gold-src-ops/pull/561). Full PR/main CI,
independent downloaded-artifact verification and separate local replays passed.
Two concurrent agents retained independent queues/sources/sequences; the healthy
server progressed during the other's HTTP 503 outage and after a cross-server
HTTP 403 without a write. Recovery produced six distinct rows with separated
Reader histories. Existing delivery/queue regressions passed. Production and
Archive observation remain separate from this technical acceptance.

Accepted: [telemetry queue recovery acceptance](telemetry-queue-recovery-acceptance.md)
through [PR #559](https://github.com/tov-vl/gold-src-ops/pull/559). Full PR/main CI,
independent downloaded-artifact verification and separate local replays passed.
Concurrent import/delivery preserved a deferred native record at capacity,
drained three events after restart without duplicates, and retained one conflict
across a second process while two other records reached PostgreSQL and Reader.
Existing delivery regressions passed. Roadmap records the accepted technical
baseline and unfinished Archive assessment; production worker/policy and human
gameplay acceptance remain separate.

Accepted: [native gameplay telemetry acceptance](native-telemetry-acceptance.md)
through [PR #557](https://github.com/tov-vl/gold-src-ops/pull/557). Full PR/main CI,
independent downloaded fixture/diagnostic verification and separate local replays
of both runs' native inputs passed. The actual agent, HTTP/JWT API, disposable
PostgreSQL and Reader projection accepted ordinary delivery, lost acknowledgement
and unavailable API with restart without duplicates. The full CI step retains
bound telemetry receipts for seven days. Production, Archive and real-player
acceptance remain separate.

Accepted: [natural round objective engine acceptance](round-objectives-engine-acceptance.md)
through [PR #555](https://github.com/tov-vl/gold-src-ops/pull/555). The unchanged
managed profile passed real C4 explosion/defuse and 150-second round expiry,
then native restart, loadout/protection/statistics continuity and one producer
record per completed round. All 26 cases / 55 markers, seventeen runner tests
and five precise negative controls passed. Full PR/main CI and independent
downloaded fixture/evidence verification passed. Real-player acceptance remains
separate. No game profile, addon, producer, client laptop or Archive runtime
was changed.

Accepted: [round.ended producer engine acceptance](round-ended-producer-engine-acceptance.md)
through [PR #553](https://github.com/tov-vl/gold-src-ops/pull/553). The real
round-end/restart hooks, roster snapshots, deduplication, backpressure and
filesystem failures passed: 23 cases / 46 markers, fifteen runner tests and four
precise negative runs. Full PR/main CI and independently downloaded artifacts
passed. The existing agent imported ten native records and rejected five
malformed controls with delivery disabled. Producer/schema semantics are
preserved; human activity and production acceptance remain separate. No runtime
was changed.

Accepted: [automated multiplayer technical acceptance](automated-multiplayer-acceptance.md)
through [PR #551](https://github.com/tov-vl/gold-src-ops/pull/551). Native protection,
automatic/disabled respawn and three-client state isolation passed with the
existing combat/persistence suite: 22 cases / 42 markers, fourteen runner
regressions and three real negative checks. Full PR/main CI and independent
downloaded fixture/evidence acceptance passed, including retained negative logs
and owned-container cleanup. The two-human gameplay pilot remains separate.
Game server, addon version, client laptop and Archive runtime were preserved.

Accepted: [external Archive trigger rc.4](archive-trigger-progress.md#rc4-candidate-and-r3-acceptance).
Product PR #549, full PR/main/candidate CI, signed publication, independent ZIP
and extracted-package checks passed. The retained-ledger R3 accepted the real
credential gate, reused API/Web, no-write probe, controlled Archive and two natural
hourly slots with independent Recovery of each exact object. Observer metrics,
Operator overview/detail/eight-source report and final runtime acceptance passed.
The external timer is enabled; legacy scheduling is disabled. Thirteen other
containers, the existing credential/identity, prior packages and the earlier
Verified claim/history were preserved. The
[follow-up seven-day assessment](archive-trigger-progress.md#seven-day-assessment-on-2026-11-22)
passed. [Stable publication](archive-trigger-publication.md#stable-release-on-2026-11-22)
verified the signed tag and byte-identical assets independently.

Released: [Archive trigger 2.132.1](archive-trigger-publication.md#stable-release-on-2026-12-08).
The [rc.2 R3 acceptance](archive-trigger-progress.md#21321-r3-acceptance-on-2026-12-08)
verified the retained ledger, rollback package, two automatic slots and
independent Recovery of the second. Full stable tag CI passed. Independent
download matched both assets byte for byte with the accepted candidate.

Accepted: [2026-12-05 forward Archive resumption](archive-trigger-rollout.md#forward-archive-resumption-on-2026-12-05).
The retained ledger preserves the original `Unknown` claim and transitions.
Both natural slots in the new generation passed independent Recovery with the
same stable component and existing roles. The runbook records the remaining
unconfirmed interval.

Prepared: [Archive reliability decision](archive-trigger-decision.md) and
[implementation plan](archive-trigger-implementation-plan.md). A read-only
seven-day audit found 25 successful scheduled jobs/receipts but a 6h 44m median
interval and a three-hour age breach for 54.50% of the reconstructed window.
The selected external timer retains the existing GitHub writer and requires
durable claims, single-owner cutover and explicit new credential approval.
No new service, credential, dispatch, source audit, production change or release
was performed by this planning stage.

Completed: [v2.131 Operator command dispatcher health](v2.131-operator-command-dispatch-health.md)
is released and installed. The read-only API, detail page, eighth overview card
and eighth report source expose existing progress and warnings together.
Required CI, immutable publication, independent API/Web and authenticated
browser/download acceptance passed. Thirteen other containers and protected
configuration were preserved. Stable reused candidate bytes without rebuilding.
Command execution, monitoring policy, game/agent and Archive cadence stayed unchanged.

Completed: [v2.130 command dispatcher liveness](v2.130-command-dispatch-liveness.md)
is released and installed. Private cycle metadata, three held warnings and five
panels distinguish empty-queue progress, repeated exceptions, stalls and missing
observation. Required CI, immutable publication, API/monitoring continuity,
later natural progress and isolated IRM Resolved acceptance passed. Fourteen
other containers and protected unrelated files were preserved. Stable reused
accepted digests without rebuilding. Command claiming/recovery/concurrency,
credentials, Web/receiver, game/agent and Archive cadence stayed unchanged.

Completed: [v2.129 retention in the Operator report](v2.129-retention-health-report.md)
is released and installed. The bounded UTF-8 attachment now includes all seven
independent sources, retention cycle metadata and its three existing warnings.
Required CI, immutable publication, Web-only runtime and actual authenticated
download acceptance passed. Fourteen other containers and protected configuration
were preserved; stable reused accepted digests without rebuilding. Retention
behavior/settings, monitoring policy, credentials, game/agent and Archive cadence
stay unchanged.

Completed: [v2.128 Operator retention health](v2.128-operator-retention-health.md)
is released and installed. Operator retention health now shows cleanup cycle
metadata and the three existing warning states on a detail page and seventh
overview card. Independent API/Web and authenticated browser acceptance passed;
thirteen other containers and protected configuration were preserved. Stable
reused accepted digests without rebuilding. The six-source download, retention
behavior/settings, monitoring policy, credentials, game/agent and Archive cadence
stay unchanged.

Completed: [v2.127 snapshot retention liveness](v2.127-retention-liveness.md)
is released and installed. Independent cycle metadata and three held warnings
separate empty success, repeated errors, stopped progress and unavailable data.
Required CI, immutable publication, API/monitoring continuity, a later natural
cleanup cycle and isolated IRM Resolved acceptance passed. Fourteen other
containers and protected unrelated files were preserved. Stable reused accepted
digests without rebuilding. Retention policy/batch/delay, Archive cadence,
credentials, Web/receiver, game and agent stayed unchanged.

Completed: [v2.126 complete Operator report](v2.126-complete-health-report.md)
is released and installed. All six sources retain independent times, metadata
precision, failure isolation and disabled access. Required CI, immutable
publication, Web-only runtime and actual authenticated UTF-8 download acceptance
passed. Fourteen other containers and protected configuration were preserved;
stable reused accepted candidate digests without rebuilding. Workers, providers,
permissions, monitoring, game/agent and Archive cadence were unchanged.

Completed: [v2.125 incident delivery overview](v2.125-incident-delivery-health.md)
is released and installed. Outbox and receiver cards retain independent queue
snapshots, configured/disabled access and worker/CatchUp modes. Required CI,
immutable publication, Web-only runtime and actual Operator Refresh/detail
acceptance passed. Fourteen other containers and monitoring configuration were
preserved. Stable reused all candidate digests without rebuilding. Workers,
permissions, providers, game/agent and Archive cadence stayed unchanged.

Completed: [v2.124 Operator operations health overview](v2.124-operator-health-overview.md)
is released and installed. Four existing sources retain independent freshness,
observation/rule times, fixed detail links and explicit Unknown/Stale. Concurrent
reads, caller cancellation, role denial and JS-disabled desktop/mobile behavior
passed. Required CI, immutable publication, Web-only runtime and actual Operator
Refresh/detail acceptance passed. Fourteen other containers and monitoring
configuration were preserved; stable reused all candidate digests without rebuild.
API, permissions, providers, game/agent and Archive cadence stayed unchanged.

Completed: [v2.123 polling in the Operator report](v2.123-operator-polling-report.md)
is released and installed. The bounded UTF-8 attachment preserves three
independent health sources, polling progress and all three existing rule states.
Required CI, immutable publication, Web-only continuity and actual authenticated
download acceptance passed. Fourteen other containers, API identity and protected
monitoring configuration were preserved; stable promotion reused accepted digests
without rebuilding. Permissions, game/agent and Archive cadence were unchanged.

Completed: [v2.122 Operator polling health](v2.122-operator-polling-health.md)
is released and installed. The bounded read-only page and Operator-only API
separate worker progress from three existing warning evaluations. Required CI,
immutable publication, API/Web-only continuity and authenticated browser Refresh
acceptance passed. Thirteen other containers and monitoring configuration were
preserved; stable promotion reused all three accepted digests without rebuild.
Game/agent, permissions and hourly :53 Archive cadence were unchanged.

Completed: [v2.121 A2S polling liveness](v2.121-polling-liveness.md) is released
and installed. Cycle progress, worker errors, stale observations and disabled
replicas stay distinct from A2S server failures. Private Grafana provisioning,
three held warnings, independent API-only runtime acceptance and isolated IRM
firing/resolved provider acceptance passed. Fourteen other captured containers
were retained; stable promotion reused accepted digests without rebuilding.
Game/agent, permissions and the hourly :53 Archive cadence were unchanged.

Completed: [v2.120 Archive health in the Operator report](v2.120-operator-archive-report.md)
is released and installed. The bounded UTF-8 attachment retains independent
game-host and Archive observations, timestamps, Unknown/Stale and all four
Archive rule states. Required CI, published digest checks, Web-only runtime and
actual Operator download acceptance passed. All 14 other captured containers
and monitoring configuration were preserved; stable promotion did not rebuild.
Archive scheduling, keys, policies, game and agent were not changed.

Completed: [v2.119 bounded Archive completeness diagnostics](v2.119-archive-completeness.md)
is released as an operational component. Protected PR/main CI, signed immutable
package/download verification and same-byte stable promotion passed. One new
read-only audit independently reproduced all eight missing source minutes and
their precise neighbors, plus separate scheduled/manual receipt coverage. The
original draft target remains missed. Exporter pin, SLI policy, schedules,
thresholds, credentials and application/game runtimes were preserved.

Completed: [v2.118 Archive health in the Operator portal](v2.118-archive-health.md)
is released and installed. The separate Operator-only page projects schedule age,
observer freshness and four existing warning states through bounded private
Prometheus reads and the BFF. Explicit Unknown/Stale handling, authorization,
static Refresh, desktop/mobile browser checks, independent API/Web runtime and
actual Operator acceptance passed. The other 13 captured containers and existing
monitoring configuration were preserved; stable promotion reuses the accepted
digests. Archive writes, policies, schedules, credentials and game/agent stay
outside this R1 slice.

Completed: [v2.117 Archive reliability](v2.117-archive-reliability.md) is released
and installed. Scheduled exports request 24 hours; an independent ten-minute
public-API observer tracks the last accepted schedule success and feeds four
held warnings through existing IRM/email. Exact-head CI, immutable same-byte
candidate/stable publication, a 24-hour Archive with independent read-only
Recovery, runtime continuity, a natural timer cycle and isolated Resolved canary
acceptance passed. Manual defaults, exporter pin, keys and writer serialization
stay fixed. This mitigates delayed events without promising hourly GitHub delivery,
complete source coverage or an achieved SLO.

B2 availability key rotation on 10-11 November passed replacement read/write,
actual scheduled Archive/readback, exact old-key retirement and post-retirement
read/write checks. The owner retained protected history and marked old records
Retired. The four-date Operator update also passed independent runtime,
monitoring and authenticated browser acceptance with the same API image and
all 14 other captured containers preserved. See the
[rotation evidence and limits](b2-availability-key-rotation-20261110.md).
Future ordinary cadence remains an observation follow-up under v2.117.

Completed: [v2.116 recorded credential expiry notifications](v2.116-credential-notifications.md)
is released and installed. Four fixed purposes reuse the existing date evaluation
and private IRM/email path. API-only digest rollout, monitoring reload, independent
runtime/policy checks and isolated firing/resolved provider acceptance passed.
All 14 other captured containers and the existing notification state were retained;
same-digest stable promotion passed. Key rotation and archive scheduling remain
separate operations. No live credential failure or inbox-receipt claim is made.

Completed: [v2.115 minute-precision expiry](v2.115-minute-credential-expiry.md)
is released and installed. The Operator register shows two previously checked
B2 minute records without invented seconds and retains their actual verification
time. Conservative warning boundaries, independent runtime/browser acceptance
and same-digest stable promotion passed. Only API/Web changed; all 13 other
captured containers were preserved. Key rotation and scheduler/secret changes
remain separate operations.

Completed: [v2.114 credential expiry metadata](v2.114-credential-expiry.md)
is released and installed. The Operator-only four-purpose register passed exact
deadline/7/30-day fixtures, independent runtime and actual browser acceptance,
and same-digest stable promotion. Only API/Web changed; all 13 other captured
containers were preserved. Grafana dates were verified; that rollout left B2
metadata Unknown. The later v2.115 fills its provider-checked minute records.
No rotation or notification-policy change was made.

Completed: [v2.113 Operator health report](v2.113-operator-health-report.md)
is released and installed. The bounded, Operator-only UTF-8 download passed
actual browser/file acceptance, runtime checks and same-digest stable promotion.
Only Web changed; API/contracts, monitoring policies and all 14 other captured
containers were preserved. That rollout retained the accepted v2.111 API.

Completed: [v2.112 Operator warning guidance](v2.112-operator-warning-guidance.md)
is released and installed. Static first checks, preservation notes and fixed
runbook links cover the existing 17 warnings and Unknown/Stale snapshots.
Only Web runtime changed; that rollout retained the accepted v2.111 API.

Client acceptance on 2026-11-08: fresh RU/EN `/guns` trials passed the required
OpenGL, nine-frame UI, controls, respawn/loadout and cleanup gates. Both new
receipts retain their original raw results; the earlier UI-only campaign is
unchanged. See [weapons acceptance](client-guns-acceptance.md#fresh-renderer-required-matrix-accepted-on-2026-11-08).
No addon or production rollout was needed. Subsequent same-day signed
maintenance archived only the two accepted weapons requests, preserving all
results and frames. Sequence is 33 at revision 16 with unchanged runner bytes;
the client queue is six of eight, leaving two slots for a later campaign.

Backup acceptance on 2026-11-08: the scheduled weekly copy completed verified
capture and Archive/readback registration. A separate isolated AMXX exercise
passed two engine starts, each checking all 43 records through native reads and
addon 0.39.0 loaders. Source files, all 23 backup ledger records and game/agent
process identities were preserved. See the [weekly-copy acceptance](player-backup-weekly-20261108.md).
This closes the engine gate for this retained copy; no production restore or
new off-host Recover was performed.

Completed:

- Repository and solution initialized.
- A2S spike implemented in `src/GoldSrcOps.A2SSpike`.
- `A2S_INFO` live query verified.
- README and spike documentation added.
- ASP.NET Core API skeleton added.
- Domain/Application/Contracts/Infrastructure projects added.
- A2S client moved into Infrastructure behind `IGoldSrcServerQueryClient`.
- Initial domain entities added.
- PostgreSQL Docker Compose file added.
- EF Core DbContext and initial migration added.
- Health endpoints and initial server registration/status endpoints added.
- Background polling service added.
- Successful and failed poll attempts update `ServerCurrentState`.
- Every poll attempt writes a `PollSnapshot`.
- Availability incident detection added.
- `GET /api/incidents/open`, `GET /api/incidents/{id}`, and bounded
  `GET /api/servers/{id}/incidents?limit=` added.
- Unit tests added for incident open/close transitions.
- Code style and static analysis configured through `.editorconfig`, `Directory.Build.props`, and Meziantou.Analyzer.
- `GET /api/servers/{id}/snapshots?from=&to=&limit=` added.
- `GET /api/dashboard/overview` added.
- Unit tests added for monitoring read aggregation and snapshot query defaults.
- Integration tests added for `POST /api/servers` and `GET /api/servers/{id}/status`.
- Unit tests added for A2S packet parsing with captured byte arrays.
- Unit tests added for core server state transition rules.
- GitHub Actions CI added for format, build, test, and package vulnerability checks.
- Docker-based smoke-test notes added for polling against a live server.
- API integration tests added for snapshot history and dashboard overview.
- Readiness health check validates database connectivity.
- `GET /metrics` exposes ASP.NET Core, runtime, and application polling metrics in Prometheus format.
- Deterministic polling integration tests added with fake A2S query responses and EF-backed repositories.
- Integration tests cover incident opening after repeated polling failures.
- Architecture overview and runtime flow diagrams added to `docs/architecture.md`.
- PostgreSQL-backed integration tests added with Testcontainers and EF Core migrations.
- `PATCH /api/servers/{id}` added for editing server connection details and polling settings.
- `POST /api/servers/{id}/enable` and `POST /api/servers/{id}/disable` added.
- Disabled servers are skipped by background polling and covered by deterministic integration tests.
- Local startup and migration workflow documented in README and smoke-test docs.
- `tools/dev/start-local.ps1` added for local PostgreSQL startup, EF migration, and API launch.
- `ServerCredential` added with external secret references instead of persisted plaintext secrets.
- `CommandExecution` added with command type, status, payload, requester, and execution timestamps.
- Command and credential endpoints added for RCON credential metadata, queuing commands, and reading command history.
- PostgreSQL migration added for `server_credentials` and `command_executions`.
- Unit, API integration, and PostgreSQL-backed integration tests added for the command foundation.
- `IRconCommandExecutor` boundary added for safe command dispatch.
- Pending commands are executed by a background dispatcher that transitions them through `Running` into `Succeeded` or `Failed`.
- Deterministic tests cover successful fake dispatch, executor failure, timeout, missing RCON port, lost completion claims, and PostgreSQL status persistence.
- RCON credentials now use validated aliases stored as canonical `rcon-secret://<alias>` references.
- Secret resolution is restricted to the dedicated `RconSecrets:<alias>` namespace; arbitrary environment and configuration keys are rejected.
- Live GoldSrc RCON client added behind `IRconCommandExecutor` with challenge/command handling, timeout mapping, authentication failure handling, and sanitized result summaries.
- Focused protocol, client, resolver, and executor tests added for command dispatch.
- Command execution metrics added for queued, dispatched, completed, recovered, succeeded, failed, timed-out, and authentication-failed command dispatch paths.
- Authentication, authorization, endpoint policy, and audit-identity model documented in `docs/security.md` and Architecture Decision 9.
- JWT bearer validation and `Reader`/`Operator` policies applied to API, metrics, OpenAPI, and anonymous health probes.
- Command request contracts no longer accept `RequestedBy`; audit identity is derived from the authenticated token subject.
- Unit and API integration tests cover subject validation, the endpoint policy matrix, and requester spoofing protection.
- PostgreSQL atomically claims pending commands, serializes execution per server across workers, and conditionally persists completion for the active claim.
- Interrupted `Running` commands are recovered as `Failed` without automatic RCON retry, and PostgreSQL integration tests cover concurrent claims and recovery.
- Polling metadata and failure reasons are bounded by domain invariants that match the EF Core column limits.
- The v1 singleton-poller deployment constraint and the trigger for distributed polling leases are documented.
- Structured RCON lifecycle logs identify command and server ids, command type,
  status, result, and duration without payload or credential material.
- Guarded local RCON smoke helper added with owned-server acknowledgement,
  authenticated preflight, `-WhatIf`, exact server-id confirmation, and a
  generated `say` command only.
- Configurable poll-snapshot retention added with fail-fast bounds for retention,
  cadence, and batch size.
- A background cleanup worker deletes one oldest PostgreSQL batch per pass while
  preserving snapshots at the cutoff, current server state, and incident history.
- Retention completion, deletion, failure, and duration metrics added with unit,
  Prometheus endpoint, and PostgreSQL Testcontainers coverage.
- A concurrent `(CheckedAtUtc, Id)` index and operational retention guide added.
- The one-command Development startup was verified and repaired to restore with
  its selected SDK and forward EF application arguments correctly.
- Local Bearer issuer/audience settings moved to ignored
  `appsettings.Local.json` through a dedicated helper, leaving tracked
  configuration clean.
- The v1 readiness matrix and runtime evidence were recorded in
  `docs/v1-readiness.md`; no unresolved v1 blocker remains.
- A five-to-ten-minute presenter guide now demonstrates auth, live A2S polling,
  deterministic incident creation, durable command audit, and observability
  without sending RCON traffic to a third-party server.
- Published v1.0.0 release notes summarize delivered scope, reliability and
  security decisions, verification evidence, operational limits, and deferred
  work.
- Public-release hygiene removed local workspace paths and internal process
  wording, replaced the development-log README opening with a release-facing
  summary, and added a documentation map and explicit prerequisites.
- All existing commits have valid SSH signatures, and a high-signal scan of the
  complete Git history found no private-key, JWT, or common provider-token
  patterns. Tracked passwords are limited to documented local Docker defaults
  and test fixtures.
- The public repository license is MIT, with the canonical text and copyright
  notice stored in the root `LICENSE` file.
- The public GitHub repository is published at `tov-vl/gold-src-ops` with
  `main` as its default branch and the release-facing description and topics.
- Private vulnerability reporting, the dependency graph, Dependabot alerts and
  security updates, Secret Protection, and push protection are enabled.
- The active `Protect main` ruleset has no bypasses and requires signed commits,
  linear history, and the GitHub Actions `Quality Gate`, `Container Smoke`, and
  `Browser Smoke`; it also blocks branch deletion and force pushes.
- The initial publication commit was pushed and passed the GitHub Actions
  `Quality Gate`.
- Release documentation was integrated into `main` through a signed linear
  commit, and the required `Quality Gate` passed for the resulting revision.
- The final release checklist was integrated into `main` through a signed
  linear commit, and its required `Quality Gate` passed.
- The signed annotated `v1.0.0` tag identifies the verified release revision,
  and its tag-triggered `Quality Gate` passed.
- The
  [GoldSrcOps v1.0.0 GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v1.0.0)
  is published as the initial stable release.
- The v1.1 container baseline now uses a multi-stage .NET 10 image, runs the
  API as a non-root user on port `8080`, excludes local configuration, and
  keeps EF migration execution outside application startup.
- An isolated container smoke script verifies image contents, production
  configuration fail-fast behavior, separate EF migrations, liveness, and
  PostgreSQL-backed readiness with finally-based Docker resource cleanup.
- GitHub Actions runs the container smoke script in a dedicated job after the
  regular code quality gate succeeds.
- The active `main` ruleset requires both `Quality Gate` and `Container Smoke`
  while retaining signed commits, linear history, deletion protection, and
  force-push protection.
- The v1.1 deployment guide defines immutable image versioning, the runtime and
  configuration contract, singleton-worker topology, separate EF migrations,
  health probes, rollout order, and application/database rollback boundaries.
- OpenTelemetry SDK and instrumentation packages are aligned on stable `1.18.0`,
  and the direct Prometheus exporter is upgraded to the latest available
  `1.18.0-beta.1` with endpoint integration coverage retained.
- Architecture Decision 12 records why v1.1 keeps the authenticated direct
  exporter despite its prerelease status and when to replace it with stable
  OTLP export through an OpenTelemetry Collector.
- The v1.1 readiness matrix records the compatibility review, final local
  quality gate, production container smoke evidence, accepted deployment
  boundaries, and publication prerequisites.
- Published v1.1.0 release notes describe the focused operability delta from
  v1.0.0 without claiming an API or database-schema change.
- The final v1.1 pull request, post-merge `main` run, and signed-tag run passed
  both required GitHub Actions jobs on revision `eb0f02e`.
- The signed annotated `v1.1.0` tag identifies that verified revision, and the
  [GoldSrcOps v1.1.0 GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v1.1.0)
  is published as the preceding stable release.
- Versioned incident-alert contracts, the EF Core outbox model, an additive
  migration, database invariants, and PostgreSQL migration coverage are added.
- Polling transactionally enqueues unavailable and recovered alerts through an
  explicit outbox writer and unit of work. Deterministic and PostgreSQL tests
  cover commit, rollback, and duplicate prevention.
- PostgreSQL atomically claims due outbox messages, conditionally completes or
  reschedules the active claim, recovers expired claims, and preserves ordering
  per incident. Concurrent PostgreSQL tests cover the claim state machine.
- The generic HTTP webhook adapter sends one POST per application attempt with
  a stable idempotency key, classifies retryable and permanent outcomes, honors
  bounded `Retry-After`, applies a request timeout, rejects implicit redirects,
  and never reads response bodies. Synthetic Kestrel tests cover the network
  boundary.
- The hosted alert dispatcher runs each attempt in its own scope, owns bounded
  exponential retry scheduling, dead-letters permanent and exhausted messages,
  recovers expired claims without exceeding the attempt limit, and deletes one
  bounded batch of expired processed rows per cleanup pass. Startup validation,
  safe structured logs, OpenTelemetry counters, duration metrics, and backlog
  gauges are covered by unit, Prometheus, and PostgreSQL tests. Delivery remains
  disabled by default until deployment configuration is supplied.
- Alert-delivery rollout, topology, secret injection, telemetry, recovery, and
  rollback are documented. The production container smoke verifies HTTPS
  configuration fail-fast, enabled-dispatcher startup, endpoint/authorization
  log safety, separate migrations, hardening, and health probes.
- The complete v2 alert-delivery capability was integrated through pull request
  #8 into protected `main` as verified squash commit `2f17aa8`. Required
  `Quality Gate` and `Container Smoke` checks passed before and after merge,
  local `main` was synchronized, and the merged feature branch was removed.
- Published v2.0.0 release notes record delivery semantics, compatibility,
  migration, deployment, verification evidence, and intentional limits.
- Final candidate pull request #10, its post-merge `main` run, and the signed-tag
  run passed `Quality Gate` and `Container Smoke` on revision `9d7176f`.
- The signed annotated `v2.0.0` tag identifies that verified revision, and the
  [GoldSrcOps v2.0.0 GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.0.0)
  is published as an earlier stable release.
- Bounded Reader dead-letter inspection, transactional Operator replay, durable
  audit reads, idempotency, and concurrent-request protection were integrated
  through pull request #15 as verified squash commit `6a8b486`; its required
  pull-request and post-merge checks passed.
- Replay outcome telemetry now exposes only `accepted`, `idempotent`,
  `conflict`, and `invalid` labels. Source-generated lifecycle logs and focused
  unit, API, Prometheus, cancellation, and log-safety tests cover the operator
  recovery path without recording subjects, reasons, payloads, or failure
  details.
- The final local dead-letter replay gate passed audit restore, format
  verification, a zero-warning solution build, all 239 tests, a transitive
  vulnerability report with no findings, and the production container smoke
  against isolated PostgreSQL.
- Pull request #16 integrated replay observability and final operations guidance
  into protected `main` as verified squash commit `bd000b7`. Its required
  pull-request and genuine post-merge `Quality Gate` and `Container Smoke`
  checks passed, local `main` was synchronized, and the merged feature branch
  was removed.
- Published v2.1.0 release notes record the additive inspection and replay API,
  database compatibility, operator workflow, accepted boundaries, and final
  verification evidence without rewriting the published v2.0.0 history.
- Final candidate pull request #17, its post-merge `main` run, and the signed-tag
  run passed `Quality Gate` and `Container Smoke` on revision `af7c2f4`.
- The signed annotated `v2.1.0` tag identifies that verified revision, and the
  [GoldSrcOps v2.1.0 GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.1.0)
  is published as the preceding stable release.
- Published v2.2.0 release notes record bounded multi-datagram RCON response
  collection, endpoint isolation, validated receive ceilings, compatibility,
  owned-server evidence, and residual UDP limits.
- Final release-documentation pull request #23, post-merge run #76, and
  signed-tag run #77 passed `Quality Gate` and `Container Smoke` on revision
  `9e02f07`.
- The signed annotated `v2.2.0` tag identifies that verified revision, and the
  [GoldSrcOps v2.2.0 GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.2.0)
  is published as the latest stable release.
- Post-release documentation pull request #24 synchronized the published v2.2
  status across the repository. Its required checks and genuine post-merge CI
  run #80 passed on protected `main` revision `947d54c`.

## Completed v1.1 Milestone

GoldSrcOps v1.1.0 was published on 2026-08-23 as a focused operability release
without changing the v1 API contract or pulling the deferred v2 outbox work
forward.

Release status: implementation, local readiness evidence, required remote
checks, signed tag, and GitHub Release publication are complete.

Completed definition of done:

- A production-oriented container image packages the API with a non-root
  runtime and leaves EF migration execution as a separate deployment action.
- CI builds the image and smoke-tests it against PostgreSQL using the documented
  configuration contract.
- Deployment documentation covers image versioning, health probes,
  configuration, migrations, and rollback expectations.
- The prerelease Prometheus exporter dependency is reevaluated before v1.1 and
  either upgraded or retained with an explicit current rationale.
- The public API and v1 reliability semantics remain backward compatible.

## Completed v2.0.0 Milestone

The first v2 capability is defined by Decision 13 and
`docs/v2-alert-outbox.md`.

GoldSrcOps v2.0.0 was published on 2026-08-26 as the first supported
incident-alert delivery release.

Release status: implementation, local readiness evidence, required remote
checks, signed tag, and GitHub Release publication are complete.

Completed slices:

1. Add versioned incident-alert contracts, the EF Core outbox model and
   configuration, an additive migration, database constraints, and a
   PostgreSQL migration test.
2. Add the explicit outbox writer and unit of work, then enqueue unavailable
   and recovered events inside the existing incident transaction. Cover commit,
   rollback, and duplicate prevention through polling and PostgreSQL tests.
3. Add the PostgreSQL claim protocol, conditional completion, expiring-claim
   recovery, retry scheduling, per-incident ordering, and concurrent-dispatcher
   integration tests.
4. Add the generic HTTP webhook adapter and synthetic-server tests for
   idempotency headers, status classification, timeouts, bounded responses, and
   one request per application attempt.
5. Add the hosted dispatcher, validated configuration, OpenTelemetry metrics,
   sanitized structured logs, dead-letter behavior, and bounded processed-row
   retention.
6. Complete rollout and operations documentation, then run the full local
   quality gate and production container smoke test.

All six implementation slices and the protected-main integration workflow are
complete. Pull request #8 integrated the capability, pull request #9 recorded
its readiness, and final candidate pull request #10 integrated the release
notes. The post-merge `main` and signed-tag workflows passed on `9d7176f`, and
the stable GitHub Release is published. Evidence and accepted boundaries are
recorded in `docs/v2-readiness.md`.

Published repository: [tov-vl/gold-src-ops](https://github.com/tov-vl/gold-src-ops)

Configured GitHub description:

> Production-minded .NET 10 control plane for monitoring and administering
> GoldSrc servers through A2S and RCON.

Configured topics: `dotnet`, `aspnet-core`, `postgresql`, `opentelemetry`,
`goldsrc`, `counter-strike`, `a2s`, `rcon`, and `testcontainers`.

## Completed v2.1.0 Milestone

GoldSrcOps v2.1.0 was published on 2026-08-27 as a backward-compatible
dead-letter recovery release. Its accepted contract and operational boundaries
are documented in `docs/dead-letter-replay.md` and `docs/alert-delivery.md`.

Release status: implementation, local readiness evidence, required remote
checks, signed tag, and GitHub Release publication are complete.

Completed slices:

1. Add replay metadata, append-only audit persistence, constraints, indexes,
   and a new additive PostgreSQL migration.
2. Add bounded `Reader` inspection endpoints with cursor pagination and a
   newer-event ordering warning.
3. Add the single-message `Operator` replay endpoint with stable event identity,
   explicit idempotency, atomic audit, and concurrent-request protection.
4. Add replay outcome metrics and sanitized lifecycle logs, complete final
   operations guidance, and run the full release-gate verification.

All four implementation slices and the protected-main integration workflow are
complete. Pull request #15 integrated the audited replay capability, pull
request #16 completed observability and operations guidance, and final candidate
pull request #17 integrated the release notes. The post-merge `main` and
signed-tag workflows passed on `af7c2f4`, and the stable GitHub Release is
published. Evidence and accepted boundaries are recorded in
`docs/v2.1-readiness.md`.

A second delivery channel, broker, service extraction, bulk replay, and a
distributed polling claim remain deferred until their scaling, receiver, or
ownership requirements become concrete.

## Completed v2.2.0 Milestone

GoldSrcOps v2.2.0 was published on 2026-08-28 as a backward-compatible RCON
reliability release. The design and accepted protocol limits are documented in
`docs/v2.2-rcon-response-reliability.md`; release notes and evidence are in
`docs/release-notes-v2.2.md` and `docs/v2.2-readiness.md`. Published `v2.1.0`
is the preceding stable release.

Release status: implementation, owned-server evidence, local readiness gates,
required remote checks, signed tag, and GitHub Release publication are
complete.

Why this work was selected:

- The pre-v2.2 RCON client read exactly one command-response datagram even though
  a server can flush longer console output through several ordinary
  `A2A_PRINT` datagrams.
- The reliability slice prevents this known partial-success path within
  documented receive bounds.
- The fix stays inside the current modular-monolith and RCON boundaries. It
  requires no public API or database-schema change.
- Deferred broker, second-channel, bulk-replay, service-extraction, and
  distributed-polling work still lacks a concrete scaling or ownership need.

Completed and integrated slices:

1. Preserve `A2A_PRINT` chunk boundaries until final normalization and assemble
   single or multi-datagram responses in receive order.
2. Add a bounded response collector, one end-to-end deadline, and a connected
   UDP socket without automatic command retry.
3. Validate the quiet interval, datagram ceiling, and aggregate wire-byte
   ceiling while retaining compatible defaults when the settings are omitted.
4. Cover quiet completion, cancellation, malformed responses, response
   ceilings, continuous response flow, first-response timeout, and endpoint
   isolation with synthetic UDP tests.
5. Update tracked defaults, deployment guidance, and RCON operations guidance.
6. Verify guarded `say` dispatch plus multi-datagram timing and framing with a
   read-only `cvarlist` command against an isolated local ReHLDS 3.14.0.857
   instance.
7. Integrate the implementation through protected `main` in pull request #20
   and pass its required pull-request and genuine post-merge checks on
   `f6baf40`.

All seven implementation and owned-server verification slices are complete.
Pull request #20 integrated the implementation, pull request #22 corrected the
timing-sensitive test exposed by the first candidate post-merge run, and pull
request #23 integrated the final release documentation. Post-merge run #76 and
signed-tag run #77 passed on `9e02f07`, and the stable GitHub Release is
published. Post-release pull request #24 recorded that publication and passed
post-merge CI run #80 on `947d54c`. Evidence and accepted boundaries are
recorded in `docs/v2.2-readiness.md`.

Definition of done:

- Existing single-datagram command behavior remains backward compatible.
- Multi-datagram text is assembled in receive order within documented bounds.
- Known partial responses fail explicitly instead of being persisted as a
  successful truncated result.
- Response text, command payloads, and credentials remain absent from logs and
  metric dimensions.
- Public API, authorization, and database contracts remain unchanged.
- The unavoidable UDP loss, ordering, and quiet-window limitations remain
  explicit in the RCON operations guide.

## Completed v2.3 Milestone: Reference Production Deployment

This milestone moved GoldSrcOps from a production-oriented container
contract to a continuously running reference environment across a real external
network boundary. The accepted topology and telemetry direction are defined by
Architecture Decisions 16 through 18; the reviewable delivery plan is recorded in
`docs/v2.3-production-deployment.md`.

Milestone status: completed. Architecture and delivery plan are accepted;
immutable GHCR image
publication now covers strict stable and release-candidate tags with
digest-preserving candidate promotion, and the controlled game-server baseline
contract is defined. A self-operated MyArena game VDS is provisioned for the
approved bounded trial, with Timeweb Cloud retained as fallback. DDoS
source-address preservation and bounded trial-period public-address stability
have passed from the production control plane. The other purchase conditions
and checkout approval were completed before provisioning. The pinned ReHLDS
and ReGameDLL_CS versions
have passed both a disposable local Linux rehearsal and the initial controlled
external activation with verified artifacts, A2S, and guarded RCON preflight.
The provider-independent Slice 3
Compose, preflight, and one-shot migration contracts are now defined under
`ops/production`, with only Caddy publishing host ports, PostgreSQL isolated
behind a Unix-domain socket, and the same API image carrying the serialized EF
Core migration bundle. Encrypted off-host backup, repository checking, and
isolated restore-rehearsal automation are implemented and covered by the
container smoke flow. The first host-readiness gate is also implemented as a
read-only Linux audit with deterministic failure-path coverage. A plan-first,
two-phase Ubuntu bootstrap now prepares a dedicated key-only operator before
disabling provider-created SSH access; the audit verifies those effective SSH
settings and rejects public Docker API listeners. Compose validation enforces
runtime restart policies and bounded logs. Snapshot results cannot count as
live host evidence. Signed tag `v2.3.0-rc.5` now identifies the current
immutable candidate from revision `58a74da`; workflow
[#204](https://github.com/tov-vl/gold-src-ops/actions/runs/33631016313)
published and verified digest
`sha256:f146c61e5eba942fc40d27792088ec6666fb2605959429093930c30a43f7d639`.
A private
Backblaze B2 repository in EU Central is initialized, its bucket-scoped
credential and restic recovery key are separated from the control-plane VPS,
and a repository integrity check configured with a `100%` data subset has
passed. The first encrypted PostgreSQL backup, repeated full data check, and
isolated restore rehearsal have now also passed on the target; all eight
migrations and required tables were verified.
The control-plane VPS is provisioned and has passed the two-phase SSH hardening,
controlled reboot, and live baseline host audit. Public DNS for
`api.goldsrcops.com` and real ACME certificate issuance through digest-pinned
Caddy have also passed. The external Auth0 issuer, API audience, namespaced role
claim, exact Reader/Operator roles, and dedicated Operator login are configured;
token issuance has been verified without storing credentials in Git. The
`v2.3.0-rc.5` runtime is enabled behind Caddy: public liveness and readiness are
healthy. The complete Operator, Reader, and negative-token authorization matrix
passed on `v2.3.0-rc.4`; the rc.5 rollout preserved those contracts. The live
runtime host audit confirms only Caddy is publicly published. A guarded daily
backup schedule, scoped retention policy, and freshness probe are active on the
target. Its non-destructive preview retained the existing recoverable snapshot,
and the first completed cycle produced a fresh owner-only marker. The previous
rc.4 source,
environment, and image digest remain available for rollback. Game-server host
access is provisioned with a dedicated key-only operator, disabled root and
interactive SSH authentication, exact-source UFW rules, and synchronized time.
The plan-first game-host bootstrap has now been applied from a reviewed revision:
full dependency-bearing security updates, minimal 32-bit runtime dependencies,
the locked service identity, owner-scoped directories, unattended updates, and
kernel hardening are active. A controlled reboot and post-reboot audit verified
the new kernel, marker, SSH and firewall policy, clock, package state, and
systemd health. The pinned runtime was subsequently installed and independently
verified while its service remained disabled and inactive. Rollback-safe
activation has now applied the reviewed public/private configuration and left
the healthy service active but disabled across reboot. The MyArena game
protection profile is scoped to the reviewed Counter-Strike 1.6 UDP endpoint.
External A2S from the production control plane passed with the expected source
address preserved in both directions. Authenticated `rcon_users` returned a
non-empty exact-source allowlist with no world allowance, and the escrowed
secret matched both protected runtime copies without appearing in process
arguments, environment, unit configuration, public configuration, markers, or
the current journal. A short stability gate completed seven of seven A2S
queries with zero service restarts and zero bots. Trial-period address
stability later passed its bounded terminal comparison. The reviewed endpoint
is now registered in the production control plane, where three scheduled A2S
snapshots over 120 seconds succeeded with zero failures and zero bots. One guarded
production `say` completed with a persisted Operator identity, `Succeeded`
terminal state, complete timestamps, and no failure reason. PostgreSQL and
ReHLDS journal checks confirmed the single dispatch, and the service remained
active with zero restarts. On 2026-09-02, controlled stop, deliberate
configuration withdrawal, atomic restore, post-restart `rcon_users`, and a
30-minute scheduled A2S check also passed. One probe three seconds after start
recorded the startup transition; from the first healthy result, 31 snapshots
spanned 1,802 seconds with zero failures and zero bots while the invocation and
process remained unchanged. The standalone 24-hour no-bot gate was removed from
Slice 2 by an accepted scope decision; bot count remains part of the integrated
24-hour deployment soak. The private observability stack is now deployed on the
target from `v2.3.0-rc.5`. Collector, Prometheus, and Grafana health, live
application and ASP.NET Core metrics, Grafana provisioning, internal-only
networking, absent host port publication, zero restart counts, and root-only
evidence all passed. The broader recovery exercise has now also passed: one
incident opened after the configured threshold and closed after recovery, its
two alert events were delivered once each through a temporary restricted HTTPS
receiver, pending work survived an API restart, and rc.4 rollback plus rc.5
roll-forward preserved durable counts. Trial-period address stability passed.
The 24-hour release soak completed after 24.095 hours; the control-plane
evaluator passed 18/18 checks and the game-host evaluator passed 8/8 checks
with target evidence. Sanitized terminal SLI values are recorded, while raw
target evidence remains outside Git. Final evidence pull request
[#68](https://github.com/tov-vl/gold-src-ops/pull/68) and publication hardening
pull request [#69](https://github.com/tov-vl/gold-src-ops/pull/69) were integrated
through protected `main`; post-merge workflows
[#33784710906](https://github.com/tov-vl/gold-src-ops/actions/runs/33784710906)
and
[#33787856532](https://github.com/tov-vl/gold-src-ops/actions/runs/33787856532)
passed. Signed tag `v2.3.0` promotes the verified candidate digest, final
publication workflow
[#33788658773](https://github.com/tov-vl/gold-src-ops/actions/runs/33788658773)
passed all four jobs, and the stable
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.3.0)
is published.

Why this work was selected:

- At selection time, the released backend already demonstrated protocol
  integration, durable workflows, security, observability, and recovery, but
  had not yet been operated as a persistent public environment.
- A remote game server and a separate control-plane host exercise the real
  A2S/RCON network, identity, TLS, secret, backup, and rollback boundaries that
  local and CI environments cannot prove.
- Stable OTLP metrics through an OpenTelemetry Collector make observability an
  explicit deployment component while preserving the existing authenticated
  `/metrics` contract during the v2 compatibility window.
- Real operational data should guide the later public dashboard and Operator UI
  instead of designing those views around synthetic assumptions.

Delivered reviewable slices:

The canonical ten-step execution order for the milestone is in
`docs/v2.3-production-deployment.md#delivery-order-and-status`; this backlog
tracks state without duplicating that operational sequence.

1. Completed: record the provider-independent production topology, OTLP
   transition, threat boundaries, delivery sequence, and evidence contract.
2. Completed: publish an immutable application image from a verified stable or
   release-candidate revision and deploy it by registry digest with a documented
   rollback digest. A matching stable tag promotes the verified candidate digest
   without rebuilding it. Signed tag `v2.3.0-rc.5` and workflow
   [#204](https://github.com/tov-vl/gold-src-ops/actions/runs/33631016313)
   published and verified
   `sha256:f146c61e5eba942fc40d27792088ec6666fb2605959429093930c30a43f7d639`
   from revision `58a74da`. Signed stable tag `v2.3.0` targets that revision;
   workflow
   [#33788658773](https://github.com/tov-vl/gold-src-ops/actions/runs/33788658773)
   promoted and verified the same digest before publishing the stable release.
3. Completed: use `docs/v2.3-controlled-gameserver-baseline.md` to operate
   one controlled ReHLDS and ReGameDLL_CS server outside the control-plane
   host. The local target-runtime compatibility gate is complete. The
   conditional provider decision and bounded trial exception are recorded in
   `docs/v2.3-gameserver-provider-decision.md`; non-deferred pre-purchase checks,
   checkout approval, initial provisioning, key-only operator access, SSH
   hardening, and exact-source UFW are complete. The provider-independent
   foundation under `ops/gameserver` has been applied, followed by a controlled
   reboot and successful post-reboot host audit. Initial management reachability
   survived the reboot. The plan-first pinned runtime installer was matched by
   SHA-256 and applied. Pinned artifact hashes and detached signatures passed;
   HLDS build `5433925`, ReHLDS `3.15.0.896`, ReGameDLL_CS `5.30.0.814`, and all
   recorded hashes were independently verified. The constrained unit was then
   activated through the plan-first workflow, which verified the installed
   runtime and exact SSH/UFW source, accepted the existing secret through stdin
   only, retained rollback on failure, and never enabled the unit. The healthy
   service is active and disabled. Provider game protection, external A2S from
   the production control plane, source-address preservation, a non-empty exact
   `rcon_users` allowlist, secret containment, and a seven-query stability gate
   have passed. The reviewed endpoint is registered in production, and three
   scheduled A2S snapshots over 120 seconds passed with zero failures and zero
   bots. One guarded production `say` passed with its Operator audit identity
   and terminal state persisted. Controlled stop, configuration restore,
   post-restart allowlist verification, and 31 healthy snapshots across 30
   minutes and 2 seconds have also passed with zero bots and a stable process.
   Trial-period address stability and the integrated Slice 6 24-hour no-bot
   observation passed. The standalone 24-hour no-bot observation is
   intentionally omitted; the integrated soak retains the combined stability,
   bot-count, API, durable-state, backup, and observability evidence.
4. Completed: deploy the single-node reference control plane with PostgreSQL,
   TLS reverse proxy, external OIDC integration, secret injection, serialized
   migrations, and off-host backup and restore evidence. The provider-independent
   Compose topology, bounded forwarded-header trust, file-based secret boundary,
   contract preflight, same-image one-shot migration bundle, client-side
   encrypted backup, repository check, and isolated restore rehearsal are
   implemented. The read-only host audit covers Docker service startup, time,
   capacity, UFW, effective SSH hardening, listeners, container port
   publication, and optional external dependencies without recording sensitive
   values. The two-phase Ubuntu bootstrap is plan-only by default and preserves
   the provider-created login until a separate operator session is verified.
   The selected VPS has completed the two-phase SSH hardening, controlled reboot,
   and live baseline audit. DNS for `api.goldsrcops.com` resolves to the host,
   and real ACME certificate issuance has passed with Caddy `2.11.4` pinned by
   digest. A provider-independent JWT role-claim contract and its startup,
   token-validation, Compose, and preflight checks are implemented. The first
   encrypted live backup, repeated full data check, isolated restore rehearsal,
   all eight migrations, idempotent rerun, public runtime HTTPS checks, anonymous
   rejection, Operator authorization, and live runtime host audit have passed.
   The API, Caddy, and PostgreSQL showed zero restarts with the expected
   `unless-stopped` policy and bounded local logs. The guarded daily backup
   schedule, scoped retention policy, mandatory preview, and 36-hour freshness
   probe are active on the target. The preview retained the existing recoverable
   snapshot, the persistent timer is enabled, and its first completed cycle
   produced a valid owner-only freshness marker. The rc.5 rollout passed
   preflight and its already-up-to-date migration bundle before recreating the
   API. The dedicated Reader-only token, missing-role, expired-token,
   wrong-issuer, and wrong-audience cases all passed through public HTTPS. The
   previous rc.4 source, environment file, and digest remain the rollback
   baseline and passed the later live rollback exercise.
5. Completed: the stable OTLP exporter, private digest-pinned OpenTelemetry
   Collector, Prometheus, Grafana, provisioned dashboard, and container-level
   health and metric-path coverage are implemented and deployed. Direct
   `/metrics` remains available for compatibility but is not part of the
   production scrape path. On 2026-09-02, private-network and host-port checks,
   service health, application and ASP.NET Core queries, Grafana datasource and
   dashboard provisioning, zero restart counts, and root-only target evidence
   all passed. Analytics reporting and both Grafana update-check paths are
   disabled; the final Grafana-only recreation did not interrupt other runtime
   services.
6. Completed: the controlled endpoint is registered, repeated scheduled A2S
   polling is verified, and one guarded production `say` has passed with durable
   audit evidence. Controlled failure/recovery, alert delivery, restart with
   pending work, backup/restore, and image rollback have sanitized target
   evidence. The 24-hour deployment soak completed after 24.095 hours with
   18/18 control-plane and 8/8 game-host checks passing, target evidence on both
   hosts, zero failed A2S polls, zero bots, unchanged runtime processes, and a
   passing bounded address comparison. Read-only evaluators, deterministic
   pass/fail smoke coverage, the explicit SLI measurement contract, reviewed
   inactive objective register, terminal observation in
   `docs/service-level-objectives.md`, and `docs/v2.3-readiness.md` are complete.
   The short soak is operational evidence for this reference deployment, not
   proof of long-term reliability or an achieved SLO.

Definition of done:

- The deployed application and every supporting image are pinned by immutable
  version or digest; deployment metadata identifies the source revision.
- Public HTTP traffic terminates at HTTPS, production bearer tokens come from an
  external identity provider, and no production credential is stored in Git,
  image layers, logs, or public telemetry.
- A2S polling and one guarded `say` RCON command succeed against the controlled
  remote server. RCON uses an approved private path or, when the selected host
  cannot provide one, a source-IP allowlist with the residual lack of transport
  confidentiality explicitly accepted.
- YaPB load, when enabled, is visibly separated from real-player counts and is
  never presented as organic usage.
- Production metrics travel over a private OTLP path through the Collector and
  can be queried in Prometheus and Grafana without exposing Collector receivers
  publicly.
- Stopping and restoring the game server opens and closes an availability
  incident, and the configured alert path records the expected durable state.
- PostgreSQL backup restoration, application restart recovery, and image
  rollback are rehearsed and recorded without automatic RCON replay.
- The deployment completes a documented soak period with initial service-level
  indicators and known single-node limitations.

Non-goals for v2.3:

- High availability, Kubernetes, multi-region deployment, or zero-downtime
  database failover.
- A public dashboard or authenticated operator web UI.
- Automatic provisioning or lifecycle management through a hosting-provider
  control-panel API.
- AMX Mod X/ReAPI agent ingestion, durable gameplay inboxes, VIP entitlements,
  or payment processing.
- Service extraction, a message broker, or multiple active polling workers.

## Completed v2.4 Milestone: Continuous Evidence And Operator Experience

v2.4 turns the bounded v2.3 deployment evidence into continuously reviewable
operations data while the operator-facing web experience advances in parallel.
The milestone does not change the v2.3 single-node availability claim or
activate an SLO retroactively.

Delivery order:

1. **External availability contract (completed 2026-09-04)**: define the
   independent primary probe, expected-minute population, raw result schema,
   missing-data rules, retention, and activation gates. Decision 19 and
   `docs/v2.4-external-availability-monitoring.md` define this slice.
2. **Provider selection (completed 2026-09-04)**: Decision 20 and
   `docs/v2.4-synthetic-monitoring-provider-decision.md` conditionally select
   Grafana Cloud Synthetic Monitoring for shadow validation, with explicit
   account, export, retention, cost, credential, and exit gates.
3. **Measurement rollout (implementation slice completed 2026-09-05)**: the
   public readiness primary probe and both diagnostic checks were configured on
   2026-09-04 under
   `v2-4-shadow-001`. The standalone Metrics API exporter, canonical create-only
   JSONL format, overlap deduplication, expected-slot evaluator, and deterministic
   contract fixtures are implemented. A bounded least-privilege live export
   passed on 2026-09-04. A separate private B2 archive, split prefix-scoped
   reader/writer credentials, one content-addressed upload, sequential duplicate
   suppression, SHA-256 verified recovery, and deterministic report comparison
   also passed live on 2026-09-04. The fail-closed GitHub-hosted scheduler,
   pinned-revision gate, serialized writer, bounded catch-up window, temporary
   evidence cleanup, and contract smoke are implemented. Its environment,
   pinned revision, scheduler-enable variable, and one explicitly confirmed
   manual archive/recovery cycle are complete. A scheduled export/archive passed
   in [run 33964685839](https://github.com/tov-vl/gold-src-ops/actions/runs/33964685839),
   and independent read-only recovery of that segment passed digest,
   canonical-record, and deterministic-report checks in
   [run 33968872991](https://github.com/tov-vl/gold-src-ops/actions/runs/33968872991).
   A bounded optional Loki adapter classifies known DNS, connect, TLS,
   and timeout failures, while unknown or ambiguous details remain
   `monitor_error`; safe fixtures cover correlation, response limits, and
   payload-free exceptions. The workflow maps the three optional Loki secrets
   only into the export step. Its least-privilege live `logs:read` path and
   controlled DNS classification passed in
   [run 33964036998](https://github.com/tov-vl/gold-src-ops/actions/runs/33964036998)
   without B2 access or retained raw evidence. The current availability
   implementation slice is now closed. The isolated custom alert-route exercise
   passed on 2026-09-09: the route delivered firing and resolved notifications,
   the final three-bad/two-good hysteresis policy was observed, and the
   temporary validation check was restored disabled. Shadow collection
   continues while one fresh contiguous 24-hour activation window remains
   pending; that gate blocks `API-01` activation, not UI development.
   The first complete audit in
   [run 34257679406](https://github.com/tov-vl/gold-src-ops/actions/runs/34257679406)
   evaluated all 1,440 mature slots but failed closed on one missing slot. Its
   99.93056% aggregate met the draft percentage target, while bounded read-only
   diagnosis found a check-specific cadence delay crossing a UTC-minute
   boundary and no corresponding diagnostic-check interruption.
   A second independent 24-hour audit in
   [run 34340321910](https://github.com/tov-vl/gold-src-ops/actions/runs/34340321910)
   produced the same aggregate and again failed closed on one missing primary
   minute. This time the cadence gap overlapped the diagnostic check in the same
   public location, while a second public location continued reporting
   successful health. Decision 22 resolves the contract mismatch without hiding
   either observation: a mature missing slot remains bad but no longer makes an
   otherwise complete 1,440-slot population invalid. The audit now fails
   separately on evidence integrity and shadow-target attainment. Historical
   runs retain their original failed status. Alert-route proof is complete. The
   fresh revised-policy audit passed in
   [run 34495816614](https://github.com/tov-vl/gold-src-ops/actions/runs/34495816614)
   with 1,440/1,440 good slots, matching identity and population integrity, and
   no bad, missing, pending, duplicate, or ignored non-canonical records.
   The sanitized setup and implementation records are in
   `docs/v2.4-synthetic-monitoring-rollout.md` and
   `docs/v2.4-availability-evidence-exporter.md`.
4. **Activation and first review (completed 2026-09-17)**: the immutable tuple started the
   prospective seven-day `API-01` window at `2026-09-10T16:45:00Z`, under
   Decision 23, without importing shadow or v2.3 soak samples. The terminal
   review evaluated all 10,080 prospective minutes: 10,072 good, eight bad,
   five of those missing, and no pending or duplicate slots. Availability was
   99.92063%, so the first window met the 99.5% target with 42 of 50 error-budget
   minutes remaining. The reproducible evidence is recorded in
   `docs/service-level-objectives.md`.
5. **Public experience (completed 2026-09-08)**: the
   compact Blazor Web App and anonymous, cached, deliberately sanitized
   current-status read model are implemented. Pull request #84 packaged the API
   and Web host as separately digest-addressed release artifacts and added the
   hardened Web health and Compose/Caddy contract. Pull request #85 corrected
   the static-SSR rendering contract. Signed candidate `v2.4.0-rc.2` and
   [workflow 33983719134](https://github.com/tov-vl/gold-src-ops/actions/runs/33983719134)
   published and verified both images from revision `c173c27`; the production
   rollout and sanitized post-deployment checks passed. The fresh ten-case
   authenticated API policy matrix passed against the public production route
   on 2026-09-06. A subsequent repository slice added a cached anonymous A2S
   history projection and static-SSR chart: 24 hourly buckets or 28 six-hour
   buckets, explicit unknown gaps, aggregate-only percentages, strict query
   validation, and no server or provider identifiers. Unit, API, real
   PostgreSQL, client, and rendered-page coverage protect the boundary.
   Pull request [#98](https://github.com/tov-vl/gold-src-ops/pull/98)
   corrected the PostgreSQL aggregate precision boundary. Signed candidate
   `v2.4.0-rc.8` passed post-merge
   [workflow 34200721648](https://github.com/tov-vl/gold-src-ops/actions/runs/34200721648)
   and publication
   [workflow 34201594544](https://github.com/tov-vl/gold-src-ops/actions/runs/34201594544).
   The production rollout, exact-digest verification, public health, 24-hour
   and seven-day history rendering, durable-state checks, and rollback
   preservation all passed on 2026-09-08.
   See `docs/v2.4-public-dashboard-deployment.md` and
   `docs/v2.4-reader-portal.md`.
6. **Operator experience (fourth production slice verified 2026-09-07)**: pull
   request #87 added OIDC login/logout, a server-side BFF session, server
   inventory, and current server status without mutations. Signed candidate
   `v2.4.0-rc.3` and
   [workflow 34026555320](https://github.com/tov-vl/gold-src-ops/actions/runs/34026555320)
   published and verified both images from revision `cb4bf4f`. Production OIDC
   callbacks, the namespaced role claim in both token types, Reader and
   Operator rendering, no-role denial, logout, and process-local session
   invalidation across a controlled Web restart passed live verification. The
   fresh invalid-token and role API matrix also passed. A dedicated
   Kestrel-backed Playwright check now verifies empty browser storage,
   token-free protected responses and DOM content, and the opaque secure
   session-cookie contract. This closes the bounded token-boundary evidence
   item; separate availability and release-readiness criteria remain.
   The second repository slice adds an open-incident fleet view and per-server
   tabs for current status versus bounded A2S and incident history. The incident
   API now validates an optional limit, clamps it defensively in the application
   layer, and applies it before EF Core materialization. Reader, Operator,
   no-role, API-boundary, browser token-boundary, and stylesheet-activation
   checks cover the new surface; desktop and mobile screenshots were reviewed
   locally. Pull request
   [#91](https://github.com/tov-vl/gold-src-ops/pull/91) integrated the slice as
   revision `b275115`. Signed candidate `v2.4.0-rc.4` and
   [workflow 34042350507](https://github.com/tov-vl/gold-src-ops/actions/runs/34042350507)
   passed all repository gates plus API and Web image publication and digest
   verification. Production preflight, backup, the already-up-to-date migration
   bundle, rollout, public health, and rollback preservation passed. Reader and
   Operator rendered the server list, open incidents, current server detail,
   and bounded observation and incident history. Runtime continuity, the online
   zero-bot server state, empty incident and durable-work queues, and scheduled
   backup freshness remained healthy.
   The third read-only repository slice adds bounded per-server command audit
   history and cursor-based dead-letter list and detail views. It deliberately
   omits command and event payloads and exposes no mutation controls. Reader,
   Operator, no-role, not-found, API-client, browser token-boundary, and
   responsive desktop/mobile checks cover the surface. Pull request
   [#93](https://github.com/tov-vl/gold-src-ops/pull/93) integrated the slice as
   revision `da3268a`. Signed candidate `v2.4.0-rc.5` and
   [workflow 34101231881](https://github.com/tov-vl/gold-src-ops/actions/runs/34101231881)
   passed all repository gates plus API and Web image publication and digest
   verification. A fresh encrypted off-host backup and full repository check,
   production preflight, the already-up-to-date migration bundle, isolated API
   and Web recreation, public health, and rollback preservation passed on
   2026-09-07. The live command-history and empty dead-letter routes rendered
   without payloads, token-shaped content, or mutation controls. Runtime and
   game-host continuity, the online zero-bot server state, empty incident and
   durable-work queues, and scheduled backup freshness remained healthy.
   The fourth repository slice adds the first guarded mutation surface. An
   Operator can queue only a `say` command through a dedicated static-SSR form;
   Reader sessions receive no form, and the POST independently requires the
   Operator policy plus a stable subject. Antiforgery validation, an explicit
   acknowledgement, and a bounded one-time confirmation tied to subject and
   server reduce accidental or duplicate browser submissions. The confirmation
   is consumed before the API call, no message is retained in it, and an
   uncertain API outcome redirects to command history without retrying. This is
   deliberately not API-level idempotency: RCON still cannot prove whether an
   uncertain command executed. Raw, restart, map-change, and dead-letter replay
   controls remain later Operator work and must preserve the existing API
   policies, concurrency protection, non-retry semantics, and audit trail.
   Pull request [#95](https://github.com/tov-vl/gold-src-ops/pull/95)
   integrated this fourth slice as revision `0635052`. Signed candidate
   `v2.4.0-rc.6` and
   [workflow 34119583632](https://github.com/tov-vl/gold-src-ops/actions/runs/34119583632)
   passed all repository gates plus API and Web image publication and digest
   verification. A fresh encrypted off-host backup and full repository check,
   production preflight, the already-up-to-date migration bundle, isolated API
   and Web recreation, public health, and owner-only `v2.4.0-rc.5` rollback
   preservation passed. Reader concealment and the responsive Operator form
   boundary passed live verification without submitting a production command.
   Runtime and game-host continuity, the online zero-bot server state, empty
   incident and durable-work queues, and scheduled backup freshness remained
   healthy.
   The fifth repository slice adds a guarded dead-letter replay surface. An
   Operator can submit an individual replay with antiforgery validation,
   explicit acknowledgement, and a bounded one-time confirmation tied to the
   subject, event, and canonical idempotency request ID. The confirmation is
   consumed before the API call; an unknown delivery outcome is shown without
   automatic retry. Reader sessions can inspect the durable replay receipt but
   receive no mutation form, and raw event payloads remain outside the browser
   boundary. Local verification passed the solution build, all 450 non-browser
   tests, and four responsive browser tests. Pull request
   [#100](https://github.com/tov-vl/gold-src-ops/pull/100) integrated the slice as
   revision `2769d89`. Signed candidate `v2.4.0-rc.9` and
   [workflow 34235947471](https://github.com/tov-vl/gold-src-ops/actions/runs/34235947471)
   passed all repository gates plus API and Web image publication and digest
   verification. A fresh encrypted off-host backup and full repository check,
   the migration gate, isolated API and Web recreation, public health, and
   rollback preservation passed on 2026-09-08. The live Operator dead-letter
   route rendered its empty state, while anonymous API and Web requests failed
   closed through the Bearer and OIDC boundaries. No production dead letter was
   manufactured and no replay was submitted. Runtime and game-host continuity,
   the online zero-bot server state, empty incident and durable-work queues, and
   backup freshness remained healthy. A follow-up host-preflight correction now
   accepts any-source SSH only on an explicitly declared private management
   interface and still rejects the same rule on any other interface; the
   corrected read-only target audit passed with owner-only evidence.
7. **Stable release (published 2026-09-11)**: pull request
   [#114](https://github.com/tov-vl/gold-src-ops/pull/114) recorded the immutable
   activation tuple, and post-merge
   [workflow 34501694808](https://github.com/tov-vl/gold-src-ops/actions/runs/34501694808)
   passed. Signed annotated tag
   [`v2.4.0`](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.4.0)
   points to revision `2769d89`. Stable
   [workflow 34504124988](https://github.com/tov-vl/gold-src-ops/actions/runs/34504124988)
   promoted the exact API and Web digests verified for `v2.4.0-rc.9` on
   2026-09-10, skipped both rebuild steps, and passed both published-digest
   smoke tests. The GitHub Release was published on 2026-09-11.
8. **First SLO review (completed 2026-09-17)**: the complete forward-looking
   seven-day window evaluated 10,080/10,080 minutes and reported `API-01` met at
   99.92063% without changing the 99.5% target. The sanitized per-day evidence
   and short-window caveat are published in `docs/service-level-objectives.md`.

Acceptance boundaries:

- Exactly one external monitor location defines the `API-01` primary result;
  all other probes remain diagnostic until a separate aggregation decision.
- Raw monitoring results and provider credentials remain outside the production
  control plane and Git; only sanitized aggregates may be public.
- Missing primary samples and planned maintenance consume the error budget.
- No objective is active until its activation tuple is recorded, and no
  objective is achieved before its complete prospective window passes.
- The public UI must not expose server addresses, provider identifiers,
  authenticated operational data, or private observability endpoints.

Non-goals for the first v2.4 slices:

- Multi-node or multi-region GoldSrcOps deployment.
- A custom monitoring service when a managed provider satisfies the contract.
- Gameplay-agent ingestion, VIP entitlements, or payment processing.

## Completed v2.5 Milestone: Guarded Server Lifecycle UI

The first local v2.5 slice extends the authenticated Operator portal without
changing the backend contract or the v2.4 release boundary:

- An Operator can pause or resume scheduled monitoring for an existing server.
- A Reader can inspect the current monitoring state but receives no lifecycle
  controls.
- Each change requires antiforgery validation, explicit acknowledgement, and a
  bounded one-time confirmation tied to the authenticated subject, server, and
  requested final state.
- An uncertain HTTP outcome is never retried automatically. The browser returns
  to a freshly loaded server status so the operator can reconcile the result.
- Focused client, confirmation-store, authorization, form-workflow, and
  responsive browser coverage protect the surface.

The second local v2.5 slice adds guarded registration of an existing server:

- Only an authenticated Operator can discover, review, or submit the form.
- The review stores validated connection details in a bounded server-side
  confirmation tied to the authenticated subject. The final form carries only
  antiforgery state, the one-time confirmation, and explicit acknowledgement.
- The API creates the aggregate atomically in `Paused` state, so polling and
  incident evaluation cannot begin between registration and a later lifecycle
  decision. Enabling monitoring remains a separate confirmed action.
- The registration sends a UUID `Idempotency-Key`. PostgreSQL persists its
  intent fingerprint behind a unique index, returns the same server for the
  same request, and rejects reuse for different values.
- The form accepts an optional RCON port but never accepts or stores an RCON
  credential. Credential setup remains a later, separate workflow.
- An uncertain HTTP outcome is never retried automatically. The Operator is
  returned to the inventory to reconcile the endpoint before taking another
  action.

The third local v2.5 slice adds guarded editing of a paused server:

- Reader sessions can inspect connection and polling metadata. Only Operators
  receive the edit form, and only while scheduled monitoring is paused.
- The editable boundary is limited to name, host, query port, optional RCON
  port, poll interval, and notes. RCON credentials are never read, rendered,
  replaced, or cleared by this workflow.
- Each review is bound to the authenticated subject, server, complete
  non-secret draft, and displayed server revision. PostgreSQL optimistic
  concurrency and a fresh monitoring-state check reject stale or racing writes.
- Antiforgery validation, explicit acknowledgement, and a bounded one-time
  confirmation protect the final POST. An uncertain HTTP outcome is not
  retried; the page reloads current Reader data for reconciliation.
- API, PostgreSQL concurrency, client, authorization, confirmation-store,
  workflow, and responsive browser tests cover the slice.

The fourth local v2.5 slice adds guarded RCON credential binding and rotation:

- Reader sessions can inspect only whether the credential is configured, its
  revision, and its timestamps. The current alias, secret reference, and raw
  password never cross the API or browser read boundary.
- Only an Operator can submit a validated deployment alias, and only while
  scheduled monitoring is paused and no command is `Pending` or `Running`.
- The review is bound to the authenticated subject, server, alias, displayed
  server revision, and displayed credential revision. The final POST carries
  only antiforgery state, the one-time confirmation, and explicit
  acknowledgement.
- Server and credential revisions provide optimistic concurrency. PostgreSQL
  rejects stale or racing bindings, including concurrent first-time inserts,
  without silently replacing the winner.
- An uncertain HTTP outcome is never retried automatically. The page reloads
  sanitized credential metadata so the Operator can reconcile before making a
  new attempt.
- Domain, API, PostgreSQL concurrency, client, authorization,
  confirmation-store, workflow, and responsive browser tests cover the slice.

The fifth local v2.5 slice adds guarded server restart:

- Reader sessions can inspect restart readiness, including monitoring state,
  sanitized RCON binding state, and the count of incomplete commands. Only an
  Operator receives the submission form.
- The review is available only when an RCON binding exists and no retained
  command is `Pending` or `Running`. The Web host refreshes the incomplete
  command snapshot again immediately before forwarding the mutation.
- Antiforgery validation, explicit acknowledgement, and a bounded one-time
  confirmation tied to the subject, server, and `Restart` action prevent
  ordinary double submission and cross-command token reuse.
- The existing API queues only the fixed restart command. No raw command or
  browser-provided RCON payload crosses this workflow, and PostgreSQL continues
  to serialize actual command execution per server.
- An uncertain HTTP or RCON outcome is never retried automatically. The
  Operator returns to durable command history and current server status before
  deciding whether a deliberate follow-up is safe.
- Client, confirmation-store, authorization, submit-time precondition,
  workflow, token-boundary, and responsive browser tests cover the slice.

The sixth local v2.5 slice adds guarded map change:

- Reader sessions can inspect sanitized readiness and expected impact. Only an
  Operator receives the map-name form and confirmation controls.
- The API and Web form share a strict map-name allowlist: ASCII letters,
  digits, underscores, and hyphens only, with an alphanumeric first and last
  character. Command separators, embedded whitespace, paths, and control
  characters are rejected before queueing; the Web form normalizes only
  surrounding whitespace.
- The Operator first enters a map name, then reviews a server-side draft. The
  final POST carries only a bounded one-time token and explicit acknowledgement;
  the map cannot be replaced through a forged confirmation field.
- The confirmation is bound to subject, server, and normalized map, consumed
  before the API call, and followed by a fresh incomplete-command check.
- PostgreSQL remains the execution serialization boundary. The Web host never
  retries an uncertain API or RCON outcome and directs the Operator to durable
  command history and current status before a deliberate follow-up.
- API, client, confirmation-store, authorization, forged-form, workflow,
  token-boundary, and responsive browser tests cover the slice.

Raw command controls remain outside these first six slices. No v2.5 UI change
was deployed before the v2.4 stable-publication gate completed. The exact
`v2.5.0-rc.1` candidate is production-deployed and has passed bounded
acceptance. Stable
[`v2.5.0`](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.5.0) is
published.

Release-candidate preparation and publication completed on 2026-09-11 after
that gate passed. Signed candidate `v2.5.0-rc.1` was published from revision
`c8000c090cb0de03f848ec4e999bcf4505332b93`; [workflow
#34586962203](https://github.com/tov-vl/gold-src-ops/actions/runs/34586962203)
passed `Quality Gate`, `Container Smoke`, `Browser Smoke`, and independent API
and Web published-digest verification. The candidate was subsequently deployed
using those exact immutable digests.

The scope remained frozen to these six slices while bounded production
acceptance ran. On 2026-09-11, a fresh encrypted off-host PostgreSQL
backup, authenticated `100%` repository data check, and network-isolated
candidate restore passed. The exact candidate migration bundle produced 11 EF
Core migration records, all 8 required application tables, and the expected
single controlled-server record. Reapplying the candidate migration bundle
left all 11 migration records unchanged, and the retained previous v2.4 API
passed liveness and readiness against the same migrated copy through a
read-only database connection with background work disabled. The combined
rehearsal completed in approximately 18 seconds; this is an observation, not
an RTO commitment. Matching owner-only evidence remains outside Git, and all
temporary recovery resources were removed.

The compatibility tooling merged in [pull request
#119](https://github.com/tov-vl/gold-src-ops/pull/119) and passed its
[post-merge workflow
#34599354618](https://github.com/tov-vl/gold-src-ops/actions/runs/34599354618).
Production preflight then passed against the exact recorded candidate API and
Web digests without deploying them. The production database and runtime stayed
unchanged, all seven container restart counts remained zero, and public health
returned HTTP `200`.

The digest-pinned rollout and Stage A read-only acceptance then passed on
2026-09-11. The serialized candidate migration completed, only API and Web were
recreated, and the other five control-plane services plus the game host kept
their recorded identities. All seven containers and the game service remained
at zero restarts. Public health, anonymous boundaries, exact candidate
metadata, rollback-reference retention, A2S reachability, the online zero-bot
state, no open incidents or pending durable work, and backup freshness passed
the strict post-rollout checks.

The ten-case live OIDC matrix passed Reader, Operator, missing-role,
expired-token, issuer, and audience boundaries. Reader mutation controls were
concealed, while every v2.5 Operator review flow rendered without final
submission. The post-review durable-state projection exactly matched its
baseline, and the temporary test-only role and token-lifetime settings were
restored and re-read. Sanitized owner-only evidence remains outside Git.

Stage B reversible-state acceptance passed on 2026-09-12. A confirmed pause
advanced the server revision and held both the poll timestamp and snapshot count
unchanged for more than three intervals. The independently available deployment
alias was rebound once with the expected revisions, without changing endpoint
metadata, and a fresh confirmed resume was followed by four reachable
zero-player/zero-bot polls. The rebind used an authenticated Operator API
fallback; the deferred live Web submission and narrowed evidence claim are
recorded explicitly in `docs/v2.5-readiness.md`. Stage B added no incident,
outbox, command, or dead-letter record, and both hosts retained their recorded
process and restart continuity.

A brief incident opened and recovered between Stage A and Stage B. Its two
outbox records were deliberately dispositioned before Stage C. The first
temporary receiver used a source-IP matcher that rejected the observed public
boundary and moved both records to dead letter after one attempt. No database
row was edited directly and no ambiguous delivery was retried automatically.
After the boundary was replaced with a one-time header-protected HTTPS receiver,
an authenticated Operator replay was submitted exactly once for each record.
Both records reached `Processed`, the replay audit delta was exactly two,
pending and dead-letter counts returned to zero, and alert delivery was restored
to disabled. API and Caddy were temporarily recreated before the Stage C
baseline, while their candidate images remained unchanged.

Stage C disruptive-command acceptance passed on 2026-09-12. One fixed restart
reached `Succeeded` and was followed by three healthy scheduled polls. One
change to an installed alternate map reached `Succeeded` and was followed by
two healthy polls; a separate confirmed command restored the original map and
was followed by two more. Every observed poll remained reachable with zero
players and bots. The final audit found no open incident, pending outbox work,
dead letter, or incomplete command; backup evidence remained fresh. All seven
control-plane containers retained their Stage C identities, images, and zero
restart counts, while the game service retained its restart count, invocation,
main process, and single owned UDP listener. Candidate acceptance is therefore
complete. Signed stable tag `v2.5.0` targets the accepted candidate revision;
[workflow #34694005530](https://github.com/tov-vl/gold-src-ops/actions/runs/34694005530)
promoted the exact API and Web digests without rebuilding, independently
verified both stable refs, and preceded GitHub Release publication. The write
path still does not create a disposable server record while no retirement
workflow exists. See `docs/release-notes-v2.5.md` and
`docs/v2.5-readiness.md`.

The active `API-01` window continues independently. Candidate work does not
pause or reset it, and any rollout-time bad or missing primary minute consumes
the unchanged error budget.

For subsequent MVP slices, routine UI-only changes use CI, focused browser
coverage, and one 10-15 minute bounded production smoke. Ordinary backend
changes without schema or infrastructure impact add focused integration checks
but keep the same short live window. A 24-hour soak is reserved for changes to
host or network topology, persistence and recovery, telemetry delivery, or a
major release milestone. Passive health and availability checks should run
automatically; interactive user participation is limited to unavoidable OIDC or
MFA ceremonies and separately approved irreversible or financial actions.

## Completed v2.6 Milestone: Fleet Triage

The first local v2.6 slice turns the Reader inventory into a bounded operational
triage view:

- `GET /api/dashboard/fleet` returns one ordered projection with aggregate
  counts, current server state, latest bot count, open-incident count, and
  freshness derived from the configured polling interval.
- The contract omits notes, credentials, failure reasons, incident details,
  command payloads, and other mutation or secret-bearing data.
- `/operator/servers` uses that single Reader request, treats every open incident
  as attention even when monitoring is paused, and then prioritizes offline,
  stale, healthy, and paused rows. Query-driven state filters, search, and
  sorting remain compatible with static server-side rendering.
- The slice adds no migration and no mutation surface. Unit, in-memory API,
  PostgreSQL translation, Reader authorization, API-client, static-rendering,
  and responsive browser checks define its repository acceptance boundary.
- The signed `v2.6.0-rc.1` candidate was published from revision `b7c95be`,
  deployed by exact API/Web digest, and retained after a 10 minute 38 second
  read-only production smoke. It did not pause or reset the active `API-01`
  evidence window.
- Signed stable `v2.6.0` targets the same accepted revision. Stable
  [workflow #34706665424](https://github.com/tov-vl/gold-src-ops/actions/runs/34706665424)
  skipped both build paths, promoted the exact candidate API and Web digests,
  and independently smoke-tested both stable refs before the
  [GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.6.0)
  was published.

The repository slice is integrated through
[#124](https://github.com/tov-vl/gold-src-ops/pull/124), and its acceptance
contract through [#125](https://github.com/tov-vl/gold-src-ops/pull/125).
Candidate publication, digest-pinned API/Web rollout, control-plane and game
continuity, authenticated Fleet Triage checks, and owner-only evidence are
complete as recorded in `docs/v2.6-readiness.md`. No backup/restore rehearsal,
lifecycle mutation, OIDC reconfiguration, or new multi-day soak was required
for this additive no-migration slice. Stable digest-preserving publication is
complete, and no accepted image was rebuilt.

## Completed v2.7 Milestone: Incident Investigation

The first v2.7 slice turns the existing incident and snapshot Reader contracts
into one bounded investigation path:

- `/operator/incidents/{id}` renders one durable availability incident under
  the Reader policy and handles missing or unavailable data without exposing a
  mutation surface.
- The Web API client composes `GET /api/incidents/{id}`, the associated server
  and current status, and at most 50 snapshots from each 15-minute window around
  incident opening and recovery. Overlapping snapshots are de-duplicated.
- The page presents incident timing, failure streak, trigger and resolution,
  current server context, and boundary observations. It does not claim a full
  causal trace when retained snapshots are absent.
- Fleet triage links to open-incident investigation, while the incident list
  and per-server history link to the exact incident record.
- API-client, static-rendering, missing-record, token-boundary, and responsive
  browser coverage define the repository acceptance boundary.
- The slice adds no migration, command, credential access, background worker,
  or production configuration. It does not pause, reset, or reinterpret the
  active prospective `API-01` window.

The repository slice is integrated through
[#128](https://github.com/tov-vl/gold-src-ops/pull/128). Signed
`v2.7.0-rc.1`, exact API/Web image publication, digest-pinned production
rollout, and a 10 minute 1 second read-only smoke have passed. The smoke retained
the candidate after 11 successful samples, confirmed control-plane and game-host
continuity, A2S reachability with zero bots, no new or open incidents, empty
durable-work queues, fresh backup evidence, and the authenticated read-only
investigation path. Reader-only concealment was reused from Browser Smoke on
the exact Web image because OIDC and authorization were unchanged. No incident
manufacture,
backup/restore rehearsal, lifecycle mutation, RCON traffic, OIDC
reconfiguration, or new multi-day soak was required.

Signed stable `v2.7.0` targets the same accepted revision. Stable
[workflow #34757277795](https://github.com/tov-vl/gold-src-ops/actions/runs/34757277795)
skipped both image build paths, promoted the exact candidate API and Web
digests, and independently verified both stable references. The
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.7.0)
is published. Stable publication is complete, and no accepted image was
rebuilt; details and claim limits are in `docs/v2.7-readiness.md`.

## Completed v2.8 Milestone: Server Trends

The first v2.8 product slice turns retained per-server A2S observations into a
bounded Reader trend view:

- `GET /api/servers/{id}/trends?window=1h|6h|24h|7d` performs server-side
  PostgreSQL bucket aggregation and returns 12 to 28 buckets rather than raw
  multi-day snapshot history;
- `/operator/servers/{id}/history` offers static-rendered range presets and
  separate accessible tracks for observed reachability, average reachable-probe
  latency, and peak reported player/bot counts;
- missing buckets remain visibly unknown and are excluded from percentages and
  averages;
- the UI states that these metrics are recorded A2S probe outcomes, not service
  uptime or evidence that an SLO has been achieved;
- existing recent-observation and incident investigation paths remain intact.

This is an additive Reader-only slice. It adds no migration, background job,
OIDC change, secret handling, or mutation surface. Repository acceptance covers
window semantics, weighted aggregates, response minimization, Reader policy,
static HTML, browser token boundaries, and desktop/mobile overflow. A short
read-only production smoke is sufficient after an eventual candidate rollout;
this slice does not justify another soak or backup/restore rehearsal.

The repository slice is integrated through
[#132](https://github.com/tov-vl/gold-src-ops/pull/132). Signed
`v2.8.0-rc.1`, exact API/Web image publication, digest-pinned production
rollout, and a 10 minute 2 second read-only smoke have passed. The smoke retained
the candidate after 11 successful samples, confirmed control-plane and game-host
continuity, A2S reachability with zero bots, no new or open incidents, empty
durable-work queues, fresh backup evidence, and all four authenticated trend
ranges. Reader-only concealment was reused from Browser Smoke on the exact Web
image because OIDC and authorization were unchanged. No synthetic incident,
backup/restore rehearsal, lifecycle mutation, RCON traffic, OIDC
reconfiguration, or new multi-day soak was required.

Signed stable `v2.8.0` targets the same accepted revision. Stable
[workflow #34765576154](https://github.com/tov-vl/gold-src-ops/actions/runs/34765576154)
skipped both image build paths, promoted the exact candidate API and Web
digests, and independently verified both stable references. The
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.8.0)
is published. Stable publication is complete, and no accepted image was
rebuilt; details and claim limits are in `docs/v2.8-readiness.md`.

## Completed v2.9 Milestone: Recent Operations Activity

The v2.9 product slice adds one bounded Reader timeline for the
latest operational changes across incidents and commands:

- `GET /api/dashboard/activity?limit=` merges at most the requested number of
  recent incident and command records in deterministic reverse-chronological
  order;
- the response contains only event identity, server identity and name,
  category, state, and event time. Incident reasons, command payloads,
  requesters, results, failures, and server addresses stay outside the
  contract;
- `/operator/activity` provides static-rendered All, Incidents, and Commands
  views with direct navigation to incident investigation or per-server command
  history;
- the repository query materializes at most `2 * limit` source rows before the
  final merge and caps the public limit at 100.

This is an additive read-only slice. It adds no migration, worker, realtime
connection, OIDC change, secret handling, or mutation surface. Repository
acceptance covers response minimization, ordering and limit semantics, Reader
authorization, static HTML filtering, browser token boundaries, and
desktop/mobile overflow. It does not justify a new soak or recovery rehearsal.

The repository slice is integrated through
[#137](https://github.com/tov-vl/gold-src-ops/pull/137). Signed
`v2.9.0-rc.1`, exact API/Web image publication, digest-pinned production
rollout, and three healthy read-only samples spanning 405.61 seconds have
passed. The smoke retained the candidate, confirmed public health,
control-plane and game-host continuity, A2S reachability with zero bots, fresh
backup evidence, and zero open incidents or pending durable work. An existing
Operator session verified six minimized activity events and all three
static-rendered views without exposing a mutation or browser secret boundary.
Reader-only concealment was reused from Browser Smoke on the exact Web image
because OIDC and authorization were unchanged.

Signed stable `v2.9.0` targets the same accepted revision. Stable
[workflow #34825735706](https://github.com/tov-vl/gold-src-ops/actions/runs/34825735706)
skipped both image build paths, promoted the exact candidate API and Web
digests, and independently verified both stable references. The
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.9.0)
is published. No synthetic incident, backup/restore rehearsal, lifecycle
mutation, RCON traffic, OIDC reconfiguration, or new soak was required for this
additive no-migration slice. Details and claim limits are in
`docs/v2.9-readiness.md`.

## Completed v2.10 Milestone: Game Events Foundation And Sandbox Agent

The first v2.10 slice establishes a bounded ingress boundary for future
AMX Mod X/ReAPI agents without installing an agent or changing production:

- `POST /api/servers/{id}/game-events` accepts contract version 1 with one
  stable event ID, source-instance ID, monotonic source sequence, allowlisted
  event type, occurrence time, optional map, and aggregate player/bot counts;
- a dedicated OAuth machine permission, `ingest:game-events`, is separate from
  the human `Reader` and `Operator` roles. A namespaced JWT claim binds each
  machine token to exactly one canonical server ID;
- the PostgreSQL inbox is idempotent by event ID and rejects reuse of one
  `(ServerId, SourceInstanceId, SequenceNumber)` tuple;
- the request body is limited to 4 KiB, map names are allowlisted, future clock
  skew is bounded to five minutes, and the contract contains no player
  identifier, chat text, IP address, provider ID, or arbitrary extension bag;
- inbox retention uses server receive time, a 45-day default, bounded batches,
  and low-cardinality ingestion and cleanup metrics.

This local foundation includes the migration, API/application/domain layers,
and focused in-memory and PostgreSQL verification. It does not provision an
Auth0 M2M application, deploy the migration, install an AMX Mod X plugin, send
production events, expose gameplay events to the Web UI, or introduce a broker.
Those are separate rollout and product decisions after this contract is
reviewed. The detailed contract is in `docs/game-events.md` and Decision 24.

The second local slice adds `GoldSrcOps.GameEventAgent` as a separate sandbox
Worker. Its file-backed test source atomically writes a generated event ID,
persistent source identity, monotonic sequence, and exact serialized request to
a bounded SQLite WAL outbox. Leased dispatch recovers after interruption,
accepts only matching `202`/`200` receipts, retries bounded transient and
identity-configuration failures, and preserves conflicts or exhausted entries
in dead-letter state. OAuth client credentials are read from an external secret
file and cached in memory; redirects, remote cleartext HTTP, oversized
responses, and incomplete configuration fail closed. Delivery remains disabled
by default. This is local implementation evidence, not production rollout or
game-host installation evidence.

The third local slice adds a versioned file-spool IPC between a future game
plugin and the companion Worker. A producer publishes one strict, anonymous,
4 KiB source-event envelope through a complete-file rename. The importer uses
bounded `incoming`, `processing`, `accepted`, and `rejected` states plus an
exact-byte SQLite receipt committed with the outbox event. Restart recovery
therefore reconciles the commit boundary without allocating a duplicate event
or sequence. Temporary files are ignored, conflicting record-ID reuse is
quarantined, transient queue or filesystem failures remain retryable, and logs
expose aggregate counts only. Spool import remains disabled by default. The
slice includes no AMX Mod X/ReAPI plugin, production identity, migration,
deployment, game-host installation, or event delivery.

The fourth local slice adds one default-off sandbox AMX Mod X/ReAPI producer
for `round.ended`. It excludes setup and restart pseudo-rounds, validates the
map allowlist, records only aggregate connected player and bot counts, derives
UTC directly from Unix time, and publishes a lowercase UUID v4 envelope through
an owner-only temporary-file permission check and same-directory rename. A
pinned, hash-verified compiler smoke and a producer-shaped fixture parsed by the
strict .NET importer cover the local contract. No plugin is installed, no
production identity is provisioned, and neither migration nor delivery is
activated.

The fifth local slice adds a bounded Reader-only product projection over the
accepted inbox contract. `GET /api/servers/{id}/game-events?limit=` returns only
recent `round.ended` records, newest first, with occurrence time, map, and
aggregate player/bot counts. It omits event/source identities, source sequence,
receive time, intent hash, and raw persistence state. The Blazor `Events` view
uses the same Reader policy and exposes no mutation controls. The query uses the
existing server/occurrence index, so this slice adds no migration and does not
provision an identity, install the producer, deliver a production event, or
change either running host.

All five repository slices are integrated through pull requests #140-#144.
Candidate identity and acceptance evidence are recorded in
`docs/release-notes-v2.10.md` and `docs/v2.10-readiness.md`. Because the
combined milestone contains one additive
migration, candidate acceptance included one fresh encrypted backup, a `100%`
repository check, and one isolated restore/migration/previous-runtime rehearsal
before a digest-pinned dormant API/Web rollout. Signed `v2.10.0-rc.1` targets
revision `c5bb47d`; [workflow
#34956379584](https://github.com/tov-vl/gold-src-ops/actions/runs/34956379584)
built and independently verified the exact API and Web images. The candidate
migration produced the expected 12-entry history and schema, reapplied
idempotently, and remained compatible with retained v2.9 read-only startup.

Production retained the exact candidate after 11 healthy control-plane samples
over 602 seconds and eight game-service continuity checks over 1,045 seconds.
Public health, release identity, A2S with zero bots, backup freshness, durable
queues, incidents, the empty Reader Events view, and the disabled delivery
boundary all passed. This is bounded dormant-release evidence rather than a
soak, production gameplay-delivery result, long-term reliability claim, or
achieved SLO. Signed stable `v2.10.0` targets the same accepted revision. Stable
[workflow #34966981033](https://github.com/tov-vl/gold-src-ops/actions/runs/34966981033)
skipped both image build paths, promoted the exact candidate API and Web
digests, and independently smoke-tested both stable references before the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.10.0)
was published. Machine-client provisioning, game-host installation, delivery
activation, and the first real event remain a separate pilot.

## Completed v2.11 Milestone: Bounded Game-Event Pilot

The first v2.11 slice turns the dormant v2.10 components into a reproducible,
reviewable installation input without crossing the production activation
boundary:

- `GoldSrcOps.GameEventAgent` has a conditional .NET 10 `linux-x64`
  self-contained single-file publish profile with native libraries embedded for
  protected extraction;
- one builder pins and verifies AMX Mod X `1.10.0.5481`, Metamod-R `1.3.0.149`,
  and ReAPI `5.24.0.300`, compiles the producer, strips default plugins, and
  writes an exact manifest for every payload file;
- tracked-dirty development bundles are explicitly ineligible for production,
  immutable output is not overwritten, and plan mode performs no download,
  compile, or write;
- the host installer verifies the external bundle digest, strict manifest,
  component pins, archive safety, and all file hashes before storing a
  content-addressed release beside the live runtime;
- the installed agent environment keeps producer, spool import, and delivery
  off, uses a separate systemd credential boundary, and leaves the unit
  disabled and inactive;
- installation never edits `liblist.gam`, copies plugin files into the live
  game tree, provisions identity, or starts, stops, enables, or restarts a
  service;
- a pre-activation rollback removes only verified dormant files and refuses to
  run after credentials, state, plugin activation, or service activation.

The repository slice is covered by lightweight bundle and installer contract
smokes in ordinary CI. Full toolchain download and bundle construction remain
an explicit release/pilot operation so routine pull requests do not inherit a
large latency penalty. The complete boundary and deferred activation checklist
are in `docs/v2.11-game-event-pilot.md`.

The second local v2.11 slice adds the separately gated activation and active
rollback workflow. Its strict state machine preserves the exact pre-pilot
loader and dormant environment, inspects the issued M2M token for one server
binding and only `ingest:game-events`, starts spool-only, permits one bounded
producer window, requires exactly one sealed event before delivery, and invokes
the same rollback after any failed mutating transition. A deterministic smoke
covers identity/state rejection, config rendering, ordering, secret transport,
boot-disablement, and rollback structure. It performs no target mutation or
production event.

The first bounded production attempt reached spool-only operation, captured and
sealed one anonymous round event, but did not deliver it. Seven scheduled
delivery attempts produced no matching ingress request, durable inbox row, or
Reader result. Explicit rollback restored the plugin-free game service and
removed temporary pilot state; A2S, zero bots, restart continuity, durable
queues, and incidents were healthy afterwards. A follow-up local hardening
slice adds an access-token preflight under the exact delivery service account,
credential, environment, HTTP stack, and systemd sandbox. A later production
retry remains required and must pass that preflight before enabling the
producer or asking a player to complete another round.

The next bounded activation reached the new service-context preflight and
failed before any token-endpoint or API request because the agent treated
systemd's ACL-backed `0440` credential as a generic group-readable file.
Explicit rollback restored the plugin-free game service with zero automatic
restarts and removed temporary identity, credential, activation, and plugin
state. A narrow follow-up accepts that read-only mode only for an immediate,
non-symlink file in the exact `$CREDENTIALS_DIRECTORY`; a rebuilt reviewed
bundle and successful production preflight were still pending at that point.

The third bounded activation used reviewed bundle `2.11.0-pilot.2` from source
revision `ac34f21b3fc3332334e74fe745ca419023e895f0`. Its service-context OAuth
preflight passed before player participation. Spool-only activation, external
A2S, and the zero-bot gate passed; one controlled round produced and sealed
exactly one anonymous event while HTTP delivery remained off. Delivery then
made one ingest request that returned HTTP `202`, produced one durable inbox
row and one matching Reader result, and left no duplicate, pending, in-flight,
receipt, dead-letter, rejected, or temporary spool state.

Explicit active rollback restored the exact plugin-free game runtime with zero
automatic restarts, removed temporary identity, credential, activation, and
plugin state, and left the dormant bundle installed with the agent inactive and
boot-disabled. The control plane remained healthy, A2S remained reachable with
zero bots, and no open incident appeared. This closes the bounded v2.11 pilot;
it does not leave gameplay delivery active, establish long-term reliability or
an achieved SLO, or authorize unattended rollout.

## Completed v2.12 Milestone: Latest Round Overview

The first v2.12 slice makes the already retained gameplay record visible during
ordinary server triage without widening the game-event runtime boundary:

- the Reader server overview requests only the newest retained completed round
  through the existing `GET /api/servers/{id}/game-events?limit=1` projection;
- the compact summary shows occurrence time, map, aggregate players, and bots,
  and links to the existing bounded Events history;
- empty history is a normal state, while an unavailable gameplay projection is
  isolated from the core A2S status so the server overview remains usable;
- the slice adds no API contract, migration, worker, identity, production
  activation, or mutation permission.

Static-rendering integration coverage for populated, empty, and unavailable
gameplay-history states defines the focused repository acceptance boundary.
The product slice is integrated through pull request #156. Signed candidate
`v2.12.0-rc.1` was published from revision `93989c0`, deployed by exact API and
Web digest, and retained after four healthy production samples over 182 seconds.
The authenticated Latest Round and Events views passed, while a separate
692-second check preserved the game service and inactive, boot-disabled event
agent. Two pre-existing pending alert-outbox records remained unchanged with
delivery disabled and are recorded as an operational follow-up; no queue state
was mutated to pass the release gate. Signed stable `v2.12.0` targets the same
accepted revision. Stable
[workflow #35111632801](https://github.com/tov-vl/gold-src-ops/actions/runs/35111632801)
skipped both image builds, promoted and independently verified the exact
candidate digests, and the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.12.0)
is published. Details, rollback rules, and claim limits are defined in
`docs/release-notes-v2.12.md` and `docs/v2.12-readiness.md`. No backup/restore
rehearsal, migration action, pilot reactivation, or long soak was required for
this additive read-only composition.

The v2.12 alert-outbox follow-up completed on 2026-09-16 without a production
mutation. Two read-only samples retained the same two pending records, zero
processing or dead-letter records, zero open incidents, and zero incomplete
commands. The rows are the unattempted `unavailable` and `recovered` pair for
one closed 186.20-second incident, so they are retained as valid deferred
catch-up work rather than deleted or assigned a fictitious terminal status.
Alert delivery remains disabled until a permanent receiver can ingest that
historical pair idempotently and in order without generating a stale page.

## Completed v2.13 Milestone: Gameplay Activity Timeline

The v2.13 product slice brings retained completed rounds into the existing
Reader Recent Activity workflow:

- the bounded dashboard projection merges `round.ended` records with incidents
  and commands before applying the requested global limit;
- the projection exposes only event identity, source type, server identity and
  name, category, recorded state, and occurrence time. Map, population, source
  instance, sequence, receipt time, and intent hash remain outside this view;
- the Reader UI adds a `Rounds` count and filter, visually distinguishes
  gameplay rows, and links each row to the existing bounded Events history;
- desktop and mobile layouts keep all four activity filters visible without
  horizontal page overflow.

This slice changes no database schema or response shape and adds no worker,
identity, mutation permission, event producer, or delivery activation.
Repository acceptance is bounded to cross-source ordering and sanitization,
static Reader filtering, browser token-boundary coverage, and responsive
desktop/mobile rendering.

The product slice is integrated through pull request
[#161](https://github.com/tov-vl/gold-src-ops/pull/161). Its pull request and
post-merge workflows passed `Change Scope`, `Quality Gate`, `Container Smoke`,
and `Browser Smoke`. Signed candidate `v2.13.0-rc.1` was published from revision
`cc80b74`, deployed by exact API and Web digest, and retained after four healthy
production samples over 181 seconds. Authenticated Recent Activity showed
All/Incidents/Commands/Rounds counts of 8/3/4/1, the retained gameplay row linked
to Events, and the minimized activity projection exposed no gameplay detail.
A separate 442-second check preserved the game service and dormant event agent.
Two reviewed deferred alert-outbox records remained unchanged with delivery
disabled. Signed stable `v2.13.0` targets the same accepted revision. Stable
[workflow #35143562487](https://github.com/tov-vl/gold-src-ops/actions/runs/35143562487)
skipped both image builds, promoted and independently verified the exact
candidate digests, and the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.13.0)
is published. No game-host soak, migration or restore rehearsal, pilot
activation, alert-outbox mutation, or gameplay capture was required. See
`docs/release-notes-v2.13.md` and `docs/v2.13-readiness.md`.

## Completed v2.14 Milestone: Scoped Activity Investigation

The v2.14 product slice makes the bounded Reader Recent Activity timeline useful
for investigating one controlled server without widening the read boundary:

- `GET /api/dashboard/activity` accepts optional `serverId` and validated
  `kind=all|incidents|commands|gameplay` filters while retaining the existing
  sanitized response shape;
- server and source filters are applied to each source query before its bounded
  `Take(limit)`, followed by the existing global newest-first limit, so newer
  unrelated records cannot displace an older matching event;
- the static-rendered Activity page adds a server selector and preserves that
  scope across type tabs, refresh, and empty-result navigation, while
  `Clear server` intentionally removes the server scope;
- summary and tab counts remain based on one all-source bounded snapshot for
  the selected server, while a selected type uses a separate bounded source
  query for the timeline rows;
- invalid activity kinds return a validation problem instead of silently
  broadening the query.

This additive slice changes no database schema, response body, authorization
policy, worker, identity, mutation permission, production runtime, or event
delivery state. Focused repository acceptance covers filter forwarding,
pre-limit PostgreSQL filtering, query-string encoding, static Reader rendering,
and responsive Chromium behavior on desktop and mobile.

The product slice is integrated through pull request
[#166](https://github.com/tov-vl/gold-src-ops/pull/166). Its pull request and
post-merge workflows passed `Change Scope`, `Quality Gate`, `Container Smoke`,
and `Browser Smoke`. Signed candidate `v2.14.0-rc.1` was published from revision
`c5402de`, deployed by exact API and Web digest, and retained after three healthy
production samples over 181 seconds. Authenticated Recent Activity showed
scoped All/Incidents/Commands/Rounds counts of 8/3/4/1; type tabs, Refresh, and
`Clear server` preserved the intended query scope. A separate 234-second check
preserved the game service and dormant event agent. Two reviewed deferred
alert-outbox records remained unchanged with delivery disabled. Signed stable
`v2.14.0` targets the same accepted revision. Stable
[workflow #35212041218](https://github.com/tov-vl/gold-src-ops/actions/runs/35212041218)
skipped both image builds, promoted and independently verified the exact
candidate digests, and the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.14.0)
is published. No game-host soak, migration or restore rehearsal, pilot
activation, alert-outbox mutation, Auth0 change, RCON action, or gameplay
capture was required. See `docs/release-notes-v2.14.md` and
`docs/v2.14-readiness.md`.

## Completed v2.15 Milestone: Bounded Activity Windows

The first v2.15 product slice adds an explicit investigation horizon to the
Reader Recent Activity workflow:

- `GET /api/dashboard/activity` accepts optional, validated
  `window=1h|6h|24h|7d`; omitting it preserves the existing API behavior for
  current clients;
- incidents, commands, and completed rounds are constrained by their effective
  event time before each source query applies `Take(limit)`, followed by the
  existing deterministic global newest-first limit;
- the static-rendered Reader UI defaults to `24h` and preserves the selected
  range across server filtering, event-type tabs, refresh, clear-server, and
  empty-result navigation;
- every server section exposes a predictable `24h` server-scoped Activity entry
  point, and incident investigation links to the corresponding server-scoped
  incident view without broadening authorization or exposing new data;
- invalid windows return a validation problem instead of silently widening the
  query;
- focused service, API, PostgreSQL, Reader client, static-rendering, and
  responsive Chromium coverage protects the window contract and sanitized
  response boundary.

This additive slice changes no response body, database schema, authorization
policy, worker, identity, mutation permission, game-host runtime, or event
delivery state.

The two product slices are integrated through pull requests
[#169](https://github.com/tov-vl/gold-src-ops/pull/169) and
[#170](https://github.com/tov-vl/gold-src-ops/pull/170). Their pull request and
post-merge workflows passed `Change Scope`, `Quality Gate`, `Container Smoke`,
and `Browser Smoke`. Signed candidate `v2.15.0-rc.1` was published from revision
`fd63e15`, deployed by exact API and Web digest, and retained after four healthy
production samples over 182 seconds. Authenticated Recent Activity verified the
`24h` default, all four windows, contextual entry points, scope-preserving
navigation, and server-only clearing. Two reviewed deferred alert-outbox
records remained unchanged with delivery disabled. Signed stable `v2.15.0`
targets the same accepted revision. Stable
[workflow #35227905125](https://github.com/tov-vl/gold-src-ops/actions/runs/35227905125)
skipped both image builds, promoted and independently verified the exact
candidate digests, and the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.15.0)
is published. No game-host soak, migration or restore rehearsal, pilot
activation, alert-outbox mutation, Auth0 change, RCON action, or gameplay
capture was required. See `docs/release-notes-v2.15.md` and
`docs/v2.15-readiness.md`.

## Completed v2.16 Milestone: Bounded Activity Pagination

The v2.16 product slice extends the Reader Recent Activity investigation
without turning it into an unbounded history endpoint:

- `GET /api/dashboard/activity` accepts an optional opaque `cursor` and returns
  nullable `previousCursor` and `nextCursor` links alongside the existing
  bounded items;
- every cursor fixes the UTC query anchor and is bound to the requested limit,
  controlled server, event type, and activity window; malformed cursors and
  cursors reused under a different scope return a validation problem;
- each source query materializes at most `offset + limit + 1` rows, the cursor
  offset is capped at 500, and the final cross-source merge remains ordered and
  bounded;
- the static-rendered Reader page exposes `Newer` and `Older` navigation,
  preserves the active server, type, and range while paging, and intentionally
  returns to the newest page when one of those filters changes;
- focused cursor, service, API, Reader client, static-rendering, and responsive
  Chromium coverage protects the bounded contract and desktop/mobile layout.

This is an additive read-only response change. It adds no database migration,
authorization-policy change, worker, identity, mutation permission, game-host
runtime, or event-delivery activation. Pull request
[#173](https://github.com/tov-vl/gold-src-ops/pull/173) integrated the product
revision after `Change Scope`, `Quality Gate`, `Container Smoke`, and `Browser
Smoke` passed. The post-merge workflow passed the same four gates. Signed
candidate `v2.16.0-rc.1` was published from revision `545909f`, deployed by
exact API and Web digest, and retained after four healthy production samples
over 182 seconds. An authenticated Reader session rendered six natural `7d`
events; the fixed 50-item page therefore exposed no pagination control. A
bounded API cycle accepted a canonical cursor, rejected malformed and
mismatched-scope cursors, and verified filter resets without manufacturing
production data. Two reviewed deferred alert-outbox records remained unchanged
with delivery disabled. Signed stable `v2.16.0` targets the same accepted
revision. Stable
[workflow #35252019303](https://github.com/tov-vl/gold-src-ops/actions/runs/35252019303)
skipped both image builds, promoted and independently verified the exact
candidate digests, and the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.16.0)
is published. No game-host soak, migration or restore rehearsal, pilot
activation, alert-outbox mutation, Auth0 change, RCON action, or gameplay
capture was required. See `docs/release-notes-v2.16.md` and
`docs/v2.16-readiness.md`.

## Completed v2.17 Milestone: Alert Delivery Overview

The v2.17 product slice adds a Reader-facing operational summary for the
existing durable alert outbox:

- `GET /api/alert-delivery/status` returns the configured delivery state,
  pending, processing, and dead-letter counts, the oldest pending event time,
  and an explicit UTC observation time;
- the projection is aggregate-only and excludes payloads, delivery errors,
  webhook addresses, authorization values, and other secret material;
- `/operator/alert-delivery` presents clear, in-progress, paused, and
  action-required states, with a direct path into the bounded dead-letter
  review workflow;
- the endpoint and page reuse the existing Reader policy, while delivery
  activation and replay remain unchanged;
- focused application, API authorization, PostgreSQL, Reader client,
  static-rendering, token-boundary, and responsive Chromium coverage protects
  the new read-only surface.

This slice adds no database migration, worker, identity, mutation permission,
game-host runtime, webhook configuration, or event-delivery activation. Pull
request [#177](https://github.com/tov-vl/gold-src-ops/pull/177) integrated the
product revision after all required checks passed. Signed candidate
`v2.17.0-rc.1` was published from revision `fc71368`, deployed by exact API and
Web digest, and retained after four healthy samples over 181 seconds plus eight
game-host continuity checks over 225 seconds. Authenticated Reader output
matched the owner-only aggregate, delivery stayed disabled, and the two
reviewed pending records remained stable. The first rollout attempt failed
closed on a version-string preflight mismatch and automatically restored
v2.16; the corrected exact-digest rollout then passed. Stable workflow
[#35273291824](https://github.com/tov-vl/gold-src-ops/actions/runs/35273291824)
promoted and independently verified both accepted digests without rebuilding,
and the [GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.17.0)
is published. See `docs/release-notes-v2.17.md` and
`docs/v2.17-readiness.md` for the bounded claim and anomaly record.

## Completed v2.18 Milestone: Pending Delivery Triage

The v2.18 product slice adds the bounded read-only queue inspection required
before any future delivery activation:

- `GET /api/alert-delivery/pending?limit=&cursor=` lists only `Pending` rows in
  ascending claim order using the existing partial claim index;
- the versioned opaque cursor is based on next-attempt time, occurrence time,
  and event ID, with a default page size of 50 and a maximum of 200;
- the safe projection contains event identity and type, retry timing and count,
  plus linked incident/server display identity and `Open`, `Recovered`, or
  `Missing` relation state;
- payloads, delivery errors, claim identity, webhook data, server addresses,
  credentials, and mutation controls remain outside the contract;
- `/operator/alert-delivery/pending` provides a static-rendered Reader table,
  empty/failure states, and bounded forward navigation;
- focused service, cursor, authorization, PostgreSQL translation, Reader
  client, static-rendering, token-boundary, and responsive Chromium tests cover
  the new surface.

The slice is additive and requires no migration because its ordering matches
`IX_outbox_messages_pending_claim`. It changes no worker, retry policy,
authorization role, identity, delivery configuration, game-host runtime, or
production queue state. Pull request #180 integrated the product slice, and
pull request #181 closed the PostgreSQL game-event idempotency race exposed by
the first pre-publication candidate gate. Signed `v2.18.0-rc.2` at revision
`0dc6b30` published and independently verified both immutable images.

Production retained those exact API and Web digests after four healthy samples
over 181 seconds. Public health, A2S reachability, zero bots, container and game
service continuity, incident and durable-work invariants, and backup freshness
passed. The Reader page matched the natural two-row pending baseline, with
delivery disabled, zero processing rows, zero attempts, zero missing links, and
zero dead letters. Stable workflow
[#35335400426](https://github.com/tov-vl/gold-src-ops/actions/runs/35335400426)
promoted and verified both accepted digests without rebuilding, and the
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.18.0)
is published. See `docs/release-notes-v2.18.md` and
`docs/v2.18-readiness.md` for the bounded claim and anomaly record.

## Completed v2.19 Milestone: Permanent Receiver Readiness

The product/operations slice closes the receiver-selection gate without
prematurely draining the durable alert backlog:

- completed: test Grafana Cloud IRM as the preferred incoming-webhook candidate
  through a dedicated integration with no escalation chain;
- completed: retain `eventId`, `incidentId`, and source timestamps in the
  synthetic receiver evidence without notifying a user;
- failed closed: the exact duplicate unavailable event created a second firing
  group, and the recovery plus its duplicate created two separate resolved
  groups while both unavailable groups remained firing;
- selected: implement the thin durable adapter with exact event-level
  idempotency, per-incident ordering, catch-up mode, and a provider outbox;
- completed locally: add the independent `GoldSrcOps.AlertReceiver` API and
  dedicated `receiver` PostgreSQL migration, with atomic event ledger,
  incident state, provider outbox, fail-safe `CatchUp` default, and
  PostgreSQL-backed readiness;
- completed locally: the provider-delivery core claims work with PostgreSQL
  `SKIP LOCKED`, preserves strict per-incident order, retries bounded failures,
  recovers expired claims, dead-letters exhausted/permanent failures, and
  deletes processed rows through bounded retention;
- completed locally: provider delivery remains disabled by default, requires
  explicit HTTPS endpoint plus authorization when enabled, sends a stable
  source-event idempotency key and provider-neutral action envelope, does not
  follow redirects or read response bodies, and exposes only bounded
  secret-free metrics;
- completed locally: twenty-five real-PostgreSQL integration cases plus nine
  focused delivery tests cover ingestion, exact/conflicting duplicates,
  transition and provider ordering, concurrent races and claims, catch-up
  suppression, lease recovery, retry/restart durability, dead-letter blocking,
  migration upgrade compatibility, retention, transport classification,
  metrics, and fail-closed configuration;
- completed locally: preserve valid recovery correlation across PostgreSQL's
  microsecond precision boundary and a receiver restart, without modifying
  source JSON or weakening exact event-level duplicate checks;
- completed locally: add the independent non-root receiver image, exact
  receiver migration bundle, file-backed secret entrypoint, fail-closed
  standalone and `gso-control-01` co-location Compose contracts, resource
  limits, and CI container smoke;
- completed locally: give the dedicated receiver database a distinct encrypted
  restic archive/tag namespace and prove both receiver migrations, a
  suppressed CatchUp pair across restart, a `100%` repository check, isolated
  restore, and idempotent migration reapplication;
- completed locally: add a fail-closed muted-provider Compose overlay,
  deployment preflight, and plan-first synthetic trial that keeps endpoint and
  Bearer material in owner-controlled files outside Git and requires one
  one-attempt `Trigger` followed by one one-attempt `Resolve` despite exact
  duplicate source submissions;
- completed: execute the isolated trial against the dedicated muted provider
  route with ingestion statuses `202`, `204`, `202`, `204`, exactly one
  one-attempt `Trigger`, exactly one one-attempt `Resolve`, and one resolved
  provider group containing two ordered alerts;
- completed: confirm the provider route had no escalation chain, involved no
  users, produced no notification effect, and left the production queue
  untouched; retain sanitized transport and provider observations outside Git;
- selected: use the existing paid Selectel VDS `gso-control-01` for the first
  persistent placement, reusing production Caddy and its edge network without
  publishing a second ingress; this is process/data isolation, not a separate
  failure domain or availability claim;
- completed: merge the reviewed receiver deployment package;
- completed: publish and independently verify the immutable AlertReceiver image
  alongside API and Web artifacts;
- completed: deploy signed `v2.19.0-rc.2` on `gso-control-01` in `CatchUp` mode
  with provider delivery disabled, and pass the bounded health, migration,
  resource, backup, restore, and continuity evidence;
- failed closed: the bounded historical catch-up accepted and suppressed the
  opening event, then rejected the matching recovery because the receiver
  incorrectly treated the opening failure count as immutable; the sender was
  disabled, the recovery was preserved as a dead letter, and no provider work
  was created;
- completed: publish `v2.19.0-rc.3` with PostgreSQL regression coverage and a
  receiver correlation fix that accepts a nondecreasing final failure count,
  stores that final value, and still rejects a lower value without mutation;
- completed: deploy only the exact `rc.3` receiver digest, replay the preserved
  recovery once through the guarded operator boundary, run exactly one bounded
  sender dispatcher, and verify a resolved two-event CatchUp incident with the
  final failure count and zero provider work;
- completed: return the source sender to disabled, retain the receiver in
  `CatchUp`, verify public health, fresh reachable A2S with zero bots, empty
  durable work, and unchanged control-plane/game-host continuity;
- completed: publish signed stable `v2.19.0` from the exact accepted `rc.3`
  revision; stable workflow
  [#35523842242](https://github.com/tov-vl/gold-src-ops/actions/runs/35523842242)
  skipped all three builds, promoted and independently verified the accepted
  API, Web, and AlertReceiver digests, and the
  [GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.19.0)
  is published;
- completed: run one separately gated post-release provider canary through the
  stable receiver; a fresh pair produced one ordered one-attempt `Trigger` and
  one ordered one-attempt `Resolve`, and the owner confirmed receipt of one
  email notification;
- failed closed and preserved: an invalid placeholder authorization value
  produced one HTTP `403` provider dead letter before the accepted pair; the
  matching source recovery was reconciled in `CatchUp` without provider action
  or direct database mutation, and the stale `Trigger` remains terminal rather
  than being replayed after recovery;
- next: add bounded provider-outbox inspection and audited reviewed disposition
  while preserving the immutable historical failure;
- keep the sender and provider worker disabled outside separately reviewed
  operations until that operational boundary is available and sustained
  activation is authorized.

The repository contract, candidate comparison, direct-trial result, local
adapter foundation, and provider-delivery core are recorded in
`docs/v2.19-permanent-receiver-readiness.md`; the release boundary is recorded
in `docs/release-notes-v2.19.md` and `docs/v2.19-readiness.md`; the separate
live-provider evidence is recorded in `docs/v2.19-provider-canary.md`. No secret
was stored; the dedicated receiver database and runtime are persistent, the
source recovery is processed after one audited replay, the bounded provider
pair is terminal, and both delivery workers are configured off. The
compatibility remediation and later canary changed no identity, UI, game-host,
schema, or published-artifact boundary.

## Completed v2.20 Milestone: Provider Delivery Operations

The first local slice adds the bounded operational boundary required by the
preserved v2.19 provider dead letter without authorizing delivery activation:

- completed locally: add an append-only `receiver.provider_outbox_reviews`
  relation with one review per provider message and one immutable result per
  idempotency request;
- completed locally: expose separately authorized internal list, detail,
  review, and review-result endpoints with cursor pagination, bounded request
  sizes, and sanitized metadata only;
- completed locally: preserve the source message as `DeadLetter`; review does
  not replay, delete, retry, reclassify, or unblock later work for the same
  incident;
- completed locally: keep provider operations disabled by default and hidden
  as `404`, with an authorization value independent from ingestion and provider
  delivery credentials;
- completed locally: prove exact retry idempotency, conflicting reuse,
  one-review uniqueness, concurrent requests, non-dead-letter rejection,
  pagination, authorization separation, and PostgreSQL timestamp consistency;
- completed locally: inspect the generated migration SQL and confirm one
  additive table, one unique index, and one restrictive foreign key with no
  existing-row rewrite or backfill;
- completed locally: add an Operator-only BFF list, detail, and immutable
  review receipt with a dedicated server-side receiver credential that never
  reaches browser code;
- completed locally: bind review submission to antiforgery, authenticated
  subject, message, idempotency request, and a single-use confirmation; an
  uncertain transport result is reconciled by receipt and never retried;
- completed locally: verify the provider review UI at desktop and mobile
  viewports with no horizontal overflow and no raw payload or credential
  projection;
- completed locally: add disabled-by-default receiver and Web deployment
  contracts with one shared file-backed operations credential, a private BFF
  endpoint, and no provider-delivery activation;
- completed locally: add a cross-stack preflight that keeps the public Caddy
  allowlist limited to availability-event POSTs and rejects direct secret
  values in Compose environment configuration;
- completed locally: extend container smoke across the public Caddy and private
  operations path, then pass encrypted backup creation, a `100%` repository
  check, isolated restore, and reapplication of all three receiver migrations;
- completed locally: classify v2.20 as R3 and add a pending readiness/release
  package with disabled-first rollout, recovery, authorization, one-review,
  rollback, and claim boundaries;
- completed: merge product/readiness PR #196 and focused host-alias remediation
  PR #197 through protected `main`, then publish and independently verify signed
  `v2.20.0-rc.2` from merge `c91b660`;
- completed: pass the R3 backup, restore, migration, disabled-first rollout,
  private authorization, public-route, one-review, immutable receipt, and
  211-second continuity gates while both delivery workers remained disabled;
- completed: publish signed stable `v2.20.0`; stable workflow
  [#35603766807](https://github.com/tov-vl/gold-src-ops/actions/runs/35603766807)
  skipped all three builds, promoted and independently verified the accepted
  API, Web, and AlertReceiver digests, and the
  [GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.20.0)
  is published;
- keep source alert delivery and provider delivery disabled until separately
  reviewed sustained operation is authorized.

The contract and accepted rollout boundaries are recorded in
`docs/v2.20-provider-delivery-operations.md`, `docs/v2.20-readiness.md`, and
`docs/release-notes-v2.20.md`. The additive receiver schema and one immutable
review are retained; no provider replay, deletion, reclassification, source
delivery, or provider-worker activation occurred.

## Completed v2.21 Milestone: Provider Delivery Overview

The first v2.21 product slice adds a read-only Operator overview for the
independent provider outbox without widening the v2.20 mutation boundary:

- completed locally: add one separately authorized receiver status endpoint
  reporting provider-worker configuration, pending, processing, dead-letter,
  and unreviewed-dead-letter counts plus oldest-pending and observation times;
- completed locally: compose that sanitized snapshot through the existing
  server-side provider-operations client without exposing its authorization to
  browser code;
- completed locally: add an Operator-only `/operator/provider-delivery` page
  that distinguishes clear, active, paused-with-work, and action-required
  states and links to the existing immutable dead-letter review workflow;
- completed locally: keep the overview read-only and explicitly unable to
  retry, replay, delete, reclassify, unblock, or enable provider work;
- completed locally: reuse the existing provider-outbox schema and statistics
  path with no migration, source-delivery change, provider activation, identity
  change, public route, or game-host change;
- completed locally: focused receiver, BFF client, static-rendered
  authorization, PostgreSQL, and responsive Chromium coverage passed, followed
  by the complete local Quality Gate with no vulnerable packages reported;
- completed: integrate the product slice through pull request
  [#199](https://github.com/tov-vl/gold-src-ops/pull/199) as squash merge
  `260eeff`; required `Change Scope`, `Quality Gate`, `Container Smoke`, and
  `Browser Smoke` checks passed before merge;
- completed locally: classify the release as R1 and prepare the separate
  `v2.21.0-rc.1` readiness, compatibility, rollback, short acceptance, and
  claim-boundary record without repeating unrelated recovery exercises;
- completed: merge readiness PR
  [#200](https://github.com/tov-vl/gold-src-ops/pull/200), freeze exact revision
  `f9b7945`, and publish independently verified `v2.21.0-rc.1` API, Web, and
  AlertReceiver images in candidate workflow
  [#35618048968](https://github.com/tov-vl/gold-src-ops/actions/runs/35618048968);
- completed: roll out only AlertReceiver and Web by digest, keep API, database,
  ingress, telemetry, identity, and game-host runtime unchanged, and pass three
  healthy read-only samples spanning 181 seconds while both delivery workers
  remained disabled;
- completed: publish signed stable `v2.21.0`; stable workflow
  [#35624106092](https://github.com/tov-vl/gold-src-ops/actions/runs/35624106092)
  skipped all three builds, promoted and independently verified the accepted
  API, Web, and AlertReceiver digests, and the
  [GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.21.0)
  is published.

This is an R1 additive read-only slice. Provider delivery and source alert
delivery remain disabled operational decisions outside the milestone.

## Completed v2.22 Milestone: End-to-End Delivery Readiness

The first v2.22 product slice makes the complete delivery path observable
without turning the Operator UI into an activation surface:

- completed locally: extend the sanitized receiver status with its configured
  `CatchUp` or `Live` mode without exposing endpoint or authorization data;
- completed locally: compose the existing source alert-delivery snapshot and
  receiver provider-delivery snapshot in the Web BFF;
- completed locally: show control-plane sender, receiver mode, and provider
  worker as one delivery chain with explicit `Safely paused`, `Partially
  active`, `Action required`, and `Live` states;
- completed locally: preserve the existing provider queue and immutable review
  workflow while adding no retry, replay, delete, reclassification, unblock,
  enable, or configuration action;
- no database migration, public route, identity change, provider mutation,
  worker activation, or game-host change is part of this slice;
- completed locally: focused readiness rendering passed for action-required,
  safely paused, live, and unknown mixed-version states; the opt-in browser
  check passed at desktop and mobile viewports without horizontal overflow;
  format, solution build, documentation validation, and 774 non-PostgreSQL
  tests passed;
- completed: integrate the product slice through pull request
  [#203](https://github.com/tov-vl/gold-src-ops/pull/203) as squash merge
  `cda2047`; final product workflow
  [#35637975342](https://github.com/tov-vl/gold-src-ops/actions/runs/35637975342)
  and post-merge workflow
  [#35639230653](https://github.com/tov-vl/gold-src-ops/actions/runs/35639230653)
  passed the required quality, container, and browser gates on clean runners;
- completed locally: classify the release as R1 and prepare the separate
  `v2.22.0-rc.1` readiness, compatibility, rollback, short acceptance, and
  claim-boundary record without repeating unrelated recovery exercises;
- completed: merge readiness PR
  [#204](https://github.com/tov-vl/gold-src-ops/pull/204), freeze exact revision
  `7c4d6f6`, and publish independently verified candidate images in workflow
  [#35651626318](https://github.com/tov-vl/gold-src-ops/actions/runs/35651626318);
- completed: roll out only AlertReceiver and Web by digest, pass bounded
  read-only production acceptance, and promote the exact accepted API, Web,
  and AlertReceiver digests without rebuild in stable workflow
  [#35659136810](https://github.com/tov-vl/gold-src-ops/actions/runs/35659136810);
- completed: publish signed stable tag and
  [GoldSrcOps v2.22.0](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.22.0),
  with sanitized release evidence and explicit claim limits.

Both delivery workers remain operationally disabled, the receiver remains in
`CatchUp`, and any activation plus passive observation window is a separately
authorized runtime operation outside this release.

## Current API Scope

Access policies for these endpoints are implemented as defined in
`docs/security.md`.

Servers:

- `POST /api/servers`
- `GET /api/servers`
- `GET /api/servers/{id}`
- `PATCH /api/servers/{id}`
- `POST /api/servers/{id}/enable`
- `POST /api/servers/{id}/disable`

Credentials:

- `PUT /api/servers/{id}/credentials/rcon`
- `GET /api/servers/{id}/credentials`

Monitoring:

- `GET /api/servers/{id}/status`
- `GET /api/servers/{id}/snapshots?from=&to=&limit=`
- `GET /api/servers/{id}/trends?window=1h|6h|24h|7d`
- `GET /api/dashboard/overview`
- `GET /api/dashboard/fleet`
- `GET /api/dashboard/activity?limit=&serverId=&kind=all|incidents|commands|gameplay&window=1h|6h|24h|7d&cursor=`

Incidents:

- `GET /api/incidents/open`
- `GET /api/servers/{id}/incidents?limit=`
- `GET /api/incidents/{id}`

Commands:

- `POST /api/servers/{id}/commands/change-map`
- `POST /api/servers/{id}/commands/restart`
- `POST /api/servers/{id}/commands/say`
- `POST /api/servers/{id}/commands/raw`
- `GET /api/servers/{id}/commands`
- `GET /api/commands/{commandId}`

Alert delivery:

- `GET /api/alert-delivery/status`
- `GET /api/alert-delivery/pending?limit=&cursor=`
- `GET /api/alert-delivery/dead-letters`
- `GET /api/alert-delivery/dead-letters/{eventId}`
- `POST /api/alert-delivery/dead-letters/{eventId}/replay`
- `GET /api/alert-delivery/replays/{requestId}`

Game events:

- `GET /api/servers/{id}/game-events?limit=`
- `POST /api/servers/{id}/game-events`

Health and metrics:

- `GET /health/live`
- `GET /health/ready`
- `GET /metrics`

## Current Core Domain Entities

`Server`:

- `Id`
- `Name`
- `Game`
- `Host`
- `QueryPort`
- `RconPort`
- `IsEnabled`
- `PollIntervalSeconds`
- `Notes`
- `CreatedAtUtc`

`ServerCurrentState`:

- `ServerId`
- `Status`
- `IsReachable`
- `LastCheckedAtUtc`
- `LastSuccessAtUtc`
- `LatencyMs`
- `CurrentMap`
- `Players`
- `MaxPlayers`
- `FailureReason`

`PollSnapshot`:

- `Id`
- `ServerId`
- `CheckedAtUtc`
- `IsReachable`
- `LatencyMs`
- `Map`
- `Players`
- `MaxPlayers`
- `Bots`
- `RawVersion`
- `FailureReason`

`AvailabilityIncident`:

- `Id`
- `ServerId`
- `Type`
- `OpenedAtUtc`
- `ClosedAtUtc`
- `StartReason`
- `EndReason`
- `ConsecutiveFailures`

`ServerCredential`:

- `Id`
- `ServerId`
- `Kind`
- `SecretReference` (canonical `rcon-secret://<alias>` value)
- `CreatedAtUtc`
- `UpdatedAtUtc`

`CommandExecution`:

- `Id`
- `ServerId`
- `Type`
- `Status`
- `Payload`
- `RequestedBy` (derived from the authenticated token subject; never supplied by the command request)
- `RequestedAtUtc`
- `StartedAtUtc`
- `CompletedAtUtc`
- `ResultSummary`
- `FailureReason`

`GameEventInboxEntry`:

- `Id`
- `ServerId`
- `SourceInstanceId`
- `SequenceNumber`
- `ContractVersion`
- `Type`
- `OccurredAtUtc`
- `ReceivedAtUtc`
- `Map`
- `Players`
- `Bots`
- `IntentHash`

Future entity candidates:

- `PlayerSnapshot`
- A derived gameplay projection only after retained event data demonstrates a
  concrete Reader or Operator workflow.

Alert delivery state and replay audit are intentionally Infrastructure
persistence models, not future Domain entities.

## Verification Plan

Released automated baseline:

- Unit tests for A2S packet parsing with captured byte arrays.
- Unit tests for state transition rules.
- Integration tests for `POST /api/servers` and `GET /api/servers/{id}/status`.
- Testcontainers for PostgreSQL.
- Fake query client for deterministic polling tests.
- Integration test for incident opening after repeated failures.
- Integration coverage for `PATCH /api/servers/{id}`.
- Integration coverage for enable/disable behavior.
- Unit coverage for command execution and credential domain rules.
- API integration coverage for command queueing and credential metadata.
- PostgreSQL-backed integration coverage for the command and credential schema.
- Unit coverage for secret-reference resolution and GoldSrc RCON protocol/client behavior.
- Unit and API integration coverage for command execution metrics.
- Unit and PostgreSQL integration coverage for background dispatch, atomic per-server claiming, and interrupted-command recovery.
- API integration coverage for anonymous, Reader, and Operator access across the endpoint policy matrix.
- API integration coverage proving command requester identity comes from the authenticated token subject.
- Unit and PostgreSQL integration coverage for snapshot-retention cutoff,
  bounded batching, metrics, and preservation of non-snapshot monitoring data.
- API and PostgreSQL integration coverage for bounded dead-letter inspection,
  audited replay, idempotency, rollback, aggregate ordering, and concurrent
  requests.
- Unit and API integration coverage for replay outcome metrics, Prometheus
  export, HTTP-validation accounting, sanitized lifecycle logs, cancellation,
  and fault redaction.
- Domain, application, API, and PostgreSQL integration coverage for versioned
  game-event validation, machine authorization, server binding, idempotency,
  sequence conflicts, request bounds, metrics, and bounded retention.
- Application, API, PostgreSQL, static-rendered Web, and browser coverage for
  the bounded Reader-only round-event projection, minimal response fields,
  authorization split, missing resources, and responsive desktop/mobile layout.
- SQLite-backed agent coverage for persistent source identity, monotonic
  sequence allocation, capacity, lease recovery, exact-byte retry,
  retry/dead-letter transitions, receipt validation, HTTP classification, and
  client-credentials token caching without external network calls.

For v1.1:

- Container-image smoke coverage for the documented deployment shape.

For v2 alert delivery:

- Unit and PostgreSQL integration coverage for transactional enqueueing,
  claiming, ordering, retry, dead-letter, stale-claim recovery, metrics, log
  safety, and bounded retention.
- Synthetic HTTP-server coverage for one POST per attempt, idempotency headers,
  status classification, timeout, `Retry-After`, redirect, and response bounds.
- Production container smoke coverage for HTTPS startup validation, enabled
  dispatcher registration, and endpoint/authorization log safety.

For the completed v2.3 deployment milestone:

- Completed: configuration and fail-open API integration coverage for optional
  OTLP export without changing direct metric names, bounded labels, or API
  readiness semantics.
- Completed: container-level validation of Collector, Prometheus, and Grafana
  configuration, provisioning, the private application-to-Collector metric
  path, and API readiness after Collector loss.
- Completed: deterministic host-preflight coverage for Docker boot enablement,
  time, capacity, firewall scope, prohibited public listeners, published ports,
  and external dependency failures; live output remains separate target
  evidence.
- Completed: target-environment evidence for TLS, OIDC metadata, secret
  injection, external A2S/RCON traffic, backup restoration, and immutable
  rollback.
- Completed: a controlled stop/recovery scenario that verifies incidents and
  durable alert state without treating YaPB sessions as real-player adoption.

## Portfolio Baseline And Remaining Gaps

### v2.23 Managed Game-Server Profile

Status: **implementation and target acceptance complete; accepted profile
active after the required rollback rehearsal**.

The next product slice returns to the controlled ReHLDS runtime. It adds one
versioned, credential-free public match profile and map rotation with plan-only
inspection, exact backup, fail-closed apply, current-invocation verification,
map-change reapplication after ReGameDLL defaults, and active rollback. The
second target run proved the need for that map-change hook, then restored the
exact baseline. The corrected merged profile subsequently passed external A2S,
all eleven authenticated RCON checks, one audited transition to `de_inferno`,
post-transition rule verification, active rollback, host baseline checks, and a
final external baseline A2S probe. The same accepted profile was then activated
from final `main`, with external A2S, all eleven managed RCON checks, active
hashes, map-change hook, and zero restarts verified. Provider-delivery outcome
history remains a later backlog
item because it does not improve the playable MVP while both delivery workers
remain disabled outside bounded operations.

The first local increment is defined in
[`docs/v2.23-managed-server-profile.md`](v2.23-managed-server-profile.md).

### v2.24 Guarded Game-Server Autostart

Status: **accepted on the target game host**.

The accepted public profile should survive a planned host reboot without
silently starting drifted bytes. This slice adds a plan-first, reversible boot
policy that enables only the game service behind a hash- and metadata-bound
systemd pre-start guard. It leaves the event agent and automatic host reboot
disabled, preserves the active game invocation while changing policy, and
requires one controlled reboot plus independent A2S and RCON evidence before
acceptance. Profile replacement remains interlocked until boot policy is first
returned to active/disabled.

Merged revision `2928522` passed hash-bound apply and a controlled target reboot
on 2026-09-22. The new boot session retained operator access, the installed
guard passed, the game service returned `active/enabled` with zero restarts,
and the event agent remained `inactive/disabled`. Independent control-plane
A2S and authenticated RCON probes confirmed the accepted public profile, zero
players and bots, all eleven managed invariants, and the fixed source policy.
Automatic host reboot remains disabled.

The bounded contract and target gates are defined in
[`docs/v2.24-guarded-gameserver-autostart.md`](v2.24-guarded-gameserver-autostart.md).

### v2.25 Public Server Join

Status: **stable `v2.25.0` published; public join and one real operator
connection accepted**.

Expose one deliberately advertised public game endpoint on the anonymous
status page, backed by the existing A2S state of the accepted managed server.
The UI includes current state, map, occupancy, freshness, a Steam deep link,
and a copyable console command. Public name and address are deployment
configuration, not inventory projection, so the endpoint cannot leak the
private host, query port, credentials, notes, or provider topology. The
remediation adds one reversible IPv4 UFW rule for the game UDP port while
preserving exact-source SSH and the already active ReHLDS RCON `/32`; it does
not restart the game process.

The bounded application contract is defined in
[`docs/v2.25-public-server-join.md`](v2.25-public-server-join.md).
The R3 firewall contract is defined in
[`docs/v2.25-public-game-boundary.md`](v2.25-public-game-boundary.md), and the
revised release scope, rollback, and minimized candidate sequence are defined
in [`docs/v2.25-readiness.md`](v2.25-readiness.md).

### v2.26 Persistent Gameplay Telemetry

Status: **stable [`v2.26.0`](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.26.0)
published from accepted `v2.26.0-rc.6`**.

The proven v2.11 one-event path is now a bounded persistent game-host runtime.
The product adds fail-closed producer backpressure, suppression of rounds
without human players, and aggregate-only `status --json`. A separate R3 host
workflow activates the exact reviewed bundle, retains the public profile and
guarded autostart, and enables the independent agent across boot. API, Web,
AlertReceiver, database, and control-plane workers were not redeployed.

The product boundary and R3 host policy are defined in
[`docs/v2.26-persistent-gameplay-telemetry.md`](v2.26-persistent-gameplay-telemetry.md).
The candidate identity, persistent-runtime policy, rollback, reboot, and
one-round acceptance evidence are defined in
[`docs/v2.26-readiness.md`](v2.26-readiness.md), with the release-facing summary
in [`docs/release-notes-v2.26.md`](release-notes-v2.26.md). Earlier candidates
remain immutable rejection evidence. `rc.5` activated but revealed extra
empty-round emission; [PR #224](https://github.com/tov-vl/gold-src-ops/pull/224)
fixed that behavior. The accepted `rc.6` passed the rollback rehearsal,
external game checks, controlled reboot, one real-round delivery, Reader
projection, and empty-round suppression. Queue and spool aggregates settled
at zero. Signed stable `v2.26.0` targets the same revision; its publication
reused all three candidate image digests without rebuilding and passed
independent published-image checks in
[stable CI #36032772302](https://github.com/tov-vl/gold-src-ops/actions/runs/36032772302).

### v2.27 Fast Re-entry Experiment

Status: **stable [`v2.27.0`](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.27.0)
published; fixed pilot profile active and quick respawn observed**.

This slice tests a fixed team-based fast-reentry profile, starting
with native ReGameDLL settings rather than a new gameplay plugin. It targets
bounded respawn and short protection while preserving `public-classic-v1` as
the known-good rollback state. The existing hash-bound boot and
persistent-agent policies required an explicit, rehearsed profile transition;
editing the active game configuration in place is not an approved path.
Solo play can validate the mechanic but not multi-player balance or spawn
safety. A Deathmatch plugin, ranks, custom spawns, and player identity remain
outside this slice. See the
[v2.27 product boundary and transition design](v2.27-fast-reentry.md). The
pinned binaries and loopback A2S were verified locally; one player reported
near-immediate respawn and visible protection ending on attack. A later
disposable pinned-runtime check proved profile reapplication after changing
from `de_dust2` to `cs_office`. Exact respawn timing and damage immunity remain
unverified. Objective-round endings are explicitly deferred for the MVP, not
part of its acceptance claim. The fixed
`fast-reentry-v1` file and schema-2 persistent marker verification provide an
explicit profile-hash contract while retaining schema-1 compatibility for
the classic profile. The plan-first workflow and mock fault-injection smoke cover
exact classic restoration while retaining identity, queue, and spool.
Product [PR #226](https://github.com/tov-vl/gold-src-ops/pull/226) merged and
the [post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/36065360554)
passed. The reviewed R3 switch passed independent A2S, RCON, guard, and
queue/spool gates on the pilot host. A player observed immediate respawn after
several controlled deaths, then exited; the post-session profile, guard, and
aggregate checks passed. The player did not observe the protection effect from
first person, so visuals, damage immunity, and attack-unset behavior remain
unverified. The fast profile remains experimental; no further live session was
required for the limited quick-respawn claim. Signed `v2.27.0` targets the
accepted `v2.27.0-rc.1` revision, and
[stable CI](https://github.com/tov-vl/gold-src-ops/actions/runs/36150171803)
promoted the same three image digests without rebuilding or redeploying the
control plane. See [v2.27 release readiness](v2.27-readiness.md).

### v2.28 Fast Re-entry Loadout

Status: **merged with CI passing; pilot loadout profile active; player
inventory acceptance deferred**.

Both teams receive the same native MP5 default primary weapon and backpack
ammo refill after fast respawn. The v2.27 profile remains unchanged; a new
exact-hash revision and guarded upgrade operation preserve the classic
rollback boundary. Focused profile and transition smoke pass, and a pinned
local game runtime reports all three intended cvar values. Product
[PR #229](https://github.com/tov-vl/gold-src-ops/pull/229) merged and
[post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/36157818110)
passed. The approved host upgrade completed on 2026-10-03; independent external
A2S/RCON, persistent guard, retained recovery inputs, active enabled services,
and settled queue/spool checks passed. Inventory in a player client remains
unverified because the short player check was deferred. Stable v2.28
publication remains open; unrelated product development may continue. See the
[v2.28 product and transition record](v2.28-fast-reentry-loadout.md).

### v2.29 Weapon Selection

Status: addon installed on the active game host on 2026-10-04; bounded A2S,
two-plugin loading/configuration and baseline-preservation checks passed.
The earlier short local client test was reported successful; stable publication
and additional gameplay claims remain separate.

The next small gameplay experiment adds MP5, AK-47, and M4A1 selection for
either team. The choice applies at the next spawn, lasts for the connection,
and does not refill a living player's inventory through menu use. The
separate plugin compiles with the pinned AMX Mod X/ReAPI toolchain. An offline
sandbox ZIP and its focused hash/content/no-overwrite smoke pass. On 2026-10-04,
the plugin and ReAPI loaded on a network-isolated local server; diagnostic
status confirmed disabled/enabled/disabled mode. The container was stopped.
The owner subsequently reported the localhost `/guns`, AK-47 respawn, and
M4A1 repeat successful; that player fixture was stopped. This is a bounded
local client result, not active-host acceptance or multiplayer validation.
The addon now has its own supplemental loader, auto-executed configuration,
hash receipt and stopped-game install/enable/disable workflow. It leaves the
original telemetry files, persistent guard, boot policy, queue and spool alone.
Version `0.1.1` changes configuration loading only. One brief host game
stop/install/start completed from reviewed PR #232 without a mutating retry.
External A2S and both plugins passed, queue/spool stayed empty and the existing
agent invocation, baseline hashes, persistent guard and boot policy were
preserved. The missing dedicated addon-config directory was created; the pilot
payload allowlist was not expanded. No new human session, reboot exercise,
long soak, API/Web rollout or stable publication was performed. Installation
acceptance does not claim new active-host inventory or multiplayer validation.
See the [v2.29 prototype boundary](v2.29-weapon-selection.md).

### v2.30 Spawn Loadout

Status: implementation, both package targets, upgrade/rollback fixture,
isolated nine-combination inventory smoke, required PR CI and active-host
upgrade/loading acceptance passed on 2026-10-04. Human menu presentation and
multiplayer balance remain unverified, not mandatory MVP deployment gates.

Extend the existing addon with USP/Glock/Desert Eagle selection after the
primary menu and a fixed 100 armor/helmet spawn grant. Choices remain
connection-local and apply only on spawn. Clear both weapon slots before ammo
grants because MP5/Glock share the 9mm pool; preserve other inventory slots.
Add a stopped-game binary-only upgrade with a pinned predecessor, root-only
backup and focused rollback fixture. No telemetry, baseline, boot-policy,
API/Web, database, rank or round-rule change belongs to this slice. Reuse the
MVP verification budget instead of another long release sequence. See the
[v2.30 boundary](v2.30-spawn-loadout.md).

PR #234 was merged after all required checks. One brief game-only upgrade
reused the verified package and retained the previous addon. Independent A2S,
plugin/configuration, binary/receipt, guard and baseline checks passed.
Queue/spool stayed empty; the agent invocation and active/enabled boot policy
were preserved. No credential prompt, reboot, long soak, control-plane rollout
or stable publication was added to this small gameplay slice.

### v2.31 Map Menu

The small map-facing experiment adds `/maps` and `/timeleft` using native
ReGameDLL voting/time commands, without changing the five-map cycle, round
rules or spawn points. The current map is disabled in the menu and unsupported
cycle changes are refused so native vote IDs remain correct. Voting thresholds
remain unchanged; this is not a second voting engine or a deathmatch decision.

The optional, default-off plugin passed pinned compilation and a short isolated
engine smoke alongside weapon selection 0.2.0. Synthetic requests exercised
native player-count refusal and one recorded vote without a forced map change.
Required PR CI passed, followed by a separate bounded supplemental-addon host
installation; human menu/quorum and spawn-balance results are not claimed. See the
[v2.31 boundary](v2.31-map-menu.md). No additional owner session, full local .NET
gate, reboot, soak, credential input or stable publication is required for
this implementation stage.

The completed bounded addon step reuses the stopped-game installer with the
fixed `--map-menu` selector and separate package/receipt/loader. Focused package
and filesystem checks cover install, identity refusals, rollback and exact
removal while preserving weapons and telemetry. A host rollout uses one short
stop/install/start and A2S/plugin/configuration acceptance, without a new OAuth
prompt, agent restart, reboot, soak or stable tag. See the same v2.31 record for
the source/binary identity, recovery boundary and client limitations. External
acceptance found all three plugins running, map-menu 0.1.0 enabled with five
maps, unchanged weapon selection 0.2.0, empty queue/spool and no new AMXX errors.
The recorded baseline and agent invocation stayed unchanged. Product and addon
workflows are merged in PRs #236 and #237; the addon installation is accepted,
without claiming the untested human voting path.

### v2.32 First Spawn

Weapon addon 0.3.0 adds one automatic primary-menu display and a concise
`/guns`, `/maps`, `/timeleft` hint after the first eligible human spawn. It
does not replace an active menu or repeat after every respawn, and manual
`/guns` cancels the pending automatic display. Timer/state are reset on
disconnect; state remains map/plugin-local, not persistent player identity.
Inventory still changes only on spawn. No rank, round-rule, map-vote, queue,
database or boot-policy change is included.

Pinned compilation, isolated first-spawn cases and the nine-combination
inventory regression passed without AMXX error logs. Host package content,
hash and no-overwrite checks passed. PR #239 passed required CI and was merged;
the frozen 0.3.0 binary-only upgrade is accepted on the pilot. External and host
checks verified the enabled addon, unchanged map addon/baseline/agent invocation,
settled queue/spool and no new AMXX errors. Human presentation and precise timer
delay remain deferred, not mandatory MVP gates. See the
[v2.32 boundary and acceptance](v2.32-first-spawn.md).

### v2.33 Map Stats

The existing addon 0.4.0 adds private `/stats` and a bounded `/top` for connected
human players on the current map/connection. Enemy kills score; world deaths,
suicide and teamkill award no kill. Bot/HLTV encounters are ignored. Scores reset
on disconnect/slot reuse and map/plugin reload; no persistent ranks, identity,
database, API or telemetry change belongs to this slice.

Pinned product/fixture compilation, native-damage statistics, first-spawn and
nine-combination inventory regression and host package checks passed without
AMXX error logs. PR #241 passed all required CI on the first attempt and was
merged; the frozen 0.4.0 binary upgrade is accepted on the pilot. External and
host checks verified statistics configuration, unchanged map/baseline/agent
invocation, settled queue/spool and no new AMXX errors. Human chat rendering
and multiplayer balance remain untested, not mandatory MVP gates. See the
[v2.33 boundary and acceptance](v2.33-map-stats.md).

### v2.34 - Persistent Player Stats

The existing gameplay addon 0.5.0 saves human `/stats` totals by canonical
SteamID in a local schema-1 nVault. `/top` remains connection/map-local.
Unknown/shared identities stay explicitly unsaved; no nickname/IP fallback,
rank, global leaderboard, API, database or telemetry changes are included.

Focused real-nVault/native-death, reconnect, late authorization, duplicate
identity, malformed-record, map reload and new-process recovery checks passed.
Map-leader, first-spawn, nine-loadout regression and package checks passed.
PR #243 passed required CI on its first attempt and was merged. The frozen
0.5.0 addon is installed; independent external/host checks confirmed open
nVault with zero errors, owner-only storage, unchanged baseline/map/agent and
settled queue/spool. The owner confirmed one real-client `/stats` display,
death increment and reconnect restoration (`D: 0 -> 1 -> 1`). Multiplayer
scoring and abrupt disk-failure durability remain untested MVP limits. See the
[v2.34 boundary and acceptance](v2.34-persistent-stats.md).

### v2.35 - Player Ranks

Addon 0.6.0 adds private `/rank` progress tiers from the existing saved enemy
kill count: Recruit, Fighter, Veteran, Elite and Legend at 0/25/100/250/500.
No separate XP/rank storage, rewards, public leaderboard or API change is
included. Unknown identity/storage remains explicitly unavailable; `/stats`
and connection/map `/top` keep their accepted semantics.

Pinned product/fixture compilation and one isolated real-nVault/native-damage
smoke passed, including tier boundaries, kill promotion, reconnect, private
output, independent cooldown and read-only/fallback behavior. The frozen addon
package passed inventory/hash/no-overwrite checks. PR #245 passed required CI
on its first attempt and was merged. One game-only binary upgrade installed
0.6.0; closed vault/journal hashes were unchanged across replacement.
Independent external/host checks confirmed the rank policy, open nVault without
errors, unchanged baseline/map/agent and settled queue/spool. Human rank
rendering and multiplayer pacing remain deferred MVP limits.
See the [v2.35 boundary and evidence](v2.35-player-ranks.md).

### v2.36 - Rank Feedback

Addon 0.7.0 adds private saved-rank progress to the once-only first-spawn
welcome and a private promotion message after a legitimate enemy kill crosses
a tier and the existing storage readback succeeds. Thresholds, scoring,
schema-1 storage, cooldowns, loadouts and map leaders remain unchanged; no
public broadcast, rewards, API or new persistence is introduced.

Focused real-nVault/native-damage, welcome/promotion/readback-failure checks,
first-spawn/nine-loadout regression and frozen package checks passed locally.
PR #247 passed every required CI check on its first attempt and was merged.
One binary upgrade installed 0.7.0; closed vault/journal hashes stayed unchanged
across replacement. Independent external/host checks confirmed the private
feedback policy, open nVault without errors, unchanged baseline/map/agent,
settled queue/spool and no new AMXX errors. Real-client rendering and multiplayer
pacing remain deferred MVP limits, not mandatory gates. See the
[v2.36 boundary and evidence](v2.36-rank-feedback.md).

### v2.37 - Bilingual Player Menu

Addon 0.8.0 adds `/menu` with weapons, stats, rank, map leaders, map voting,
time left and language selection. Native AMXX dictionaries provide RU/EN
for this menu, weapon menus, welcome and private stats/rank feedback. Existing
commands, cooldowns, scoring and schema-1 player storage remain unchanged.
The map addon still owns map voting/time-left behavior and its English text.

Focused bilingual menu/dispatch, rank/storage, welcome/loadout, dictionary
and package checks passed locally. The supplemental installer now owns one
hash-bound dictionary and supports legacy packages plus exact dictionary
rollback without touching the vault. PR #249 passed required CI on the first
attempt and was merged. One stopped-game transition installed 0.8.0 and its
dictionary; closed vault/journal hashes stayed unchanged. Independent external
and host checks confirmed the RU/EN menu policy, exact dictionary, open nVault
without errors, unchanged baseline/map addon/agent invocation, settled queue/
spool and no new AMXX errors. Owner-provided screenshots subsequently confirmed
legible RU/EN hub/stat/rank output in the tested client viewport; no additional
mandatory session, reboot or soak was added.
See the [v2.37 boundary and evidence](v2.37-player-menu.md).

### v2.38 - Bilingual Map Menu

Map addon 0.2.0 translates its menu and private vote messages to RU/EN and
reads the manual `/menu` language through weapon addon 0.8.1's read-only native.
Absent/disabled provider falls back to the existing client-language policy.
Native voting, rotation and `timeleft` remain unchanged. The map dictionary is
separately hash-bound by schema-2 installation/recovery; no player-data or
telemetry change is included. Focused engine checks passed with and without the
provider. PR #251 passed required CI on its first attempt and was merged.
A private-wrapper checksum parsing failure stopped before game shutdown;
the authorized corrected retry installed both addons and the map dictionary.
Independent A2S/addon/host checks passed with retained vault hashes, baseline,
player dictionary and agent invocation, settled queue/spool and no new AMXX
errors. Client rendering remains an optional MVP observation. See the
[v2.38 boundary and acceptance](v2.38-map-menu-language.md).

### v2.39 - Player Preferences

Addon 0.9.0 saves RU/EN and primary/pistol choices by canonical SteamID in a
separate nVault, restoring them after reconnect/map reload without changing
stats/ranks or applying inventory before spawn. Late auth merges untouched
fields; unknown/shared/duplicate identities remain connection-only. Joining
does not write defaults; corrupt records are retained and failed readback
blocks writes until reconnect. Product PR #253 merged after the single required
CI run; isolated real-nVault/menu/nine-loadout smoke and one stopped-game
installation passed. Independent A2S/RCON/file checks confirmed addon 0.9.0,
zero storage errors, retained stats, unchanged map addon/dictionaries/guards
and agent, settled queue/spool and no new AMXX errors. Human-client persistence
remains an optional MVP observation. See the
[v2.39 boundary and acceptance](v2.39-player-preferences.md).

### v2.40 - Player Settings

Addon 0.10.0 adds bilingual `/settings` and a seventh-item hub submenu for
next-spawn weapons, effective language and verified saved/connection-only
status. Existing weapon/language actions and Back remain native AMXX menus;
no new storage, reset, scoring, map-vote or infrastructure change is included.
Pinned compilation, dictionary/package and focused engine checks passed.
Product PR #255 merged after the single required CI run; one game-only
installation and independent A2S/RCON/file checks accepted addon 0.10.0.
Closed statistics/preferences vault hashes were retained through replacement;
map files, configuration, guards and agent stayed unchanged, queues settled,
and no new AMXX errors appeared. No tag, API/Web rollout, reboot or credential
prompt was needed. Human rendering remains an optional MVP observation. See
the [v2.40 boundary and acceptance](v2.40-player-settings.md).

### v2.41 - Player HUD

Addon 0.11.0 adds a compact private RU/EN HUD for connection/map kills/deaths
and existing saved-rank progress. One timer renders in-memory state; native
menus take priority. `/settings` gains an unsaved On/Off toggle, reset on
reconnect/map reload. No new storage, scoring, loadout or infrastructure change.
Focused HUD/menu/preferences/nine-loadout and package checks passed locally.
Product PR #257 merged after all required CI checks passed on the first attempt.
One addon-only installation and independent A2S/RCON/host checks accepted
0.11.0 with retained closed vault hashes, unchanged map/configuration/guards/
agent, settled queue/spool and no new AMXX errors. No reboot, credential prompt,
API/Web rollout or tag was needed. Human rendering is optional. See the
[v2.41 boundary and acceptance](v2.41-player-hud.md).

### v2.42 - Kill Health Restore

Addon 0.12.0 restores 15 HP after an alive human's legitimate enemy-human kill,
capped at 100. `goldsrcops_kill_heal 0` disables only healing. Existing scoring
exclusions also exclude healing; posthumous kills cannot revive players.
Weapons, armor, ranks, language, menus and storage are unchanged. Focused
native-damage engine and frozen-package checks passed. Product PR #259 merged
after required CI passed on its first attempt. One addon-only installation
and independent A2S/RCON/host checks accepted 0.12.0, preserving closed vault
hashes, map/configuration/guards/agent and settled queue/spool without errors.
No tags, control-plane rollout, reboot or mandatory player session. See the
[v2.42 boundary and evidence](v2.42-kill-heal.md).

### v2.43 - Kill Ammo Refill

Addon 0.13.0 tops up reserve ammunition after an alive human's legitimate
enemy-human kill. It uses owned loadout weapons and their spawn reserve limits,
including the shared MP5/Glock pool; clips and ordinary reloads are unchanged.
`goldsrcops_kill_ammo 0` disables only refill. Focused native-damage engine
checks passed for all nine loadouts, eligibility and existing healing/scoring.
The immutable package passed verification. Product PR #261 merged after
required CI passed on its first attempt. One addon-only installation and
independent A2S/RCON/host checks accepted 0.13.0 with retained closed vault
hashes, unchanged map/configuration/guards/agent, settled queue/spool and no
new AMXX errors. No tags, control-plane rollout, reboot or mandatory player
session. Multiplayer balance remains optional. See the
[v2.43 record](v2.43-kill-ammo.md).

### v2.44 - Kill Streaks

Addon 0.14.0 adds an RU/EN current-streak HUD line, connection/map best in
`/stats` and private messages at 3/5/10 alive enemy-human kills. Every death
resets the current streak, including excluded encounters; no posthumous
credit, persistent record or extra combat reward is added. Focused engine,
dictionary and immutable package checks passed with existing healing, ammo,
HUD/menu and saved-statistics/rank checks. Product PR #263 merged after required
CI passed on the final revision. One addon/dictionary installation and
independent A2S/RCON/host checks accepted 0.14.0 with retained closed vault
hashes, unchanged map/configuration/guards/agent, settled queue/spool and no
new AMXX errors. No tag, control-plane rollout, reboot or mandatory player
session. Human rendering and multiplayer pacing remain optional. See the
[v2.44 record](v2.44-kill-streaks.md).

### v2.45 - HUD Recovery And Readability

Addon 0.15.0 fixes HUD suppression after menu exit by ignoring AMXX's
stale key mask when no menu is active. Director HUD provides larger text with
two private message blocks and one-second expiry. The owner reported the other
non-combat checks successful; the two-player combat scenario is deferred
indefinitely at the owner's request on 2026-10-08. The focused
menu/HUD engine fixture passes, and restoring the old predicate produces the
expected regression failures. PR #266 is merged; required and post-merge CI
passed. One installation and independent server checks passed with both vaults
preserved and no new AMXX errors. The owner confirmed functional checks but
reported HUD flicker; the visual follow-up is tracked in v2.46.
See the [v2.45 record](v2.45-hud-recovery.md).

### v2.46 - HUD Continuity And Menu Coexistence

Addon 0.16.0 extends Director frame lifetime to 1.5 seconds for a half-second
margin beyond the one-second refresh. Both blocks move up by 8% of screen height
and continue refreshing while menus are open. Pinned compilation, the real
periodic HUD task under RU/EN menus, real-nVault preferences runtime and frozen
package checks pass locally. Restoring only the old frame lifetime reproduces
three periodic-margin failures. PR #267 is merged; required and post-merge CI
passed. After the initial network deferral, one installation and independent
A2S/RCON/host checks accepted 0.16.0 with both vaults preserved, unchanged
baseline/map addon/configurations/agent, settled queue/spool and no new AMXX
errors. The 0.15.0 package remains available for rollback. On 2026-10-08, the
owner completed client testing and accepted the current HUD as-is, closing
v2.46 visual acceptance. The two-player combat scenario is deferred indefinitely
at the owner's request on 2026-10-08; no session is scheduled. Human evidence for
combat rewards, streak milestones and multiplayer balance remains absent and
does not block unrelated product work.
See the [v2.46 record](v2.46-hud-continuity.md).

### v2.47 - Persistent HUD Preference

Addon 0.17.0 is merged, installed once and independently verified. Explicit HUD
on/off persists by canonical SteamID in a separate namespaced record in the
existing preferences vault and restores after reconnect and map/plugin restart.
Legacy language/weapon records and statistics stay unchanged. Late identity
preserves session toggles;
invalid records and failed readback retain usable session behavior without retry.
RU/EN settings report HUD persistence independently. Product/all fixture compile,
real-nVault reconnect/map recovery, a fresh-process 0.16.0 reverse-upgrade check,
periodic HUD/menu and all nine loadouts passed. PR #269 is merged; required and
post-merge CI passed. One installation replaced the plugin and matching RU/EN
dictionary with both vaults preserved before restart. Independent A2S/RCON/host
checks accepted 0.17.0 with unchanged map addon/configurations/baseline/agent,
settled queue/spool and no new AMXX errors. The 0.16.0 package remains available
for rollback. On 2026-10-08 the owner confirmed the human-client HUD toggle and
reconnect check; the v2.47 settings boundary is accepted. The two-player scenario
remains deferred indefinitely and is not required for this boundary.
See the [v2.47 record](v2.47-hud-preference.md).

### v2.48 - Player Help

Addon 0.18.0 adds private RU/EN `/help` with existing commands and independent
saved/session feedback for language/weapons and HUD. The welcome gains a short
hint without repeated automatic messages. Reading help does not change menus,
inventory, statistics or preferences; a five-second cooldown bounds repeated
calls. Product/all fixture compilation, real-nVault/help/menu/HUD regressions,
nine loadouts and frozen package checks passed locally. PR #271 is merged;
required and post-merge CI passed. One controlled plugin/dictionary upgrade and
independent A2S/RCON/host checks accepted 0.18.0 with both vaults preserved before
restart, unchanged baseline/map files/agent, settled queue/spool and no new AMXX
errors. The 0.17.0 rollback package remains available. Human-client readability
was not rechecked; the two-player scenario remains deferred indefinitely.
See the [v2.48 record](v2.48-player-help.md).

### v2.49 - Резервное копирование игровых данных

Ручной R3 recovery baseline принят: guarded capture двух закрытых nVault и
журналов, ограниченный архив с SHA-256, существующий зашифрованный off-host
restic backend и восстановление только в новый каталог. PR #273 слит; полный
required и post-merge CI прошли. После одной остановки пустого сервера получен
снимок и запущен прежний addon 0.18.0; baseline и агент не изменились,
независимые A2S/RCON/host postflight прошли. Одна загрузка Archive и отдельный
Recover точного snapshot подтвердили все байты. Настоящий AMXX без сети прочитал
все восстановленные записи статистики, языка, оружия и HUD; значения и timestamps
сохранились. Stop/capture/start занял 14,009 с; Recover и engine-проверка вместе
37,54 с без передачи и подготовки. Это измерения одной приемки, не обещание RTO.
Авторасписание, retention и production restore не выполнялись; возраст копии
контролирует оператор. Игра вдвоем остается отложенной на неопределенный срок.
См. [границу и результаты v2.49](v2.49-player-data-backup.md).

### v2.50 - Еженедельный backup игровых данных

На 2026-10-09 продуктовый PR #275 merged, одобренный ограниченный SSH-канал
установлен, weekly timer включен. Расписание - воскресенье, 04:00 МСК, только
при пустом сервере; ближайшая попытка - 2026-10-11. Пройдены проверки доступа,
systemd sandbox, свежести принятой v2.49 копии и неизменности игрового runtime.
При установке игра не останавливалась. Первый фактический weekly cycle и его
snapshot остаются самостоятельной приемкой. См.
[запись v2.50](v2.50-weekly-player-data-backup.md) и
[weekly runbook](game-player-data-schedule.md).

### v2.51 - Мониторинг backup игровых данных

На 2026-10-09 продуктовый PR #277 merged, мониторинг установлен и принят.
Read-only наблюдатель control-plane раз в минуту передает санитизированные
метрики через существующий Collector в Prometheus/Grafana. Проверены
автоматические обновления, firing при потере наблюдений и восстановление
без предупреждений. Полные PR и post-merge CI прошли. Прежние образы,
остальные контейнеры, weekly timer/service и журнал сохранены.
Контролируются свежесть copy/observation, weekly timer, пропущенный слот
и незавершенная/неуспешная попытка; занятость игры сама по себе не тревога.
Личная доставка отложена. Первый weekly cycle 2026-10-11 в 04:00 МСК остается
отдельной приемкой v2.50. См. [запись v2.51](v2.51-player-data-monitoring.md).

### v2.52 - Общий рейтинг игроков

Принято 2026-10-09: addon 0.19.0, приватный RU/EN `/topall` и восьмой пункт меню.
Топ-10 строится по сохраненной статистике и включает отключившихся игроков.
Индекс восстанавливается из прежних vault/journal при старте карты; старые
счетчики и timestamps не мигрируют. Имена хранятся отдельным namespace
существующего preferences vault и входят в действующий backup. Компиляция,
focused engine smoke, общая регрессия, fresh-process recovery, backup/restore,
обратный переход через 0.18.0 и package checks прошли. PR #279 слит после
required CI; post-merge CI успешен. Одна установка и независимые A2S/RCON/host
проверки подтвердили готовый индекс без ошибок, сохраненные vault и прежние
map addon/baseline/agent. MOTD в реальном клиенте пока не проверен; игра вдвоем
остается отложенной.
См. [границу и проверки v2.52](v2.52-player-leaderboard.md).

### v2.53 - Личное место в общем рейтинге

Принято 2026-10-09: addon 0.20.0 добавляет личную позицию в ручной `/rank` и
footer `/topall` для игрока вне топ-10. Место и число участников используют
общий снимок и порядок таблицы лидеров; первый результат, ожидание обновления
и недоступные данные имеют RU/EN сообщения. Новые записи хранилища не вводятся.
Компиляция, focused/full gameplay regression, fresh-process восстановление
и package checks прошли. PR #281 слит после required CI; post-merge CI успешен.
Одна установка и независимые A2S/RCON/host проверки подтвердили готовый индекс
и статус личной позиции, сохраненные vault, точный payload и прежний baseline
без новых ошибок. MOTD в реальном клиенте пока не проверен; игра вдвоем
остается отложенной. См. [границу и приемку v2.53](v2.53-player-standing.md).

### v2.54 - Сохраненный рекорд серии убийств

Принято: addon 0.21.0 сохраняет личный рекорд серии в отдельном namespace
существующего preferences vault. `/stats` отличает его от текущей серии и
лучшей серии до выхода/смены карты; новое достижение подтверждается приватным
RU/EN сообщением после readback. Исторические серии не восстанавливаются.
Компиляция, focused/full addon regression, восстановление на другой карте,
backup/restore с обратным переходом на 0.20.0 и package checks прошли.
PR #283 слит после required CI; post-merge CI успешен. Одна установка на пустом
сервере и независимые A2S/RCON/host проверки подтвердили доступный рекорд
schema 1 без ошибок, сохраненные vault, точный payload и прежний baseline.
Откат не потребовался. Проверка в реальном клиенте остается отложенной;
игра вдвоем отложена на неопределенный срок. Первый weekly backup остается
отдельной приемкой. См. [границу и приемку v2.54](v2.54-saved-streak.md).

### v2.55 - Единый профиль игрока

Принято 2026-10-09: addon 0.22.0 добавляет приватный RU/EN `/profile` и девятый
пункт меню. Один экран показывает сохраненные totals, звание/прогресс, личное место,
рекорд серии и отдельно текущую/лучшую серию подключения. Просмотр читает
существующие данные и общий кеш рейтинга, имеет cooldown пять секунд и явно
показывает недоступные значения. Новые записи и форматы хранилища не вводятся.
Компиляция, focused/full engine regression, fresh-process восстановление на
другой карте, правила боя и package checks прошли. PR #285 слит после required
CI; post-merge CI успешен. Одна установка на пустом сервере и независимые
A2S/RCON/host проверки подтвердили новый статус профиля, девять пунктов меню,
доступные хранилища без ошибок, сохраненные vault, точный payload и прежний
baseline. Откат не потребовался. Клиентская проверка и игра вдвоем остаются
отложенными; первый weekly backup остается отдельной приемкой. См.
[границу и приемку v2.55](v2.55-player-profile.md).

### v2.56 - Страница для нового игрока

Принято 2026-10-09: stable `v2.56.0` опубликован, Web `/play` установлен.
Русская страница объясняет fast-respawn пилот, выбор оружия, сохраненные
ранги и основные команды. Подключение, карта, население и время проверки
используют прежнюю публичную проекцию; offline/unknown/HTTP-ошибка сохраняют
инструкции и не выдают старые значения за текущие. Local Quality Gate
(882 теста), все 24 Chromium boundary tests, product/main/candidate/stable CI
и независимые published-image smoke прошли. Один R1 rollout заменил только
Web; шесть прочих сервисов сохранили контейнеры, время запуска и restart counts.
Production Chromium подтвердил навигацию, точные Steam/console ссылки,
настоящее копирование и layout 1440/390/320 без ошибок и browser API requests.
Stable переиспользует принятые digests без пересборки; откат не понадобился.
Steam handler и игровой клиент не запускались. Клиентская v2.55, игра вдвоем
и первый weekly backup остаются отдельными задачами. См.
[границу v2.56](v2.56-player-guide.md) и [readiness](v2.56-readiness.md).

### Addon CI Optimization

Status as of 2026-10-07: merged into `main`; required PR and post-merge CI passed.
The first eligible product PR measured the addon-only route at 1 minute 26 seconds.

An explicit `addon-only` scope preserves addon compilation, dictionary/package
checks and both isolated installer/rollback fixtures while omitting unrelated
.NET, control-plane container and browser execution. The existing required check
names remain; `Container Smoke` also requires successful addon compilation.
Shared, unknown or mixed application changes retain full CI, including this
workflow change itself. Local routing checks cover all four CI modes, failure
propagation, missing revisions and cross-boundary renames. The v2.44 product
diff selects `addon-only`; release-publication contract and gameplay-script
syntax checks and actionlint 1.7.12 pass locally. The completed
[v2.44 PR CI run #760](https://github.com/tov-vl/gold-src-ops/actions/runs/37309514691)
provides the comparison baseline: 10 minutes 3 seconds from run start to
completion, including scheduling; the addon compile job took 59 seconds.
These are observed durations for one full run, not an addon-only result.

[PR #265](https://github.com/tov-vl/gold-src-ops/pull/265) passed all five checks
on reviewed head `258bd14e0a08bd48d9f71869426610cb845b2a6c` and was squash-merged
into `main` as `4ce9e049d875f39a02cb77cc83db53699b26e691`; the merged tree matches
the reviewed tree. The [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/37351179667)
completed in 8 minutes 29 seconds, and the
[post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/37353531270)
completed in 9 minutes 11 seconds with Change Scope, Quality Gate, Map Menu
Compile, Container Smoke and Browser Smoke successful. Both runs selected
`full` because the change includes the workflow; their durations do not measure
the `addon-only` improvement.

The v2.45 [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/37592652239)
selected `addon-only` and passed in 1 minute 26 seconds; its compile job took
38 seconds and installer/rollback checks took 28 seconds. The
[post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/37592933547)
passed in 1 minute 30 seconds. Compared with the 10-minute-3-second full baseline,
the observed PR run was 8 minutes 37 seconds shorter. Scheduling and runner
variation remain part of these individual measurements.
See the [CI scope contract](release-process.md#ci-scope-for-game-addons).
The workflow change itself required no game-server installation or release.

The released v1 baseline includes:

- One-command local startup.
- Clear README.
- Architecture diagram or concise text diagram.
- Working polling against at least one real server.
- Current state and snapshot history.
- Basic incident detection.
- Health checks.
- Metrics.
- A few meaningful tests.
- A short section explaining trade-offs.

The first prospective seven-day `API-01` review is complete and met the
unchanged 99.5% target. Its short-window result remains operational evidence,
not proof of long-term reliability; rolling collection continues.

The repository-side portfolio closure package is complete:

- `docs/portfolio-walkthrough.md` provides a three-to-five-minute, production
  read-only recording sequence with explicit claim and data-safety boundaries;
- `docs/postmortem-controlled-recovery.md` records the sanitized controlled
  failure/recovery timeline, impact, successful safeguards, limits, and the
  then-remaining permanent-receiver gate. That gate and its separate bounded
  provider canary were later completed in v2.19.

Recording the short video from that script remains a presentation action, not a
product or release gate. It requires no production mutation or new release.

VIP entitlements and payment integration remain a separate, later milestone.
The first entitlement experiment must stay sandbox-only and must not process
real money.

### v2.57 - Публичный топ-10

Принято 2026-10-09: stable `v2.57.0` опубликован. Готовый рейтинг addon через
bounded read-only снимок доступен на anonymous SSR `/leaderboard` с состояниями
fresh/stale/unavailable и переходом на `/play`. R2: точный addon 0.23.0 и API/Web
digests установлены; vault и пять остальных сервисов сохранены. Local Quality
Gate (930 тестов), 26 browser cases, required PR/main CI и все 11 candidate/stable
jobs прошли. Независимые source/API строки совпали; плановый снимок обновился
через 60 секунд. Production Chromium 1440/390/320px прошел без ошибок, overflow,
токенов или browser API requests. Откат не потребовался. Сохранения и ранги
прежние. First weekly backup, отложенная клиентская проверка, игра вдвоем и
личные уведомления остаются независимыми. См.
[границу](v2.57-public-leaderboard.md) и [доказательства](v2.57-readiness.md).

### v2.58 - Мониторинг свежести рейтинга

Принято 2026-10-09: stable `v2.58.0` опубликован из `v2.58.0-rc.2`.
Метрики API, provisioned Grafana dashboard и четыре Prometheus warning правила
проверены на target. Сохраненные метрики прежнего API не смешиваются с текущими;
25 policy сценариев покрывают в том числе четыре restart regression.
Автоматические успешные проходы продвинулись на 60,128 секунды, соответствующие
API/telemetry снимки совпали. Пересозданы только API/Prometheus, остальные пять
контейнеров, private ports и volumes сохранены. CI и stable promotion зеленые,
новой сборки или повторного rollout при promotion не было. См. [контракт](v2.58-leaderboard-monitoring.md)
и [readiness](v2.58-readiness.md). Первый weekly backup 2026-10-11 в 04:00 МСК
и отложенная клиентская приемка остаются отдельными этапами.

### v2.59 - Обновление рейтинга на открытой странице

Принято 2026-10-10: stable `v2.59.0` опубликован из принятого rc.1.
Web обновляет SSR результаты раз в минуту в видимой вкладке и вручную,
сохраняя документ/фокус; возраст растет между запросами, ошибки переводят
прежние строки в stale. Timeout/size/overlap/hidden/expiry и fallback без JS
проверены. Local Quality Gate (941 .NET tests), 32 browser cases, required CI,
все 11 candidate/stable jobs и независимые artifact checks прошли.
Один Web-only R1 rollout и независимая runtime/Chromium приемка подтвердили
реальное минутное обновление, advancing capture и layouts 1440/390/320px
без overflow/browser API requests; шесть прочих контейнеров и полные mounts/
volumes сохранены. Откат не понадобился; stable без пересборки или rollout.
Первый weekly backup 2026-10-11 в 04:00 МСК и отложенные client/two-player
остаются отдельными задачами. См. [контракт](v2.59-leaderboard-refresh.md)
и [readiness](v2.59-readiness.md).


### v2.60 - Актуальный статус на странице подключения

Принято 2026-10-10: stable `v2.60.0` опубликован из принятого rc.1.
Web обновляет `/play` раз в минуту в видимой вкладке и вручную. Возраст A2S
проверки растет между ответами; ошибки/expiry убирают текущую карту и онлайн.
Online/offline/unknown/unavailable и recovery проверены; документ, фокус и
работающее копирование команды сохраняются. Local Quality Gate (944 .NET tests),
40 browser cases, три local container smokes, required CI и все 11 candidate/
stable jobs прошли. Один Web-only R1 rollout и независимая runtime/Chromium
приемка подтвердили реальный минутный refresh, advancing observation, actual
clipboard и layouts 1440/390/320px без overflow/browser API requests. Шесть
прочих контейнеров и полные mounts/volumes сохранены; rollback не понадобился.
Stable использует те же digests без пересборки или повторного rollout.
Weekly backup 2026-10-11 в 04:00 МСК и отложенные client/two-player независимы.
См. [контракт](v2.60-play-status-refresh.md) и [readiness](v2.60-readiness.md).

### Аудит тестов - октябрь 2026

Текущий этап завершен 2026-10-10: все пять пакетов находятся в `main`.
Последний пакет принят через [PR #303](https://github.com/tov-vl/gold-src-ops/pull/303),
PR и post-merge CI прошли. Подробные границы и доказательства приведены в отчете.

Аудит от 2026-10-10 охватил 138 C# test/helper файлов и 54 smoke/fixture файла.
Первый пакет усиливает cookie boundary публичного refresh, отрицательные
проверки возраста наблюдения и привязки provider confirmation. В браузерных
тестах удалены 42 избыточных ожидания NetworkIdle при навигации; все сценарии
сохранены. Local Quality Gate, focused проверки и 40 Chromium случаев прошли.
Одна пара локальных browser прогонов: 130,5 -> 79,8 секунды; это не оценка
ускорения полного CI. Продуктовый runtime, зависимости и CI routing прежние.
Первый пакет прошел обычный PR CI и не потребовал release tag или rollout.

Второй пакет заменяет задержку 200 мс в concurrent replay наблюдением настоящей
блокировки PostgreSQL с конечным timeout и добавляет 11 отрицательных A2S
случаев. Контрольные подмены подтвердили обнаружение потери row lock, приема
неверного header и незавершенной строки. Production source сохранен.

Post-merge CI выявил гонку виртуальных часов и HTTP-ответа в browser refresh.
Она воспроизведена удержанием ответа; в трех тестах обычного автообновления
движение часов отделено от ожидания результата. Timeout/lifecycle проверки
сохранены. Причина и evidence описаны в отчете аудита.

Третий пакет вводит class fixture для семи PostgreSQL replay cases: один
контейнер на класс, отдельная БД и полный набор миграций на каждую фабрику.
Холодные migration cases сохранены. Две новые проверки подтверждают изоляцию
параллельных записей и очистку после ошибки запуска. Три локальных прогона до и
после дают медиану группы 34,09 -> 16,32 секунды (-52,1%); это не ускорение
полного CI.

Четвертый пакет заменяет оставшиеся 12 NetworkIdle в семи browser-сценариях
на ожидания конкретного результата: активная вкладка, статус страницы, URL,
новый DOM фильтра или форма подтверждения. Сохраняются все 40 browser cases,
проверки ролей и отрицательные сценарии. В tests больше нет NetworkIdle.

Пятый пакет ускоряет только изолированный monitor stack в Container Smoke:
временная копия Prometheus config использует интервалы 1s. Исходная production
конфигурация по-прежнему валидируется, все 44 policy случая, live переходы,
Grafana и проверки восстановления сохранены. Исходные шесть CI запусков и
локальное парное сравнение описаны в отчете аудита: три пары дали медиану
235,47 -> 49,97 секунды (-78,8%), все запуски прошли. Полный Container Smoke
в PR занял 393 секунды, после merge - 349 секунд против исходной медианы 466,5.
Это два отдельных CI запуска, а не новая устойчивая медиана; на итог влияет
разброс неизмененных этапов. В обоих CI прошли 957 обычных и 40 browser тестов.
Расширение PostgreSQL fixture на другие классы остается необязательной задачей
с предварительными замерами и отдельной проверкой изоляции.
Массовое удаление тестов не обосновано. См. [отчет](test-suite-audit-2026-10.md) и
[полную инвентаризацию](test-suite-inventory-2026-10.md).

## v2.61 - Backup baseline и reconciliation

Статус на 2026-10-11: [PR #305](https://github.com/tov-vl/gold-src-ops/pull/305)
слит после полного CI; исправление установлено и принято. Обновлены три записи
baseline принятого addon; слот завершен как reconciled-no-capture с сохранением
исходных записей. Monitor/Grafana показывают код 8, предупреждение снято.
Игра, агент, контейнеры и weekly timer сохранены; новой копии нет, ее возраст
не обновлен. Первый успешный weekly cycle остается отдельной приемкой. См.
[границу исправления и приемку](v2.61-backup-reconciliation.md).

## v2.62 - Ручные backup в мониторинге

Принято 2026-10-11: PR #307 слит после полного CI, scripts и dashboard
установлены. Проверенная ручная копия от 15:32 МСК зарегистрирована один раз.
Автоматический heartbeat и Grafana показывают новый capture и источник
"Ручная", сохраняя weekly code 8 и исходный журнал. Семь правил healthy,
предупреждений нет; игра, агент, контейнеры и timer не перезапускались.
Нового backup не было. Полный post-merge CI прошел; первая успешная попытка
weekly timer остается отдельной приемкой. См.
[границу и приемку](v2.62-manual-backup-monitoring.md).

## Клиентская приемка одним игроком - октябрь 2026

Статус на 2026-10-11: владелец выполнил [короткий проход](single-player-client-acceptance-2026-10.md)
до примерно 17:00 МСК. Postflight исправен: runtime и payload сохранены,
AMXX error logs отсутствуют. Скриншоты выявили отсутствие выхода из главного
меню, мелкий текст MOTD и одноцветные ответы чата. Замечания исправлены в v2.63
и визуально приняты 2026-10-17. Владелец отдельно подтвердил успешные English,
подключение через сайт и сохранение языка/оружия/HUD после reconnect;
функциональный проход принят. Игра вдвоем
остается отложенной; код и серверная конфигурация на этом шаге не менялись.

## v2.63 - Читаемость игрового интерфейса

Установлен addon 0.24.0: явный выход из главного меню, общий компактный
MOTD shell для профиля/рейтинга и будущих окон, цветовые акценты `/rank` и `/help`.
PR #309 и post-merge CI прошли. Empty-server rollout и независимые A2S/RCON,
payload/хранилища приняты; backup baseline согласован, monitor исправен.
Визуальная приемка RU/EN закрыта 2026-10-17 на установленном addon 0.26.0:
`/menu`, `/profile`, `/topall`, `/rank`, `/help`, выход клавишей 0 и HUD при меню
приняты владельцем и по скриншотам. Режим: OpenGL, 1920 x 1200, Widescreen,
полный экран. Окончание проверки в 12:54 МСК, отключение в 12:55 МСК;
read-only postflight в 12:59 МСК подтвердил прежние runtime identities и payload,
отсутствие AMXX error logs и публичную доступность. Нового rollout не было.
См. [границу, общий контракт MOTD и проверки](v2.63-player-interface.md)
и [результаты и пределы визуальной приемки](single-player-client-acceptance-2026-10.md).

## v2.64 - Проверяемое обновление и откат addon

Реализован общий operator workflow: frozen plan, empty-server gate,
существующий installer, независимый version probe, сохранение player files,
согласование backup baseline и журнал этапов. Изолированные upgrade/rollback
и failure cases прошли; PR #311 слит, полный PR CI и post-merge CI прошли.
Production addon 0.24.0
не меняется, визуальная приемка v2.63 отложена владельцем. Первое реальное
использование инструмента относится к следующему addon release.
См. [контракт, запуск и пределы приемки](v2.64-addon-upgrade-workflow.md).

## v2.65 - Движковая репетиция обновления addon

Локально проверены переход 0.23.0 -> 0.24.0, обратный plan и отказ приемки
с возвратом предыдущего addon. Настоящие ReHLDS, RCON, A2S и nVault дополняют
изолированный workflow v2.64. Стандартный read-only probe связывает manifest
с загруженной версией, состоянием хранилищ и AMXX errors. PR #313 слит; полный
PR CI и post-merge CI прошли. Production source/игра не менялись. См. [сценарии и границы](v2.65-addon-engine-rehearsal.md).

## v2.66 - RU/EN публичных страниц

Принято 2026-10-11: stable `v2.66.0`, [PR #315](https://github.com/tov-vl/gold-src-ops/pull/315)
и полный CI прошли. RU/EN для `/play` и `/leaderboard` сохраняется в URL,
переходах и refresh без cookies/browser storage. Production RU/EN,
1440/390/320px, реальный минутный refresh, clipboard и no-JavaScript приняты.
Обновлен только Web; шесть других сервисов и volumes сохранены. Игра и addon
не менялись. См. [контракт](v2.66-public-language.md) и
[readiness](v2.66-readiness.md).

## v2.67 - Единый язык публичного сайта

Принято 2026-10-12: stable v2.67.0, [PR #317](https://github.com/tov-vl/gold-src-ops/pull/317)
и полный CI прошли. Главная страница, общая навигация и подвал поддерживают
RU/EN. Язык сохраняется между тремя публичными страницами, период 24h/7d -
при переключении языка. Исправлено переполнение заголовка с широким шрифтом
на 320px. Production RU/EN, clipboard, оба периода, три ширины и no-JavaScript
проверены. Обновлен только Web; шесть сервисов и volumes сохранены.
См. [контракт](v2.67-public-status-language.md) и [readiness](v2.67-readiness.md).

## v2.68 - Актуальный статус на открытой главной

Принято 2026-10-12: stable v2.68.0, [PR #319](https://github.com/tov-vl/gold-src-ops/pull/319)
и полный CI прошли. Главная обновляется раз в минуту и вручную, сохраняет
RU/EN, 24h/7d, документ, scroll, фокус и элементы подключения. Устаревший
снимок не подтверждает текущую доступность; временный отказ join projection
сохраняет прежнюю команду подключения. Production подтвердил настоящий
минутный refresh с продвижением наблюдения, оба языка, три ширины, clipboard
и no-JavaScript. Обновлен только Web; шесть сервисов и volumes сохранены.
См. [контракт](v2.68-public-status-refresh.md) и [readiness](v2.68-readiness.md).

## v2.69 - Клавиатура и увеличенный текст публичного сайта

Принято 2026-10-12: stable v2.69.0, [PR #321](https://github.com/tov-vl/gold-src-ops/pull/321)
и полный CI прошли. Публичные страницы поддерживают быстрый переход к
содержимому, видимый фокус и увеличенный текст без переполнения. Ручное
обновление объявляет результат, фоновое - смену состояния без повторения
обычных проверок. Production подтвердил 12 клавиатурных комбинаций RU/EN
с JavaScript и без него, 18 увеличенных раскладок и настоящий минутный
refresh трех страниц. Только Web; шесть сервисов и mounts сохранены.
2026-10-12 владелец подтвердил успешное прохождение предложенного сценария
прослушивания экранным диктором в RU/EN. Игровая визуальная приемка независима;
полное соответствие WCAG не заявляется. См. [границу](v2.69-public-accessibility.md) и
[readiness](v2.69-readiness.md).

## v2.70 - Помощь при подключении

Принято 2026-10-12: stable v2.70.0, продуктовый PR #324 и required CI прошли.
На `/play` добавлены RU/EN инструкции при проблемах запуска Steam, копирования
и неясном статусе, а также переход к первым шагам. Нативные разделы работают
без JavaScript; фоновое обновление с JavaScript сохраняет их состояние.
Production подтвердил клавиатуру,
реальный clipboard, refresh и увеличенный текст. Обновлен только Web; шесть
сервисов и mounts сохранены. Stable использует принятые digests без пересборки.
Игровая визуальная приемка независима. См. [границу](v2.70-player-connection-help.md)
и [readiness](v2.70-readiness.md).

## CI - Явная версия Ubuntu

Принято 2026-10-12: [PR #326](https://github.com/tov-vl/gold-src-ops/pull/326)
закрепил Ubuntu 24.04 в 15 Linux jobs пяти workflow. Существующий routing smoke
и полный PR CI прошли. Проверка CSS, упавшая в первом main CI, исправлена PR #327;
его PR CI и post-merge CI прошли. Windows-компиляция addon сохранена.
Публикация и ручные availability workflow повторно не запускались.
Приложение и production не менялись; [baseline и проверки](ci-runner-baseline.md).

## Скорость публичных страниц - октябрь 2026

Измерения завершены 2026-10-12: 60 production-навигаций трех страниц,
кеширование ресурсов и локальные сценарии отказа/задержки API проверены.
Выбрано одно улучшение: общий пятисекундный бюджет запроса и чтения JSON
в PublicStatusClient. Реализовано и принято в v2.71: локальное ожидание при семисекундной задержке тела сократилось до 5.00-5.02 с.
См. [измерения, ограничения и критерии следующего этапа](public-page-performance-2026-10.md).

## v2.71 - Полный таймаут публичного API

Принято 2026-10-12: stable v2.71.0, PR #329 и required CI прошли.
Общий бюджет запроса и чтения JSON ограничивает ожидание публичных страниц.
Локальный сценарий с семисекундной задержкой тела сократился до 5.00-5.02 с.
Production подтвердил RU/EN с JavaScript и без него, шесть ручных refresh.
Обновлен только Web; шесть сервисов и mounts сохранены. Stable использует
принятые digests без пересборки. Игровая визуальная приемка независима. См.
[контракт](v2.71-public-response-deadline.md) и [readiness](v2.71-readiness.md).

## v2.72 - Наблюдаемость публичных API-чтений Web

Принято 2026-10-13: stable v2.72.0, PR #331 и required CI прошли.
Полная длительность чтения и фиксированные результаты поступают через приватный
OTLP в существующие Prometheus/Grafana. Панель показывает четыре операции,
задержку, трафик, ошибки и отмены. Локально проверены отказ Collector, откат сети
и возобновление экспорта. Production подтвердил метрики, панель и RU/EN страницы.
Обновлен только Web и добавлен файл панели; шесть сервисов и mounts сохранены.
Stable использует принятые digests без пересборки; личные уведомления и игровая
визуальная приемка остаются отдельно. См. [контракт](v2.72-public-api-observability.md)
и [readiness](v2.72-readiness.md).

## v2.73 - Предупреждения об ошибках публичного API

Принято 2026-10-13: PR #333 и полный required CI прошли. Правила Prometheus
и панель Grafana показывают устойчивые ошибки/таймауты отдельно по операции
с минимальным объемом чтений. Три файла установлены по точным хешам; reload,
независимая приемка и сохранность семи контейнеров подтверждены.
Отмены и допустимые 404 не считаются отказами. Отсутствие трафика или данных
не доказывает исправность. Только monitoring configuration; application images,
игра и личные уведомления не входят в этап. См. [readiness](v2.73-readiness.md)
и [пороги, диагностику и откат](web-public-api-alerts.md).

## v2.74 - Понятный прогресс игрока на сайте

Выпущено в v2.74.0: таблица рангов и порогов на `/play#ranks`, переход из `/leaderboard`
и объяснение разницы между рангом и местом в топ-10. RU/EN, клавиатура,
мобильная версия и no-JavaScript; только Web, без изменений addon и сохранений.
См. [контракт](v2.74-player-rank-guide.md) и [readiness](v2.74-readiness.md).

Web-only rollout и RU/EN browser acceptance прошли; stable продвигает принятые
digests без пересборки. Шесть остальных контейнеров, mounts и monitoring
configuration сохранены. Игровая визуальная приемка остается отдельной.

## Эксплуатационная сверка после v2.74 - 2026-10-13

Проверено только чтением в 16:58-16:59 МСК: runtime, свежий экспорт четырех
Web API-операций, Prometheus rules и запросы двух Grafana panels исправны.
Предупреждений не обнаружено. Трафика недостаточно для оценки скорости:
до контрольных GET в 15-минутном окне новых чтений не было.

Свежая ручная копия от 11 октября, 15:32 МСК подтверждена по принятой записи.
Последний weekly slot имеет статус `reconciled-no-capture`; pending отсутствует.
Timer включен, следующий запуск - 18 октября, 04:00 МСК, только при пустом
сервере. Первый успешный автоматический cycle остается открытым.
Runtime-исправление не требуется; [результаты и ограничения](operational-check-2026-10-13.md).

## v2.75 - Прогресс до следующего ранга в рейтинге

Выпущено в v2.75.0: число убийств до следующего ранга под текущим рангом в топ-10;
для Легенды - высший ранг. Один Web-каталог порогов для рейтинга и `/play`,
RU/EN, сохранение stale warning и прогресса при refresh. Неизвестные или
несогласованные данные не создают выдуманный прогресс. Только Web.
См. [контракт](v2.75-leaderboard-rank-progress.md) и [readiness](v2.75-readiness.md).

Web-only rollout и production browser acceptance прошли. Stable использует
принятые digests без пересборки; остальные шесть контейнеров, mounts и все
11 monitoring hashes сохранены. Игровые проверки и weekly backup независимы.

## CI - Параллельный запуск Container Smoke

Принято: PR #340 и полный PR/main CI прошли. Container Smoke запускается
параллельно с Quality Gate после компиляции addon. В замере PR CI сократился
с 11m16s до 7m20s, main - с 10m57s до 7m23s.
Все тесты, обязательные проверки и зависимости публикации сохранены.
Без нового application release и production rollout.
См. [замеры и ограничения](ci-release-timing-2026-10.md).

## CI - Диагностика вспомогательных workflow

Проверено 2026-10-14: четыре отказа push завершились до запуска jobs с ошибкой
валидации `deployment`. Параметр поддерживается GitHub; неизмененный workflow
сбора evidence после отказа трижды прошел по расписанию. Ошибка кода репозитория
не подтверждена, workflow сохранены. Три локальных smoke прошли.
См. [диагностику и границы вывода](availability-workflow-validation-2026-10.md).
При первом новом docs push отказы не повторились; required docs CI проверяется отдельно;
новый application release и production rollout не требуются.

## v2.76 - Поиск игрока вне топ-10

Исследование завершено 2026-10-14. Полный индекс до 4096 записей находится
в addon; API получает только топ-10, а события PostgreSQL не содержат
персональных счетчиков. Поиск требует addon/API/Web, класс будущего среза R2.
Выбран первый вариант: точное совпадение с сохраненным ником, до десяти
результатов и явная обработка одинаковых имен, без публичных идентификаторов.
Границы нагрузки, свежести, совместимости и проверки описаны в
[спецификации](player-search-feasibility.md).

Addon foundation 0.25.0 реализован: отдельная default-off команда, строгий
UTF-8/hex протокол, до десяти совпадений и общий cooldown десять секунд.
Кеш имен не меняет vault schema; lookup не читает и не пишет vault.
Компиляция, package smoke и полный изолированный engine-набор прошли.
На 4096 записях с максимальными полями: среднее 1.708 мс, максимум 1.810 мс;
значения и timestamps сохранены. См. [контракт и ограничения замера](player-search-addon.md).
API foundation реализован: default-off POST endpoint, строгая проверка ответа,
общий cooldown и один запрос в работе, кеш до 60 секунд, ограничение HTTP до чтения
тела. Сервер и credential берутся только из существующей конфигурации.
См. [контракт API и границы проверки](player-search-api.md).
Web foundation реализован: default-off форма RU/EN на `/leaderboard`, обычный
POST с CSRF, безопасные карточки совпадений и явные состояния результата.
Поиск работает без JavaScript и не повторяется при обновлении топ-10.
См. [поведение Web и границы проверки](player-search-web.md).
Web PR #346 и полный PR/main CI прошли. Подготовлен
[план v2.76 и приемки](v2.76-readiness.md). При проверке выпуска обнаружено,
что текущий пакет не сохраняет включение lookup, а installer/upgrade запрещают
изменять config. Для выпуска требуется ограниченное расширение обновления и
отката конфигурации, повышающее общий класс до R3, и отдельные default-off
флаги API/Web в Compose. Расширение R3 согласовано и реализовано локально:
строгое включение в пакете, откат config с receipt/baseline, независимые флаги.
Проверены 28 workflow cases, 20 schedule, 23 maintenance, оба installer,
пакеты и четыре режима Compose. Настоящий ReHLDS подтвердил 0.24 -> 0.25,
холодный запуск, смену карты, обратный переход и откат при отказе приемки;
новый прогресс и метаданные закрытых vault сохранены. PR #347 слит, полный
PR/main CI прошел. Candidate v2.76 зафиксирован на `a563cea`: проверены текущие
addon/API/Web, 24 файла backup baseline и доступность rollback-артефактов.
Candidate `v2.76.0-rc.1` опубликован, все 11 CI/publication jobs прошли.
Первый addon upgrade завершился `refused` до остановки игры после локального
RCON ban. По отдельному разрешению снята только блокировка собственного адреса;
A2S восстановлен. Новый plan/claim принят: addon 0.25, постоянный lookup,
24 файла backup baseline и host pre/postflight проверены, pending отсутствует.
API и Web развернуты по digest, HTTP и browser приемка прошли. Пять остальных
контейнеров, mounts и 11 monitoring hashes сохранены. В Prometheus виден
`player_search`; warning policy не менялась. v2.76.0 опубликован: все 11 stable
jobs прошли, digests совпадают с candidate без пересборки, GitHub Release создан.
См. [приемку, инцидент и ограничения](v2.76-readiness.md).

## Безопасная приемка игровых релизов

Принято в main после v2.76: повторяемая read-only проверка addon/A2S/backup baseline
через существующие SSH aliases, RCON только с control-plane. Локальный probe
сохранен для явно изолированного engine-теста и отказывает на управляемом хосте
до чтения пароля и отправки пакетов. Browser checks учитывают директиву no-store
и только коррелированную отмену полностью завершенного refresh; сравнение mounts
сохраняет все поля и повторы, но не зависит от порядка. Production rollout,
смена credentials, исправление ban или новая версия приложения не входят в срез.
См. [инструменты и границы](release-acceptance.md).

Проверено 2026-10-14:

- Локально: 9 Python acceptance checks, 8 RCON protocol checks и 3 Node checks
  прошли; real-engine rehearsal прошел upgrade, planned rollback и automatic
  rollback с сохранением vaults/baseline. CI routing, actionlint и проверка
  документации прошли.
- Read-only production acceptance: A2S, addon 0.25.0 и empty lookup исправны;
  все 24 уникальных файла frozen baseline совпадают, pending отсутствует,
  game/agent invocations и API container identity/mounts не изменились.
- Browser acceptance: RU/EN, JavaScript on/off, keyboard POST, ширины
  320/390/1440 и текст 200% прошли. Поиск сохраняется после refresh; одна
  отмена запроса коррелирована с успешно завершенным обновлением.
- Полный локальный .NET Quality Gate не повторялся: application source не
  менялся. [PR #349](https://github.com/tov-vl/gold-src-ops/pull/349) слит
  в `74871fb`; все пять проверок
  [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38573253943) и
  [post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38574582919) прошли.
  Production install/restart, новые теги и stable promotion не выполнялись.

## Предупреждения об отказах поиска игроков

Принято 2026-10-14: `player_search` добавлен в существующую политику Web API.
Ошибки, таймауты и отсутствующий маршрут поиска считаются отказами; пустой
успешный поиск остается успехом. `busy` и отмены не создают предупреждение,
не заполняют минимальный объем и не занижают долю отказов. Grafana использует
ту же семантику. Пороги и предыдущие четыре операции сохранены.

PR #350 и полный PR/main CI прошли. 76 сценариев мониторинга и изолированная
репетиция замены/отката правил прошли. Два файла установлены из `c5a54a2` по
зафиксированным хешам; отдельная приемка подтвердила правила и панель, сохранность
семи контейнеров и остальной конфигурации. После раннего отказа проверки здоровья
правил выполнена сверка и завершена запись приемки без повторной установки/reload.
Активных предупреждений нет; новых поисковых чтений в 15-минутном окне не было.
См. [evidence и ограничения](player-search-alerts-readiness.md). R3 configuration-only;
приложение v2.76.0, игра, backup schedule и личные уведомления не менялись.

## Обратный отсчет перед повторным поиском

Включено через PR #352, полный PR/main CI прошел.
После `busy` форма RU/EN отсчитывает полученные от сервера
1-10 секунд, блокирует раннюю отправку кнопкой и Enter и разрешает ручной повтор
с сохраненным ником. Автоматического запроса нет. Обновление рейтинга не сбрасывает
ожидание; возврат к странице учитывает прошедшее время. Без JavaScript форма
сохраняет прежнее поведение. Экранному диктору объявляется окончание ожидания.

См. [контракт, проверки и приемку](player-search-countdown.md).
Изменение только Web, R1; API, addon, данные и политика мониторинга прежние.
Свежий поиск и метрики предыдущей версии сверены 2026-10-14 в 18:15 МСК;
[результат](player-search-alerts-readiness.md#follow-up-browser-and-telemetry-check---2026-10-14)
не является production-приемкой нового отсчета.

Принят [Web-only выпуск v2.77](v2.77-readiness.md) 2026-10-15: candidate и stable
CI прошли, stable сохранил три candidate digest без пересборки. Обновлен только
Web; RU/EN отсчет, ранний Enter, сохранение ввода, ручной повтор и no-JavaScript
проверены на сайте. Новый экземпляр Web зарегистрировал 6 успешных поисков и 2 busy,
что совпало с 8 отправками браузера; ошибок поиска и активных предупреждений нет.
Остальные 8 контейнеров, mounts, 11 файлов мониторинга и 6 Compose-файлов сохранены.

## Повторяемая browser-приемка обратного отсчета

Принято в main 2026-10-15 после v2.77: штатный browser-инструмент проверяет
естественный busy в RU/EN, блокировку кнопки и раннего Enter, сохранение ввода при
обновлении рейтинга, завершение ожидания без автоматического поиска и ручной
повтор. Проверки без JavaScript сохранены. Лимиты: 10 POST, 256 HTTP-запросов,
120 секунд browser-run и отдельные 15 секунд запуска браузера. Перенаправления,
сторонние адреса и прямые API-запросы запрещены до выхода за заданную границу.
См. [контракт инструмента](release-acceptance.md#public-browser-acceptance).

- Локально: 9 Node checks, dry-run и валидация недопустимых CLI-аргументов прошли.
  Изолированный browser-fixture подтвердил cookies, POST формы и блокировку
  перехода на адрес из redirect. Прежние тесты приложения не дублировались.
- На публичном сайте прошли RU/EN с JavaScript и без него, ширины 320/390/1440,
  текст 200%, refresh и ручной поиск. Оба естественных countdown составили
  10 секунд; автоматического POST не было. Всего 9 POST и 101 HTTP-запрос,
  ошибок браузера и некоррелированных отмен нет. Вывод не содержит ников.
- Application source, production-конфигурация, контейнеры и теги не менялись.
  Полный локальный .NET Quality Gate не повторялся на неизмененном приложении.
  [PR #354](https://github.com/tov-vl/gold-src-ops/pull/354) слит в `5f520a5`;
  все пять обязательных jobs [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38722752224)
  и [post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38723807609) прошли.

## Поиск игрока по части ника - исследование

Локальное исследование завершено 2026-10-15. Предложен отдельный режим substring
с минимумом три Unicode scalar values и прежним пределом 31 UTF-8 байт. Регистр
ASCII и русского алфавита сравнивается по фиксированному одинаковому правилу;
остальные символы буквальны. Точный поиск сохраняется. Новый wire v2 должен
возвращать реальные имена записей, а кеш API разделяться по режиму и запросу.
Общий cooldown, лимит десять результатов, ручной повтор и no-JavaScript сохраняются.

На настоящем изолированном ReHLDS/AMXX проверены 4096 синтетических записей,
11 комбинаций алгоритма/данных по 30 замеров после прогрева. В итоговой матрице
поиск с приведением регистра при каждом запросе занял в среднем 1,787-2,774 мс,
максимум 3,355 мс; более ранняя проба дала максимум 6,605 мс. Оба результата
ниже локального бюджета 25 мс. Дополнительный кеш быстрее, но требует 512 КиБ
и синхронизации. Для первого среза рекомендован вариант без дополнительного кеша.
Функциональные проверки и сохранность исходных in-memory записей прошли;
проверки загрузки/сохранности vault и полного transport остаются на интеграцию.

См. [контракт, замеры, окружение и план](player-substring-search-feasibility.md).
Результат - исследовательский прототип и предложение, а не включенная функция.
Product addon, API, Web, CI и production не менялись. Следующий срез - addon v2
с общим cooldown и engine-проверками совместимости точного и частичного поиска.

## Поиск игрока по части ника - addon v2

Локально реализовано и проверено 2026-10-15 в addon 0.26.0. Новая команда
`goldsrcops_player_lookup_v2` использует существующий индекс и возвращает
реальные имена совпавших записей. Точная команда v1 и прежний рейтинг сохранены;
обе версии используют один cooldown. Схема vault и настройки включения прежние.

Реальные nVault-проверки подтвердили совместимость режимов, общий cooldown,
отсечение неверных запросов, сохранение значений/временных меток статистики,
имен, настроек, HUD и серий после запросов и повторного открытия обоих vault.
Полный игровой runtime-набор и сборка продукта/пяти fixture прошли; локальный
пакет game-host проверен. На 4096 записях в полном прогоне v2: среднее 4,161 мс,
максимум 4,890 мс; предшествующий focused-прогон того же кода: максимум 10,210 мс.
Оба ниже бюджета 25 мс. Сетевой RCON и production этим замером не проверялись.

См. [контракт и evidence addon v2](player-substring-addon.md). Push/PR/CI,
публикация и установка не выполнялись. Следующий срез - режим поиска в API,
парсер v2 и ключи кеша с учетом режима, затем выбор режима в Web.

## Поиск игрока по части ника - API

Локально реализовано 2026-10-15: POST принимает `match: exact|contains`;
отсутствующее поле сохраняет точный поиск. Неизвестные значения и явный null
отклоняются. Для contains нужны минимум три Unicode scalar values при прежнем
пределе 31 UTF-8 байт. Парсер v2 проверяет реальные имена совпадений по тому же
фиксированному правилу ASCII/русского алфавита, что и addon.

Кеш разделен по режиму и запросу; размер, cooldown и слот выполняемого запроса
остаются общими. Ошибки версии/кадра не вызывают повтор через другой протокол.
Текущий Web сохраняет прежнее тело запроса без `match`, совместимое со старым API.

Профильные 139 UnitTests и 41 WebTests прошли, сборка и форматирование успешны.
Общий запуск дважды дал таймауты существующих RCON-тестов; отдельно все 753
UnitTests прошли. Web: 398 passed/61 skipped; AlertReceiver: 54 passed.
Причина нестабильности общего запуска пока не установлена; зеленый CI остается
обязательным условием интеграции.

См. [контракт, совместимость и локальные проверки](player-substring-api.md).
Push/PR/CI и deployment не выполнялись. Следующий срез - выбор режима в Web
с RU/EN, ручным повтором и поддержкой формы без JavaScript.

## Поиск игрока по части ника - Web

Локально реализовано 2026-10-15: форма RU/EN предлагает точный ник и часть ника.
Точный режим остается начальным и совместимым со старым API; частичный требует
минимум три Unicode scalar values. Web проверяет реальные имена результатов
по тому же правилу ASCII/русского алфавита, сохраняя регистр вывода и повторы.

Режим и ник сохраняются после отправки и обновления панели рейтинга. Смена режима
не сбрасывает обратный отсчет и не запускает запрос; без JavaScript работает
обычный POST. Старый API, отклонивший частичный поиск, дает недоступность без
автоматического перехода к точному поиску. URL, browser storage и метрики прежние.

Проверены 83 профильных теста и пять browser-сценариев обоих режимов, включая
RU/EN, 320/390/1440, текст 200%, ручной повтор и форму без JavaScript. Полный
Quality Gate прошел: 1247 тестов, сборка без предупреждений, форматирование и
аудит зависимостей. 61 browser-тест штатно пропущен в общем прогоне; пять
затронутых сценариев запущены отдельно. RCON-таймауты предыдущего этапа не
повторились, но их причина не установлена.

См. [контракт и локальные проверки](player-substring-web.md). Push/PR/CI,
публикация и production не выполнялись. Следующий этап - совместная интеграционная
проверка addon v2, API и Web, затем CI и подготовка согласованного выпуска.

## Поиск игрока по части ника - сквозная интеграция

Локально проверено 2026-10-15: настоящий Web, API, отдельная PostgreSQL и UDP
RCON до ReHLDS/AMXX. Повторяемый стенд использует только синтетические данные,
временные контейнеры и локальные порты. Продуктовый код менять не потребовалось.

Два полных прогона прошли. Финальный прогон занял 181,133 секунды вместе с запуском
стенда и ожиданиями cooldown. Подтверждены оба режима, разделение кеша, общий
cooldown API/addon, формы RU/EN, Unicode, экранирование HTML, пустые результаты
и корректная недоступность при отключении поиска. Проверка числа RCON-команд
подтвердила отсутствие автоматического повтора или перехода между протоколами.

Новый API совместим с точным поиском addon 0.25.0; неподдерживаемый частичный
поиск дает недоступность. Оба vault-файла с 80 синтетическими записями совпали
побайтно после запросов, отката на 0.25.0 и повторного открытия в 0.26.0.
Временные контейнеры, сеть и процессы остановлены; локальное evidence сохранено.

См. [стенд, матрицу и результаты](player-search-integration.md). Полный Quality
Gate неизменного продукта уже прошел на Web-этапе и для этого tooling-среза
не повторялся. Следующий gate - push общей ветки, PR и полный CI после точного
согласования удаленных действий. Публикация и production остаются отдельным этапом.

## v2.78 - Совместный выпуск частичного поиска

Согласованный выпуск начат на ревизии `1dfe43b4ddeb2d536026b17d4a37b6773a2b332c`.
Подписанный `v2.78.0-rc.1` опубликован; полный candidate CI и независимая проверка
трех образов прошли. Класс R2, граница - weapon-selection addon 0.26.0, API и Web.

Claimed workflow проверил предыдущий addon и пустой сервер, установил 0.26.0,
но приемочный hook вернул отказ. Автоматический откат восстановил 0.25.0;
его hook также вернул отказ, поэтому журнал сначала получил `reconciliation-required`.
Независимая сверка после отката подтвердила загруженную 0.25.0, точный поиск,
прежние payload/receipt и 24 записи baseline. Оба vault-файла совпадают побайтно,
агент не перезапускался. API, Web, остальные контейнеры и контрольные файлы сохранены.

После отдельного согласования владельца 2026-10-15 в 20:44:47 МСК сверенный откат
закрыт как `rolled-back`. Исходные pending/status сохранены, matching pending снят.
Независимая приемка подтвердила отсутствие pending, прежние runtime/vault/baseline,
A2S и точный поиск. Weekly timer active/enabled; блокировка capture этим claim снята.
Игра и агент при reconciliation не перезапускались; backup и повтор установки
не запускались. Расписание сохранено.
Причина отказа установлена по истории polling и порядку guard: обе приемки
попали между offline poll в 19:45:25 МСК и следующим online poll в 19:46:25.
Hook зависел от минутного публичного статуса и отказал до RCON. Исходные детали
Refusal потеряны адаптером; сохраненные факты позволяют восстановить механизм.

Подготовлен отдельный control-plane hook с проверкой адреса по конфигурации API
и прямой проверкой версии/хранилищ/lookup. Итоговая приемка по-прежнему требует
публичный online. Добавлены сохранение стадии отказа и ограничение времени hook.
Все 24 локальные проверки прошли; read-only hook на текущей 0.25.0 прошел за
1,644 секунды. Новая установка, изменение polling и повтор claim не выполнялись.
Stable promotion и приемка частичного поиска остаются заблокированы.

См. [readiness, evidence и порядок отката](v2.78-readiness.md) и
[планируемые release notes](release-notes-v2.78.md). Исправление объединено через
[PR #356](https://github.com/tov-vl/gold-src-ops/pull/356), полный PR CI прошел;
[полный post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38789992597)
также прошел с первой попытки. Новый план `v278-search-retry-20261015-a19959752c1a`
подготовлен локально. Проверены оба пакета, восемь payload-файлов, синтаксис hook,
отказ при изменении хешей и четыре сценария адаптера квитанций. Свежая read-only
сверка подтвердила прежние runtime/baseline и отсутствие pending.

Повтор выполнен 2026-10-16: addon 0.26.0 принят, API прошел семь проверок обоих
режимов, общего cooldown, разделения кеша и валидации. В операторском API-скрипте
исправлено ошибочное требование no-store к GET рейтинга; поисковые ответы сохранили
строгую проверку. Исходный отказ произошел до поисковых POST и сохранен.

После установки Web браузерная приемка завершилась отказом за 43,44 секунды.
Стадия и счетчики не попали в отчет, поэтому причина пока не установлена;
полная браузерная приемка и сверка метрик не заявляются. Повтор не запускался.
Web v2.77 и API v2.76 восстановлены по прежним digest. Новый обратный claim
`v278-search-reverse-20261016-5cd0a6328fca` вернул addon на 0.25.0 и завершился
`accepted`. Проверены оба version hook, сохранность vault, исходный baseline,
отсутствие pending и непрерывность агента. Stable promotion не выполнялся.

Следующий этап - добавить в браузерный checker безопасную диагностику стадии
и бюджета, локально воспроизвести отказ и подготовить новый план запуска.
Завершенные журналы и claims не переиспользуются; immutable artifacts сохранены.

## v2.78 - Диагностика браузерной приемки

Локально 2026-10-16: checker сохраняет стадию отказа, язык, режим, счетчики,
завершенные сценарии и тип ошибки без сырых исключений и данных игроков. Проверка
обоих режимов перенесена из частного скрипта в репозиторий под `--partial`;
по умолчанию сохранены точный поиск и прежний бюджет.

Прошли 11 Node-проверок и две полные локальные browser-матрицы с настоящим Web
и синтетическим API: RU/EN, JavaScript/no-JavaScript, оба режима, cooldown,
обновление рейтинга, 320/390/1440 и текст 200%. Последний прогон: 101,430 секунды,
13 POST, 129 HTTP, 11 fresh и 2 busy. Контролируемый отказ contains сохранил
точную стадию `search-submit` и два POST, без повторов. Сырые production-данные
для стенда не использовались.

Исторический отказ не воспроизведен, причина остается неизвестной. Production
не менялся, новые claims/теги не создавались. Инструментарий объединен через
[PR #358](https://github.com/tov-vl/gold-src-ops/pull/358); полный PR/main CI прошел
с первой попытки. Подготовлен новый план с диагностикой; завершенные журналы не повторять.
См. [результаты и границы](v2.78-readiness.md#local-browser-diagnostics-follow-up---2026-10-16).

## v2.78 - Новый план после диагностики

Подготовлен локально, без запуска: `v278-search-retry-20261016-b174d1795718`.
Product revision и candidate образы сохранены; operator revision - `73adcdc`.
Новый addon plan, hook и
раздельные API/Web журналы не пересекаются с завершенными попытками.

Свежая read-only проверка подтвердила addon 0.25.0, A2S/lookup, 24 записи baseline,
23 файла workflow, отсутствие pending, восстановленные API/Web и 17 неизменных
файлов Compose/мониторинга. Изолированная проверка плана и защиты хешей, четыре
сценария координатора и 11 Node-проверок прошли. Registry identities сверены.

Браузерная приемка использует tracked checker с `--partial`: один прогон,
14 POST / 256 HTTP / 180 секунд, сохранение структурированного отказа и сверка
метрик нового Web. Причина прежнего отказа остается неизвестной. Следующий gate -
согласованный запуск нового плана со свежим preflight; staging, claims, установка,
теги и удаленные Git-записи на этапе подготовки не выполнялись.
См. [план, границы и проверки](v2.78-readiness.md#diagnostic-retry-plan---2026-10-16).


## v2.78 - Диагностическая попытка завершена откатом

Операция `v278-search-retry-20261016-b174d1795718` выполнена однократно.
Addon 0.26.0 и API прошли приемку; API-проверка выполнила 7 POST за 33,88 секунды.
Браузерная проверка завершила RU с JavaScript, затем отказала на `page-contract`
для EN: 35,326 секунды, 4 POST / 48 HTTP, один неожиданный request failure,
без ошибок JavaScript. Причина внутри transport/guard/lifecycle пока не установлена.

Выполнен и независимо проверен откат Web v2.77 -> API v2.76 -> addon 0.25.0.
Для addon создана новая reverse-операция; vault сохранен, исходный baseline
восстановлен, pending отсутствует, игра/A2S/поиск исправны. Backup timer активен,
правила мониторинга здоровы, предупреждений нет. Stable-тег не создавался.

Следующий шаг - локально воспроизвести отказ на переходе RU -> EN и проверить
жизненный цикл request guard; после установленной причины добавить регрессию.
Повтор production-попытки и ослабление приемки в этот шаг не входят.
См. [подробный отчет](v2.78-readiness.md#diagnostic-retry-outcome---2026-10-16).


## v2.78 - Исправление гонки при закрытии браузерного контекста

Локально подтверждена гонка checker: RU уже отмечен успешным, но обработчик
HTTP еще освобождает ответ. Закрытие контекста вызывает ошибку dispose и переводит
общий request guard в отказ; следующая EN-навигация блокируется до отправки.
На настоящем Web с синтетическим API воспроизведены те же 4 POST / 48 HTTP,
EN `page-contract` и один request failure. Старый production-отчет не содержит
первичной операции, поэтому единственную историческую причину доказать нельзя.

Подготовлено ожидание завершения обработчиков до закрытия с ограничением времени
и повторной проверкой после него. Успех сценария фиксируется после cleanup;
первая фаза отказа сохраняется без сырых ошибок. Лимиты и запреты не ослаблены.

Прошли 15 Node-тестов и полная локальная матрица с задержкой dispose: 13 POST,
129 HTTP, все четыре контекста. Отрицательный contains-сценарий сохранил отказ.
Следующий gate - review/полный CI и новый план выпуска. Production не затрагивался.
См. [диагноз и доказательства](v2.78-readiness.md#local-context-close-diagnosis-and-correction---2026-10-16).

## v2.78 - Новый план после исправления закрытия контекста

Исправление объединено через [PR #360](https://github.com/tov-vl/gold-src-ops/pull/360).
Полный PR CI прошел после согласованного повтора отказавшего RCON-теста;
полный main CI прошел с первой попытки. Код продукта и candidate не меняются.

Подготовлена операция `v278-search-retry-20261016-595a579bc253` с operator revision
`56eb09b`, отдельными addon/API/Web журналами и фиксированными хешами.
Свежая read-only сверка подтвердила восстановленные addon 0.25.0, API v2.76,
Web v2.77, baseline, отсутствие pending, сохранность остальных контейнеров,
workflow и Compose/мониторинга. Candidate identities сверены, stable отсутствует.

Изолированная проверка плана, двух manifest, восьми payload и защиты хешей,
а также четыре сценария координатора прошли. Приемка сохраняет один полный
RU/EN прогон с ожиданием route cleanup, первой фазой отказа и прежним бюджетом.
Порядок установки: addon -> API -> Web; откат: Web -> API -> addon с новым
reverse claim и проверкой пустого сервера.

План подготовлен локально; staging, claims, установка и публикация не выполнялись.
Следующий gate - согласование этой операции и свежий preflight перед исполнением.
См. [план и доказательства](v2.78-readiness.md#context-close-correction-retry-plan---2026-10-16).

## v2.78 - Выпуск частичного поиска завершен

Операция `v278-search-retry-20261016-595a579bc253` выполнена однократно после
согласования. Addon 0.26.0, API и Web установлены и независимо приняты. Vault
сохранен, backup baseline согласован, pending отсутствует; агент, семь остальных
контейнеров и 17 файлов Compose/мониторинга не менялись.

API-приемка: 7 POST за 33,92 секунды. Исправленный browser checker прошел RU/EN,
JavaScript/no-JavaScript, оба режима, countdown/manual retry, три ширины и текст
200%: 13 POST / 129 HTTP за 103,847 секунды, без request/page/console errors.
Метрики нового Web точно совпали: 11 success и 2 busy; правила здоровы,
предупреждений нет. Откат этой попытке не потребовался.

Подписанный `v2.78.0` указывает на исходную product revision. Все три stable
digest совпадают с candidate без пересборки; AlertReceiver runtime не обновлялся.
[Promotion CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38901722201)
прошел все 11 jobs с первой попытки,
[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.78.0)
опубликован. История прошлых отказов и откатов сохранена.

См. [итоговую приемку и границы](v2.78-readiness.md#context-close-correction-retry-outcome---2026-10-16).
Визуальная проверка игрового интерфейса и игра вдвоем остаются отдельными задачами.

## После v2.78 - Стабилизация RCON timeout-теста

В первом запуске CI PR #360 общий deadline 200 мс мог истечь до окончания
challenge. Клиент уже завершался с TimeoutException, а тестовый сервер продолжал
ждать команду. Локальная задержка challenge до истечения deadline воспроизвела
этот порядок событий; Windows вернул SocketException при ожидании команды,
тогда как Linux CI завершился по таймауту тестового сервера.

Тест отсутствующего первого ответа теперь сначала подтверждает получение
команды, затем явно запускает deadline через TimeProvider. Production по
умолчанию использует TimeProvider.System; общий срок по-прежнему начинается
до DNS/challenge и не сбрасывается после отправки команды. Новых зависимостей
нет. Отмена вызывающей стороны проверяется отдельно до и после challenge;
существующая проверка отсутствующего challenge сохраняет системный таймер.
Защитное ожидание теста не может само удовлетворить проверку TimeoutException.

Локальная проверка с задержкой challenge 300 мс прошла. Временное удаление
преобразования отмены в TimeoutException привело к ожидаемому отказу нового
теста; диагностические изменения удалены. Все 20 повторных прогонов класса
прошли: 240 проверок без отказов. Полный локальный Quality Gate прошел:
restore с AuditPipeline, format, build без предупреждений, 1248 тестов и
проверка зависимостей без известных уязвимостей. 61 opt-in browser test пропущен;
отдельные browser и container smoke этим локальным шагом не запускались.

Стабилизация объединена через [PR #362](https://github.com/tov-vl/gold-src-ops/pull/362)
в коммите `da45104`. Полные [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38906465685)
и [post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38907796609)
прошли с первой попытки. Production этим этапом не менялся.

## После v2.78 - Частичный поиск из пустого точного результата

После пустого точного результата добавлена кнопка "Искать по части ника".
Она сохраняет ник и отправляет существующую защищенную форму с явным выбором
contains. Для ников короче трех Unicode-символов кнопка не предлагается;
повторная серверная валидация сохраняется. Автоматического запроса нет.
Ответ busy сохраняет ник и выбранный частичный режим для обычного ручного
повтора; общий cooldown, API/addon и формат vault не меняются.

Локальный Quality Gate прошел: restore с AuditPipeline, format, build без
предупреждений, 1258 тестов, проверка зависимостей без известных уязвимостей.
62 opt-in browser tests пропущены общим прогоном; отдельно прошли 115 проверок
поиска и рейтинга с включенным браузером. Проверены RU/EN, JavaScript/no-JavaScript,
клавиатура, busy/retry и ширины 320/1440 при тексте 200%. 10 тестов сервиса поиска
подтвердили существующие ограничения общего cooldown и разделение кеша.

Первый браузерный прогон один раз сообщил горизонтальное переполнение; оно
не повторилось в пяти повторных матрицах. Добавлены диагностика геометрии и
ожидание полной загрузки перед ее проверкой. Итоговый прогон из 115 проверок
прошел; причина первоначального сбоя не подтверждена.

Изменение объединено через [PR #363](https://github.com/tov-vl/gold-src-ops/pull/363)
в `8b2d929`. Полные [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38924828540)
и [post-merge CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38927301500)
прошли с первой попытки, включая browser/container smoke. Production этим шагом
не менялся. См. [поведение формы](player-search-web.md#empty-exact-result-fallback).

## v2.79 - Выпуск Web с переходом к частичному поиску

Согласованный [план установки, приемки и отката](v2.79-readiness.md) выполнен: R1, только Web, source `8b2d929`, операция
`v279-web-empty-fallback-20261016-9c7a7061ff66`. Candidate CI прошел все 11 jobs.
Установлен проверенный Web digest; восемь остальных контейнеров, mounts,
17 файлов и все остальные байты deployment сохранены.

RU/EN с JavaScript и без него, клавиатура, общий cooldown, ручной повтор,
ширины 320/390/1440 и текст 200% прошли приемку: 10 POST, 82 HTTP-запроса,
8 fresh и 2 ожидаемых busy, без ошибок браузера. Метрики нового экземпляра
совпали; правила здоровы, предупреждений нет. Откат не потребовался.
[Stable CI](https://github.com/tov-vl/gold-src-ops/actions/runs/38937253827)
прошел все 11 jobs с первой попытки. Три stable digest совпали с candidate
без пересборки; опубликован [v2.79.0](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.79.0).
Итоговая документация закрывается одним evidence PR; игра, API, addon,
мониторинг и backup policy не менялись.


## После v2.79 - Штатная приемка перехода к частичному поиску

Сценарий v2.79 перенесен из закрытой записи выпуска в штатный browser checker:
`--empty-fallback`, отдельно от прежних exact/partial сценариев. Он использует
общий request guard и ожидание очистки HTTP перед закрытием контекста. Сохранены
лимиты 10 POST, 256 HTTP, 180 секунд, RU/EN с JavaScript и без него, клавиатура,
общий cooldown, ручной повтор и проверка узких экранов/текста 200% без JavaScript.
Каждое явное действие разрешает один POST с ожидаемыми ником, режимом и action;
несовпадение, дубликаты полей и отсутствие antiforgery блокируются до отправки.
Первая ошибка сохраняется при сбое cleanup, автоматического повтора нет.

Прошли 19 Node-проверок и синтаксическая проверка Python. Локальная приемка на
настоящем Web с синтетическим API и задержкой очистки RU-ответа прошла четыре
контекста: 10 POST / 82 HTTP, 8 fresh / 2 busy, без ошибок, за 77,652 секунды.
Намеренный contains-отказ завершился кодом 1 на фазе `busy`: RU, 2 POST / 24 HTTP,
1 fresh / 1 unavailable, без завершенных контекстов и повторных запросов.
Прежняя exact/contains-матрица также прошла: 13 POST / 112 HTTP, 11 fresh /
2 busy, четыре контекста, без ошибок, за 99,363 секунды.

Это проверка tooling на loopback, а не новая production-приемка. Продуктовые
.NET-исходники не менялись; полный локальный Quality Gate не повторялся.
Следующий gate - review и полный PR CI. Deployment и новые теги не требуются.
Команды и границы описаны в [release acceptance](release-acceptance.md#empty-exact-result-action).


## v2.80 - Полная справка в пяти сообщениях чата

Принят 2026-10-19 addon 0.27.0: `/help` выводит четыре строки команд и один общий
статус сохранения языка/оружия и HUD. Это устраняет шестое сообщение, которое
вытесняло первую строку из пятистрочной истории чата. Независимость состояний
сохранения и прежний cooldown сохранены; чтение справки не записывает nVault.

Локально прошли компиляция продукта и пяти fixtures, RU/EN dictionary/package
checks и 17 изолированных ReHLDS-сценариев, включая real-nVault, reconnect/map
reload и поиск v1/v2. На прежнем addon ограничение воспроизведено двумя
ожидаемыми отказами RU/EN. Loader/config совпадают с 0.26.0; меняются plugin
и словарь. Full .NET/browser suite не повторялся.
PR #367 принят в main (`b3e17e7`); required CI и post-merge CI прошли.
Подготовлен frozen plan `v280-help-20261017-2e99cad9119a`: свежая read-only
сверка addon 0.26.0, backup baseline, 23 workflow-файлов и runtime прошла.
Локально приняты оба package, отказ при подмене plan/hook и 12 проверок
внешней приемки/help status. После согласования addon 0.27.0 установлен одной
операцией, результат `accepted`. Независимая техническая приемка подтвердила
`lines=5`, live payload, baseline из 24 записей, сохранность закрытых данных,
неизменность агента/control-plane, A2S, public online и поиск exact/contains.
Backup monitor и семь его правил здоровы; pending и warnings нет. Откат
не потребовался. Клиентская приемка RU/EN завершена владельцем 2026-10-19
примерно в 11:34 МСК: на снимках видны все пять цветных строк без обрезания,
повторный вызов после пяти секунд также прошел. Клиентский gate закрыт.
Следующий срез с тихим открытием `My Settings` и цветными подтверждениями
изменений установлен как v2.81 и принят владельцем в игровом клиенте.
См. [план и evidence](v2.80-player-help-chat-budget.md).

## v2.81 - Настройки без лишних сообщений в чат

Принят в main addon 0.28.0: `/settings` и пункт 7 открываются тихо,
оружие/язык и независимые статусы сохранения показаны в персональном меню.
Изменение дает одно приватное цветное подтверждение с проверенным статусом
сохранения. Повторный выбор не переписывает настройки; просмотр не сбрасывает
pending. Форматы vault, поиск, API/Web и выдача оружия не меняются. Класс R2
из-за изменения обработчиков сохраняемых настроек.

Прошли компиляция продукта и пяти fixtures, словарь RU/EN, 17 движковых
сценариев и package smoke. После финальной правки пунктуации повторены четыре
затронутых сценария. Проверены nVault, reconnect/map reload, независимость
клиентов, ошибки сохранения и прежние игровые функции. Loader/config совпали
с 0.27.0. Полный .NET/browser suite локально не повторялся.

PR #369 принят в `a777acf`; required PR CI и post-merge CI прошли с первой
попытки. Подготовлен frozen plan `v281-settings-20261019-32e2a51f90e5` для
0.27.0 -> 0.28.0: read-only сверка установленного addon, baseline, 23 workflow-файлов,
пустого сервера, runtime и backup monitor прошла. Локально проверены оба пакета,
отказ при подмене plan/hook, 12 status cases и четыре сценария координатора.
Согласованный план из `7ecf1f5` выполнен 2026-10-19: host dry run принят,
один apply завершен как `accepted`. Независимая техническая приемка в 14:47 МСК
подтвердила 0.28.0, settings status `private_menu / opening_chat=0 / change_chat=1`,
пять строк help, сохранность закрытых данных и baseline из 24 записей.
Агент и девять контейнеров сохранили runtime identities; A2S, public online,
поиск exact/contains и backup monitor прошли. Pending и AMXX errors нет,
семь backup rules здоровы, rollback не потребовался. От stopping до starting
прошло 26,805 секунды, до runtime-accepted - 42,309 секунды по журналу операции.
Клиентская проверка RU/EN подтверждена владельцем 2026-10-19 сообщением
"все нормально"; gate закрыт. Отдельное замечание к одноцветной подсказке
при входе вынесено в v2.82.
См. [план и evidence](v2.81-player-settings-feedback.md).


## v2.82 - Цветная подсказка при входе

Принят в main addon 0.29.0: приветственная подсказка использует общий
`PlayerChat`, как `/help` и строка ранга. Префикс и команды выделены зеленым,
пояснения используют обычный цвет. Тексты RU/EN, показ один раз за подключение,
отложенное открытие оружейного меню и данные игрока остаются прежними. Класс R1.

Прошли компиляция продукта и трех существующих fixtures, словарь RU/EN,
проверка пакета и три изолированных движковых сценария menu/help, spawn/loadout
и persistent stats/rank. Меняется только plugin; словарь, loader и config
побайтно совпали с 0.28.0. Полные .NET/browser и прочие движковые suites
не повторялись. PR #371 принят в `c2c8c4a`; required PR CI и post-merge CI
прошли с первой попытки на addon-only scope.

Подготовлен план `v282-welcome-20261019-3a8db6c727de` для 0.28.0 -> 0.29.0.
Read-only сверка подтвердила текущий addon, пустой сервер, 24 записи baseline,
23 workflow-файла, отсутствие pending и здоровый backup monitor. Локально
проверены оба пакета, отказ при подмене plan/hook, 12 status cases и четыре
сценария координатора. Согласованный план из `adae316` выполнен 2026-10-19:
host dry run прошел, один apply завершен как `accepted`, откат не потребовался.
Независимая техническая приемка в 17:12 МСК подтвердила 0.29.0, сохранность
четырех закрытых vault/journal entries, 24 записи baseline и отсутствие pending.
Изменены только plugin и installation receipt; агент и девять контейнеров
сохранили runtime identities. A2S, public online, exact/contains и backup monitor
прошли; AMXX errors и backup warnings нет. От stopping до starting - 24,932
секунды, до runtime-accepted - 38,997 секунды по журналу workflow.
Клиентский gate приветствия закрыт по сообщению владельца о выполнении
чеклиста v2.83 на addon 0.30.0 2026-10-20, окончание в 13:48 МСК.
Приложенный снимок подтверждает цветное RU-приветствие после переподключения.
См. [план и evidence](v2.82-player-welcome-color.md).

## v2.83 - Границы цветовых акцентов в чате

Установлен addon 0.30.0: общий `PlayerChat` выделяет самостоятельные
команды и целые числа. `language/weapons`, `MP5`, `AK-47` и `M4A1` остаются
обычным цветом целиком; лимит 190 байт и fallback без обрезания сохранены.
Замечания получены после проверки владельцем 2026-10-19 в 17:30-17:35 МСК.
Класс R1; обработчики настроек, vault, игровой процесс и API/Web не меняются.

Прошли компиляция продукта и трех существующих fixtures, словарь RU/EN,
package smoke и три изолированных движковых сценария menu/help, spawn/loadout
и persistent stats/rank. Регрессионные проверки охватывают четыре состояния
сохранения и три названия оружия на обоих языках, точные цветовые границы
и прежний chat budget. В payload меняется только plugin; словарь, loader
и config совпадают с 0.29.0. Полные .NET/browser suites не повторялись.

PR #373 принят в `c321d86`; required PR CI и post-merge CI прошли
с первой попытки на addon-only scope. Пакет сверен с main без пересборки.
Подготовлен план `v283-chat-20261020-b068d62c536d` для 0.29.0 -> 0.30.0.
Read-only сверка 2026-10-20 подтвердила текущий addon, пустой сервер,
24 записи baseline, 23 workflow-файла, отсутствие pending и здоровый backup
monitor. Локально проверены оба пакета, отказ при подмене plan/hook,
12 status cases и четыре сценария координатора.
Согласованный план из `0db751b` выполнен 2026-10-20: host dry run прошел,
один apply завершен как `accepted`, откат не потребовался. Независимая
техническая приемка в 12:19 МСК подтвердила 0.30.0, сохранность четырех
закрытых vault/journal entries, 24 записи baseline и отсутствие pending.
Изменены только plugin и installation receipt; 23 workflow-файла, агент
и девять контейнеров сохранили свое состояние. A2S, public online,
exact/contains и backup monitor прошли; AMXX errors и backup warnings нет.
От stopping до starting - 26,035 секунды, до runtime-accepted - 40,390 секунды
по журналу workflow. Клиентская приемка подтверждена владельцем 2026-10-20,
окончание в 13:48 МСК. Шесть снимков подтверждают целые слова в EN `/help`,
AK-47 в EN, M4A1 в RU, цветные числа ранга RU/EN и RU-приветствие после
переподключения. Полный чеклист принят по сообщению владельца; клиентские
gates v2.83 и приветствия v2.82 закрыты. Новых замечаний нет.
См. [план и evidence](v2.83-player-chat-token-boundaries.md).

## v2.84 - Справочник рангов в игре

Установлен addon 0.31.0: приватный RU/EN MOTD `/ranks` с пятью рангами
и порогами 0 / 25 / 100 / 250 / 500 из существующих констант. Справочник
объясняет начисление прогресса, отличие ранга от места и отсутствие боевых
преимуществ. `/help` сохраняет пять строк. Просмотр не обращается к nVault,
не сохраняет pending настроек и использует независимый cooldown 5 секунд.
Класс R1; форматы данных и игровой процесс прежние.

Прошли компиляция продукта и трех fixtures, 81 ключ словаря RU/EN, package
smoke, три движковых сценария и дополнительная проверка alias/приватности
с настоящим nVault. Plugin и dictionary меняются, loader/config совпадают
с 0.30.0. Полные .NET/browser suites локально не повторялись.

PR #376 принят в `3ae28d0`; required PR CI и post-merge CI
прошли с первой попытки. Пакет сверен с main без пересборки. План
`v284-ranks-20261020-99b56e956083` выполнен 2026-10-20:
host dry run и один apply завершились успешно, terminal `accepted`.
Независимая техническая приемка подтвердила 0.31.0, rank-guide status,
24 записи baseline, четыре закрытых vault/journal entries и отсутствие pending.
Изменены только plugin, dictionary и installation receipt; агент, 23 workflow-файла
и девять контейнеров сохранили свое состояние. A2S, public online,
exact/contains и backup monitor прошли; AMXX errors и предупреждений нет.
Откат не потребовался. Клиентская приемка подтверждена владельцем 2026-10-20
в 15:28 МСК: OpenGL, 1920 x 1200, Widescreen, Windowed Mode. Четыре снимка
показывают пять строк help и полные таблицы/правила рангов RU/EN; остальные
обязательные действия приняты по сообщению владельца. Укороченный внешний
RU-заголовок окна сохранен как косметическое наблюдение, внутренний текст
полный. Технический и клиентский gates закрыты; v2.84 завершен. Игра вдвоем
и 24-часовое окно активности остаются отложенными.
См. [план и evidence](v2.84-player-rank-guide.md).


## v2.85 - Заголовки игровых окон RU/EN

Установлен addon 0.32.0: отдельные шапки `/ranks`, `/profile`, `/topall`
с бюджетом 31 байт UTF-8; полные внутренние заголовки сохранены.
Шапка справочника теперь "Ранги" / "Ranks". Профиль и общий рейтинг
сохраняют прежние названия. Класс R1; данные и игровой процесс не меняются.

Прошли компиляция продукта и трех fixtures, проверка 84 ключей словаря,
51 граничный и негативный случай, package smoke и пять изолированных
движковых сценариев, включая заполненный рейтинг и профиль с настоящим nVault.
Первый CI выявил требование ключей MOTD от словаря меню карт; правило
ограничено ключами переданного source. Оба словаря и 51 случай повторно прошли,
игровой пакет не менялся. Полные .NET/browser suites и InspectCode
не запускались; C# не менялся.

PR #379 принят в `3b701e3`; required PR CI и post-merge CI прошли.
Пакет сверен с main без пересборки. План `v285-motd-20261020-bd0198b05be1`
выполнен одним apply с terminal `accepted`; независимая техническая приемка
подтвердила 0.32.0, отсутствие pending и сохранность четырех закрытых
vault/journal entries. В 24 записях baseline изменены только plugin,
dictionary и installation receipt. Агент, 23 workflow-файла и девять
контейнеров сохранили состояние. A2S/public online, exact/contains и backup
monitor прошли, AMXX errors и предупреждений нет. Откат не потребовался.
Техническое evidence принято PR #380 в `195f6d6`; required PR CI и
post-merge CI прошли. Клиентская приемка RU/EN завершена владельцем
2026-10-20 в 16:29 МСК: OpenGL, 1920 x 1200, Widescreen, Windowed Mode.
Шесть снимков подтверждают полные внешние и внутренние заголовки `/ranks`,
`/profile` и заполненного `/topall` на обоих языках, без обрезания и
поврежденной кириллицы. Закрытие окон, повторное открытие и переключение
языка приняты по сообщению владельца. Технический и клиентский gates закрыты;
v2.85 завершен, замечаний нет. Игра вдвоем и 24-часовое окно активности
остаются отложенными. Документальное закрытие D0 не меняет установленный addon.
См. [план и evidence](v2.85-player-motd-titles.md).

## v2.86 - Ранги в игровом рейтинге

Установлен addon 0.33.0: столбец "Ранг" / "Rank" в `/topall` использует
существующие пороги и то же кешированное число убийств, что и строка таблицы.
Порядок, топ-10, персональное место, cooldown и шапки сохранены.
Полная таблица с длинными именами и максимальными счетчиками укладывается
в 1535 байт: RU 1529, EN 1343. Обычные ники до 31 байта остаются целыми;
HTML-представление имени ограничено 43 байтами с безопасным многоточием.

Прошли компиляция продукта и трех fixtures, 85 ключей RU/EN, 51 проверка
словаря, package smoke и шесть изолированных движковых сценариев.
Все пороги рангов, согласованность с кешем, UTF-8, экранирование и полная
персональная строка проверены. Подготовлен новый план 0.32.0 -> 0.33.0
и точный пакет отката; read-only preflight и offline-проверки прошли.
PR #382 принят в `bda5e6f`; required PR CI и post-merge CI прошли.
Пакет сверен с main без пересборки. Один apply завершен как `accepted`.
Независимая техническая приемка подтвердила точный addon 0.33.0, отсутствие
pending и сохранность четырех закрытых vault/journal entries. В 24 записях
baseline изменены только plugin, dictionary и installation receipt.
Все 23 workflow-файла, агент и девять контейнеров сохранили состояние.
A2S/public online, exact/contains и backup monitor прошли; AMXX errors
и предупреждений нет. Откат не потребовался.
Техническое evidence принято PR #383 в `6e9cafa`; required PR CI и
post-merge CI прошли. Клиентская приемка RU/EN завершена владельцем
2026-10-21 в 11:15 МСК. Два снимка заполненного `/topall` подтверждают
полные заголовки, столбцы "Ранг" / "Rank", три читаемые строки и сохранность
имен, порядка и K/D. Ранги "Новичок" / "Recruit" соответствуют счетчикам.
Сверка с `/profile`, закрытие и повторное открытие приняты по ответу
владельца о выполнении чеклиста. Технический и клиентский gates закрыты;
v2.86 завершен, замечаний нет. Игра вдвоем и 24-часовое окно активности
остаются отложенными. Документальное закрытие D0 не меняет addon 0.33.0.
См. [план и evidence](v2.86-leaderboard-ranks.md).

## v2.87 - Текущий счет в профиле

Установлен addon 0.34.0: `/profile` показывает K, D и K/D текущего
подключения на RU/EN и подсказку о сбросе при переподключении или смене карты.
Используются существующие счетчики и расчет; saved results, серии, ранги,
cooldown, хранилище и правила начисления не меняются.
Восемь движковых сценариев, компиляция продукта и трех fixtures, 87 ключей
RU/EN, 51 проверка словаря и package smoke прошли. Максимальный профиль
в проверке: RU 1027, EN 773 байта. Подготовлены точный rollback 0.33.0,
план поставки и независимые gates; read-only preflight и offline-проверки прошли.
PR #385 принят в `c413cbc`; required PR CI и post-merge CI прошли.
Пакет сверен с main без пересборки. Один apply завершен как `accepted`.
Независимая техническая приемка подтвердила точный addon 0.34.0, отсутствие
pending и сохранность четырех закрытых vault/journal entries. В 24 записях
baseline изменены только plugin, dictionary и installation receipt.
Все 23 workflow-файла, агент и девять контейнеров сохранили состояние.
A2S/public online, exact/contains и backup monitor прошли; AMXX errors
и предупреждений нет. Откат не потребовался.
Техническое evidence принято PR #386 в `921a58f`; required PR CI и
post-merge CI прошли. Клиентская приемка RU/EN завершена владельцем
2026-10-21 в 12:45 МСК. Три снимка подтверждают полные заголовки, новую
строку K/D, подсказку о сбросе и совпадение с HUD. После переподключения
текущий D сбросился с 1 до 0; сохраненный D остался 7. Смена языка
не меняет числа. Закрытие, возврат управления и повторное открытие приняты
по сообщению владельца о выполнении чеклиста. Технический и клиентский
gates закрыты; v2.87 завершен, новых замечаний нет.
Игра вдвоем и 24-часовая активность отложены. Особенность старого
float-формата K/D сохраняется. Документальное закрытие D0 не меняет addon.
См. [план и evidence](v2.87-profile-session-score.md).


## v2.88 - Корректное округление K/D

Установлен addon 0.35.0: единый целочисленный формат K/D для `/stats`,
`/profile` и `/top` на RU/EN. Исправлено 7/2: `3.49` -> `3.50`;
округление до сотых с половинами вверх. Минимальный делитель 1 сохранен.
Счетчики, сохранения, ранги, сортировка и игровой процесс не меняются.
24 случая K/D и десять движковых сценариев прошли; проверены длина,
UTF-8, предельные счетчики и отсутствие записей. Пакет 0.35.0 готов,
точный принятый 0.34.0 сохранен для rollback. Класс R1.
PR #388 принят в `8c5b516`; required PR CI и post-merge CI прошли.
Пакет сверен с main без пересборки. Один apply завершен как `accepted`.
Независимая техническая приемка подтвердила точный addon 0.35.0, отсутствие
pending и сохранность четырех закрытых vault/journal entries. В 24 записях
baseline изменены только plugin, dictionary и installation receipt.
Все 23 workflow-файла, агент и девять контейнеров сохранили состояние.
A2S/public online, exact/contains и backup monitor прошли; AMXX errors
и предупреждений нет. Откат не потребовался.
Техническое evidence принято PR #389 в `bda01a4`; required PR CI и
post-merge CI прошли. Клиентская приемка RU/EN завершена владельцем
2026-10-21 в 15:12 МСК, настройки экрана подтверждены как прежние.
Четыре снимка подтверждают K/D `0.00`, совпадение сохраненного K 0 / D 7
между `/stats` и профилем, текущий K 0 / D 0 и пустой `/top` на обоих языках.
Полные строки читаемы, повреждений кодировки нет. Закрытие, возврат
управления и повторное открытие приняты по завершению чеклиста. Дроби
и предельные счетчики покрыты движковыми тестами. Технический и клиентский
gates закрыты; v2.88 завершен. Игра вдвоем и 24-часовая активность отложены.
Документальное закрытие D0 не меняет addon.
См. [границу, проверки и evidence](v2.88-kd-rounding.md).

## v2.89 - Отметка выбранного оружия

Addon 0.36.0 добавляет отметки "выбрано" / "selected" в `/guns` для
основного оружия и пистолета следующего возрождения. Неизменяемые варианты
меню сохраняют независимость клиентов; повторный выбор и просмотр
не записывают настройки. Guards отклоняют устаревшие язык и выбор.

Локально прошли сборки продукта и четырех fixtures, семь движковых
сценариев с настоящим nVault, 18 сочетаний выбора, 69 проверок словаря
и immutable package smoke. Класс R2. PR #391 принят в
`1d74129`; required PR CI и post-merge CI прошли.
После первой ошибки CI ограничена область общего checker; пакет не пересобирался.
Addon 0.36.0 установлен одним apply с terminal `accepted`.
Независимая техническая приемка подтвердила точный payload, отсутствие
pending, сохранность четырех закрытых vault/journal entries и 23 workflow-файлов.
В 24 записях baseline изменены только plugin, dictionary и installation receipt.
Агент и девять контейнеров сохранили состояние; A2S/public online,
exact/contains и backup monitor прошли. AMXX errors отсутствуют; откат не потребовался.
Клиентская RU/EN приемка закрыта 2026-10-22 на addon 0.37.0. Владелец
сообщил об окончании чеклиста в 13:37 МСК; настройки прежние: OpenGL,
1920 x 1200, Widescreen, Windowed Mode. Снимки подтверждают полные меню
основного оружия с выбранными MP5, затем AK-47, и пистолета с выбранным
Desert Eagle на обоих языках. Недостающие снимки пистолета предоставлены
следующим сообщением. Переходы, смена набора, выдача после возрождения,
сохранение после переподключения и выход приняты по сообщению владельца.
Технический и клиентский gates v2.89 закрыты; повторного rollout не было.
Граница и доказательства - в [readiness](v2.89-weapon-selection-markers.md).
Игра вдвоем и 24-часовое окно активности остаются отложенными.


## v2.90 - Движковый smoke в обязательном CI

Завершен 2026-10-21. [PR #393](https://github.com/tov-vl/gold-src-ops/pull/393)
принят, merge `694ee5c`. Required PR CI и post-merge CI прошли полностью.
`Container Smoke` теперь запускает 18 игровых сценариев; все 27 обязательных
маркеров независимо проверены в артефактах PR и main. Намеренный assertion
корректно останавливает runner; очистка контейнеров и сохранение диагностики
подтверждены. Первоначальный сбой Linux FIFO исправлен до merge.

Закреплены хеши архивов, образы и связь скомпилированных fixtures с checkout.
Контейнер работает без сети и опубликованных портов. Класс R3 для CI policy;
итоговая документация D0. Addon остается 0.36.0, production не менялся.
Клиентская приемка v2.89, игра вдвоем и 24-часовое окно активности отложены.
См. [границу и доказательства](v2.90-engine-ci.md).

## v2.91 - Меню карт в обязательном движковом CI

Реализованы отдельные сценарии `/maps` и `/timeleft` с языковым провайдером
и без него. Они проверяют RU/EN, fallback, устаревший язык меню, текущую карту,
mapcycle, ограничения голосования и передачу команд движку. Отсутствие
обязательного провайдера проверяется отдельным отрицательным запуском.

Завершен 2026-10-21. [PR #395](https://github.com/tov-vl/gold-src-ops/pull/395)
принят, merge `2c71ce1`. Required PR CI и post-merge CI прошли полностью.
В артефактах обоих прогонов независимо подтверждены 20 сценариев / 31 маркер,
отказ при намеренном assertion и отсутствующем провайдере, очистка контейнеров.
Локально также прошли 10 тестов runner, компиляция и проверка CI routing.
Класс R3 для CI policy; итоговая документация D0.
Игровые плагины и сервер не меняются; addon остается 0.36.0.
Клиентская приемка v2.89, игра вдвоем и 24-часовая активность остаются отложенными.
См. [границу и доказательства](v2.91-map-engine-ci.md).

## v2.92 - Боевые механики в обязательном движковом CI

Общий runner запускает существующий `map_stats_smoke`: статистика карты,
лечение за убийство, боезапас девяти комплектов и серии 3/5/10 на RU/EN.
Все четыре маркера обязательны; отсутствие, ошибка или повтор любого
из них отклоняются. Пакет fixtures содержит десять связанных с исходниками
бинарных файлов; полный набор включает 21 сценарий и 35 маркеров.

Локально прошли компиляция, 11 тестов runner, CI routing, 21 движковый
сценарий / 35 маркеров и оба отрицательных прогона. Контейнеры удалены.
Завершен 2026-10-21. [PR #397](https://github.com/tov-vl/gold-src-ops/pull/397)
принят, merge `c2281cc`. Required PR CI и post-merge CI прошли полностью.
В артефактах обоих прогонов независимо подтверждены 21 сценарий / 35 маркеров,
оба намеренных отказа и очистка контейнеров. Класс R3 для CI policy;
итоговая документация D0.
Игровые плагины и сервер не меняются; addon остается 0.36.0.
Клиентская приемка v2.89, игра вдвоем и 24-часовая активность отложены.
См. [границу и доказательства](v2.92-combat-engine-ci.md).


## v2.93 - Справка о правилах режима

Addon 0.37.0 добавляет приватную `/rules` на RU/EN и ссылку в пятистрочной
`/help`. Справка показывает выбор оружия на следующее возрождение, фактическое
лечение, состояние пополнения запаса патронов, исключения и ссылку на `/ranks`.
Три alias используют отдельный cooldown 5 секунд. Просмотр не меняет настройки,
хранилище, счетчики и боевую механику.

Пакет собран; локально прошли 85 проверок словаря, компиляция десяти бинарных
файлов, 11 тестов runner и 21 движковый сценарий / 37 обязательных маркеров.
PR #399 принят в `9ac3ba0`; required PR CI
и post-merge CI прошли. Артефакты обоих прогонов независимо проверены.
Addon 0.37.0 установлен одним apply с terminal `accepted`; независимая
приемка подтвердила runtime, payload, baseline и сохранность данных.
Агент и control-plane сохранили состояние; A2S/public, exact/contains
и backup monitor прошли, AMXX errors отсутствуют. Откат не потребовался.
Класс R3 для обязательного CI; точный пакет 0.36.0 сохранен для отката.
Клиентская RU/EN приемка завершена владельцем 2026-10-22 в 12:47 МСК:
OpenGL, 1920 x 1200, Widescreen, Windowed Mode. Два снимка подтверждают
полные заголовки и текст `/rules`, +15 HP до 100 и ограничения наград.
Остальные пункты чеклиста приняты по сообщению владельца. Технический
и клиентский gates v2.93 закрыты. Дополнительные снимки основного меню оружия
вошли в приемку v2.89, впоследствии дополненную меню пистолета и подтверждением
чеклиста. Приемка v2.89 также закрыта. Игра вдвоем, боты и 24-часовая
активность остаются отложенными.
См. [границу и доказательства](v2.93-gameplay-rules.md).

## Shared network recovery - 2026-10-28

PR #404 fixes dynamic address collisions between co-located services and the
statically addressed API. Required PR CI and focused address checks passed.
The R3 target recovery restored the previous API/Prometheus, preserved images
and durable mounts, and passed four read-only samples over 244 seconds plus
controlled receiver/Web restarts. No gameplay or new application rollout was
performed. See [recovery evidence](shared-network-recovery-2026-10.md).

## v2.94 - Public status freshness

Completed: per-server freshness in the public fleet summary. Product PR #403,
required and post-merge CI, signed candidate publication and stable promotion
passed. API-only production acceptance passed three read-only samples over
196 seconds with RU/EN public status and preserved dependencies. All three
stable image references reuse candidate digests without rebuilding. No schema
or gameplay change; no interactive identity or long-term SLO claim. See
[evidence](v2.94-status-freshness.md) and [release notes](release-notes-v2.94.md).

## v2.95 - Local game-event agent diagnostics

Repository implementation accepted through PR #407, merge `eb48ffa`: passive
status, observed time, oldest waiting age and independent
import/delivery cycle evidence. Status preserves schema-1 aggregate fields and
does not initialize or migrate the queue. Diagnostics do not control delivery,
retries or queue recovery. Local/CI verification and the separate hash-bound
agent-upgrade gate are recorded in [scope and evidence](v2.95-agent-health.md).
The R3 follow-up was accepted through PR #409/#410. Full local Quality Gate,
77 focused agent tests, isolated upgrade/rollback and backup/activation checks,
required CI and scoped InspectCode passed. The separately published
[agent v2.95.0](https://github.com/tov-vl/gold-src-ops/releases/tag/game-event-agent-v2.95.0)
was installed and independently accepted on 2026-10-29: idle import/delivery
cycles advanced, queue/source continuity and passive-read bytes were preserved,
and A2S plus persistent/backup guards passed. Only the agent was restarted;
the game process, credentials, addons and control-plane runtimes were preserved.
Stable publication reused the accepted candidate ZIP without rebuilding.
See [the upgrade workflow](game-event-agent-upgrade.md) and
[evidence](v2.95-agent-health.md). No real event traffic, client rendering or
24-hour activity claim is made; no such wait is needed for this diagnostic slice.

## v2.96 - Passive agent monitoring

Completed: connect the installed v2.95 agent diagnostics to private telemetry
through one fixed `agent-status` SSH command and a once-per-minute host observer.
The new Grafana dashboard shows queue/spool aggregates, waiting age, process and
loop states, with explicit freshness gating. No queue mutation, event generation,
worker/game restart, new key or public endpoint is part of this R3 slice.
PR #412, required and post-merge CI, immutable publication and R3 production
acceptance passed. Explicit permission for the existing key's new read capability
was granted before installation. Two advancing telemetry observations, actual
Prometheus/Grafana facts, queue continuity, existing process/container/dashboard
preservation and A2S/guards passed. Stable publication reused the accepted candidate
bytes without rebuilding; the prior dispatcher and rollback boundary are retained.
See [scope and evidence](v2.96-agent-monitoring.md) and
[release notes](release-notes-v2.96.md). No second player or 24-hour wait is needed.

## v2.97 - Agent warning policy

Completed: five Prometheus warnings for lost/invalid observations, worker state,
delayed pending/in-flight and dead-letter/spool problems, with a five-minute hold
and natural recovery. An independent Grafana alerts dashboard preserves v2.96
diagnostics. R3 scope is config/rule reload and a new API-managed dashboard;
existing game/agent/observer, SSH permissions, data and container images remain.
PR #414, full required/main CI, signed immutable publication and independent R3
acceptance passed. Production holds remain 300 seconds; policy evaluation and
current panels passed, with old rules/dashboards, mounted-config inode and runtime
identities preserved. Stable reused candidate bytes without rebuilding; exact
rollback inputs are retained and rollback was not needed.
No personal notification delivery is added. See
[scope and evidence](v2.97-agent-alerts.md) and [release notes](release-notes-v2.97.md).

## v2.98 - Owner notification delivery

Completed on 2026-10-29: a private Alertmanager routes the five existing agent
warnings to the owner's existing Grafana Cloud IRM/email, with sanitized payloads,
grouping, retry/deduplication and source resolution. One canary produced an
owner-confirmed email and one resolved IRM group. Product PR #416 and correction
PR #417 passed full required/post-merge CI. Corrected rc.2 was independently
accepted and promoted to signed stable without rebuilding; global latest stays
v2.94.0. The old nine containers, rules, dashboards, observer, disabled workers
and game/agent/queue state were preserved. No separate recovery email or external
host-outage coverage is claimed. See [scope and acceptance](v2.98-owner-notifications.md)
and [release notes](release-notes-v2.98.md).

## v2.99 - Respawn and protection guide

Technically delivered on 2026-10-29: addon 0.38.0 extends private RU/EN `/rules` with the current automatic
respawn delay, protection duration and early-removal conditions. The view reads
live engine settings, handles disabled/unavailable values and preserves gameplay,
storage and existing rules. Dictionary and mandatory engine coverage are extended.
Product PR #419 and full required/post-merge CI passed. One guarded 0.37.0 ->
0.38.0 apply reached `accepted`; independent acceptance confirmed preserved
vaults, queue, agent, workflow, backup baseline invariants and control-plane.
Real-client RU/EN readability and rules-window interaction passed on 2026-10-31
against fresh isolated LAN fixtures using the exact accepted plugin/dictionary.
Ten frames were reviewed; both OK closes, alternate-alias reopening, cooldown
and returned movement were confirmed without manual window selection. Cleanup
passed. PvP behavior and human activity remain separate; no new production
runtime or renderer-verification claim is made by the client trials.
See [scope and gates](v2.99-respawn-rules.md) and
[release notes](release-notes-v2.99.md).

## v2.100 - Next-spawn loadout in the profile

Implemented locally on 2026-11-02: addon 0.39.0 adds the selected primary/pistol
pair and truthful saved/session-only status to private RU/EN `/profile`. The view
uses loaded memory only; storage formats, gameplay and existing profile behavior
are preserved. All ten fixtures compile; dictionary/package boundaries and the
21-scenario engine suite passed, including 162 language/pair/persistence cases,
zero profile storage access and fresh-process nVault confirmation. Maximum
complete profile output is 1177 of 1535 bytes. Product PR #457 merged after all
six required and post-merge checks passed; CI binaries/engine evidence and the immutable package
were independently verified. One guarded rollout on November 3 returned to
0.38.0 after the operator probe rejected a still-offline public projection before
RCON acceptance; the coordinator exited and missed the rollback hook. Separately
approved reconciliation retained original evidence, recorded rolled-back and
cleared only matching addon pending without a restart or install. Independent
checks confirmed the healthy predecessor and passing backup guards. The corrected
operator probe/coordinator passed nineteen offline/isolated cases, a fresh dry
run and predecessor callback. A distinct operation reached accepted on November 3;
independent checks confirmed exact 0.39.0, derived baseline, no pending, passing
guards and preserved agent/queue/control-plane. Public online status converged
separately. Technical delivery is accepted; the first consumed operation and its
evidence remain retained. Seven terminal client requests were archived with
exact raw results, image references and runner code preserved. After Steam became
available, reviewed 0.39.0 captures refreshed only the two profile baselines.
Tooling PR #464 and its full required/post-merge CI passed; one signed adoption
preserved eight other runner files and prior raw results. Separate fresh EN and
RU cases passed without manual window selection: ten reviewed native frames,
both OK closes, alternate-alias reopening, cooldown, returned controls and
independent cleanup. Raw result flags and historical evidence are retained;
separate review receipts record acceptance. Technical and bounded native client
gates are closed. Visual coverage is the fixed LAN/unavailable-results profile,
MP5 + USP at 1920x1200; other pairs and saved records retain separate engine
coverage. Renderer identity, PvP and 24-hour activity are outside this gate.
See [scope and gates](v2.100-profile-loadout.md) and
[release notes](release-notes-v2.100.md).

## v2.101 - Actual player-copy engine recovery

Target exercise accepted on 2026-11-03. The already verified manual Recover
readback passed two isolated engine process starts using the accepted 0.39.0
product source and pinned AMXX/ReAPI/runtime. Each checked 42 exact values and
timestamps plus statistics/ranks, preferences, HUD, streak and name loading.
Zero attempted product writes, failed assertions or AMXX errors were observed.
Synthetic positive and intentional mismatch controls passed their expected gates.
An initial local intent collision was reconciled before actual-data container
creation; a distinct execution completed. Private data stayed in memory/tmpfs.
Independent postflight confirmed unchanged source/Recover hashes, removal of
owned containers and preserved existing container identities. No production
restore, new capture/Archive/Recover, service/addon/access change or Steam launch
occurred. This closes this copy's engine gate without claiming full-host recovery,
crash-journal replay or production RPO/RTO. Publication is documentation only;
addon 0.39.0 remains accepted.
See [scope and evidence](v2.101-player-data-engine-recovery.md) and
[release notes](release-notes-v2.101.md).

## v2.102 - Player-backup owner notifications

Completed on 2026-11-03: route the five existing player-data backup
warnings through the accepted private IRM/email channel. Agent warnings, thresholds, grouping,
deduplication and privacy remain covered. Exact component/severity/name tuples
are checked in both Prometheus and Alertmanager. Existing historical warnings
are inspected before activation and preserved; no backup or game mutation is
included. PR #467, full required/main CI, signed candidate publication and one
claimed configuration reload passed. Separate acceptance preserved all ten
containers, file inodes, rule/dashboard definitions, worker flags and credential
metadata. The isolated canary's firing/resolved webhooks succeeded and it was
stopped. The owner confirmed the fresh firing email and the matching group's
Resolved state in IRM. Signed stable v2.102.0 reuses accepted candidate source,
ZIP and checksum without rebuilding; global latest remains application v2.94.0.
No separate recovery email or whole-monitoring-host outage coverage is claimed.
See [scope and gates](v2.102-backup-notifications.md) and
[release notes](release-notes-v2.102.md).

## v2.103 - Agent health publication recovery

Completed on 2026-11-04: unique sibling temporary files prevent old interrupted diagnostic
writes from blocking future health snapshots. Existing health/status schema,
freshness, queue and delivery contracts are preserved. Repeated agent upgrades
recognize the exact installed pending gate and retain unchanged reference bytes/
inodes; unknown or duplicated gates refuse preparation. The full local .NET
Quality Gate, scoped inspection, 12 Linux upgrade cases, full PR/main CI and
actual Linux package checks passed. Agent-only production acceptance preserved
the game and queue, confirmed advancing idle health and fresh monitoring. Signed
stable 2.103.0 reuses accepted candidate bytes. See
[scope and gates](v2.103-agent-health-publication.md) and
[release notes](release-notes-v2.103.md).

## v2.104 - Game-host storage monitoring

Implemented and accepted on 2026-11-04: passive available bytes/inodes for fixed
queue, spool, players and backup roles, a freshness-gated Grafana dashboard and four held warnings through
the existing owner channel. No paths/device names, automatic cleanup, queue or
gameplay mutation. Existing agent/backup contracts are preserved. Local failure,
threshold/recovery, telemetry and notification checks, exact-source PR/main CI,
signed candidate publication and independent production acceptance passed.
The owner approved the fixed SSH read capability. Signed stable
[v2.104.0](https://github.com/tov-vl/gold-src-ops/releases/tag/game-storage-monitor-v2.104.0)
reuses accepted bytes without rebuilding. A separate canary fired and resolved
in IRM; provider email sending was confirmed, inbox receipt was not. Live nVault
byte identity during the running-game window is not claimed. See
[scope and gates](v2.104-game-storage-monitor.md) and
[release notes](release-notes-v2.104.md).

## v2.105 - Game-host RAM and CPU monitoring

Implemented and accepted on 2026-11-04: passive host MemAvailable/total RAM, swap and bounded sampled CPU
work/steal through the existing SSH/private OTLP path. Independent memory/CPU
availability and freshness gates prevent stale facts appearing current. A new
private dashboard and three held warnings cover monitor availability, invalid
observations and low RAM; CPU/swap have no alert thresholds. No game/agent
restart, live stress, player-data or addon change. The owner approved the new
fixed read command. Sixteen focused cases,
six dashboard lifecycle cases, 23 policy scenarios, the complete private telemetry
stack and 106 notification routing combinations passed locally. PR #473 and full
PR/main CI passed. Independent target acceptance checked 22 ordinary samples,
nine dashboard queries, three healthy rules and preserved old runtime/data/
guards. The first operator-only canary failed before any POST; retained evidence
and a corrected separately claimed execution established firing/resolved and
provider email sending. Inbox receipt is not claimed. Signed
[stable v2.105.0](https://github.com/tov-vl/gold-src-ops/releases/tag/game-resource-monitor-v2.105.0)
reuses accepted candidate bytes. Application latest and addon remain unchanged;
the historical backup warning stays visible.
See [scope and gates](v2.105-game-resource-monitor.md) and
[release notes](release-notes-v2.105.md).

## v2.106 - Independent monitoring heartbeat

Accepted on 2026-11-05: one fixed Prometheus heartbeat through the existing
Alertmanager to external Grafana Cloud IRM, with a dedicated exact route,
one-minute repeats and a five-minute provider timeout. Preserved
the existing 17 warning tuples and owner channel; no direct cron pinger,
game/agent change, live outage or public port. Retained Alertmanager alerts
can extend detection after Prometheus loss; the local rehearsal covers expiry
and recovery. PR #475/full PR/main CI, signed candidate/stable exact-source
publication, approved provider/endpoint setup and independent R3 acceptance
passed. Only Alertmanager was recreated with its prior image/state; the other
nine containers, five dashboards, old rules/alerts and worker flags remained.
The isolated IRM test detected missing heartbeat, sent email and automatically
resolved on recovery. Delayed test disable created an extra test group/email,
manually cleaned up and excluded from recovery evidence. Test heartbeat is
disabled, histories retained, production heartbeat healthy. No inbox receipt
or separate recovery email is claimed. See
[scope and gates](v2.106-monitoring-watchdog.md) and
[release notes](release-notes-v2.106.md).

## v2.107 - Private game-host health overview

Accepted on 2026-11-05: one additive private Grafana overview reuses existing
metrics and warning policies, with independent freshness for agent, backup,
storage, RAM and sampled CPU. Latest copy/source and historical weekly attempt
stay separate. PR #477/full PR/main CI, 32 PromQL and six lifecycle scenarios,
159 existing policy cases, the real telemetry/Grafana stack, signed exact-source
candidate/stable packages and independent live acceptance passed. All ten
containers, six existing dashboards, rules, worker flags, latest capture and
historical backup warning were preserved. No restart, new permission, provider
setup or activity window. See [scope and evidence](v2.107-game-health-overview.md)
and [release notes](release-notes-v2.107.md).

## v2.108 - Process-bound client renderer evidence

Implementation and local client-policy/native compilation checks are complete;
PR #480 and all six required PR/main checks passed. After separately approved
local session recovery, the signed candidate was installed and one native EN
trial produced five reviewed frames with passing OK/alias/control checks.
Renderer identity stayed unconfirmed and diagnostic-log cleanup could not be
proved, so the overall trial failed. A distinct signed rollback restored the
exact prior nine-file runner; the worker is ready and the game is closed.
Raw evidence is retained without replay or manual log deletion. Correction
PR #481 and all six required PR/main checks passed. Its signed runner update
was accepted by exact hash readback; retained-log diagnostics now arrive through
the existing status channel without another local script. The log hash and old
result projection were independently preserved.
On 2026-11-06, PR #485 and all six required PR/main checks passed. The separately
approved R3 recovery archived the exact old log without changing the failed
result. Signed sequence 29 preserved seven files and passed nine-file readback.
One new EN `/profile` trial passed independent renderer and five-frame UI review,
both OK closes, alternate alias/cooldown, control return and full cleanup without
manual window selection. The engine reported Intel Iris Xe OpenGL; hardware
acceleration/performance are not attested. A later companion trial separately
accepted a real same-user Windows-session transition.
The bounded renderer gate is accepted. Production is unchanged.
On 2026-11-19, one isolated EN `/guns` run on 0.40.0 with two bots
passed gameplay and independent OpenGL review. The client-lab follow-up
reports four fixed renderer-log paths via SSH and accepts a completed
pre-launch rejection when no cleanup was required.
See [recovery scope and evidence](client-renderer-recovery.md).
See [scope and evidence](v2.108-client-renderer-evidence.md) and
[release notes](release-notes-v2.108.md).

## v2.109 - Renderer evidence in the campaign controller

Accepted on 2026-11-06: new campaigns require a source-result-bound renderer
receipt and bind it into the existing hash-bound visual review. One report separates UI,
renderer, Windows-session and cleanup evidence; legacy UI-only campaigns keep
their original receipt/digest and read-only inspection behavior. Existing
no-retry and source-pin guards remain. Controller preflight can recognize one
preserved terminal renderer failure after accepted archival through existing
read-only status/result evidence, without changing the queue. Product PR #488
and all six required PR/main checks passed. One new EN profile trial passed
five-frame UI/OK/alias/control, independently parsed OpenGL identity, matching
session and cleanup in the normal report. Initial unconfirmed collection was
reconciled by the same ID without replay. All nine runner hashes, prior results
and retained archive were preserved at that gate.
Subsequent approved maintenance archived two accepted terminal request records,
reducing queue occupancy from eight to six. All eight results, ten selected
images, remaining request hashes and failed evidence were preserved; sequence
advanced to 30 with unchanged runner bytes. One separately authorized RU profile
trial then passed the same five-frame UI/renderer/session/cleanup gate with one
dispatch and no replay. Both profile languages passed; prior results and EN
receipts were preserved. The subsequent remaining-case stage archived four
completed request records without changing their status, then passed RU/EN
ranks and topall with one dispatch each. Twenty new frames close the full
six-case MOTD matrix with 30 frames, independent OpenGL, matching session and
owned cleanup. All nine prior results, profile receipts, failed evidence/archive
and runner hashes were preserved. Sequence is 31 at revision 16; Steam hold is
restored and queue occupancy is seven with one free slot.
No runner installation, new permission, addon or production change.
See [scope](v2.109-campaign-renderer-evidence.md)
and [release notes](release-notes-v2.109.md).

## Autonomous client lab - same-user session mode

Prepared on 2026-11-05: an optional same-user interactive-session mode
and a one-time UAC policy bootstrap remove the need for repeated numeric session
rebinding after login. The bootstrap changes only the reviewed policy mode and
its existing updater hash pin; Worker/Diagnostics follow through the ordinary
signed-update path. The owner installed the policy on 2026-11-06. PR #483 and
all six required PR/main checks passed. One signed runner update was accepted
by independent nine-file hash readback and fresh current-session mode/status;
seven files, old request/results and retained logs were preserved. The separately
approved EN renderer gate passed under PR #485. A later real sign-out/in on
2026-11-06 automatically moved worker execution to the new session without
rewriting the legacy binding or changing any runner byte. One fresh EN profile
trial in that session passed five-frame UI/OK/alias/control and independent
renderer acceptance, full cleanup and retained-result/archive preservation.
The bounded session-transition gate is accepted. Windows/Steam login and an
unlocked desktop remain prerequisites. Production and addon are unchanged. See
[scope and evidence](client-session-policy.md).

## Autonomous client lab - repository tooling

Repository tooling implemented on 2026-10-31: move reusable Windows client runner/controller, signed-update
protocol and disposable LAN fixture tooling from operator-only prototypes into
`tools/client-lab`. Keep private profiles, credentials, licensed assets and raw
evidence outside Git. Add offline protocol, queue, cleanup, synthetic-frame and
native compilation checks plus a Windows CI job. The working laptop, access
rules, production services and addon 0.38.0 remain outside this implementation
stage. Product PR #422 passed required and post-merge CI. The separate R2
adoption completed on 2026-10-31: one local trust-engine migration, a signed
runner update, verified nine-file hashes and one bounded signed archive operation
with result/image preservation. Fresh EN/RU one-attempt trials passed with ten
reviewed native frames, independent alias/cooldown/movement markers and cleanup.
No manual window selection or new permissions were needed. Production and cloud
resources were unchanged; renderer, PvP and activity gates remain separate.
See [the client lab runbook](client-lab.md) and
[verification and adoption evidence](client-lab-readiness.md).

## Autonomous client lab - additional MOTD panels

Implemented and installed on 2026-10-31: fixed RU/EN five-frame interaction for `/ranks`, `/profile` and
`/topall`, preserving the existing rules scenario, owned-window guards and
signed update boundary. Disposable synthetic leaderboard data supports stable
visual profiles without real player data or identity impersonation. The LAN
profile scenario covers unavailable saved data and zero connection/map counters.
Product PR #424 passed required CI. Local suites, scoped InspectCode (zero
errors/warnings), six reviewed native baselines and nine installed hash checks
passed. The first autonomous request was cancelled with verified cleanup after
the owner reported Steam in use elsewhere; no interaction pass or automatic
retry is claimed. All six fresh autonomous acceptances are deferred until the
account is free. No new addon, production, cloud or access-rule change was made.
See [scope, verification and pending gate](client-panel-acceptance.md).

## Autonomous client lab - campaign controller

Repository implementation: one PowerShell 7 entry point for the six RU/EN panel
cases, persisted state, an explicit Steam hold, one-attempt dispatch, same-ID
reconciliation, cancellation, bounded cleanup and hash-bound visual review.
Offline effect-port checks cover failure and recovery paths without contacting
the target. Product PR #426 and full required/post-merge CI passed. Local checks
passed, including 96 new assertions and the complete Quality Gate. No runner
installation, permission, addon, production or cloud change is included.
The first real EN `ranks` scenario completed with five reviewed frames and
verified cleanup, but exposed a local generic-label validation bug. The
correction was accepted in PR #428 after 122 focused assertions, the full local
gates and full required/post-merge CI passed. The retained EN evidence passed
read-only inspection and independent review, without changing the old
campaign's source pins or `needs_reconciliation` phase. On 2026-11-01 (MSK), one
fresh RU `ranks` trial passed the corrected controller's complete live workflow,
five-frame review and cleanup checks. The normal hash-bound review reached
`accepted`, closing its first live end-to-end gate. Both ranks languages are
accepted. The four remaining RU/EN `profile` and `topall` cases subsequently
passed with one dispatch and five reviewed frames each on 2026-11-01 (MSK).
All six native scenarios and 30 interaction frames are accepted: readability,
both OK closes, alternate aliases, cooldown, movement and complete cleanup
passed, with zero AMXX errors. One signed maintenance package archived only two
owned accepted terminal requests to free queue capacity, preserving results,
images, other requests and all nine installed runner hashes. The campaign is
held and the game is closed. No game request was repeated and no source,
installed runner code, access, addon, production or cloud change was needed.
Renderer, production personal-data, PvP and activity claims remain separate.
See [operations](client-controller.md) and [readiness](client-controller-readiness.md).

## Autonomous client lab - weapon menus

Implemented; target acceptance held: fixed RU/EN `/guns` selection, repeated
selection, exit and post-respawn loadout acceptance on isolated fixtures with
addon 0.38.0.
Reviewed native menu profiles gate input; independent inventory and movement
markers distinguish menu selection from actual item delivery. The fixture uses
a controlled scene backdrop and one real death, without granting weapons.
Existing access, pinned runner dependencies, trust engine and production remain
outside the change. Product PR #432 passed required and post-merge CI and merged
at `06a12ab`. Capture-only adoption verified nine hashes and preservation of
three archived results/images. The sole RU baseline trial showed four identical
loading screens; it was not accepted or repeated. Cleanup and zero AMXX errors
were verified. EN and live input trials were not dispatched. One signed rollback
was rejected by gateway preflight. The later updater recovery below restored
signed updates; updater sequence 17 now retains the same capture-only runner
with weapons input disabled. Capture-readiness correction and new native trials
remain gates. See [scope and failed-trial evidence](client-guns-acceptance.md).

## Autonomous client lab - updater inbox recovery

Completed R3 recovery on 2026-11-01. Product PR #434 merged at `b84b2ec`;
required and post-merge CI passed. A local two-file migration preserved runner, policy,
task definitions and existing rights. The actual full 16-entry inbox was
observed, then all 16 successful packages moved into protected retention with
their public receipts and one-attempt IDs preserved. A new signed no-op update
installed once at updater sequence 17, with all nine runner hashes unchanged;
its package was retained too. Independent reads confirmed an empty inbox,
17 retained packages, six unchanged client requests, preserved prior evidence
and a fresh zero-game heartbeat. No game, addon, production or access change
occurred. Weapons baseline synchronization and fresh native trials remain held.
See [recovery boundary and gates](client-updater-recovery.md).

## Autonomous client lab - weapon capture readiness

Source and capture-only adoption completed on 2026-11-01; native baseline not accepted.
Product PR #436 merged at `d02844a` after six green required checks. A normal
signed update installed at sequence 18 without a local administrator installer.
Independent readback verified nine hashes, six preserved requests, prior evidence
and a fresh zero-game heartbeat. Weapons fixtures now
acknowledge connection and first spawn before the worker may trigger the finite
menu setup. Baseline collection uses the guarded desktop launcher, rejects
duplicate/loading frames and retains readiness evidence separately. Both owned
CFGs have exact-content cleanup. Live evidence requires ordered independent
readiness markers; eight reviewed menu profiles still gate weapons acceptance.
The trust engine, four pinned dependencies, permissions and production remain
outside this slice. Offline policy and synthetic-frame checks passed.
After Steam became available, one fresh RU trial confirmed connection/spawn,
the bootstrap snapshot and owned-window readiness, but produced no menu frames.
Execution of the second CFG is unproved. Independent game/both-CFG/fixture/
network/relay cleanup and a fresh zero-game heartbeat passed with zero AMXX
errors. No retry or EN run occurred; sequence 18 and prior evidence were
preserved. The next gate is menu setup delivery review, not Steam availability.
See [trial evidence and claim limits](client-guns-acceptance.md#first-handshake-trial---readiness-confirmed-baseline-not-accepted).

## Autonomous client lab - fixed native menu setup

Source and capture-only adoption completed on 2026-11-01. Product PR #439 merged
at `844a87a` after six green required checks. One normal signed update installed
at sequence 19/revision 16 without a local administrator installer. Independent
readback verified nine hashes, four unchanged pins, seven preserved requests,
prior evidence and a fresh zero-game heartbeat. The runner replaces the
server-triggered second CFG with fixed owned-window settings/language actions
and an independent fixture acknowledgement of the exact selection sequence
and effective language. Native F5 screenshots drive four-frame baseline capture;
the eight reviewed RU/EN menu profiles remain mandatory before live acceptance.
The existing trust, pinned dependencies, permissions, addon and production stay
unchanged. After the owner reported Steam available, one fresh RU trial on
2026-11-02 confirmed settings, the selection sequence and effective RU language
through the fixture acknowledgement. The native setup snapshot did not appear;
the readiness gate stopped with no menu frames. The fixture also emitted a
malformed numeric `valid` field; offline review found the then-current substring
check also matches that value's prefix. Producer normalization and exact reader
validation are required before later acceptance. This trial was rejected on
missing snapshots and frames.
Game/CFG/fixture/network/relay cleanup and a fresh zero-game heartbeat passed,
with zero AMXX error files. Nine runner hashes and seven prior requests were
preserved; eight terminal records now remain. No retry, EN run or baseline
approval occurred. The next gate is offline snapshot/diagnostic review;
end-to-end readiness and menu acceptance remain unproved.
See [correction boundary](client-guns-acceptance.md#fixed-native-setup-correction).

## Autonomous client lab - setup callback compatibility

Source and capture-only adoption completed on 2026-11-02. Product PR #443 merged
at `d6537d2` after six green required checks. One normal signed update installed
at sequence 20/revision 16. Independent readback verified nine hashes, eight
unchanged dependencies, eight preserved requests, prior results/image/receipt,
empty inbox with 20 retained packages and a fresh zero-game heartbeat.
The callback name no longer contains the fragment reported as filtered in
upstream notes. This addressed a concrete compatibility concern; native delivery
was not yet proved before the subsequent trial below. Missing setup snapshots
retain an explicit failure code and stop before menu input. Fixture integer
flags and complete ordered reader checks replace permissive substring matching.
Actual BMP receiver tests cover RU/EN and failure paths without native calls.
Readiness/profile identities advance; old evidence cannot be reused as corrected
acceptance. Only one target script changes. No native trial, queue archival,
permission, trust-engine, addon or production change was included in that delivery.
Subsequently, one signed no-code-change package at sequence 21 archived eight
terminal records, preserving result hashes, prior evidence, code and claims.
One fresh RU trial confirmed callback delivery and three normalized `valid=1`
markers. A readable primary-menu frame was collected, but the fixture's black
backdrop was absent; the unchanged visual guard rejected the frame before a
weapon selection. Cleanup, zero AMXX error files, archived-result preservation
and a fresh zero-game heartbeat passed. No retry, EN or baseline approval ran.
The subsequent offline review replaced the unreachable ShowMenu hook with a
read-only active-resource observer in fixture helper 1.6.0. Its 45 actual-Pawn
assertions passed in a network-isolated server without a client. New records
separate menu recognition from ScreenFade send; the visual guard is unchanged.
One subsequent RU baseline capture completed at 14:14:19 MSK on 2026-11-02.
All four actual native menu frames were collected and visually reviewed with
the expected MP5/USP/AK-47/Desert Eagle selection marks and opaque black backdrop.
The unchanged structure guard passed; four distinct body profiles, three
unchanged-inventory selections, zero AMXX errors and independent cleanup passed.
No manual window activation, runner update, retry or EN attempt was needed.
One fresh EN capture subsequently completed at 14:34:18 MSK on 2026-11-02,
also without manual activation. All four EN frames were visually reviewed;
native structure, producer/inventory records and independent cleanup passed.
The retained RU evidence was verified and reused without another RU launch.
`New-GunsBaselines.ps1 -ImagesReviewed` created the private reviewed set with
eight distinct native RU/EN profiles. One normal signed update subsequently
installed them at sequence 22/protocol 2/revision 16 at 15:16:03 MSK. Only embedded
profile data changed; eight other files/four pins stayed byte-identical.
Independent receipt/hash, fixed guns capability, prior receipt, three results,
nine native-image readbacks, retention and fresh zero-game heartbeat checks passed.
No installer, permissions, archival or game trial was needed during adoption.
One subsequent RU interaction case completed at 15:51:30 MSK on 2026-11-02.
All nine native frames were reviewed and hash/size/image-gate verified; menu
exit/reopen, five unchanged-inventory selections and four movement markers passed.
The independent post-respawn check returned `selected_loadout=0`, so campaign
acceptance was refused. Individual weapon/clip/reserve values were not retained;
the precise failed predicate remains unknown. Cleanup, nine unchanged runner
hashes, prior terminal identities and a later ready zero-game heartbeat passed.
Four terminal records remain; the campaign is held without retry or EN launch.
Fixture helper 1.6.1 adds one bounded eight-field presence/clip/reserve report
without changing the strict predicate, observation timing or gameplay. Its
reproducible binary is pinned at build, preparation and runtime boundaries;
predecessor/test helpers are rejected. The isolated observer harness passed 256
Pawn assertions, including all eight single-term mismatches, and seven offline
fixture-policy tests passed. No native client or second-laptop update ran.
One fresh diagnostic RU trial completed at 17:02:30 MSK on 2026-11-02.
All nine native frames, five unchanged-inventory selections and four movement
markers passed. The report isolated `de_clip=0` versus 7 as the only mismatch;
both selected weapons and all other observed values matched. Strict acceptance
remains refused. An AMXX cache/direct weapon-entity read difference is a source-
supported hypothesis, not yet a proved runtime cause or product defect.
Cleanup, unchanged runner hashes, four prior terminal identities and a fresh
zero-game heartbeat passed. Five terminal records remain, with no retry or EN.
One subsequent network-isolated HLDS comparison passed 25 assertions: real AMXX
calls returned success with cached 0/0 for both weapons while ReAPI and weapon
entities reported AK-47 30/90 and Desert Eagle 7/35. Two adjacent read-only
snapshots preserved all observed state; cleanup passed. This proves the cached
reader's limitation in the synthetic setup, not the earlier native client's
actual magazine or a product defect. No client/Steam/target operation occurred.
Fixture helper 1.6.2 now uses direct ReAPI clip/reserve reads for the strict
post-respawn check and retains AMXX cache values in a separate fixed diagnostic.
The strict predicate remains byte-identical. Both compiled ordinary helpers
match the new digest at build, preparation and runtime boundaries; predecessor
and test helpers are rejected. The isolated harness passed 340 substituted-state
assertions plus 42 real-entity assertions: a full inactive pistol with zero
cached clip passes, an actual empty magazine fails, and observation preserves
inventory/ammo. No product plugin was loaded in that synthetic control.
Seven offline fixture-policy tests and the full Windows client-lab policy suite
passed, including target and modern native compilation. No native trial, target update, permission,
addon or production change was included. Next: one separately identified RU
case using helper 1.6.2; EN follows RU acceptance. Prior failed cases remain
unchanged. Full weapons and renderer verification remain unproved. See the
[RU interaction result](client-guns-acceptance.md#first-ru-interaction-trial-after-profile-adoption).
See the [diagnostic result](client-guns-acceptance.md#ru-diagnostic-interaction-result).
See the [isolated ammo comparison](client-guns-acceptance.md#isolated-cached-versus-entity-ammo-comparison).
See the [entity observer correction](client-guns-acceptance.md#authoritative-post-respawn-ammo-observer).
See [callback correction](client-guns-acceptance.md#setup-callback-compatibility-correction).

One fresh RU interaction case with accepted helper 1.6.2 completed at 18:44:29
MSK on 2026-11-02 without manual window activation. All nine native frames were
visually reviewed and independently hash/size/image-gate verified. Five
unchanged-inventory selections, four movement markers and one real death/respawn
passed. Direct ammo reads reported AK-47 30/90 and Desert Eagle 7/35; the AMXX
cache still reported Desert Eagle 0/35. The unchanged strict loadout result was
positive. A separate hash-bound review receipt accepted this RU case, preserving
the raw worker result and all previous failed cases.
Independent cleanup, zero AMXX errors, a fresh zero-game heartbeat, nine unchanged
runner hashes and five preserved terminal identities passed. Six terminal
requests remain; no update, archival, permission or production change ran.
The campaign is held and EN remains prepared only. Next: one fresh EN case with
the same reviewed helper/runner, then separate review. Full two-language weapons
and renderer acceptance remain open. See the
[accepted RU result](client-guns-acceptance.md#ru-entity-ammo-interaction-acceptance).

The separately prepared EN interaction case completed at 19:05:35 MSK on
2026-11-02 without manual activation. All nine EN frames, five unchanged-
inventory selections, four movement markers, real death/respawn and strict
AK-47 30/90 plus Desert Eagle 7/35 passed. The cache still reported Desert Eagle
0/35, retained separately. Independent cleanup, zero AMXX errors, a fresh
zero-game heartbeat, nine unchanged runner hashes and six preserved prior
terminal identities passed. Accepted RU evidence and its receipt stayed
byte-identical. No retry, update, archival, permission or production change ran.
Separate hash-bound receipts now accept both language cases: the fixed RU/EN
weapon-menu, controls and next-spawn loadout scope is closed with 18 reviewed
native frames. Raw results retain their original flags/hashes and previous
failed cases remain unaccepted. The campaign is held with seven terminal
requests. Renderer identity, arbitrary-scene readability, real-identity
persistence, PvP and activity checks remain separate. See the
[EN result and matrix closure](client-guns-acceptance.md#en-interaction-and-fixed-matrix-closure).

## Separate recovery - uncertain weekly player backup

Target acceptance completed on 2026-11-03 after the owner's separate R3 decision
and [product PR #459](https://github.com/tov-vl/gold-src-ops/pull/459).
`closed-uncertain` closed one reviewed old started claim after a later restart
without claiming no capture or backup success. Exact original bytes and copy
age remain intact; old-slot replay was independently rejected as a new capture.
Readers preceded the writer, two ordinary monitor samples advanced, and
Grafana loaded the new mapping. Game/agent identities, accepted baseline and
all ten control-plane containers were preserved without restarts.

The failed-service and stale-copy warnings remain visible. A fresh manual copy
with Archive/Recover verification and registration is the next separate gate;
the addon remains held. Local evidence is 74 Linux tests (also repeated for the
exact target variant), 24 backup-rule cases and the complete pinned telemetry
rehearsal. Product required CI passed; main/evidence CI are separate closure
checks. This recovery does not change client-acceptance scope. See the
[recovery record](player-backup-uncertain-recovery.md).

## Manual player-backup freshness refresh

Target acceptance completed on 2026-11-03: one closed capture on an empty
server, one encrypted Archive, one separate Recover of the same snapshot and
one manual-copy registration passed. Game stop/start/postflight took 24.237
seconds; the agent and all ten control-plane containers retained their
identities. Weekly last-success and uncertain-slot evidence stayed unchanged.

Ordinary monitoring now reports a fresh manual copy; the stale-copy warning
resolved. The historical failed-weekly-service warning remains visible. Five
focused orchestration tests passed. This proves closed capture and off-host
byte/readback integrity; a real isolated AMXX recovery was left as a separate gate.
The copy was captured while addon 0.38.0 was installed; the later 0.39.0 rollout
was accepted separately in v2.100. This copy's separate engine gate subsequently
passed in [v2.101](v2.101-player-data-engine-recovery.md).
See the [manual-copy acceptance](player-backup-manual-refresh.md).

## Weekly backup service-state reconciliation

Accepted on 2026-11-05 after a separate owner decision: fresh read-only checks
confirmed the old closed-uncertain slot, no pending, a fresh verified manual
copy and the existing timer. One fixed reset-failed cleared only the retained
backup-service failure. Independent acceptance preserved all 21 JSON records,
capture time, timer, game/agent identities, ten containers, seven dashboards,
rules and worker flags. The ordinary monitor reported service_failed=0 while
retaining last_attempt_status=9; the warning disappeared from Prometheus and
the existing IRM group automatically resolved on the source at 14:47:23 MSK.
No backup launch, restart, old-slot replay, new copy or manual alert resolution.
The next weekly activation remains November 8 at 04:00 MSK; its successful
capture is a separate gate. See the
[scope and evidence](player-backup-service-reconciliation.md).

## Weekly player-backup acceptance - November 8

Accepted on 2026-11-08: the ordinary weekly cycle completed in 58.896 seconds
with verified capture and encrypted Archive/readback registration. Both retained
bundle manifests and hashes matched across the hosts; ordinary monitoring and
the existing Grafana backup views agreed with the fresh weekly source. No backup
alert was active during observation. Historical ledger records, including the
November 1 closed-uncertain slot, remained intact.

A separate isolated engine exercise used the retained verified readback without
a new capture, Archive or remote Recover. Two engine starts each checked all
43 values/timestamps and product loading or derived state: six statistics,
12 preferences, one HUD, five streak and 19 name records. Synthetic valid and
deliberately mismatched controls passed their respective acceptance/rejection
gates. Actual-copy starts reported zero failed assertions, attempted product
writes or engine/AMXX errors. Accepted addon 0.39.0 fixture bytes were reused.

Independent postflight preserved source and Archive-operation hashes, all
23 backup ledger records and game/agent process identities. Owned containers
were removed and pre-existing container identities preserved. Original Archive
metadata retains engineAcceptance=pending; the separate acceptance is bound to
this exact copy. No production restore, Steam, permission change or RPO/RTO
claim. See the [evidence and limits](player-backup-weekly-20261108.md).

## v2.110 - Operator game-host health

Accepted on 2026-11-06: a private read-only Operator page brings five
timestamped agent/queue, backup, storage, RAM/swap and sampled-CPU cards into
the main Web application. It reuses existing Prometheus warning rules and
fixed Grafana detail links, retaining unknown/stale observations and bounded
sanitized measurements behind the server-side BFF token boundary.

Product PR #493 and verification fix #494 passed required CI. RC1 is retained
with its failed pre-existing responsive-test race and skipped publication;
the deterministic slow-CSS correction and all 63 browser cases passed in RC2.
Complete RC2 and stable workflows passed. Only API and Web were recreated;
independent runtime and authenticated page acceptance passed without another
installation after reconciling a mount-list ordering diagnostic. All other
13 captured containers, game/agent, backup journal, warning policy and database
were preserved. Stable `v2.110.0` uses the accepted digests without rebuilding.
Live fault injection and an availability/SLO claim remain outside this scope.

See [scope and evidence](v2.110-operator-game-host-health.md),
[release notes](release-notes-v2.110.md) and
[stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.110.0).

## v2.111 - Active Operator game-host warnings

Accepted on 2026-11-07: the existing private game-host page now lists the 17
existing warning rules when Pending or Firing, with fixed descriptions and
Grafana destinations. A complete fresh inactive set is explicitly empty;
invalid, incomplete or stale evaluations remain unavailable/stale. Warning
availability is independent of the existing five cards and measurements.

Product PR #496, post-merge CI and all 12 RC1 jobs passed. Complete local .NET
tests and focused protocol/freshness/mixed-version, authorization and static
responsive browser checks passed. Only API and Web were recreated; independent
runtime and existing Operator-session acceptance passed, preserving all other
13 captured containers and the remaining deployment model. No game/agent,
database, warning rule, permission or notification change was made.

Stable `v2.111.0` passed all 12 promotion jobs and independent same-digest
verification without rebuilding. The GitHub Release is published. Live faults,
a game-client run and an availability/SLO observation window are outside this
claim.

See [scope and evidence](v2.111-operator-health-warnings.md),
[release notes](release-notes-v2.111.md) and
[stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.111.0).

## v2.112 - First checks for Operator warnings

Accepted on 2026-11-07: each of the 17 existing game-host warnings has static
first checks, evidence-preservation notes and a fixed guide link. Unknown and
Stale have separate advice, and the general guide remains available with a
fresh empty list. The page performs no recovery action.

Product PR #498 and post-merge CI passed. The local full gate, final focused
Web/Chromium checks, reviewed InspectCode and an independent 17-rule/19-section
check passed. RC1 and stable each passed all 12 jobs; independent registry and
job-log verification confirmed identical accepted digests without rebuilding.

Only Web was recreated. Independent runtime and existing Operator-session
acceptance passed, preserving all 14 other captured containers, including API,
mounts, static addresses and the remaining deployment model. The general link
opened all 19 published guide sections; return navigation and Refresh passed. Active
and unavailable advice is fixture coverage, not live fault injection. No
game/agent, database, rule, permission or notification change occurred.

See the [triage guide](game-host-warning-triage.md),
[scope and evidence](v2.112-operator-warning-guidance.md),
[release notes](release-notes-v2.112.md) and
[stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.112.0).

## v2.113 - Downloadable Operator health report

Accepted and released: an authenticated text attachment fetches a fresh bounded health
snapshot through the existing BFF client. It reports generation/evaluation times,
observation ages, five cards, measurements and existing warning guidance, keeping
Unknown/Stale explicit and raw provider text excluded. It requires no JavaScript
or server-side report storage. Web-only R1 delivery and v2.112 Web rollback;
no API/contracts, database, game/agent, permission or notification change.

See [scope and acceptance](v2.113-operator-health-report.md) and
[release notes](release-notes-v2.113.md).

## v2.114 - Operational credential expiry metadata

Accepted and released on 2026-11-08: the Operator-only date register shows four
fixed purposes, recorded UTC expiry/check dates and exact deadline/7/30-day
warnings. Missing or unverified metadata remains Unknown. The server-side BFF
retains bearer tokens; there is no rotation or notification control.

Product PR #504, post-merge CI and all 12 candidate jobs passed. Independent
artifact/runtime and actual Operator-page checks passed. Only API/Web were
recreated, preserving all 13 other captured containers. Stable passed all 12
promotion jobs and independent same-digest verification without rebuilding;
the GitHub Release is published. The pre-apply model check was corrected for
the existing shared dormant migration image reference; no migration ran.

Two Grafana date pairs were verified; B2 metadata remains Unknown because its
provider metadata could not be checked. InspectCode completed with a documented
compiler-proven false unused-import warning and reviewed existing-style notes.
Live expiry, failed credentials, provider validity and notification delivery
are outside this release claim.

See [scope and evidence](v2.114-credential-expiry.md),
[release notes](release-notes-v2.114.md) and
[stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.114.0).

## v2.115 - Minute-precision credential expiry

Accepted and released on 2026-11-08: the existing Operator register distinguishes
provider evidence known only to a UTC minute from an exact-second expiry.
Minute records carry no invented seconds and use a visibly explained conservative
warning boundary. Invalid or ambiguous metadata remains Unknown; exact-second
Grafana records stay compatible. Actual B2 verification timestamps are preserved.

Product PR #506, post-merge CI and all 12 candidate jobs passed. Local full and
focused/browser checks, reviewed InspectCode, independent publication/runtime
and actual Operator navigation/Refresh acceptance passed. Only API/Web were
recreated, preserving all 13 other captured containers. All 12 stable checks
and independent verification confirmed the same three digests without rebuild.

No database, game/agent, provider key/permission, GitHub secret, scheduler, rule
or notification change occurred. B2 rotation remains a separate pending operation;
recorded metadata does not establish live credential validity.

See [scope and evidence](v2.115-minute-credential-expiry.md),
[release notes](release-notes-v2.115.md) and
[stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.115.0).
