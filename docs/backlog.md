# GoldSrcOps backlog

Reviewed on 2026-12-12 at [main 8679d36](https://github.com/tov-vl/gold-src-ops/tree/8679d368b84a8ab34e39c7ff748916202cfbd7a5).
The [roadmap](roadmap.md) defines the sequence. The items below describe
open decisions and their acceptance criteria. [Milestone history](milestone-history.md)
retains the previous backlog by revision. See the [release index](release-index.md) for individual milestones.

## Next Priorities

### Ready without a second player

1. **REL-1 - Reconcile API and Web.** Read the installed image identities
   and compare each digest, source revision and release tag with the
   [November acceptance](archive-trigger-progress.md#rc4-candidate-and-r3-acceptance)
   and [published application](../README.md#release-status). Record each
   match or unexplained difference privately. Check rollback availability
   and document one recommendation for the application. Stop before any
   publication or runtime change.
2. **JOIN-1 - Audit first entry.** Check how a new player discovers `/play`,
   shares the public link and joins in RU and EN. Cover Steam handoff,
   copied command, unavailable or stale status, small screens and keyboard
   operation. Record tested paths, failures and any skipped live checks.
   Compare the guidance with the [last public run](technical-acceptance.md#single-client-public-acceptance-on-2026-12-07).
3. **JOIN-2 - Remove one observed obstacle.** Depends on JOIN-1 finding a
   reproducible issue. Define expected behavior, test the affected locale
   and input method, then verify both languages. Use [Client Lab](client-lab.md)
   for a changed in-game boundary. Close without implementation when there
   is no evidence for a change.

### First priority when a second player is available

- **PLAY-1 - Complete the [pilot](gameplay-pilot.md).** Two humans, two
  independent Steam accounts, 30-45 minutes and a fresh
  [preflight](gameplay-pilot.md#freeze-immediately-before-playing).
  Record P01-P17, including failed repeats and untested reasons. Check the
  [private report](templates/gameplay-pilot-result.md) with the
  [offline verifier](../tools/release/check-gameplay-pilot-report.py).
  The owner reviews the underlying observations and classifies the session
  as `Core passed with limits`, `Partial` or `Failed`.
- **PLAY-2 - Review the result.** Preserve any limitations. Stop on a
  critical defect, record its impact and verify a correction before inviting
  more people. Select at most one follow-up, or record `No change selected`.
  Do not infer multiplayer balance from two participants.

### After the pilot

- **GROUP-1 - Test a reason to return.** Depends on PLAY-2 and a usable
  baseline. Agree on a window and run the [small series](community-growth.md).
  Report distinct participants, return opportunities, voluntary and prompted
  returns, unknowns, critical errors and one decision for the next series.
- **DATA-1 - Decide on activity reporting.** Requires real visits and an
  agreed use for the result. Define population, time window, opt-in matching,
  missing coverage, exclusions and retention. Use anonymous totals. Keep
  manual notes if automation would not change the decision.
- **GAME-1 - Validate one improvement.** Requires a documented player
  problem from PLAY-2 or GROUP-1. Compare the same scenario before and after,
  test the relevant technical boundary and record player confirmation and
  rollback criteria. A pilot blocker can advance ahead of GROUP-1.

## Decisions and maintenance

| Item | Trigger | Completion |
| --- | --- | --- |
| SUPPORT-1 | Owner decision on [supported versions](../.github/SECURITY.md) | Explicitly name the maintained lines and preserve private reporting. A release tag alone does not grant support. |
| CI-1 | Two more ordinary full pushes to `main` comparable with [#638](technical-acceptance.md#ci-timing-after-prs-633-635) | Compare critical paths across three runs. Profile API build, startup and checks if it repeatedly dominates. Keep the existing graph until a measurable benefit justifies a split. |
| OPS-1 | A new warning or missed receipt | Use the [warning runbook](game-host-warning-triage.md) or [Archive checks](v2.117-archive-reliability.md#first-checks-for-the-external-timer). Preserve prior claims and distinguish export gaps from missing source data. |
| LAB-1 | A client change or interrupted updater operation | Run the affected [client scenario](../tools/client-lab/README.md) or [offline reconciliation](client-updater-recovery.md#offline-reconciliation-after-interruption). Keep the signed package and previous evidence. |

## Current Status

- [Technical checks](technical-acceptance.md) cover first spawn, map change,
  telemetry isolation, queue recovery and player storage. Human acceptance
  remains open. The [November preflight](gameplay-pilot.md#server-preflight-evidence-on-2026-11-22)
  is a sample only.
- [Archive acceptance](archive-trigger-progress.md#21321-r3-acceptance-on-2026-12-08)
  covers specific slots. Preserve both the [November](archive-trigger-rollout.md#forward-archive-resumption-on-2026-11-30)
  and [December](archive-trigger-rollout.md#forward-archive-resumption-on-2026-12-05)
  histories, including unconfirmed intervals.
- The [daily PostgreSQL decision](postgresql-backup.md#production-cadence-decision)
  and [weekly player schedule](game-player-data-schedule.md) stand.
  The one-hour RPO was tested in isolation. No change of provider or cadence
  is queued.
