# Milestone history

Use the [backlog](backlog.md) for active tasks and [technical acceptance](technical-acceptance.md)
for measurements. This index preserves the full earlier records at
[8679d36](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md). Status words such as "latest",
"prepared" and "pending" describe the milestone at the time of writing.
Follow the current runbook before any operational action.

## Original records by scope

| Topic | What the original record contains |
| --- | --- |
| [Prior planning order](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L1-L32) | Priorities and maintenance commitments before this review |
| [Client Lab and pilot](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L33-L101) | CI timings, signed runner, first spawn, Steam rejoin and pilot preparation |
| [Telemetry](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L102-L158) | Engine and integration evidence, including queue and server isolation |
| [Archive](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L159-L192) | Decisions, earlier pending gates and subsequent cutovers |
| [Operator visibility](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L193-L382) | Warning and report releases, credentials and client acceptance |
| [Initial control plane](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L383-L600) | MVP, incidents, verification and the v2.2 publication checkpoint |
| [v1.1 through v2.2](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L601-L765) | Server lifecycle, delivery, replay and RCON reliability |
| [v2.3 through v2.9](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L766-L1656) | Reference deployment, operational evidence and investigation |
| [v2.10 through v2.16](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L1657-L2053) | Agent pilot, activity windows and pagination |
| [v2.17 through v2.22](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L2054-L2404) | Alert delivery, receiver readiness and provider operations |
| [Earlier reference tables](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L2405-L2638) | Point-in-time API, entities, constraints and verification plan |
| [v2.23 through v2.39](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L2639-L3022) | Managed game profile and player preferences |
| [v2.40 through v2.60](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L3023-L3411) | Settings, HUD, progression, player backups and joining |
| [October test audit](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L3412-L3462) | Inventory, prioritization and coverage boundaries |
| [v2.61 through v2.79](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L3463-L4217) | Backup reconciliation, client acceptance and public pages |
| [v2.80 through v2.99](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L4218-L4718) | Player guidance, engine checks and monitoring |
| [v2.100 through v2.109](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L4719-L4938) | Next-spawn guidance, game host health and renderer acceptance |
| [Client automation](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L4939-L5225) | Session mode, panels, weapons, queue and setup recovery |
| [Player backup exceptions](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L5226-L5300) | Uncertain outcomes, service reconciliation and weekly acceptance |
| [v2.110 through v2.115](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/backlog.md#L5301-L5427) | Operator warnings, reports and credential expiry |

The original [project brief](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/project-brief.md)
and [release narrative](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/README.md)
retain earlier release sequences and deployment limits. The
[planning snapshot](https://github.com/tov-vl/gold-src-ops/blob/8679d368b84a8ab34e39c7ff748916202cfbd7a5/docs/roadmap.md)
preserves the prior order and completed milestones.

## Interpreting older results

- The [route registrations](../src/GoldSrcOps.Api/Program.cs),
  [domain model](../src/GoldSrcOps.Domain/) and [endpoint policy matrix](security.md#endpoint-policy-matrix)
  supersede the former reference tables. Use [smoke tests](smoke-test.md)
  and [release acceptance](release-acceptance.md) for current checks.
- [Archive observation](archive-trigger-progress.md#seven-day-assessment-on-2026-11-22)
  concluded after the original plan. Preserve the [later carry-forward limits](technical-acceptance.md#accepted-archive-trigger-and-seven-day-assessment).
- The [player storage release](player-storage-0.40.0-release.md) records the
  outcome of the earlier crash and rollback investigations.
- For published components use the [release overview](../README.md#release-status).
  Keep a separate record of installed images.

## Dated investigations

These are historical inputs. Check the [release index](release-index.md) for
later outcomes and [documentation by task](README.md) for current procedures.

| Area | Records |
| --- | --- |
| Availability | [October workflow validation](availability-workflow-validation-2026-10.md), [Archive scheduling decision](archive-trigger-decision.md), [November key rotation](b2-availability-key-rotation-20261110.md) |
| Hosting | [October operator check](operational-check-2026-10-13.md), [network recovery](shared-network-recovery-2026-10.md), [controlled recovery postmortem](postmortem-controlled-recovery.md) |
| Player data | [November 8 backup](player-backup-weekly-20261108.md), [durability plan](player-data-durability-plan.md), [paired rollout plan](player-data-durability-rollout-plan.md) |
| Public site | [Performance sample](public-page-performance-2026-10.md), [exact search](player-search-feasibility.md), [partial search](player-substring-search-feasibility.md) |
| Verification | [Single-player session](single-player-client-acceptance-2026-10.md), [October test audit](test-suite-audit-2026-10.md), [inventory](test-suite-inventory-2026-10.md) |
| CI | [Runner baseline](ci-runner-baseline.md), [October release timing](ci-release-timing-2026-10.md), [December measurements](technical-acceptance.md#ci-timing-after-prs-633-635) |

## Offline access

A clone containing the original commit can read the complete records locally.

```sh
git show 8679d368b84a8ab34e39c7ff748916202cfbd7a5:docs/backlog.md
git show 8679d368b84a8ab34e39c7ff748916202cfbd7a5:docs/roadmap.md
git show 8679d368b84a8ab34e39c7ff748916202cfbd7a5:docs/project-brief.md
git show 8679d368b84a8ab34e39c7ff748916202cfbd7a5:README.md
```
