# GoldSrcOps roadmap

Planning baseline - [main at 43822ce](https://github.com/tov-vl/gold-src-ops/tree/43822ce1d04e516143eab61444cb4ecf34634a5d), reviewed on 2026-12-12.
The immediate goal is to make it easy to join the existing CS 1.6 server and
find out whether people choose to come back. Keep the control plane reliable
while testing that proposition.

[Project boundaries](project-brief.md) | [Active tasks](backlog.md) |
[Community sessions](community-growth.md) | [Technical evidence](technical-acceptance.md)

## 1. Reconcile the release baseline

Completed on 2026-12-12. The installed API and Web matched the accepted
candidate. [Application v2.132.0](v2.132-archive-trigger-source.md) promoted
the same images without a new deployment. The [Archive trigger](archive-trigger-publication.md)
remains a separate component.

## 2. Make the first visit easy

The [guide](v2.133-play-guide.md) explains `/rules` and `/timeleft`.
[Web v2.134.0](v2.134-play-invite.md) added a direct home link, a compact
connection panel and a way to invite a friend. [Addon 0.41.0](solo-welcome-0.41.0.md)
added a private Russian or English hint for the first player on an empty
server. [Web v2.135.0](v2.135-public-links.md) added localized link
previews and a sitemap for the three public pages in both languages.
[Web v2.136.0](v2.136-community-site.md) added a labeled test frame and
put the Steam button before the invitation. [Web v2.137.0](v2.137-play-capacity.md)
shows capacity only in the live counter after the [32-slot rollout](team-spawns-0.1.0.md).
During the pilot, note whether
each player can share the page, join, find the next action and use
the console fallback if the Steam handoff fails. Measure time to first movement
separately from the earlier single-client connection timing.

Run the [first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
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
and reconnect. When reviewing progression, use the [0.42.0 scoring rule](round-scoring-0.42.0.md).
The deciding event counts. Later deaths during the transition do not add
credit. Cover the 13 core cases P01-P06 and P10-P16. Record the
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
- Keep the existing CI jobs after [three comparable full runs](technical-acceptance.md#ci-timing-after-prs-633-635).
  Revisit container parallelism if the gap to Browser Smoke grows consistently.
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
