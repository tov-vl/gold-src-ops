# Availability Evidence Scheduler

The [accepted control-plane timer](../../docs/archive-trigger-rollout.md#accepted-candidate-and-stable-publication)
is the only automatic owner. At minute 53 it requests one GitHub-hosted export
via `workflow_dispatch`. The pinned writer reads a rolling 24-hour window
ending five minutes before the slot and uploads a content-addressed segment
to B2. Grafana Cloud Synthetic Monitoring produces the one-minute samples.
Overlapping exports cannot recreate missing source measurements.

The independent observer validates the projection of a verified claim and
its matching GitHub evidence. The wire name `HasScheduledSuccess` is retained
for compatibility. Ordinary manual runs, probes and reruns cannot establish
automatic freshness. Check [warnings and reconciliation](../../docs/v2.117-archive-reliability.md#first-checks-for-the-external-timer)
before considering any intervention. Keep [historical coverage limits](../../docs/archive-trigger-rollout.md#forward-archive-resumption-on-2026-12-05)
separate from [2.132.1 acceptance](../../docs/archive-trigger-progress.md#21321-r3-acceptance-on-2026-12-08).

## GitHub Environment

Create an environment named `availability-evidence-shadow` with deployment
history disabled for the workflow job. Select **Selected branches and tags**
and add one **Branch** rule with the exact pattern `main`, with no tag rules.
Do not rely on **Protected branches only** when branch protection is implemented
solely by a ruleset. Do not add a required reviewer because scheduled runs are
unattended.

In external mode keep `GOLDSRCOPS_AVAILABILITY_SCHEDULER_ENABLED` explicitly
`false`. A skipped legacy schedule event is expected. The
[admission checks](archive_trigger_workflow.py) require a matching external
request and the disabled legacy flag. Paused mode admits no writer.

Set this environment variable:

```text
GOLDSRCOPS_AVAILABILITY_EXPORTER_REVISION=<reviewed 40-character main commit>
```

The workflow checks out that exact revision and fails when the effective source
does not match. Advancing the revision is a reviewed operational action and must
not happen during an active evidence window without recording a new evaluator
revision.

Set these environment secrets without printing them in workflow logs:

```text
GOLDSRCOPS_AVAILABILITY_PRIMARY_PROBE
GOLDSRCOPS_GRAFANA_METRICS_URL
GOLDSRCOPS_GRAFANA_METRICS_USER
GOLDSRCOPS_GRAFANA_METRICS_TOKEN
GOLDSRCOPS_B2_S3_ENDPOINT
GOLDSRCOPS_B2_REGION
GOLDSRCOPS_B2_BUCKET
GOLDSRCOPS_B2_WRITE_KEY_ID
GOLDSRCOPS_B2_WRITE_APPLICATION_KEY
GOLDSRCOPS_B2_READ_KEY_ID
GOLDSRCOPS_B2_READ_APPLICATION_KEY
```

The Metrics API token remains `metrics:read`. The B2 reader and writer remain
separate, bucket- and prefix-scoped, and time-bounded where supported. The job
maps secrets only into the export step; checkout, SDK setup, restore, and publish
steps do not receive them.

Optional transport-failure enrichment maps these additional environment
secrets only into the export step:

```text
GOLDSRCOPS_GRAFANA_LOGS_URL
GOLDSRCOPS_GRAFANA_LOGS_USER
GOLDSRCOPS_GRAFANA_LOGS_TOKEN
```

Use a separate access policy with only `logs:read`, scoped to the reviewed
stack and `job=~"goldsrcops-api-.*"`. Create a 90-day token. Supply the Loki
HTTPS base URL and Logs tenant user from the stack's connection details.
Do not reuse the Metrics API credential. All three secrets must be set
together; absent settings preserve metrics-only behavior, and partial settings
fail closed in the exporter.

Before advancing the scheduled exporter pin, stage all three secrets in the
main-only environment and verify them with **Availability DNS Proof**. This
manual, read-only workflow uses its dispatched `main` SHA, independent of the
scheduled exporter pin. It has no B2 credentials and retains no raw artifact.

Create a short-lived HTTP diagnostic check targeting a deliberately
unresolvable `.invalid` hostname, never the production target. Use job
`goldsrcops-api-dns-validation`, labels `environment=validation`,
`role=diagnostic`, `monitor_revision=v2-4-dns-validation-001`, the existing
Frankfurt probe, a 60-second interval, and a 10-second timeout. After at least
three completed samples, disable the check. Allow five minutes for ingestion
and dispatch the proof with the exact UTC-minute end of a 15-minute window
covering those samples. It requires at least three distinct diagnostic slots,
all `dns_error` without HTTP status, then deletes the temporary segment.
This proves DNS classification only; other transport categories remain separate
live checks. A healthy primary export does not query Loki and cannot prove log
access.

After that proof, review the workflow mapping, advance the environment's
exporter revision to the reviewed main commit containing the Loki adapter, and
verify one serialized cycle. Record the effective revision before opening a new
shadow window. Keep the previous metrics-only pin while live verification is
incomplete; do not advance it merely because secret setup succeeded.

## Operation

The workflow serializes scheduled and manual runs through one concurrency group
with cancellation disabled. It performs exactly one `archive` attempt and never
uploads raw JSONL as a GitHub artifact. The runner removes its temporary segment
whether the cycle succeeds or fails.

For a separately reviewed manual catch-up, first follow the
[handoff procedure](../../docs/archive-trigger-rollout.md#stop-reconciliation-and-rollback)
and confirm no unresolved write remains. Use maintenance mode for a manual
write while the automatic owner is paused. Set `confirm_archive` to acknowledge
the single write. `window_end_utc` must
be an exact UTC minute no newer than the five-minute ingestion boundary;
`lookback_minutes` is limited to 60 through 1,440 minutes. A blank end time uses
the latest eligible minute.

Do not blindly rerun an archive after a timeout or other unknown upload outcome.
Use the read-only `rehearse` command with the expected digest to determine
whether the object committed. Do not run a manual writer while the scheduled
workflow owns the namespace.

Use the manual `Availability Evidence Recovery` workflow for an independently
executed recovery rehearsal. Supply the reviewed segment SHA-256 and its exact
UTC evaluation window. The workflow re-exports that immutable source interval,
builds an expected deterministic report, then downloads the archived segment
with the prefix-scoped read credential and compares the recovered report. It
does not receive the B2 writer credential, upload a GitHub artifact, or retain
the temporary evidence files.

Use the manual `Availability Shadow Audit` workflow to evaluate one completed,
contiguous 24-hour primary window. Supply an exact UTC end minute at least five
minutes old. The workflow builds the reviewed exporter revision, exports the
fixed shadow identity with Metrics and Loki read credentials, requires exactly
1,440 mature evaluated slots plus a met shadow-scale target, and emits only
sanitized aggregate counts. v2.119 additionally retains exact missing UTC slots,
precise neighbors within the selected primary window and optional coverage of
caller-reviewed requested Archive windows. See the bounded receipt input and
[claim limits](../../docs/v2.119-archive-completeness.md). Blank input reports
Unknown coverage; manual catch-up is separate from ordinary schedule freshness.
A mature slot without a canonical result remains a
bad `missing` outcome and consumes the target budget without invalidating the
population. The workflow has no B2 credential, does not archive or upload an
artifact, and deletes both the raw JSONL and evaluation report from the runner.
A passing audit proves evidence integrity and shadow-target attainment for that
bounded window. An integrity or target failure emits the same bounded aggregate
counts and validated diagnostics before failing closed. Neither result activates `API-01` or establishes
that an SLO was achieved.

Before starting a 24-hour shadow, review the exporter and observer revisions,
verify an ordinary automatic slot and independently recover its object.
Confirm the notification route using the approved evidence, then record the
start. Keep the existing automatic owner throughout the observation.
