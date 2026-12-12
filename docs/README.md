# GoldSrcOps documentation

[Repository home](../README.md) | [Roadmap](roadmap.md) | [Active tasks](backlog.md) |
[Release index](release-index.md) | [History](milestone-history.md)

## Plan and play

- Read the [project brief](project-brief.md) and [community trial](community-growth.md)
  for the goal and proposed return measures.
- Prepare the [two-player pilot](gameplay-pilot.md) with the
  [participant brief in Russian](gameplay-pilot-participants-ru.md).
  Use a private copy of the [result template](templates/gameplay-pilot-result.md).
- Check [client capabilities](client-lab.md), [session boundaries](client-session-policy.md)
  and [signed scenarios](../tools/client-lab/README.md) before choosing a lab run.
  Use [technical acceptance](technical-acceptance.md) to see what was already tested.

## Develop and verify

- [Quick start](../README.md#quick-local-start), [manual development](local-development.md),
  [A2S spike](a2s-spike.md), [smoke tests](smoke-test.md) and [demo](demo.md).
- [Architecture](architecture.md), [decisions](architecture-decisions.md),
  [API policies](security.md#endpoint-policy-matrix) and [private reporting](../.github/SECURITY.md).
- [RCON](rcon.md), [game events](game-events.md), [agent upgrade](game-event-agent-upgrade.md)
  and [player search](player-search-integration.md).
- [Release process](release-process.md), [acceptance](release-acceptance.md)
  and [deployment](deployment.md). Check [publication status](../README.md#release-status)
  separately from runtime identity.

## Operate and recover

| Question | Start here |
| --- | --- |
| Which host or service needs attention? | [Warning triage](game-host-warning-triage.md), [observability](observability.md) and [service objectives](service-level-objectives.md) |
| Did the message reach the receiver? | [Alert delivery](alert-delivery.md), [dead-letter replay](dead-letter-replay.md) and [public API warnings](web-public-api-alerts.md) |
| Did the hourly export run? | [External timer checks](v2.117-archive-reliability.md#first-checks-for-the-external-timer), [reconciliation](archive-trigger-rollout.md#stop-reconciliation-and-rollback) and [export workflow](../ops/availability/README.md) |
| Can the database be restored? | [PostgreSQL backup and recovery](postgresql-backup.md). [Polling snapshot retention](snapshot-retention.md) governs a different lifecycle. |
| Can player progress be restored? | [Backup and Recover](game-player-data-backup.md), [schedule](game-player-data-schedule.md), [monitoring](game-player-data-monitoring.md) and [uncertain attempts](player-backup-uncertain-recovery.md) |
| How do I reconcile a client update? | [Updater recovery](client-updater-recovery.md) and [renderer log recovery](client-renderer-recovery.md) |

Use current procedures for operations. [Dated investigations](milestone-history.md#dated-investigations)
preserve earlier measurements, failures and limitations. Keep private evidence
outside Git.
