# Architecture Decisions

This document captures the durable reasoning behind the v1 architecture and its
intended evolution.

## Decision 1: Focus On GoldSrc First

Decision:

Start with GoldSrc / CS 1.6 servers instead of building a generic game-server monitoring platform from day one.

Reasoning:

- The developer has real domain experience with CS 1.6 servers and AMXX plugins.
- GoldSrc gives the project a clear and bounded first integration.
- A finished narrow system is stronger for a portfolio than a broad but shallow platform.
- Other game engines can be added later through adapters.

Implementation implication:

Introduce interfaces where useful, but do not over-generalize early.

Example future shape:

```csharp
public interface IGameServerQueryClient
{
    Task<GameServerInfo> QueryInfoAsync(GameServerEndpoint endpoint, CancellationToken cancellationToken);
}

public sealed class GoldSrcServerQueryClient : IGameServerQueryClient
{
}
```

## Decision 2: Use Modular Monolith For v1

Decision:

Use a modular monolith, not microservices, for the first production-like version.

Reasoning:

- One developer.
- One repository.
- One deployment lifecycle.
- One main bounded context.
- No proven need for independent scaling yet.
- No need to introduce distributed failure modes before the core product works.

This is the preferred interview explanation:

> I started with a modular monolith because the system had one bounded context and one deployment lifecycle at MVP stage. I kept module boundaries clear so collector or notification workflows can be extracted later if operational pressure appears.

Recommended solution shape:

```text
src/
  GoldSrcOps.Api
  GoldSrcOps.Contracts
  GoldSrcOps.Application
  GoldSrcOps.Domain
  GoldSrcOps.Infrastructure

tests/
  GoldSrcOps.UnitTests
  GoldSrcOps.IntegrationTests
  GoldSrcOps.ArchitectureTests
```

Recommended module areas:

- Servers.
- Monitoring.
- Commands.
- Incidents.
- Dashboard.
- Alerts.

## Decision 3: No Kafka, RabbitMQ, Or Event Store In v1

Decision:

Do not add a message broker at the start.

Reasoning:

- v1 can run with in-process background workers.
- Polling and incident detection do not require distributed messaging yet.
- A broker would add infrastructure and failure modes before they solve a real problem.

Preferred evolution:

- v1: direct in-process handling.
- v2: outbox table plus local outbox processor.
- v3: optional RabbitMQ if a processor is moved into a separate service.

RabbitMQ:

Reasonable later if notification delivery, command execution, or collectors become separate services.

Kafka:

Not recommended for this project stage. It is better suited to high-throughput event streams and replay-heavy analytics.

Event Store:

Not recommended. Event sourcing does not appear to be the natural source-of-truth model for this operational system.

## Decision 4: Do Not Use Orleans In v1

Decision:

Do not use Orleans in the first version.

Reasoning:

- Orleans could model each server as a grain, but it adds runtime and storage complexity.
- The project should first prove the backend domain and protocol integration.
- Orleans may distract from the portfolio story unless the project intentionally becomes an actor-model experiment.

When Orleans could be reconsidered:

- Thousands of stateful server entities.
- Complex per-server orchestration.
- High concurrency for commands against the same server.
- Strong need for serialized processing per entity.
- A deliberate goal to demonstrate actor-model architecture.

## Decision 5: Add Outbox Before Extracting Services

Decision:

If side effects become more complex, add an outbox before introducing separate services.

Target v2 flow:

```text
MonitoringHandler
  -> updates ServerCurrentState
  -> creates AvailabilityIncident
  -> appends ServerBecameUnavailable to outbox_messages

OutboxProcessor
  -> reads event
  -> invokes alert handler
  -> marks message processed
```

Reasoning:

- Improves reliability without requiring distributed infrastructure.
- Makes retries and side effects explicit.
- Creates a clean path to RabbitMQ later.

Decision 13 and `docs/v2-alert-outbox.md` refine this target into the accepted
first v2 design.

## Decision 6: First Service Extraction Candidates

If the project reaches v3, consider extracting:

- Collector Service: polls game servers and writes/publishes snapshots.
- Notification Service: handles Telegram/Discord/email delivery, retries, and deduplication.

Do not extract the core API first unless there is a clear reason.

## Decision 7: First Technical Risk Is A2S, Not CRUD

Decision:

Implement A2S spike before creating the full backend skeleton.

Reasoning:

- The riskiest part is UDP protocol behavior, timeouts, challenge responses, and binary parsing.
- CRUD and PostgreSQL are predictable.
- The spike proves the project is grounded in a real working protocol.

Current result:

The repository already contains the A2S spike under `src/GoldSrcOps.A2SSpike`.

## Decision 8: Store Credential References, Not RCON Passwords

Decision:

Persist RCON credentials as canonical `rcon-secret://<alias>` references instead of storing raw passwords or caller-selected configuration paths.

Reasoning:

- The API and read models should never echo secret values.
- Allowing arbitrary `env://` or `config://` paths would let an API caller select unrelated application secrets and send them to a configured RCON endpoint.
- A dedicated `RconSecrets:<alias>` namespace limits resolution to secrets owned by the RCON integration.
- Local development can populate that namespace through Secret Manager or environment variables.
- Production can later resolve the same aliases through a stronger secret store.
- Command execution should be auditable without mixing command history and credential material.

Implementation implication:

- The credential API accepts a validated `secretAlias`, not a secret value or configuration key.
- `ServerCredential.SecretReference` stores a canonical `rcon-secret://<alias>` value.
- Aliases use a constrained ASCII format that cannot contain configuration-section separators.
- Credential response contracts expose metadata only: id, server id, kind,
  configured flag, revision, and timestamps.
- Binding or rotation requires exact server and credential revisions, paused
  monitoring, and no `Pending` or `Running` command. Concurrent or stale writes
  fail closed instead of replacing a credential reference implicitly.
- `CommandExecution` records are created as `Pending` and dispatched through `IRconCommandExecutor`.
- `GoldSrcRconCommandExecutor` resolves credentials inside Infrastructure and calls the GoldSrc RCON client over UDP.
- `ConfigurationSecretReferenceResolver` reads only `RconSecrets:<alias>`; legacy `env://`, `config://`, and `dev-secrets://` references are unsupported and must be replaced.
- Missing, unsupported, timed-out, authentication-failed, and protocol-failed dispatch paths return stable failure messages without leaking raw credential values to contracts, logs, metrics, or command history.

## Decision 9: Validate External JWT Access Tokens

Decision:

Run GoldSrcOps as an OAuth 2.0 / OpenID Connect resource server. Validate JWT
bearer access tokens issued by an external identity provider, authorize requests
through `Reader` and `Operator` policies, and use `dotnet user-jwts` only for
local development.

Reasoning:

- GoldSrcOps is a control plane that can change server configuration and send
  RCON commands, so network reachability alone is not an adequate trust boundary.
- OAuth 2.0 / OpenID Connect access tokens provide standard issuer, audience,
  signature, and expiration validation semantics and can carry application roles
  without adding user or token management to this service.
- GoldSrcOps should validate tokens, not issue production tokens or accept a
  bespoke username/password exchange.
- A custom API-key handler would introduce application-specific authentication,
  long-lived shared credentials, and weaker per-operator audit identity without
  solving a requirement unique to this project.
- `dotnet user-jwts` provides isolated local tokens without weakening the
  production authentication path.

Implementation implication:

- Add ASP.NET Core JWT bearer authentication and validate issuer, audience,
  signature, and lifetime in every non-test environment.
- Require a stable `sub` claim and use it as `CommandExecution.RequestedBy`.
- Remove `RequestedBy` from command request contracts while retaining it in
  responses and persistence; no database migration is required.
- Define `Reader` to accept `Reader` or `Operator` application roles and define
  `Operator` to accept only the `Operator` role.
- Use `Operator` as the fallback policy, apply `Reader` explicitly to reads and
  metrics, and allow anonymous access only to bounded liveness/readiness probes.
- Return `401` for failed authentication and `403` for an authenticated principal
  that does not satisfy the endpoint policy.
- Keep authentication replacement strictly inside the integration-test host;
  do not add a production runtime bypass.
- Follow the endpoint matrix and verification requirements in `docs/security.md`.

Implementation status:

Implemented. JWT bearer validation, endpoint policies, subject-derived command
audit identity, and integration-test authentication overrides are in place.

## Decision 10: Keep The Polling Worker Singleton In v1

Decision:

Run exactly one active `GoldSrcPollingBackgroundService` instance in a v1
deployment. Additional API instances must set `Polling:Enabled` to `false`.

Reasoning:

- Polling currently selects due servers from persisted current state without a
  distributed claim or lease.
- Multiple active pollers could query the same server concurrently and produce
  duplicate snapshots or competing incident transitions.
- Horizontal worker scaling is not a v1 requirement, and a singleton poller is
  the simplest deployment model that preserves current semantics.
- The command dispatcher has a separate PostgreSQL claim protocol and remains
  safe to run with multiple workers or API instances.

Implementation implication:

- Enable polling on exactly one process through `Polling:Enabled=true`.
- Disable polling on HTTP-only replicas through `Polling__Enabled=false`.
- Do not infer multi-replica polling safety from the command dispatcher's
  PostgreSQL serialization.
- Before scaling polling horizontally, add an expiring PostgreSQL claim or
  lease with conditional completion. Do not hold a database transaction open
  while waiting for an A2S UDP response.

Implementation status:

Documented as a v1 deployment constraint. Distributed polling claims are
deferred until horizontal polling becomes a real requirement.

## Decision 11: Delete Expired Snapshots In One Bounded Batch Per Pass

Decision:

Run snapshot retention as a separate background use case. Each pass deletes the
oldest snapshots strictly before the retention cutoff in one PostgreSQL
statement, limited to one configured batch.

Reasoning:

- Snapshot history grows continuously and needs an explicit storage bound.
- Loading entities through the EF Core change tracker would add avoidable memory
  and round trips for a set-based operation.
- Draining every expired row in one pass would make database work and worker
  duration unbounded after downtime or a retention-policy change.
- One batch per pass gives operators a predictable cleanup rate and keeps
  completion, failure, deletion, and duration metrics unambiguous.
- Current state and incident history have different operational value and must
  not inherit the snapshot retention policy.

Implementation implication:

- Validate retention period, cleanup interval, and batch size at startup.
- Calculate a strict `CheckedAtUtc < cutoff` boundary so a row exactly on the
  cutoff remains available.
- Order candidates by `CheckedAtUtc` and `Id`, then use EF Core
  `ExecuteDeleteAsync` for at most one batch.
- Create the `(CheckedAtUtc, Id)` index concurrently to avoid blocking snapshot
  writes while the index is built.
- Use later scheduled passes to drain a backlog; tune cadence and batch size
  from observed cleanup metrics.
- Prefer one active retention worker per deployment to avoid redundant work,
  even though deleting the same eligible row is idempotent.

Implementation status:

Implemented with unit, Prometheus endpoint, and PostgreSQL Testcontainers
coverage. Operational details are documented in `docs/snapshot-retention.md`.

## Decision 12: Keep The Direct Prometheus Exporter In v1.1

Decision:

Upgrade the OpenTelemetry SDK and instrumentations to stable `1.18.0`, upgrade
`OpenTelemetry.Exporter.Prometheus.AspNetCore` to `1.18.0-beta.1`, and retain
the authenticated `/metrics` endpoint for v1.1. Do not add an OTLP exporter or
OpenTelemetry Collector to the v1.1 deployment shape.

Decision date: 2026-08-21. Revalidated for the v1.1.0 release on 2026-08-22.

Reasoning:

- NuGet has no stable release of the direct ASP.NET Core Prometheus exporter.
  Its official documentation keeps the component prerelease because it depends
  on the experimental Prometheus/OpenMetrics compatibility specification and
  recommends considering stable OTLP export for production.
- `1.18.0-beta.1` is the latest available exporter release. Relative to the
  previously pinned `1.15.3-beta.1`, the `1.16` through `1.18` releases include
  scrape serialization, content negotiation, timeout, response-size,
  concurrency, and under-load stack-overflow fixes.
- The stable `1.18.0` breaking change affects the OTLP export request-size
  default. GoldSrcOps does not reference the OTLP exporter, and the direct
  Prometheus exporter changelog contains no `1.18.0-beta.1` breaking change.
- `/metrics` is an implemented v1 operational contract. It requires `Reader` or
  `Operator`, and API integration tests cover both output and authorization.
- Introducing a collector only to remove the prerelease package would add a
  service, configuration, rollout, and failure boundary to the focused v1.1
  operability release.

Trade-offs and safeguards:

- Pin the exact exporter version; never float to an unreviewed prerelease.
- Keep the stable SDK, hosting, ASP.NET Core instrumentation, and runtime
  instrumentation packages on the same `1.18.0` line as the exporter core
  dependency.
- Treat every exporter update as potentially breaking. Review its changelog and
  rerun the authenticated Prometheus endpoint integration tests, full quality
  gate, and production container smoke test.
- Keep `/metrics` behind the `Reader` policy and a private deployment boundary.
- Reevaluate the decision before each production-oriented release. Replace the
  direct exporter when a stable version is available, or when GoldSrcOps adopts
  an OpenTelemetry Collector for OTLP metrics as an intentional deployment
  architecture change.

Implementation status:

Implemented in v1.1.0. Package status and changes were rechecked
against NuGet and the upstream OpenTelemetry .NET release notes, exporter
documentation, and changelog on 2026-08-22.

References:

- [OpenTelemetry 1.18 release notes](https://github.com/open-telemetry/opentelemetry-dotnet/blob/core-1.18.0/RELEASENOTES.md)
- [NuGet package](https://www.nuget.org/packages/OpenTelemetry.Exporter.Prometheus.AspNetCore/1.18.0-beta.1)
- [Exporter documentation](https://github.com/open-telemetry/opentelemetry-dotnet/blob/coreunstable-1.18.0-beta.1/src/OpenTelemetry.Exporter.Prometheus.AspNetCore/README.md)
- [Exporter changelog](https://github.com/open-telemetry/opentelemetry-dotnet/blob/coreunstable-1.18.0-beta.1/src/OpenTelemetry.Exporter.Prometheus.AspNetCore/CHANGELOG.md)

## Decision 13: Use A Transactional PostgreSQL Outbox For Incident Alerts

Decision:

Deliver the first v2 incident alerts through a transactional PostgreSQL outbox
and one deployment-configured HTTP webhook. Commit the outbox message in the
same EF Core transaction as the incident transition, then deliver it
asynchronously with an atomic claim and expiring lease.

Decision date: 2026-08-24.

Reasoning:

- Alert delivery is the first external side effect that must survive process
  failure after an incident transition commits.
- A second commit can lose an alert between the incident commit and outbox
  insert; sending inside the polling request can instead delay polling and
  cannot make the database and remote HTTP endpoint atomic.
- PostgreSQL is already the system of record and supports atomic claims with
  `FOR UPDATE SKIP LOCKED`, so a broker would add infrastructure before the
  workload requires it.
- A stable event ID and at-least-once contract make unavoidable ambiguous HTTP
  outcomes explicit and give receivers a practical deduplication mechanism.
- An explicit writer and unit of work keep the transaction visible without
  save interceptors or reflection-based event dispatch.

Implementation implications:

- Create unavailable and recovered events only when the corresponding incident
  opens or closes; repeated poll failures do not enqueue duplicate events.
- Persist immutable, versioned JSON payloads without CLR type names or secrets.
- Enforce one event of each type per incident with a database uniqueness
  constraint.
- Claim work atomically, call the webhook outside the database transaction, and
  condition completion on the active claim token.
- Use at-least-once delivery, stable `Idempotency-Key` values, bounded retry
  with jitter, dead-letter handling, stale-claim recovery, and bounded
  processed-message retention.
- Preserve ordering per incident, not globally, while older messages are
  pending or processing.
- Keep webhook failures out of liveness and readiness; expose backlog, retry,
  dead-letter, recovery, and duration telemetry instead.
- Keep the dispatcher multi-worker and multi-instance safe. The separate
  singleton polling constraint from Decision 10 remains unchanged.

Alternatives considered:

- Send the webhook synchronously from polling. Rejected because remote latency
  and availability would enter the polling path without solving atomicity.
- Insert the alert after the incident commit. Rejected because a process crash
  can permanently lose the notification.
- Introduce RabbitMQ immediately. Deferred until independent scaling, routing,
  or additional consumers justify another operational dependency.
- Use an EF Core save interceptor for event discovery. Rejected for the first
  slice because an explicit transaction boundary is easier to trace and test.

Implementation status:

Implemented across the six reviewable v2 slices. The schema, transactional
writer, PostgreSQL claim protocol, HTTP adapter, hosted dispatcher, retry and
dead-letter policy, telemetry, retention, rollout, operations, and verification
contract are documented in `docs/v2-alert-outbox.md` and
`docs/alert-delivery.md`.

## Decision 14: Replay Dead Letters Through An Audited State Transition

Decision:

Provide operator-facing dead-letter inspection and single-message replay inside
the modular monolith. Replay the existing outbox row through an atomic
`DeadLetter` to `Pending` transition, preserving the immutable event identity
and payload. Persist an append-only audit record in the same PostgreSQL
transaction and use a client-supplied UUID idempotency key for ambiguous HTTP
retries.

Decision date: 2026-08-26.

Reasoning:

- A dead letter is intentionally terminal for automatic dispatch, but it can
  leave a delivery gap that requires an explicit operational decision.
- Routine SQL recovery bypasses application authorization, validation,
  idempotency, concurrency protection, and durable audit.
- Creating a replacement event would change the idempotency key and represent
  one incident transition as multiple events.
- Resetting the bounded attempt count is required for a new delivery cycle, but
  the previous count, failure, and dead-letter time must be retained before the
  reset.
- PostgreSQL already owns outbox state and multi-instance claims, so the replay
  mutation belongs in the same persistence boundary rather than in a new
  service or broker.

Implementation implications:

- `Reader` can list and inspect dead letters; only `Operator` can request replay.
- `RequestedBy` comes from the validated JWT `sub` claim and cannot be supplied
  by the request body.
- Each replay requires a UUID `Idempotency-Key` and a bounded operator reason.
- Repeated identical requests return the stored accepted result; key reuse for
  different intent fails with `409 Conflict`.
- A conditional state transition and database uniqueness constraints ensure
  that only one of several concurrent requests requeues the message.
- The event ID, contract version, aggregate identity, occurrence time, and JSON
  payload remain unchanged. Only delivery state and the new retry budget change.
- Replay audit survives normal processed-outbox cleanup and contains metadata,
  not payloads or secrets.
- Operators are warned when a newer event exists for the same aggregate because
  dead-letter replay cannot restore arrival order at a remote receiver.
- Replay locks the source availability incident to serialize with creation of a
  concurrent recovered event.
- Replay locks newer active aggregate rows during the transition and refuses to
  race a newer event that is already `Processing`.
- Metrics and logs use bounded outcomes and identifiers; the persisted audit
  record is the source for principal and reason.

Alternatives considered:

- Continue with manual SQL. Retained only as the temporary recovery path until
  the API exists; rejected as the normal operating model.
- Insert a new outbox event. Rejected because it weakens receiver deduplication
  and changes event identity.
- Replay every dead letter automatically. Rejected because permanent failures
  can create an unbounded retry loop and repeat external side effects.
- Start with bulk replay. Deferred until single-message safety is proven and
  operational volume demonstrates the need.
- Add a second delivery channel first. Deferred until concrete routing and
  receiver requirements outweigh recovery through the existing channel.

Implementation status:

Implemented and released in v2.1.0. Replay metadata, append-only audit
persistence, additive migrations, bounded Reader inspection, Operator replay,
replay-record reads, PostgreSQL concurrency verification, replay-specific
telemetry, sanitized lifecycle logs, and release-gate verification are in
place. The final contract and operational evidence are recorded in
`docs/dead-letter-replay.md` and `docs/v2.1-readiness.md`.

## Decision 15: Complete Legacy RCON Responses With A Bounded Quiet Drain

Decision:

Collect one or more ordinary GoldSrc `A2A_PRINT` command-response datagrams on a
UDP socket connected to the resolved server endpoint. Require the first response
inside one end-to-end deadline, then infer completion after a bounded quiet
interval. Reject known partial responses when the deadline, datagram ceiling, or
aggregate wire-byte ceiling is reached.

Decision date: 2026-08-28.

Reasoning:

- ReHLDS can flush redirected console output through several ordinary response
  datagrams without split-packet metadata or an explicit completion marker.
- Returning after one datagram can persist an incomplete response as success.
- A connected UDP socket discards datagrams from unrelated addresses or ports.
- One deadline covers DNS resolution, challenge, command send, and response
  collection without adding unsafe automatic command retry.
- Independent network ceilings bound work before the smaller sanitized result
  summary is persisted.

Alternatives considered:

- Reuse the A2S split-packet parser. Rejected because RCON response chunks have
  no indexed split envelope.
- Return immediately after the first datagram. Rejected because it preserves the
  known partial-success path.
- Wait only for the overall timeout. Rejected because every successful command
  would consume the full timeout.
- Retry after timeout. Rejected because an RCON command may already have run and
  has no idempotency key.

Implementation status:

The collector, endpoint isolation, validated defaults, protocol parsing, and
synthetic UDP coverage are implemented for v2.2.0. Timing and framing were
verified against an isolated local ReHLDS instance, and pull request #20
integrated the implementation through protected `main` with successful
post-merge checks. Final release-documentation pull request #23, post-merge run
#76, and signed-tag run #77 passed on release revision `9e02f07`; signed tagging
and GitHub Release publication are complete. Detailed bounds and residual UDP
limitations are recorded in `docs/v2.2-rcon-response-reliability.md`,
`docs/v2.2-readiness.md`, and `docs/rcon.md`.

## Decision 16: Adopt A Provider-Independent Reference Production Topology

Decision:

Operate the first persistent GoldSrcOps environment across two independent
boundaries: one controlled Counter-Strike 1.6 server running ReHLDS and
ReGameDLL_CS, and one single-node VPS control plane. The VPS hosts the immutable
GoldSrcOps application image, PostgreSQL, a TLS reverse proxy, and the
observability components defined by Decision 17. Production identity remains
external. Docker Compose is the reference orchestration mechanism for this
single-host baseline.

The game-server host may be managed or self-operated, but application behavior
must depend only on documented A2S and RCON endpoints. Provider billing,
provisioning, restart, file-management, and panel APIs remain outside the
GoldSrcOps core contract.

Decision date: 2026-08-28.

Reasoning:

- Running the game server and control plane on separate hosts exercises the
  actual DNS, UDP, firewall, latency, timeout, and partial-failure boundaries
  that loopback and CI cannot reproduce.
- A single VPS is affordable and operationally understandable for the first
  portfolio deployment. It demonstrates rollout, migration, backup,
  observability, and recovery without claiming high availability.
- The modular monolith still has one deployment lifecycle and no observed load
  that justifies Kubernetes, service extraction, or a broker.
- A provider-independent protocol boundary keeps GoldSrcOps positioned as a
  fleet control plane rather than a replacement for one hosting company's
  panel.
- A real environment should exist before the public dashboard and Operator UI
  so those workflows are shaped by observed incidents and operations data.

Trust and operational implications:

- Terminate public HTTPS at the reverse proxy. The API container, PostgreSQL,
  Collector receivers, Prometheus, and administrative Grafana endpoints stay on
  private container or host networks unless a later decision exposes them.
- Use an external OAuth 2.0 or OpenID Connect provider. The deployment must not
  introduce a production token-issuing shortcut into GoldSrcOps.
- Prefer a private tunnel between the control plane and game server for RCON.
  If a managed host cannot provide one, restrict RCON to the VPS source address
  and document the residual lack of transport confidentiality before accepting
  that target. A2S may remain publicly queryable.
- Deploy application images by immutable registry digest and retain the previous
  known-good digest for rollback. Serialize EF Core migrations before rollout.
- Keep exactly one polling worker and one snapshot-retention worker. Existing
  PostgreSQL claim protocols continue to protect command and alert dispatch.
- Treat the VPS, its local PostgreSQL volume, and its observability data as one
  failure domain. Store encrypted database backups outside that host and rehearse
  restoration before calling the milestone complete.
- Establish ReHLDS and ReGameDLL_CS baseline behavior before adding YaPB. Bot
  sessions are synthetic load and must remain distinguishable from real-player
  usage in evidence and later UI projections.

Alternatives considered:

- Run the game server and GoldSrcOps on one host. Rejected for the reference
  environment because it hides the external network and ownership boundary.
- Adopt Kubernetes immediately. Rejected because a single application instance
  and a few supporting containers do not justify its operational cost.
- Couple the application to a managed-hosting API. Deferred until more than one
  provider and a concrete lifecycle workflow justify a separate adapter.
- Require a managed PostgreSQL service. Kept compatible but not required for the
  first baseline; off-host backup and restore evidence are mandatory either way.

Implementation status:

Implemented and exercised for v2.3 across separate control-plane and game-server
hosts. Public TLS and external identity, encrypted off-host recovery, private
observability, external A2S and guarded RCON, a recovery exercise, and the
bounded release soak all passed their documented gates. This remains a
single-node reference topology and does not claim high availability. The
delivery and evidence sequence is recorded in
`docs/v2.3-production-deployment.md`.

## Decision 17: Export Production Metrics Through OTLP And A Collector

Decision:

Add stable OTLP metric export from GoldSrcOps to a private OpenTelemetry
Collector and make that pipeline the production-default v2.3 path. The
Collector acts as the local telemetry gateway and exposes a private Prometheus
target for the reference Prometheus and Grafana stack.

Preserve the authenticated application `/metrics` endpoint throughout the v2
compatibility window. It remains available for local development, existing
integrations, and rollback, but it is not the primary production collection
path. Removing the direct prerelease exporter and endpoint requires a separate
compatibility decision, normally for a major release.

Decision date: 2026-08-28.

Reasoning:

- Decision 12 explicitly identifies an intentional Collector deployment as the
  trigger for moving the production path away from the prerelease direct
  ASP.NET Core Prometheus exporter.
- OTLP keeps application instrumentation independent from the selected metrics
  backend and lets the Collector own routing, batching, filtering, and backend
  adaptation.
- A private push path avoids giving Prometheus a bearer token for the
  application endpoint and removes `/metrics` from the production scrape path.
- Preserving `/metrics` avoids an unnecessary v2 operational-contract break and
  provides a known rollback path while the new pipeline gains evidence.
- GoldSrcOps currently instruments metrics only. Adding traces or exporting
  application logs in the first deployment slice would enlarge scope without a
  demonstrated diagnostic requirement.

Implementation implications:

- Add `OpenTelemetry.Exporter.OpenTelemetryProtocol` on the same reviewed SDK
  version line and support the standard OTLP endpoint and protocol settings.
- Production startup enables OTLP explicitly. Development and tests must remain
  deterministic when no Collector is configured.
- Bind OTLP receivers, the Collector's Prometheus exporter endpoint, and
  Collector administration endpoints to private networks. Do not publish ports
  `4317`, `4318`, or the Prometheus scrape target to the Internet.
- Preserve existing instrument names, units, bounded attributes, and dashboard
  semantics. Add integration coverage that observes representative GoldSrcOps
  metrics after the Collector boundary.
- Pin the Collector distribution and every observability image by reviewed
  version or digest. Validate configuration before rollout and expose Collector
  health and internal telemetry to the private operations stack.
- Collector or Prometheus failure must not make the GoldSrcOps API unready or
  stop A2S polling, RCON dispatch, alert persistence, or replay. Telemetry loss
  is an operational incident, not an application transaction failure.
- Document the period during which direct and OTLP readers coexist. Do not infer
  duplicate business events by adding the measurements from both paths.

Alternatives considered:

- Keep direct Prometheus scraping as the only production path. Rejected because
  it preserves the prerelease component as the production boundary and couples
  application authorization to metrics collection.
- Remove `/metrics` immediately. Rejected because it breaks an authenticated and
  integration-tested v2 operational contract without necessity.
- Export directly from the application to a hosted observability vendor.
  Rejected for the reference environment because it introduces provider lock-in
  before a backend requirement exists.
- Add traces and logs in the same slice. Deferred until production evidence
  identifies concrete investigations that metrics and structured application
  logs cannot answer.

Implementation status:

Implemented as a repository deployment contract for v2.3. The API includes the
stable OTLP package, validated opt-in configuration, and direct-exporter
compatibility. Digest-pinned Collector, Prometheus, and Grafana services use a
private internal network, tracked provisioning, bounded persistent storage, and
no host-published ports. Container smoke observes application and ASP.NET Core
metrics after the Collector boundary and verifies that Collector loss does not
change API readiness. Target-environment rollout, recovery exercise, and
24-hour release-soak evidence are complete for the v2.3 reference deployment.

References:

- [OpenTelemetry Collector overview](https://opentelemetry.io/docs/collector/)
- [OpenTelemetry Collector deployment patterns](https://opentelemetry.io/docs/collector/deploy/)
- [OTLP exporter configuration](https://opentelemetry.io/docs/languages/sdk-configuration/otlp-exporter/)
- [OpenTelemetry .NET Prometheus exporter status](https://github.com/open-telemetry/opentelemetry-dotnet/blob/main/src/OpenTelemetry.Exporter.Prometheus.AspNetCore/README.md)

## Decision 18: Use Encrypted Logical Backups With Verified Restore Rehearsals

Decision:

Use PostgreSQL custom-format logical dumps streamed directly into a
client-side encrypted restic repository outside the control-plane host. The
first production backend is S3-compatible object storage over HTTPS. Do not
write a plaintext dump to host storage.

A snapshot starts as pending and becomes eligible for restore only after both
`pg_dump` and restic return zero and restic validates repository structure.
Repository data checks and a network-isolated restore rehearsal are separate
mandatory operations. The rehearsal restores through `pg_restore`, applies the
migration bundle from the exact configured API image, and verifies migration
history and required application tables before deleting its disposable volumes.

Decision date: 2026-08-29.

Reasoning:

- The first deployment has one small PostgreSQL database and no demonstrated
  point-in-time recovery requirement. A portable logical backup is easier to
  inspect and rehearse than a provider-specific physical snapshot.
- Streaming keeps plaintext database contents off the host filesystem while
  restic provides client-side encryption, integrity metadata, and off-host
  backend support.
- Checking both sides of the stdin pipeline avoids accepting a restic snapshot
  when `pg_dump` failed or produced an incomplete stream.
- A repository check alone does not prove application recovery. Restoring into
  disposable PostgreSQL and running the same-image migration bundle exercises
  the database, schema, and deployable artifact together.
- One exclusive host lock serializes backup, repository checks, retention, and
  rehearsals; restic's repository lock protects the shared backend
  independently.
- Sanitized evidence can record the exact snapshot and image digests without
  exposing database or object-storage credentials.

Security and operational implications:

- Pin PostgreSQL, restic, and API images by reviewed SHA-256 digest in the
  target environment.
- Keep the restic password and repository-scoped S3 credential in separate
  root-owned files outside Git. Retain the encryption password in an independent
  recovery escrow.
- Treat root and Docker-daemon administration as privileged access to mounted
  secrets and backend environment values.
- Run a backup immediately before migration, scheduled backups at least daily
  for the initial target, sampled data checks routinely, and a full data check
  plus restore rehearsal before the first rollout.
- Record measured backup and recovery durations before adopting a recovery-time
  objective. Daily scheduling initially implies up to approximately 24 hours of
  schedule-derived data loss.
- Apply expiration only to the exact backup host and recoverable tag. Keep the
  latest 3, 14 daily, 8 weekly, and 12 monthly snapshots.
- Require a fresh non-destructive retention preview before enabling automated
  `forget --prune`. Publish a completed-cycle marker only after backup, sampled
  data verification, pruning, and a final repository check all succeed.

Retention policy amendment date: 2026-08-31.

Alternatives considered:

- Store dumps on the control-plane VPS. Rejected because the database and its
  backup would share one failure domain.
- Rely only on provider volume snapshots. Rejected as the baseline because
  portability, application-level restore verification, and provider independence
  would be weaker. Provider snapshots may be an additional layer.
- Add continuous WAL archiving and point-in-time recovery immediately. Deferred
  until the measured write rate, recovery objectives, or incident evidence
  justify the additional lifecycle and restoration complexity.
- Use managed PostgreSQL backups only. Kept compatible, but they do not replace
  target evidence that the GoldSrcOps schema and application artifact can be
  restored together.
- Automatically restore after a failed rollout. Rejected because restoration
  overwrites database state and requires an explicit downtime and data-loss
  decision.

Implementation status:

Implemented for v2.3 in `ops/production/postgres-backup.ps1`,
`ops/production/postgres-backup-status.ps1`, the guarded systemd installer,
`ops/production/postgres-restore-rehearsal.ps1`, and the container smoke flow.
Local evidence covers encrypted backup, retention and pruning, freshness
validation, full repository data check, eight migrations, required tables, and
a restored control record. The private remote repository is initialized and
independently escrowed; its full data check, first live backup, and isolated live
restore rehearsal have passed. The target timer and its first completed cycle
also passed for v2.3. Backup and restore durations remain evidence only; no
recovery-time objective is active.

References:

- [restic repository preparation](https://restic.readthedocs.io/en/stable/030_preparing_a_new_repo.html)
- [restic backup from stdin](https://restic.readthedocs.io/en/stable/040_backup.html#reading-data-from-stdin)
- [restic integrity checks](https://restic.readthedocs.io/en/stable/045_working_with_repos.html#checking-integrity-and-consistency)
- [restic dump](https://restic.readthedocs.io/en/stable/050_restore.html#printing-files-to-stdout)
- [restic snapshot retention and pruning](https://restic.readthedocs.io/en/stable/060_forget.html)

## Decision 19: Measure Public Availability From An Independent External Probe

Decision:

Use one designated managed black-box probe outside both GoldSrcOps host failure
domains as the authoritative source for the proposed `API-01` availability SLI.
It sends an unauthenticated HTTPS `GET` to the public `/health/ready` endpoint
once per UTC minute and requires successful DNS resolution, trusted
hostname-valid TLS, no redirect, and HTTP `200` within 10 seconds.

Generate the SLI denominator from expected minute slots after an explicit
activation timestamp, not from observed result rows. Missing slots, provider
execution failures, planned maintenance, timeouts, redirects, TLS failures, and
non-`200` responses are bad. Retries and additional probe locations are
diagnostic and cannot replace or outvote the canonical primary result.

Persist raw timestamped results and monitor revisions outside the production
control plane for at least 45 days. Keep provider secrets, account identifiers,
and raw evidence outside Git; only the provider-independent contract,
evaluator, and sanitized aggregates belong in the repository. Decision 23
supersedes the original 30-day review period without reducing this retention
boundary.

Decision date: 2026-09-04.

Reasoning:

- Public readiness traverses DNS, the Internet path, Caddy, the API, and
  PostgreSQL, which is closer to the minimum useful client experience than
  host-local liveness or Collector scrape health.
- A probe on the control-plane VPS shares the failure domain it is supposed to
  measure and cannot establish external reachability.
- One primary location gives every minute a deterministic outcome. Multiple
  equal-vote locations would require a separate quorum or aggregation policy.
- An expected-slot denominator prevents missing provider data from improving
  the reported ratio.
- Managed synthetic monitoring minimizes new operational software while the
  provider-independent export preserves an exit path.
- Alert thresholds and the SLO answer different questions: notification may
  require consecutive failures, while every bad minute still consumes budget.

Alternatives considered:

- Use private Prometheus or OpenTelemetry data as public availability. Rejected
  because those signals do not prove DNS, TLS, or the external client path.
- Run Prometheus blackbox exporter beside the API. Rejected as the primary
  source because it shares the control-plane failure domain; it remains a valid
  diagnostic pattern from an independent host later.
- Use scheduled GitHub Actions. Rejected because their minimum interval is five
  minutes and scheduled runs may be delayed or dropped, so they cannot define a
  complete one-minute population.
- Build a custom .NET probe immediately. Deferred because it adds another
  service to operate without differentiating the GoldSrcOps control plane.
- Combine several regions into the headline SLI. Deferred until observed need
  justifies a reviewed aggregation policy.

Implementation status:

Design accepted for v2.4. Decision 20 conditionally selects a preferred shadow
provider, and three non-authoritative checks were configured on 2026-09-04. The
normalized exporter, create-only JSONL format, expected-slot evaluator, and
contract fixtures are implemented. Live export, independent archive and
recovery, provider failure-detail access, and alert routing are proved. The
fresh Decision 22 audit passed with 1,440/1,440 good slots, and the immutable
tuple activates `API-01` prospectively at `2026-09-10T16:45:00Z`. One complete
prospective window under Decision 23 remains. The full contract is in
`docs/v2.4-external-availability-monitoring.md`.

References:

- [Google SRE Workbook: Implementing SLOs](https://sre.google/workbook/implementing-slos/)
- [Google SRE Workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [Prometheus multi-target exporter pattern](https://prometheus.io/docs/guides/multi-target-exporter/)
- [Prometheus blackbox exporter configuration](https://github.com/prometheus/blackbox_exporter/blob/master/CONFIGURATION.md)
- [GitHub Actions scheduled workflow limits](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)

## Decision 20: Prefer Grafana Cloud With An Independent Evidence Archive

Decision:

Use Grafana Cloud Synthetic Monitoring as the preferred provider for the v2.4
`API-01` shadow rollout. Configure one Frankfurt public probe as the canonical
one-minute `/health/ready` source, with same-location liveness and a five-minute
Stockholm readiness probe for diagnosis only.

Treat this as a conditional selection rather than SLO activation. Before an
official window begins, prove that the configured HTTP check preserves the
timeout, redirect, TLS, and exact-status contract; normalize timestamped
underlying metrics and logs; and copy recoverable evidence to a private
owner-controlled Backblaze B2 namespace for at least 45 days. Generate the
denominator from expected UTC slots rather than Grafana's displayed uptime.

Decision date: 2026-09-04.

Reasoning:

- HTTP checks support the required minute schedule, ten-second timeout,
  redirect control, certificate validation, and expected status.
- Public EMEA probes are outside both GoldSrcOps hosting failure domains.
- Prometheus metrics, probe logs, `config_version`, the Metrics API, and
  API/Terraform configuration provide the best available input for a
  reproducible provider-independent evaluator.
- The saved readiness, liveness, and secondary diagnostic checks consume an
  estimated 98,208 of the current 100,000 free API executions in a 31-day
  month, leaving only 1,792 executions of margin.
- Existing Grafana uptime aggregation is not canonical because reported-sample
  and `max_over_time` behavior does not enforce the GoldSrcOps missing-slot
  denominator.
- Free retention is 14 days, while Pro log retention is 30 days. Independent
  export is therefore required even though Pro metrics retention is longer.

Alternatives considered:

- Checkly. Not selected because its free plan cannot run every minute and its
  self-service plans retain raw results for only 7 or 30 days; the 180-day tier
  requires an enterprise agreement.
- Better Stack Uptime. Not selected because the documented response-time API is
  limited to 24 hours and a complete canonical per-attempt failure export was
  not established from the published API.
- UptimeRobot. Rejected because one-minute checking requires a paid plan and
  checks are progressively spaced out during an extended outage, violating the
  fixed expected population.
- An independent self-hosted black-box probe. Retained as an exit option if the
  managed candidate fails account, export, retention, or schedule validation;
  deferred because it adds another host and service to operate.

Implementation status:

Provider comparison completed. Account availability was validated and three
non-authoritative shadow checks were configured on 2026-09-04 under sanitized
monitor revision `v2-4-shadow-001`. The local normalized exporter and evaluator
are implemented. Live Metrics API access, independent archive and recovery,
provider failure-detail access, and alert routing are proved. `API-01` remains
`Draft` while the recorded fresh 24-hour shadow window accumulates. The
effective configuration is in `docs/v2.4-synthetic-monitoring-rollout.md`;
decision details and vendor references are in
`docs/v2.4-synthetic-monitoring-provider-decision.md`.

## Decision 21: Use a Server-Side OIDC BFF for the Operator Web UI

Decision:

Implement GoldSrcOps.Web as a confidential OIDC client and server-side BFF.
Use authorization code with PKCE, retain ID and access tokens in a bounded
server-side authentication ticket, and send only an opaque HTTP-only session
cookie to the browser. Apply the `Reader` policy in Web and independently send
the access token to GoldSrcOps.Api, which remains the final authorization
boundary.

Persist the ASP.NET Core Data Protection key ring in a dedicated writable host
directory and encrypt it with an externally escrowed X.509 certificate. Keep
the initial ticket store process-local and bounded to 1,024 sessions. A restart
logs users out, and horizontal Web scaling is prohibited until a shared
encrypted ticket store is selected.

Decision date: 2026-09-05.

Reasoning:

- Static SSR does not require API tokens in browser storage or JavaScript.
- An opaque server-side session reduces token exposure through cookie size,
  browser tooling, and client-side application code.
- The API still validates issuer, audience, lifetime, and role on every call,
  so Web authorization cannot bypass the resource-server boundary.
- Persistent encrypted Data Protection keys support controlled certificate
  and host lifecycle without writing key material into the image or Git.
- A process-local store is sufficient for the single-instance MVP and makes
  restart behavior explicit instead of introducing Redis or another database
  dependency before measured demand.

Alternatives considered:

- Store access tokens in browser local or session storage. Rejected because it
  increases token exposure and is unnecessary for server-rendered pages.
- Put serialized tokens directly in the authentication cookie. Rejected because
  the browser would carry sensitive token material and large cookies on every
  request even when protected with Data Protection.
- Add a JavaScript SPA with a public-client flow. Deferred because the first
  read-only workflows do not need client-side interactivity and the additional
  token and CORS boundary would add risk without product value.
- Introduce a shared Redis or PostgreSQL ticket store immediately. Deferred
  until Web requires horizontal scaling or restart-persistent sessions.

Implementation status:

The first Reader slice implements login/logout, fail-closed disabled behavior,
server inventory and status pages, bearer forwarding, a bounded in-memory
ticket store, and an X.509-protected production key-ring contract. Production
provider configuration and live role/callback verification remain rollout
gates. The detailed contract is in `docs/v2.4-reader-portal.md`.

## Decision 22: Separate Missing Outcomes From Evidence Integrity

Decision:

Keep Grafana Cloud Synthetic Monitoring as the conditional `API-01` primary
candidate and retain source-timestamp attribution to generated UTC-minute
slots. After the five-minute grace period, a slot without a canonical source
result is `missing` and bad. It consumes the shadow and later SLO error budget,
but it does not by itself make an otherwise mature deterministic population
incomplete.

A 24-hour shadow audit passes only when the monitor identity matches, all 1,440
expected slots are mature and evaluated, good plus bad equals 1,440, and the
result meets the 99.5% shadow-scale target. Conflicting identity or duplicate
data, pending slots, and malformed counts remain evidence-integrity failures.
Do not move a delayed result to a different slot, infer success from another
check or location, or exclude a missing slot from the denominator.

Decision date: 2026-09-09.

Reasoning:

- Grafana defines a time point from the configured check frequency and
  documents that provider-side disruptions can leave a time point without a
  reported result. Its displayed uptime omits such points, while the GoldSrcOps
  evaluator deliberately generates the expected denominator and counts them as
  bad.
- The open-source probe supports an execution offset within the configured
  period and timestamps emitted metrics with the scheduler tick. Grafana does
  not promise execution exactly at the start of each wall-clock UTC minute, so
  top-of-minute alignment is not a valid provider gate.
- The deterministic evaluator already treats one missing minute as one bad
  minute and applies the seven-minute 24-hour error-budget boundary. Requiring
  both that policy and zero missing minutes made the audit stricter than the
  target it was intended to validate.
- Both completed shadow attempts evaluated all 1,440 mature slots and met the
  draft percentage target. Their cadence gaps remain real bad observations,
  but neither produced conflicting identity, conflicting duplicates, or pending
  data.
- Moving the primary location would retain the same provider scheduling
  semantics. Replacing the provider after two isolated in-budget gaps would
  add cost and operational work without evidence that the current
  provider-independent normalization is ambiguous.

Alternatives considered:

- Preserve the zero-missing activation gate. Rejected because it treats an
  explicitly modeled bad outcome as missing evidence and can reject a window
  that meets the unchanged draft target.
- Reassign samples to the nearest phase-aligned slot. Rejected because the
  exported metrics do not expose a contractual scheduled-at identifier that
  would make such reassignment unambiguous; it could hide a skipped execution
  or backfill a slot from a later attempt.
- Promote the second public location or select another provider immediately.
  Deferred. A location change does not alter Grafana's scheduling contract, and
  the available diagnostic check does not yet provide a one-minute comparison
  window. Provider replacement remains the exit path if a fresh audit misses
  the target or source attribution becomes ambiguous.

Implementation status:

The shadow runner now separates evidence integrity from target attainment. Its
contract smoke covers an in-budget missing minute as a passing bad outcome and
an eight-minute target miss as a failing complete population. The audits from
2026-09-08 and 2026-09-09 remain failed under their original workflow revision;
they are not reclassified. Alert-route proof is complete. The fresh
forward-looking 24-hour window recorded for 2026-09-09 through 2026-09-10 is
complete. Its revised-policy audit passed with matching identity, a complete
1,440-slot population, no bad or missing slots, and target attainment.

References:

- [Grafana Cloud uptime and reachability](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/analyze-results/uptime-and-reachability/)
- [Grafana Cloud Synthetic Monitoring introduction](https://grafana.com/docs/grafana-cloud/observe-and-act/testing/synthetic-monitoring/introduction/)
- [Grafana Synthetic Monitoring agent scheduler](https://github.com/grafana/synthetic-monitoring-agent/blob/main/internal/scraper/scraper.go)

## Decision 23: Use A Seven-Day API-01 Window For The MVP

Decision:

Shorten the proposed `API-01` objective from 30 rolling days to seven rolling
days while retaining the 99.5% target, one-minute primary population, and all
missing-data rules. A complete window contains 10,080 expected slots. At most
50 bad minutes pass the target; 51 bad minutes fail it.

The first official window begins only after the revised-policy 24-hour shadow
passes and the immutable activation tuple is recorded. Shadow and v2.3 soak
samples are not imported. Continue retaining normalized raw evidence for at
least 45 days so several complete seven-day windows remain reproducible.

Decision date: 2026-09-09.

Reasoning:

- Seven days is a bounded MVP feedback interval and avoids waiting a month for
  the first met-or-missed result. Product work remains independent of that
  review.
- It still covers every day of the week and 10,080 independent minute slots,
  which is sufficient for the initial operational hypothesis.
- Keeping the target at 99.5% preserves the service expectation; recalculating
  the integer budget prevents a fractional minute from weakening it.
- The shorter rolling period reacts faster to both regressions and recovery,
  but it also has more variance. A passing week is not evidence of long-term
  reliability or high availability.
- The existing 45-day archive remains useful for trend comparison and future
  reconsideration of a longer objective window.

Alternatives considered:

- Keep the original 30-day window. Rejected for the first MVP review because it
  delays feedback without changing the single-node architecture or improving
  the measurement boundary.
- Use only the 24-hour shadow as the objective window. Rejected because the
  shadow validates measurement readiness and is too short to cover weekly
  operating patterns.
- Change the target to fit observed shadow results. Rejected. The 99.5% target
  and bad-minute semantics remain unchanged.

Implementation status:

The SLO register, external-monitoring contract, roadmap, and release-closure
documents use the seven-day window and 50-minute budget. The shadow gate passed
and the immutable tuple records `API-01` as `Collecting` from
`2026-09-10T16:45:00Z`; no met-or-missed decision is permitted before the
complete prospective window and maturity grace period end.

## Decision 24: Use A Server-Bound OAuth Writer And Durable Gameplay Inbox

Decision:

Introduce gameplay events through one versioned HTTP ingress in the existing
modular monolith. Require a dedicated OAuth machine permission and exactly one
namespaced server-binding claim; do not authorize the endpoint with the human
`Reader` or `Operator` roles. Persist each accepted event in a PostgreSQL inbox
with a stable event ID and a unique server/source/sequence tuple.

Contract version 1 contains only an allowlisted event type, occurrence time,
optional bounded map name, and optional aggregate player/bot counts. Limit the
body to 4 KiB and reject timestamps more than five minutes in the future. Do
not accept player identifiers, IP addresses, chat, arbitrary JSON, provider
metadata, or game-console output. Retain inbox rows by server receive time for
45 days by default and delete only one bounded batch per cleanup pass.

Decision date: 2026-09-14.

Reasoning:

- OAuth issuer, audience, signature, lifetime, and subject validation reuse the
  established resource-server boundary without creating another credential
  protocol.
- A separate permission prevents a compromised game-agent token from acquiring
  human read or control-plane mutation access. The route/claim equality check
  limits the same token to one registered server.
- Stable event IDs make ambiguous HTTP delivery retryable. A unique monotonic
  source sequence detects a restarted or misconfigured sender that reuses an
  ordering position for different content.
- PostgreSQL already owns durable control-plane state. An inbox transaction and
  database constraints are sufficient for the expected MVP volume and keep
  replay, backup, and migration behavior inside the existing operational model.
- A narrow, anonymized contract preserves room for later projections without
  collecting identity-bearing gameplay data before a concrete product need.
- Receive-time retention cannot be bypassed by a sender with a stale or forged
  occurrence timestamp.

Alternatives considered:

- Give each agent a custom API key. Rejected because it would create a second
  authentication lifecycle, storage format, rotation path, and audit boundary.
- Reuse the `Operator` role. Rejected because a game-host credential must not
  inherit inventory reads, RCON operations, or administrative mutations.
- Accept raw ReAPI payloads or arbitrary extensions. Rejected because it makes
  validation, privacy, compatibility, and bounded storage unverifiable.
- Introduce Kafka, RabbitMQ, or a separate ingestion service now. Deferred until
  measured throughput, ownership, or failure-isolation pressure exceeds the
  modular-monolith and PostgreSQL boundary.
- Install the agent and provision production credentials in the same slice.
  Rejected because repository contract acceptance must precede a new game-host
  executable and production trust relationship.

Implementation status:

The local v2.10 foundation implements contract version 1, the server-bound
authorization policy, durable inbox and constraints, race-safe idempotency,
bounded retention, metrics, migration, and focused tests. A separate local
slice now exposes only retained `round.ended` time, map, and aggregate
population through the Reader policy; event/source identities and inbox
metadata remain internal. Auth0 M2M provisioning, production migration and
rollout, game-host installation, and production delivery remain separate
follow-up gates. The wire and read contracts are in `docs/game-events.md`.

## Decision 25: Use A Durable Local File Spool Between The Game Plugin And Agent

Decision:

Use one versioned, bounded file-spool envelope as the local IPC boundary between
a future AMX Mod X/ReAPI plugin and `GoldSrcOps.GameEventAgent`. The producer
writes and flushes a temporary file, then publishes it with a same-directory
rename. The agent claims ready files through `incoming`, `processing`, and
`accepted` states; invalid or conflicting records move to `rejected`.

Commit the exact record SHA-256 and allocated outbox identity in the same
SQLite transaction as the event. Keep that receipt until the accepted file is
finalized. Import and delivery remain independently disabled by default.

Decision date: 2026-09-14.

Reasoning:

- The game plugin only needs bounded local file creation. It does not receive
  OAuth credentials, implement HTTP, or own delivery retry policy.
- Complete-file publication prevents the consumer from parsing a partial
  producer write. Fixed names and a strict 4 KiB versioned envelope make the
  boundary testable and fail closed.
- A transactionally stored exact-byte receipt distinguishes recovery after a
  committed enqueue from a record-ID collision and prevents duplicate sequence
  allocation across agent interruption.
- Explicit filesystem states make deferred, rejected, and reconciliation work
  observable without logging gameplay payloads.
- The expected single-server MVP rate does not justify a broker or another
  network listener.

Alternatives considered:

- Send UDP or an unacknowledged local datagram. Rejected because process
  interruption and receiver downtime can silently lose events.
- Give the plugin OAuth credentials and send HTTP directly. Rejected because
  secret storage, token refresh, response classification, and retry state do
  not belong in the game-server plugin.
- Use a local socket with an in-memory handoff. Deferred until measured latency
  requires it; durable restart recovery would still need a queue.
- Introduce a broker. Deferred until observed throughput, multi-host fan-in, or
  ownership boundaries justify its operational cost.

Implementation status:

The local v2.10 implementation includes the reference writer, bounded importer,
SQLite schema migration and receipts, aggregate status, spool-only Worker mode,
focused crash-boundary tests, and one default-off sandbox AMX Mod X/ReAPI
producer for `round.ended`. The producer has pinned compile evidence and a
fixture accepted by the strict .NET importer, but no plugin is installed. It
does not include production credentials, migration rollout, or gameplay event
delivery. The contract and state transitions are in `docs/game-events.md`.

## Decision 26: Activate The First Gameplay Event As A Reversible State Machine

Decision:

Cross the production game-event boundary through explicit `spool-only`,
`capture`, `event-sealed`, `delivery`, and `delivered` stages. Keep producer and
HTTP delivery independently gated, permit exactly one anonymous event, and use
one active-rollback path for every failed mutating transition and the final
rehearsal. Neither game nor agent service becomes boot-enabled.

Before the first live-tree change, preserve the exact loader and dormant agent
environment plus relevant ownership and service-continuity metadata. Require a
server-bound M2M token containing exactly `ingest:game-events` and no human
role. Restore the plugin-free game tree and active/disabled game service after
the bounded pilot.

Decision date: 2026-09-15.

Reasoning:

- Independent producer, spool, and delivery gates prevent one configuration
  change from simultaneously introducing native modules, event creation, and a
  remote write.
- Sealing exactly one local event before delivery bounds duplication and
  dead-letter exposure while retaining the real plugin-to-agent path.
- One rollback implementation avoids different cleanup behavior after a local
  failure, lost operator session, or successful pilot.
- Exact-byte backups and content-addressed payload verification make the
  plugin-free baseline recoverable without treating a reinstall as rollback.
- Boot-disabled services preserve the existing manual restart boundary during
  this first production experiment.

Alternatives considered:

- Enable producer, import, and delivery in one restart. Rejected because a
  failed event would not identify which boundary failed and would broaden the
  rollback surface.
- Leave the pilot active after one event. Rejected because one success is not
  evidence for unattended operation or long-term compatibility.
- Use a separate ad hoc cleanup script. Rejected because it could drift from
  the failure path and would not cover interruption during a transition.

Implementation status:

The local v2.11 workflow and deterministic smoke implement and validate this
state machine. On 2026-09-16, a separately approved bounded production pilot
passed the service-context OAuth preflight, external A2S and zero-bot gates,
captured and sealed exactly one anonymous round event, received one HTTP `202`
ingest response, and exposed one matching durable Reader result without a
duplicate or dead letter. The same active rollback restored the exact
plugin-free runtime and dormant-agent boundary with zero automatic restarts.

This completes the operational evidence for the decision once. Gameplay-event
delivery remains rolled back and disabled; the result is not evidence of
long-term reliability, broad plugin compatibility, an achieved SLO, or
authorization for unattended rollout. The complete procedure and bounded
result are in `docs/v2.11-game-event-pilot.md`.

## Decision 27: Prefer Grafana Cloud IRM Behind A Receiver Compatibility Gate

Decision:

Use Grafana Cloud IRM as the first permanent alert-receiver candidate, but do
not enable production delivery until a synthetic no-notification trial proves
the complete GoldSrcOps receiver contract. Group unavailable and recovered
events by `incidentId`, retain `eventId` and source timestamps in receiver
evidence, and resolve the group from the recovered event. Require duplicate
trigger and recovery requests to have one logical delivery effect.

Use a muted route for the first historical catch-up so the already recovered
pending pair cannot page an operator. If the direct integration cannot prove
event-level duplicate safety, resolved-pair behavior, or muted catch-up, place a
thin durable adapter in front of Grafana rather than weakening the contract.

Decision date: 2026-09-18.

Reasoning:

- Grafana Cloud is already part of the project's external operations boundary,
  so its IRM incoming webhook is the lowest-cost candidate to validate.
- IRM templates document custom payload grouping and source-based resolution,
  which can map the existing immutable event body without changing the sender.
- Provider grouping is not automatically equivalent to GoldSrcOps event-level
  idempotency, and provider documentation does not prove notification behavior
  for ambiguous retries or historical catch-up.
- PagerDuty documents incident-level `dedup_key` behavior, but requires a
  provider-specific envelope and still does not remove the bounded catch-up
  proof requirement.
- Keeping delivery disabled until receiver behavior is observed preserves the
  durable two-row baseline and avoids turning integration setup into an
  unreviewed production drain.

Alternatives considered:

- Enable the generic webhook directly after one successful request. Rejected
  because HTTP acceptance does not prove duplicate, resolution, or paging
  behavior.
- Adopt PagerDuty first. Deferred because it adds a new provider and adapter
  shape without a demonstrated advantage for the current bounded workload.
- Build a receiver adapter before testing the direct path. Initially deferred
  so the lower-cost candidate could be tested; the failed trial has now selected
  the adapter without relaxing the receiver contract.
- Delete or mark the historical pair processed before activation. Rejected
  because it would falsify durable delivery history.

Implementation status:

The receiver contract, comparison, synthetic test matrix, muted catch-up
sequence, fallback boundary, and non-goals are defined in
`docs/v2.19-permanent-receiver-readiness.md`. On 2026-09-18, a dedicated muted
Grafana IRM integration accepted four synthetic payloads but created two
independent firing groups for the duplicated unavailable event and two
independent resolved groups for the recovery and its duplicate. The direct path
therefore failed hard gates 1 through 3, and the thin durable adapter is now the
selected boundary.

The adapter was subsequently implemented and accepted as stable v2.19. On
2026-09-20, a separately gated post-release canary delivered one fresh ordered
`Trigger` and `Resolve` pair through the adapter and Grafana Cloud IRM, and the
owner confirmed one email notification. An earlier invalid-authorization
attempt failed closed as one retained HTTP `403` dead letter; it was not
retried, deleted, or reclassified. Both delivery workers were disabled again.
The sanitized sequence and claim limits are recorded in
`docs/v2.19-provider-canary.md`.

## Decision 28: Record Provider Dead-Letter Review Without Mutating Delivery History

Decision:

Expose bounded provider dead-letter metadata through a separately authorized
internal receiver API and record an append-only operator review for each
terminal provider message. A review is an acknowledgement of completed human
investigation, not a delivery-state transition: it must not replay, delete,
retry, reclassify, or unblock the source message.

Use a caller-supplied UUID idempotency key for the review request. The same key,
message, operator identifier, and reason return the original review; reuse with
different intent conflicts. Permit only one review per provider message. Keep
the boundary disabled by default, use authorization distinct from ingestion and
provider delivery, and never expose the credential to browser code.

Decision date: 2026-09-21.

Reasoning:

- The retained v2.19 HTTP `403` is historical evidence of a failed-closed
  provider attempt. Changing its state would weaken that evidence and could
  release later work whose ordering still depends on the terminal predecessor.
- An append-only review proves that the retained row was investigated without
  pretending it was delivered or making an uncertain retry safe.
- Separate authorization limits the blast radius of an operations credential
  and lets the public receiver ingress remain restricted to one event-ingestion
  POST route.
- Stable tuple pagination and minimal projections keep inspection bounded and
  avoid disclosing provider payloads, receiver credentials, or raw responses.
- Database uniqueness plus transaction-scoped advisory locks makes exact
  retries and concurrent review attempts deterministic.

Alternatives considered:

- Reuse the provider outbox status as the review marker. Rejected because it
  conflates delivery truth with human workflow and would rewrite historical
  state.
- Replay the stale trigger after correcting authorization. Rejected because its
  incident had already recovered and replay could create a false current alert.
- Delete the retained row after manual inspection. Rejected because it removes
  evidence and silently changes the per-incident ordering boundary.
- Expose the receiver operations credential directly to the Operator browser.
  Rejected because `GoldSrcOps.Web` is an OIDC BFF and protected downstream
  credentials must remain server-side.

Implementation status:

The additive review relation, internal list/detail/review API, independent
disabled-by-default authorization, and PostgreSQL integration coverage are
implemented locally for v2.20. The source dead letter remains terminal. The
Operator BFF projection, deployment secret wiring, container/restore evidence,
and target rollout remain separate review gates documented in
`docs/v2.20-provider-delivery-operations.md`.

## Decision 29: Manage Initial Game Rules As A Fixed Host Profile

Decision:

Install the first persistent Counter-Strike 1.6 match rules and map rotation as
one fixed, versioned, credential-free host profile. Keep application, rollback,
and target verification in the existing game-host operations boundary. Do not
give the GoldSrcOps API or Web host SSH credentials, filesystem access, or an
arbitrary `server.cfg` editing surface.

Require an exact pre-profile backup, content hashes for both active and rollback
inputs, one stop/install/start transition, current-invocation load markers, and
the existing active-but-boot-disabled service boundary. Reject an active plugin
pilot, missing maps, occupied paths, or drifted runtime files before mutation.

Decision date: 2026-09-22.

Reasoning:

- The playable MVP benefits from durable rules and rotation, but remote file
  management would add a privileged transport unrelated to the current control
  plane contract.
- A fixed profile is reviewable, reproducible, and cannot carry a credential or
  arbitrary console command supplied by a browser.
- Exact active and baseline hashes distinguish safe rollback from a reinstall
  or a best-effort rewrite after drift.
- Keeping plugins out of this transition preserves the accepted plugin-free
  runtime and leaves the larger Metamod-R/AMX Mod X boundary separately gated.

Alternatives considered:

- Send a semicolon-separated cvar batch through raw RCON. Rejected because it
  is not durable across restart and weakens the typed command boundary.
- Add SSH or SFTP access to the control plane. Rejected because it broadens the
  BFF and API secret boundary into host administration.
- Activate the dormant plugin stack together with the profile. Rejected because
  configuration and native-plugin failures would share one rollback surface.

Implementation status:

The local v2.23 workflow renders `public-classic-v1`, verifies the five map
files before mutation, binds the active and rollback bytes into one marker, and
uses one restoration path for apply failures and explicit rollback. The fixed
profile assigns itself as ReHLDS `mapchangecfgfile`, so its reviewed cvars are
re-applied after ReGameDLL executes its vendor `game.cfg` during map activation;
the workflow does not edit vendor configuration or the systemd unit. Repository
smoke covers the plan, rendering, map-change hook, ordering, secret exclusion,
boot-disable invariant, and interrupt traps. On 2026-09-22, merged revision
`1d7178c` passed live apply, external A2S and authenticated RCON inspection,
one audited map transition with post-transition rule verification, and active
rollback. The live host was intentionally restored to the verified baseline;
the subsequently approved activation of final `main` revision `3716ce6` left
the accepted profile active with external and host invariants verified. Details
and claim limits are documented in
`docs/v2.23-managed-server-profile.md`.

## Decision 30: Enable Game Boot Startup Only Behind The Accepted Profile Guard

Decision:

Permit `goldsrcops-gameserver.service` to become boot-enabled only while the
accepted `public-classic-v1` profile is active and a read-only systemd pre-start
guard binds the runtime, base unit, public configuration, profile, mapcycle,
drop-in, and guard bytes to reviewed markers. Keep the game-event agent and
automatic host reboot disabled.

Record guard rejection as a logged, non-restartable skipped start. Changing
boot policy must not stop or restart the current game process, and profile
replacement or rollback must first restore the prior active/disabled boundary.

Decision date: 2026-09-22.

Reasoning:

- A persistent public MVP should recover after a planned reboot without waiting
  for an interactive operator session.
- `ConditionPathExists` alone proves presence, not integrity; the accepted
  profile and its exact map-change reapplication hook need a fresh check before
  every unattended start.
- A dedicated guard keeps boot safety on the game host and does not introduce
  SSH credentials or arbitrary host control into the application plane.
- Separating service enablement from automatic host reboot preserves an
  explicit maintenance window and post-reboot acceptance gate.
- A fixed `ExecCondition` rejection exit status prevents deterministic drift
  from entering the ordinary bounded restart policy intended for unexpected
  runtime failures.

Alternatives considered:

- Run `systemctl enable` against the existing unit without another guard.
  Rejected because startup would bypass the marker and profile hash checks used
  during controlled activation.
- Start the game from the control plane after each reboot. Rejected because it
  introduces privileged remote host control and makes control-plane
  availability part of game recovery.
- Enable the game-event agent together with the game. Rejected because its
  identity, spool, producer, and delivery lifecycle remains a separately gated
  boundary.
- Allow unattended host reboot after security updates. Deferred because host
  reboot scheduling and post-reboot evidence are distinct from game-service
  startup policy.

Implementation status:

The v2.24 workflow renders the fixed drop-in, rewrites only the recorded
autostart field and dependent active-profile hash, preserves exact rollback
markers, installs itself as the immutable guard, and checks that enable/disable
does not change the running invocation or restart count. Repository smoke,
including `systemd-analyze`, covers the local contract. Merged revision
`2928522` passed hash-bound target apply, a controlled reboot, the installed
guard, zero-restart service recovery, and independent A2S and authenticated
RCON acceptance on 2026-09-22. The retained limits are defined in
`docs/v2.24-guarded-gameserver-autostart.md`.

## Decision 31: Separate The Advertised Game Endpoint From Server Inventory

Decision:

Publish one optional game-server join projection using a deployment-configured
public name, host, port, and selected inventory server ID. Read current map,
occupancy, and freshness from that enabled server's A2S state, but never copy
its inventory name, host, query port, notes, credentials, or provider metadata
into the anonymous response.

Treat an entirely absent configuration as feature-disabled. Reject partial or
invalid configuration at startup. Return no join projection when the selected
server is missing or disabled, and map stale online observations to unknown.

Decision date: 2026-09-22.

Reasoning:

- A visitor needs a direct connection path, but inventory addresses belong to
  the operator boundary and may be private or change independently.
- A separate advertised endpoint makes the publication decision explicit and
  reviewable without changing the server entity or adding a migration.
- Reusing the bounded A2S projection avoids a second polling path and keeps the
  displayed map and occupancy consistent with existing monitoring evidence.
- Fail-closed partial configuration prevents a typo from publishing an
  incomplete or unintended endpoint.

Alternatives considered:

- Expose `Server.Host` and `Server.QueryPort` directly. Rejected because those
  are inventory fields, not an explicit public-advertising decision.
- Store public endpoint fields on the server entity. Deferred because one
  deployment-level public endpoint does not justify schema and operator CRUD
  expansion in the MVP.
- Hard-code the accepted game-host address in Web. Rejected because it couples
  presentation to target topology and makes address rotation a source change.

Implementation status:

The v2.25 implementation adds a minimal anonymous API response, optional
validated configuration, a responsive join section, a Steam deep link, a
copyable console command, and boundary-focused automated coverage. Production
configuration, DNS selection, immutable rollout, and one external connection
remain the separate R1 target gate described in
`docs/v2.25-public-server-join.md`.

## Decision 32: Bound Gameplay Intake Before Persistent Activation

Decision:

Require the game plugin to inspect a fixed-capacity incoming spool before it
creates each anonymous round event. Count every non-directory entry, including
temporary and unknown files, and suppress new publication when enumeration
fails, the configured bound is invalid, or the bound has been reached. Do not
delete queued evidence to make room.

Expose the companion agent's local state through one versioned,
machine-readable aggregate snapshot. Keep that snapshot free of payload,
identity, path, endpoint, credential, map, and player data. Treat the snapshot
as input to later host policy rather than as a Boolean readiness contract.

Decision date: 2026-09-23.

Reasoning:

- A long-lived producer must remain bounded when the importer, SQLite, OAuth,
  network, or API path is unavailable.
- Applying backpressure before UUID allocation and file creation avoids a
  second unbounded cleanup workflow and preserves every already committed
  record for reconciliation.
- Counting temporary and unknown files fails closed on interrupted or drifted
  producer state instead of assuming only canonical records consume capacity.
- A stable JSON snapshot lets a future systemd guard and owner-only probe use
  the same aggregate facts without parsing human text or reading SQLite
  directly.
- Startup reconciliation needs to process transient receipt, accepted,
  processing, and in-flight states, so a naive non-zero-means-unhealthy check
  would prevent the mechanism that repairs those states.

Alternatives considered:

- Delete the oldest incoming record when full. Rejected because it silently
  discards undelivered gameplay evidence.
- Rely only on the SQLite queue capacity. Rejected because files accumulate
  before SQLite import while the agent is stopped.
- Add player or event detail to the status snapshot. Rejected because host
  readiness needs aggregate state only and detailed gameplay remains behind
  the authenticated Reader projection.
- Enable the producer and agent across boot in the same slice. Deferred because
  the accepted game boot guard currently proves a plugin-free runtime; overlay
  integrity, boot ordering, identity, rollback, and live-round acceptance form
  a separate R3 boundary.

Implementation status:

The v2.26 local increment adds the bounded producer cvar and directory check,
extends the aggregate status command with schema version 1 JSON, and covers the
new contracts with focused .NET tests plus pinned AMX Mod X/ReAPI compilation.
No production activation or host policy change is part of this decision.

## Decision 33: Keep Persistent Gameplay Services Independent And Hash-Bound

Decision:

Promote the accepted `public-classic-v1` game profile to persistent gameplay
telemetry through a dedicated plan-first host workflow. Reuse the reviewed
v2.11 spool-only transition, then bind both the game and companion agent to
exact persistent-policy hashes with separate `ExecCondition` guards. Enable
both units across boot without `Requires` or `PartOf` coupling.

Own one active rollback that disables producer intake and both boot entries,
stops the agent and game, atomically moves complete local SQLite and producer
spool state into an owner-only rollback record, executes the existing pilot
rollback, and restores the exact prior `guarded-autostart-v1` bytes.

Decision date: 2026-09-23.

Reasoning:

- Game availability must not depend on OAuth, network, delivery, queue, or
  companion-agent health.
- A persistent plugin overlay changes the accepted boot guard, so both active
  content and systemd policy need exact hash verification before startup.
- Reusing the spool-only pilot keeps identity, secret transport, overlay, and
  original game-tree restoration inside the already reviewed transition.
- Moving unresolved state into the same-filesystem rollback record preserves
  evidence without deleting or automatically replaying uncertain work.
- Separate service enablement allows either unit to fail closed without causing
  a cross-service restart loop.

Alternatives considered:

- Add the agent as a hard game-service dependency. Rejected because an external
  delivery failure would reduce public game availability.
- Extend the temporary pilot in place. Rejected because its deliberate
  boot-disabled and dormant-baseline contract remains useful for bounded
  rehearsal and rollback.
- Delete queue or spool state during rollback. Rejected because unresolved and
  uncertain work is evidence requiring explicit reconciliation.

Implementation status:

The v2.26 repository change adds `game-event-persistent.sh`, deterministic
smoke coverage, CI integration, and the operator contract. It does not mutate a
target host. Candidate publication, exact-bundle verification, target rollback
rehearsal, controlled reboot, and one-real-round acceptance remain separate R3
gates.

## Decision 34: Use Native Dictionaries For Player UI

Decision date: 2026-10-04.

Use AMXX `register_dictionary` and `%L` for the player addon instead of adding
a localization plugin. Keep `[ru]` and `[en]` translations in one UTF-8
dictionary shipped alongside the binary, with key/format parity and bounded
chat validation. Keep aggregate operator status machine-readable in English.

Respect the client's supported `lang`: `ru` or `en`. A missing value selects
Russian; an unsupported value selects English. An explicit language choice
in `/menu` is connection-local and does not write client configuration, change
global AMXX settings, alter another plugin's language or create a new vault.
After reconnect/map reload, use the client's preference again.

The connection-only persistence policy above is superseded by Decision 35 for
verified Steam identities; dictionary, fallback and client-config rules remain.

Cache one menu per supported language, preserve the existing gameplay commands
and cooldowns, and delegate map actions to their owning addon through fixed
AMXX commands. Localize those addon messages separately when needed.

The supplemental installer owns exactly one additional hash-bound dictionary
under `data/lang`. Schema-2 weapon packages/receipts include it; legacy schema-1
weapon and map packages remain supported. Rollback restores the prior
dictionary or removes only the newly owned file, while player storage remains
unchanged. Do not chmod or recreate the existing vault to install translations.

## Decision 35: Separate Player Preferences From Statistics

Decision date: 2026-10-05.

Store the explicit language override and primary/pistol indices in a separate
schema-1 nVault, using the same canonical Steam identity validation as saved
stats. Never migrate, reset or append preference fields to the statistics
record. Unknown/shared identities retain connection-only choices; nicknames
and addresses are not identity fallbacks.

Joining reads but does not create a default record. Save only an explicit menu
selection, with bounded canonical values and readback. Load untouched fields
on late authorization while retaining choices already made in this connection.
Reject duplicate connected identities and malformed records without overwriting
them. Failed readback blocks further writes for the connection; unavailable
storage does not prevent session menus or respawn loadouts.

The existing read-only language native exposes the effective restored choice
to the map addon. Client configuration, global AMXX language, rank thresholds,
statistics format and inventory timing stay unchanged. Reverse upgrade to the
accepted addon ignores but retains the separate preferences vault; deleting or
rewriting it is not part of installation or rollback.

## Decision 36: Persist HUD In A Separate Preference Record

Decision date: 2026-10-08.

Store explicit HUD state in the existing preferences nVault under
`hud:<canonical preference key>`, with exact schema-1 values `1 0` for enabled
and `1 1` for disabled. Keep the language/weapon and statistics formats unchanged.
Addon 0.16.0 ignores the new namespace while retaining it, so reverse upgrade
needs no player-data migration, reset or vault restore.

Reuse canonical Steam identity and connected-owner guards. Joining reads without
creating defaults; late identity preserves an explicit session toggle. HUD writes
use exact readback and block after an uncertain failure until reconnect. Invalid
records remain intact. A blocked base preference identity cannot be bypassed,
while a HUD-only failure does not block separate language/weapon writes.

Report saved/session status independently for HUD and language/weapons. Package
the plugin and matching RU/EN dictionary together and reverse both on rollback.
Rendering and menu inspection do not write player state.

## Решение 37: Закрытый снимок игровых vault и отдельная проверка восстановления

Дата решения: 2026-10-08.

Сохранять статистику и preferences вместе с их журналами только при остановленном
игровом процессе. Низкоуровневое сравнение байтов не заменяет согласованное окно
обслуживания. Manifest фиксирует отсутствие журнала явно; форматы игровых
записей остаются неизменными.

Использовать существующий зашифрованный off-host restic backend через control-plane,
без копирования credentials на игровой хост. Отдельные host/tag/path и общая
recovery-блокировка отделяют player-data от PostgreSQL retention. Первая версия
ручная, без автоматического удаления snapshot или остановки игры по расписанию.

Восстанавливать только точный snapshot с ожидаемым хешем в новый закрытый каталог.
Не заменять рабочие vault и не смешивать файлы разных снимков. Побайтовый readback,
проверка настоящим движком и production acceptance - отдельные результаты.
Автоматическое повторение неизвестной загрузки и production restore запрещены.
Процедура и ограничения описаны в [игровом backup runbook](game-player-data-backup.md).

## Решение 38: Недельный backup не повторяет неопределенные side effects

Дата решения: 2026-10-08.

Выбранное владельцем окно - воскресенье, 04:00 Europe/Moscow, при пустой игре.
Реализация проверяет окно и A2S перед stop, не догоняет пропуск после загрузки
хоста и не переносит занятую попытку на произвольное время. Дата слота служит
идентичностью попытки; незавершенная запись блокирует следующие недели до
ручной сверки. Успешная передача байтов и приемка настоящим движком остаются
отдельными результатами.

Scheduler размещается на control-plane, где уже находится restic configuration.
Новый ограниченный machine SSH identity должен разрешать только фиксированный
capture/status/bundle dispatcher на игре. Личные ключи и backup credentials на
игру не переносятся. Новая граница доступа устанавливается только после
отдельно одобренного R3 bundle.

Возраст успешной копии отсчитывается от capture, не от запуска timer или
пропущенной попытки. Weekly schedule не обещает RPO в семь суток при занятом
сервере. Snapshot deletion и автоматическое снятие блокировок не добавляются.
См. [weekly backup runbook](game-player-data-schedule.md).

## Решение 39: Наблюдение backup независимо от выполнения backup

Дата решения: 2026-10-09.

Читать закрытый control-plane ledger и фиксированные systemd properties
отдельной минутной службой без backup lock, SSH к игре или обращения к restic.
Передавать только числовую проекцию через внутренний OTLP/HTTP receiver
существующего Collector. Новые credentials и публичный endpoint не нужны.

Ошибочный sample целиком недостоверен; его отдельный heartbeat позволяет
отличить ошибку данных от отсутствующего наблюдателя. Prometheus вычисляет
свежесть по исходному capture timestamp и не считает повторяемые старые gauges
новым наблюдением. Обычный skipped-busy не ошибка и не обновляет capture time.

Незавершенная попытка требует сверки после выхода backup service; выполняющаяся
попытка имеет конечный срок. Мониторинг не удаляет pending и не инициирует retry.
Предупреждения пока видны только в Prometheus/Grafana по решению владельца.
Отказ всего monitoring stack остается за пределами этой доставки.
См. [runbook мониторинга](game-player-data-monitoring.md).


## Decision 40: Overall Player Leaders Use A Rebuildable Local Index

The overall leaderboard derives its counts from the existing schema-1 statistics
vault. At map initialization, bounded readers collect canonical keys from the
vault and pending journal before native nVault recovery consumes the journal.
The native recovered values are authoritative. The in-memory index is disposable;
no alternate totals, migration, live file scan or new backup file is introduced.
Uncertain source data or capacity overflow makes the whole table unavailable.

Ordering is kills descending, deaths ascending, then canonical key for stable
ties. Only ten rows are exposed; identities remain private. A shared five-second
cache and an independent command cooldown bound repeated display work.

Names use an additive namespace in the existing preferences vault, recorded once
per authenticated connection when changed. Existing stats, preferences and HUD
records remain compatible with addon 0.18.0. Unknown legacy names have an explicit
localized fallback. The existing two-vault backup continues to cover the data;
engine recovery and a reverse-upgrade exercise are required for this R2 change.
See [the v2.52 record](v2.52-player-leaderboard.md).

Personal standing uses the same five-second score snapshot as the top ten.
Its denominator includes every eligible saved score, not just connected players
or visible rows. A bounded scan applies the same comparator; newly saved first
scores report pending until that snapshot advances. This adds no persistent
record or scoring rule. See [the v2.53 record](v2.53-player-standing.md).


## Decision 41: Saved Streak Records Use An Additive Player Namespace

Keep the best recorded eligible kill streak under `streak:<canonical player key>`
in the existing preferences nVault, alongside HUD and name metadata. The exact
schema-1 value is `1 N`, with a bounded nonnegative counter. Existing statistics,
language/weapon, HUD and name records retain their formats. Addon 0.20.0 ignores
but retains this namespace; the existing two-vault backup covers the new data.
No new storage file, migration or backfill is needed.

Only living enemy-human kills can advance a record. Count the persistent life
from the point a verified, unique connected identity and its storage become
available; do not import preceding unknown-identity kills or reconstruct past
records from accumulated totals. Any death ends this life counter. Disconnect,
map change and process restart clear active counters while retaining the record.
The saved maximum is independent of map best and does not affect rank ordering.

Joining and reading do not create a default record. Write only a strict increase,
require exact readback before announcing success, and block further record writes
for the connection after an uncertain result. Reconnect reads actual stored state
without replaying the attempted event. Corrupt records remain intact and unavailable;
record failure does not block separate preferences or statistics. The existing
preference identity guard remains authoritative, including duplicate ownership
and blocked base records. Record feedback is private and replaces a coincident
3/5/10 streak message. See [the v2.54 record](v2.54-saved-streak.md).

## Decision 42: Public Leaderboard Reads The Authoritative Addon Cache

Expose the existing `/topall` snapshot through one fixed read-only RCON command,
not a second scoring pipeline or direct vault parser in the control plane.
Transfer at most ten rows as a versioned ASCII frame with strict UTF-8 hex names,
complete framing and source timestamps. Private tie-break keys stay in the addon.
The existing registered server and external RCON secret reference are reused.

A default-off API worker polls only the configured public server once per minute,
with bounded transport and no queue or database writes. Anonymous HTTP requests
read a process-local sanitized projection and cannot trigger a game request.
A failed attempt makes the prior snapshot stale; source unavailability clears it,
and a one-day ceiling hides retained rows. Static SSR Web encodes names and
shows explicit fresh, stale, empty and unavailable states. Restart begins empty.
This is a public pilot, with no persistent leaderboard history or real-time promise.
See [the v2.57 contract and recovery boundary](v2.57-public-leaderboard.md).

The public page may progressively refresh its existing SSR results through a
bounded anonymous same-origin GET with credentials omitted. It does not add
interactive server circuits or browser access to the API. Visible-tab reads
are serialized and timed out; monotonic browser age downgrades retained data
between responses. A normal SSR reload remains available without JavaScript.
See [the v2.59 refresh boundary](v2.59-leaderboard-refresh.md).


## Decision 43: Refresh Public Connection Status Without Browser API Access

The player guide reuses the public A2S-derived join projection through bounded,
credential-free same-origin SSR reads. Keep the existing static rendering and
polling source; no browser API endpoint or interactive server circuit is needed.
Server-computed observation age advances by monotonic browser time. Expiration
or a transport failure removes current map/population claims, while confirmed
configuration unavailability removes connection controls. Preserve existing
controls/focus when applying a successful address update; retain normal SSR
reload without JavaScript. See [v2.60](v2.60-play-status-refresh.md).

The public dashboard follows the same bounded SSR-read model in
[v2.68](v2.68-public-status-refresh.md), preserving the selected history window.
Track aggregate and advertised-server observation age separately; aggregate
last-observed time does not prove that every server has a fresh observation.
Keep historical counts labeled as the last snapshot, expire current availability
claims after 180 seconds, and preserve connection configuration on a transient
join-projection failure. Replace only validated display regions while retaining
navigation, connection controls, focus and scroll.

## Decision 44: Claim Addon Transitions Through Baseline Acceptance

Use one hash-bound operator workflow for an enabled schema-2 addon update.
Reuse the existing installer and baseline helper; keep schedule, backup and
transition locks across the operation, passing the same transition descriptor
to the installer. Record intent before every service/file effect. A completed
failure may restore only a verified predecessor and reconcile its baseline;
unknown outcomes retain a pending claim and block later updates and scheduled
capture. Never restore player data to make an addon rollback pass. Runtime
acceptance is a separately reviewed, hash-pinned read-only probe for both
artifacts. Host acceptance does not replace external monitoring or client
acceptance. See [v2.64](v2.64-addon-upgrade-workflow.md).

## Decision 45: Keep Public Page Language In The URL

The public status page, player guide and leaderboard use a bounded RU/EN query parameter and a
shared Web resource catalog. Russian remains the default. Preserve language in
links between these pages and in their anonymous refresh reads, including
normal navigation without JavaScript. Do not change request culture, BFF
sessions, API contracts, browser storage or the independent in-game preference.
Pass static translated refresh messages through encoded HTML attributes and
reject a refresh response whose page language differs from the open document.
The status page preserves its bounded history window when switching language.
Shared public navigation and footer use the same language; Operator content
remains English. See [v2.66](v2.66-public-language.md) and
[v2.67](v2.67-public-status-language.md).

## Decision 46: Select The Linux CI Distribution Explicitly

Use `ubuntu-24.04` for Linux jobs in CI, image publication and availability
workflows. Successful runs inspected on 2026-10-12 used this image family.
Keep the existing Windows addon compilation branch unchanged. A distribution
upgrade requires a reviewed workflow change and relevant CI evidence.

The label pins the Ubuntu release, not the hosted image revision or every
installed tool. GitHub continues to update the image within that release.
See [runner baseline evidence](ci-runner-baseline.md).

## Decision 47: Measure Complete Public API Reads In Web

Keep public read telemetry in the Web host, around the shared request and JSON
read boundary. HTTP header timings alone do not represent the delay seen by a
server-rendered page. Export only fixed operation/outcome tags and a duration
histogram through the existing private OTLP Collector. Treat caller cancellation
and optional missing projections separately from failure. Do not expose metrics
or protected API access in the browser.

Web may join the internal telemetry network while retaining edge as its preferred
egress gateway. Collector availability must not gate Web startup or page reads.
Dashboard rates and quantiles are passive traffic observations, not an availability
or SLO claim. See [the v2.72 contract](v2.72-public-api-observability.md).

## Decision 48: Bound Exact Player Search At API And Addon

Search saved nicknames through a separate default-off, read-only addon command
and API port. Use exact case-sensitive UTF-8 names without public player IDs.
Send query text only in a bounded POST body; never put it in URLs or telemetry.
Bind transport to the existing advertised server and its credential, validate
nonce/name correlation and complete frames, and preserve duplicate results.

Keep one in-flight API lookup, a ten-second admission interval without a queue,
and successful results for at most 60 seconds. HTTP admission precedes body
parsing; the addon independently enforces the game cooldown. A failed or cancelled
attempt does not reset admission or authorize retry. Missing/old source data is
unavailable, not a successful empty result. Multiple API replicas require shared
admission before search is enabled. See [the API contract](player-search-api.md).

## Decision 49: Add Substring Search As A Separate Addon Protocol

Extend Decision 48 with the explicit `goldsrcops_player_lookup_v2` command and
wire version 2. Preserve v1 exact matching. Both commands share admission,
source flags and the same bounded in-memory index; no second persistent or
folded-name index is introduced. Require at least three strict UTF-8 scalars
within 31 bytes and use the fixed ASCII/Russian case map, leaving other symbols
literal. Return each matched record's actual name and retain score/private-key
ordering without deduplication or public identity keys.

The API extension explicitly selects the mode, validates the matching version
and separates cache keys while sharing admission. Web exposes both modes with
exact as the default, preserves the legacy exact request body and validates
returned names independently. Its static SSR selector preserves manual retry,
shared cooldown and privacy boundaries. See [API modes](player-substring-api.md)
and [Web modes](player-substring-web.md). Missing v2 support must not
trigger an automatic fallback or reinterpretation as an empty result. See
[the addon contract and verification](player-substring-addon.md) and [the complete proposed integration
contract](player-substring-search-feasibility.md).

## Decision 50: Keep Real-Client Acceptance Tooling In The Repository

Own the reusable client runner, fixed command protocol, signed-update logic,
isolated fixture helper and policy tests with the product source. Keep their
contracts and changes reviewable alongside the addon UI they exercise. Do not
ship licensed game data, machine profiles, keys, installed state or raw evidence
through Git or the public control plane.

Separate offline policy verification from target provisioning and real-client
acceptance. A bundle generator does not create authority to install accounts,
tasks, firewall access or a new trust engine. Preserve exact target/session and
predecessor pins, one-attempt dispatch, bounded runtime, owned-window input and
independent cleanup evidence. CI cannot establish that a rendered client passed;
retain the operator review gate described in [the client lab runbook](client-lab.md).

## Decision 51: Separate Archive Triggering From Its Existing Writer

Design selected on 2026-11-14. See the subsequent
[cutover](archive-trigger-rollout.md#accepted-candidate-and-stable-publication)
and [2.132.1 acceptance](archive-trigger-progress.md#21321-r3-acceptance-on-2026-12-08).
Use one bounded external timer on the control plane to dispatch the existing
GitHub Archive workflow. Retain hosted runner execution, current exporter and
Grafana/B2 credential placement. The seven-day assessment found prompt execution
after creation but multi-hour gaps between scheduled runs; it did not meet the
selected three-hour automatic-success age objective.

Do not introduce a fallback writer or mistake a dispatch response for an archive
receipt. Persist a claim before each single attempt, reconcile uncertain POSTs
and PUTs, coalesce missed slots within the existing 24-hour bound and switch
automatic ownership only after draining the prior path. Manual maintenance must
not overlap automatic admission. Preserve independent Recovery and source
completeness as separate checks.

The timer is independent of GitHub cron, not of the control-plane host or GitHub
API/runners. It does not alter Decisions 19/20: the primary probe and independent
stored evidence remain outside the product hosts. A fully independent executor
is deferred until the measured API/runner behavior or required failure boundary
justifies new hosting and secret distribution. See the
[assessment](archive-trigger-decision.md) and
[implementation/rollback plan](archive-trigger-implementation-plan.md).

## Decision 52: Install Process-Durable Player Storage As A Verified Pair

Selected on 2026-11-18 from the approved
[R3 plan](player-data-durability-rollout-plan.md). Addon 0.40.0 requires native
process contract 1, so its production delivery unit includes the exact addon
and nVault binaries, corresponding source and predecessor hashes. Keep the old
standalone installer blocked rather than weakening its dependency guard.

Freeze the receipt and full before/after backup baseline from reviewed inputs.
Change only the module, plugin and paired receipt rows; preserve identical
repeated invariants and reject conflicting duplicates or unrelated drift.
Use one claimed operation under the established locks and matching pending
marker. Never start a mixed pair or replay an uncertain side effect.

Rollback returns exact predecessor binaries/static metadata while retaining
latest valid player data. Restoring an older data snapshot is a separate
decision. Closed-byte identity, private semantic equality after checkpoint,
independent backup readback and runtime/module identity are separate gates.
Keep the ordinary backup format and process-only durability boundary unchanged.
See the [installer contract and local verification](paired-player-storage-installer.md).

## Decision 53 - Separate a hosted game time from observed occupancy

[Next game](next-game.md) is a single operator-confirmed invitation per
inventory server. Expose only its UTC start on the existing public join
response for the enabled target. Keep the revision and operation ID on
the protected path for concurrency checks and readback after an
uncertain result. Expire the invitation at read time, 30 minutes after
the start. Cancellation retains the revision so a delayed write cannot
recreate the first announcement.

Only observed population determines available places. An invitation
cannot reserve a slot, change monitoring, dispatch a game command or
count as attendance. Agreement stays in the participants' own chat.
