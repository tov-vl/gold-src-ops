# Production Observability

## Status

The repository-side v2.3 observability contract and its first target rollout
are complete. On 2026-09-02, signed candidate `v2.3.0-rc.5` was deployed by its
verified image digest. The private Collector, Prometheus, and Grafana services
passed production preflight, health, metric-path, provisioning, and host-network
checks. Sanitized target evidence remains outside Git in the root-only
`/var/lib/goldsrcops/evidence` directory.

## Data Path

The production path is deliberately private:

```text
GoldSrcOps API
  -> OTLP gRPC :4317
Player backup monitor (control-plane host)
  -> OTLP HTTP :4318 (v2.51 configuration)
OpenTelemetry Collector
  -> Prometheus exporter :9464
Prometheus :9090
  <- Grafana :3000

Prometheus also scrapes Collector internal telemetry on :8888.
Collector health is available on :13133.
```

All observability ports exist only on the internal Docker `telemetry` network.
They are not published on the host and Caddy does not route them. The
API keeps the `edge` network as its egress gateway and uses the telemetry
network only to send OTLP metrics.

The authenticated API `/metrics` endpoint remains available for v2
compatibility, local development, and rollback. Production Prometheus does not
scrape it, so direct and OTLP observations are never added together.

## Components

`ops/production/deployment.env.example` is the source of truth for reviewed
image references. The current contract pins these releases by multi-platform
digest:

- OpenTelemetry Collector Contrib `0.159.0`;
- Prometheus `3.14.0`;
- Grafana `13.2.1`.

The Collector accepts OTLP gRPC and private OTLP/HTTP metrics, applies a memory
limiter and batching, and exposes a private Prometheus target. Prometheus retains at most 15
days or 1 GB, whichever limit is reached first. Grafana provisions one immutable
Prometheus datasource, the `GoldSrcOps Operations` dashboard and the v2.51
player-backup dashboard from tracked files. Prometheus and Grafana data use
named volumes; Collector state is ephemeral.

## Secret And Access Boundary

Create `GOLDSRCOPS_GRAFANA_ADMIN_PASSWORD_FILE` outside the repository with a
unique generated password. On the Linux target, the file must be owned by UID
`472`, use mode `0400`, and contain only the password. Do not place it in the
environment file, shell history, logs, or deployment evidence.

Anonymous access, self-registration, analytics reporting, core update checks,
plugin update checks, and startup plugin downloads are disabled. The reference
deployment does not expose Grafana through Caddy. Open an SSH tunnel only for
the operator session that needs it:

```powershell
ssh -N -L 3000:<GOLDSRCOPS_GRAFANA_IP>:3000 <operator>@<control-plane-host>
```

Then browse to `http://127.0.0.1:3000` and sign in as `admin`. Close the SSH
session when finished. Do not add a temporary Docker port publication or a
public firewall rule.

## Deployment And Verification

Run the full production preflight before changing the runtime:

```powershell
sudo pwsh -NoProfile -File ./ops/production/preflight.ps1 `
  -EnvironmentFile /etc/goldsrcops/deployment.env
```

After the existing backup and migration gates pass, start or update the runtime
from the reviewed source tree:

```powershell
sudo docker compose `
  --env-file /etc/goldsrcops/deployment.env `
  --file ./ops/production/compose.yml `
  --profile runtime `
  up --detach --remove-orphans
```

Check container health and bounded recent logs:

```powershell
sudo docker compose `
  --env-file /etc/goldsrcops/deployment.env `
  --file ./ops/production/compose.yml `
  --profile runtime `
  ps

sudo docker compose `
  --env-file /etc/goldsrcops/deployment.env `
  --file ./ops/production/compose.yml `
  logs --tail 100 otel-collector prometheus grafana
```

After at least two scrape intervals, query Prometheus from inside its container:

```powershell
sudo docker compose `
  --env-file /etc/goldsrcops/deployment.env `
  --file ./ops/production/compose.yml `
  exec -T prometheus wget -qO- `
  'http://127.0.0.1:9090/api/v1/query?query=up%7Bjob%3D%22goldsrcops%22%7D'
```

The result must contain one series with value `1`. In Grafana, confirm that the
provisioned datasource is healthy and that the Operations dashboard has recent
API and GoldSrcOps application data. Finally, rerun host readiness and retain
sanitized evidence that ports `3000`, `4317`, `4318`, `8888`, `9090`, `9464`, and
`13133` are not publicly listening.

In this topology, `up{job="goldsrcops"}` reports Prometheus reachability of the
Collector's application-export endpoint. It does not probe the public API and
must not be presented as API uptime. Continuous HTTP availability requires a
separate external black-box time series; until then, public health evidence is
explicitly sampled. The inactive objective and its measurement gate are recorded
in [service-level objectives](service-level-objectives.md).

### First Target Result

The first target rollout completed on 2026-09-02 from signed tag
`v2.3.0-rc.5`, revision
`58a74dafecb7eefe3b4f1e310347dbafb94d4b05`, and API image digest
`sha256:f146c61e5eba942fc40d27792088ec6666fb2605959429093930c30a43f7d639`.
Tag workflow
[#204](https://github.com/tov-vl/gold-src-ops/actions/runs/33631016313)
published and verified that image. The final Grafana outbound-update hardening
is recorded in
[pull request #62](https://github.com/tov-vl/gold-src-ops/pull/62) and was
validated by workflow runs
[#205](https://github.com/tov-vl/gold-src-ops/actions/runs/33635546123)
and
[#206](https://github.com/tov-vl/gold-src-ops/actions/runs/33635585889).

The target checks established all of the following:

- public liveness and PostgreSQL-backed readiness returned `200`;
- `up{job="goldsrcops"}` was `1`, and both GoldSrcOps polling and ASP.NET Core
  request metrics were present;
- the provisioned datasource reported `OK`, and dashboard
  `goldsrcops-operations` was provisioned with `editable=false`;
- the telemetry network was internal and non-attachable, with no Collector,
  Prometheus, or Grafana host port publication;
- all six runtime services had zero restart counts after rollout;
- only Grafana was recreated for the final configuration hardening, while the
  API, Collector, Prometheus, Caddy, and PostgreSQL containers were preserved;
- fresh Grafana startup logs contained no external plugin-update request or
  outbound update error after both update-check settings were disabled.

The owner-only target records are
`/var/lib/goldsrcops/evidence/observability-rollout.json` and
`/var/lib/goldsrcops/evidence/host-runtime-observability.json`. They contain no
credentials, bearer tokens, private endpoint values, or operator addresses.

## Failure Semantics

Collector, Prometheus, and Grafana are operational dependencies, not
transactional application dependencies. Collector loss can drop telemetry, but
must not make the API unready or stop polling, RCON dispatch, alert persistence,
dead-letter replay, or retention. The API does not wait for the Collector at
startup. Container smoke enforces this by stopping the Collector and rechecking
API readiness.

When telemetry is missing:

1. Check `docker compose ps` and the bounded logs for all three services.
2. Query `up{job="otel-collector"}` and `up{job="goldsrcops"}` in Prometheus.
3. If Collector is down, validate its tracked configuration with production
   preflight before restarting it.
4. If only application series are absent, verify the API OTLP settings and the
   `otel-collector:4317` network path; do not switch Prometheus to `/metrics` as
   an undocumented repair.
5. If Grafana is empty while Prometheus has data, verify the provisioned
   datasource UID `goldsrcops-prometheus` and dashboard UID
   `goldsrcops-operations`.

Configuration and provisioned dashboards are restored from the reviewed
revision. Prometheus history and mutable Grafana state are intentionally not
part of the PostgreSQL recovery contract. Their loss must be recorded, but it
does not block restoration of GoldSrcOps durable workflows.

## Player Backup Monitoring

The v2.51 configuration adds a read-only host observer, a private HTTP receiver,
a mounted Prometheus rule file and provisioned dashboard
`goldsrcops-player-backup`. Source configuration is separate from installation
evidence; see [v2.51 readiness](v2.51-player-data-monitoring.md).

Rules detect old or missing copies, disabled/missed schedules, failed or
unfinished attempts, invalid observations and missing monitor heartbeats.
A busy server alone does not alert. Current-state panels suppress expired or
invalid observations. These are Prometheus rules, not Grafana-managed rules:
Grafana displays the `ALERTS` series and does not send notifications.

The owner chose in-stack visibility only; direct delivery is deferred. Loss of
Prometheus/Grafana itself is outside this monitoring path. The
[monitor runbook](game-player-data-monitoring.md) defines installation,
thresholds, target acceptance and rollback without running a backup.

## Public Leaderboard Freshness

The API leaderboard worker emits bounded observations through the existing
`GoldSrcOps` Meter and Collector. Dashboard `goldsrcops-public-leaderboard` and
four pending warnings cover stale/unavailable data, stalled passes and missing
observations. Disabled and valid-empty states do not produce data warnings;
operator busy allowance expires after 15 minutes. Gauge aggregation selects the
current API resource before reading retained Collector data. The existing API
OTLP interval is 60 seconds; snapshot age describes that observation, which can
precede the latest public API snapshot. See the
[v2.58 contract](v2.58-leaderboard-monitoring.md) for metric names, thresholds,
recovery boundary and claim limits. Direct notification delivery remains deferred.

## Web public API reads

Web exports its bounded public-read histogram through the existing private OTLP
Collector. Production Web attaches to internal telemetry and edge, with edge as
its preferred gateway; Collector availability does not gate startup. Web exposes
no `/metrics` route. The exporter is disabled unless explicitly enabled and uses
a fixed 60-second interval and 30-second export timeout.

Dashboard `goldsrcops-web-public-api` shows complete reads including JSON, traffic,
p95, failures and cancellations. Only four operation labels and five outcomes are
accepted by the client call sites. Optional 404 and caller cancellation are not
API failures. Sparse traffic and missing observations do not prove availability;
see [the metric and recovery contract](v2.72-public-api-observability.md).

The v2.73 configuration adds the `PublicWebApiReadFailures` warning and estimated
15-minute read totals to that dashboard. The policy combines minimum traffic,
failures and ratio with a five-minute hold. It does not alert on missing passive
observations or deliver personal notifications. See the
[thresholds, diagnosis and recovery guide](web-public-api-alerts.md).

## Public play actions

JOIN-5 is off by default. When enabled, Web keeps five process-local
totals on the existing private metrics pipeline. Each accepted report
adds one to a single series. The only application label is `action`.

| Byte | Action | What counts |
|---|---|---|
| 1 | `guide_click` | Activating a play guide link from home or the leaderboard |
| 2 | `steam_click` | Activating a Steam link on home or the guide, even if Steam never opens |
| 3 | `command_copy` | The clipboard accepts the connection command |
| 4 | `invite_copy` | The clipboard accepts the localized invitation link |
| 5 | `help_open` | A visitor expands a connection troubleshooting answer, including a reopen |

Direct page loads, status refreshes, rank links, closing an answer and
manual copy fallbacks add nothing. A click does not establish that the
client launched or a player joined. Counts cannot identify distinct
people, reconstruct sequences, attribute a visit to a directory or
measure conversion. Repeat actions count. Clients can omit or forge
reports. Traffic from other clients and scripts can exhaust the shared
limit of 60 requests per ten seconds per Web process.

The public script makes one best-effort same-origin `POST /play/action`
with one byte of `application/octet-stream` and no query, credentials or
referrer. It never waits for the response before continuing the action
and never retries. Web requires `Sec-Fetch-Site: same-origin`, rejects
cookies, authorization and referrer headers, and bounds the read to two
seconds. It retains no event log, visitor key, address, command text or
invitation URL. No browser storage or external analytics service is used.

**Before enabling.** Deploy the [proxy rules](../ops/production/Caddyfile)
first. With only `log_skip`, Caddy 2.11.4 still recorded the request
in its error log when it could not reach Web. The Web site routes
both spellings of the action path to a named logger and excludes just
`http.log.error.play_actions` from the default log. Retain normal access
and error logs for other requests.

Run the [Compose checks](../tools/smoke/play-actions-compose.py). Rehearse
an unavailable upstream with the pinned proxy image in isolation. On the
running proxy, verify that test requests are absent from both logs while
guide requests are visible. Confirm no intermediary captures bodies.
Keep the private OTLP exporter enabled. Set
`GOLDSRCOPS_PUBLIC_PLAY_ACTIONS_WEB_ENABLED=true` only after those checks.
Compose passes it to Web as `PublicPlayActions__Enabled`. Recreate Web.
To stop, restore `false` and recreate Web. Keep both log exclusions for
stale tabs. Those reports receive an empty 404. Page links and clipboard
controls still work.

The [isolated Web rehearsal](v2.72-public-api-observability.md#verification-and-recovery-boundary)
checks that all five counters start at zero and reach Prometheus after
the Collector returns. For a complete week of observations, use

```promql
sum by (action) (increase(goldsrcops_web_play_actions_total{job="goldsrcops",service_name="GoldSrcOps.Web"}[7d]))
```

Treat the result as an estimate. Prometheus extrapolates across sample
boundaries. Check coverage, restarts and known test windows first.
The Web process retains totals across a Collector outage, but a restart
resets them and can lose unexported actions. Missing series mean unknown.
Compare the sample count, series count and resets for each action. A
replacement process can create a second series without a visible reset.
Old totals may remain visible after collection stops.

## Game-event agent diagnostics

The v2.96 operations package adds a passive observer of the existing agent status
contract. One fixed restricted SSH command returns bounded queue/spool counts and
worker-cycle evidence to the private OTLP pipeline. Dashboard
`goldsrcops-game-event-agent` suppresses invalid, future-dated or expired current
facts. Idle loop success is distinct from an accepted event. No direct notification,
worker restart or queue recovery is added. Installation was explicitly approved
and independently accepted on 2026-10-29; see
[the v2.96 record](v2.96-agent-monitoring.md) for runtime proof and rollback limits.

The v2.97 policy adds five held Prometheus warnings and separate dashboard
`goldsrcops-game-event-agent-alerts`, covering monitor/snapshot loss, worker state,
waiting age and dead-letter/spool problems. Idle and disabled states are explicit;
data warnings require fresh valid observations. There is no direct delivery or
automatic repair. The policy was installed and independently accepted on
2026-10-29 through a validated SIGHUP reload, preserving previous rules and runtime
identities. See [thresholds and recovery](v2.97-agent-alerts.md) for isolated
warning/recovery proof and the separate healthy-target acceptance.
