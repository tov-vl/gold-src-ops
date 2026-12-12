# GoldSrcOps roadmap

Planning baseline - [main at 8679d36](https://github.com/tov-vl/gold-src-ops/tree/8679d368b84a8ab34e39c7ff748916202cfbd7a5), reviewed on 2026-12-12.
The immediate goal is to make it easy to join the existing CS 1.6 server and
find out whether people choose to come back. Keep the control plane reliable
while testing that proposition.

[Project boundaries](project-brief.md) | [Active tasks](backlog.md) |
[Community sessions](community-growth.md) | [Technical evidence](technical-acceptance.md)

## 1. Reconcile the release baseline

Compare installed API and Web digests with the accepted application
candidate, its source and the last stable [publication](../README.md#release-status).
Check the Archive trigger separately. Record the match or explain any drift
and decide whether to promote the candidate, prepare a replacement or leave
the deployment unchanged. Use the [release process](release-process.md)
for any subsequent delivery.

This read-only comparison and the entry review can proceed while waiting
for a second player. A release decision alone authorizes no deployment.

## 2. Make the first visit easy

Walk through finding the public server, joining via Steam, copying the command
when the handoff fails, reaching the first controllable spawn and understanding
the next action. Review `/play` in Russian and English on a small screen and
with a keyboard. A visitor should be able to share the public entry point
with a friend and find `/rules`, `/menu`, `/guns`, `/profile` and `/timeleft`
without operator help.

Record where the journey breaks and the smallest correction worth testing.
Use existing server settings and the public projection for guidance. Check
the [first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
when entry changes and the [map-cycle regression](../tools/client-lab/README.md#isolated-map-cycle)
when re-entry changes. The [December map-cycle result](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09)
is a single-client technical baseline.

## Gameplay Pilot And Follow-up

### 3. Observe two people playing

Prioritize this session as soon as two people with independent Steam accounts
are available and the fresh preflight passes. Neither a new addon release nor
additional CI samples are prerequisites. Reserve 30-45 minutes for the
[pilot](gameplay-pilot.md). Use the [Russian participant brief](gameplay-pilot-participants-ru.md)
and a private copy of the [result form](templates/gameplay-pilot-result.md).

Observe re-entry, protection, team interaction, round objectives, progression
and reconnect. Cover the 13 core cases P01-P06 and P10-P16. Record the
conditional P07-P09 and P17 separately, with reasons for all omissions.
Review the report and choose at most one reproducible issue. If there is no
such issue, record `No change selected`. Resolve a critical defect before
inviting more people.

### 4. Test voluntary return

After a usable pilot, run a [small session series](community-growth.md).
The proposed starting sample is 3-5 sessions with 4-8 distinct human players
across the series. Look for independent returns, ask why people came back
or stopped and decide whether to repeat the series or fix one obstacle.
Keep pilot attendance and invited repeats separate from voluntary returns.

### 5. Decide what activity is worth measuring

After real visits, agree on the question, observation window and coverage
before implementing aggregation. Report how many people had an opportunity
to return, how many did and how many outcomes are unknown. Exclude synthetic
sessions and bots. A2S counts cannot establish identity or repeat visits.
If the private session notes answer the question, keep the process manual.

### 6. Change one aspect of play

Choose a single problem supported by observations. Prioritize progress loss
and correctness, then repeated difficulty returning to play, then map or spawn
friction. Specify a baseline, a player-visible improvement, a regression check
and a rollback. Repeat the affected player scenario before expanding scope.
Keep the [five-map policy](../samples/amxmodx-map-menu/README.md), familiar
handling and existing ranks unless a reviewed change explicitly revises them.

## Routine work and deferrals

- Keep [hourly Archive](v2.117-archive-reliability.md#first-checks-for-the-external-timer),
  [daily PostgreSQL](postgresql-backup.md#production-cadence-decision) and
  [weekly player backups](game-player-data-schedule.md). Investigate new
  failures under the relevant runbook. Preserve old `Unknown` claims and gaps.
- Collect [CI timings](technical-acceptance.md#ci-timing-after-prs-633-635)
  on ordinary full merges. No waiting loop, artificial commits or container
  job split is planned.
- Before a bot trial decide how to handle bot-only and mixed rosters. The
  [producer checks](round-ended-producer-engine-acceptance.md) document the
  existing behavior. Keep the trial separate from human activity evidence.
- Defer plugin packs, extra modes, paid advantages, cosmetics, economies and
  payments. Review source, license, compatibility, hooks, assets and rollback
  before considering any external plugin.
- Revisit more frequent backups, PITR or another production store only if the
  recovery objective changes. Service extraction, a broker, support for other
  engines and wider client access need a specific operational constraint.

Update this plan and the backlog together when priorities or dependencies
change. Put release results in their own dated records.
