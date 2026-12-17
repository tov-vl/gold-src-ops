# GoldSrcOps roadmap

Planning baseline - [main at 4df506e](https://github.com/tov-vl/gold-src-ops/tree/4df506eda67ee7f17c078057c5380a7640479794), reviewed on 2026-12-15.
The next question is what the first player can do while waiting for an
opponent. Protect the human pilot and the accuracy of public status while
testing a solo option.

[Project boundaries](project-brief.md) | [Active tasks](backlog.md) |
[Community sessions](community-growth.md) | [Technical evidence](technical-acceptance.md)

## 1. Reconcile the release baseline

[Team Spawns 0.1.0](team-spawns-0.1.0.md) advertised 32 slots on all five
maps on the empty public server. The 32-client exercise ran in isolation.
Performance and balance with 32 people remain open questions.
[Player storage 0.42.0](round-scoring-0.42.0.md) governs round scoring.
[Web v2.137.0](v2.137-play-capacity.md) shows the live limit on both
guides. All three monitored listings showed 32 slots on December 15.

## 2. Make the first visit easy

**While waiting for a second player**

1. **PLAY-0 completed locally.** The updated [server preflight](gameplay-pilot.md#server-preflight-evidence-on-2026-12-15)
   confirmed 32 slots, both Team Spawns files and the current map marker.
   Take another fresh sample immediately before PLAY-1.
2. **BOT-1 completed in isolation.** [The experiment](solo-practice-lab.md)
   found two delayed objective wins after bot exit and no reliable
   early encounter. Keep the public server bot-free. PLAY-1 takes
   priority as soon as both people are available.
3. **INDEX-1, December 17-19.** Check Google Search Console and Yandex
   Webmaster for all six localized URLs. Separate sitemap processing,
   crawling and indexing. This checkpoint is independent of play tests.

**Private practice.** [BOT-20](solo-practice-lab.md#bot-20---opengl-feedback-after-the-fix)
confirmed the corrected feedback across Train and Dust2 with one client.
[BOT-22](solo-practice-lab.md#bot-22---same-map-stop) verified a mid-map
stop with YaPB and synthetic participants. [BOT-23](solo-practice-lab.md#bot-23---addon-and-telemetry)
verified stored scores and the event queue with the integrated pair in
isolation. Next, [BOT-24](solo-practice-integration.md#before-any-public-trial)
checks contact timing and controls with a private client on both maps.
A public trial still requires accurate human and bot counts, a review
of listing rules and a separate deployment decision.

During the pilot, note whether each player can share the page, join,
find the next action and use the console fallback if the Steam handoff
fails. Measure time to first movement separately from the earlier
single-client connection timing.

Run the [first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
when entry changes and the [map-cycle regression](../tools/client-lab/README.md#isolated-map-cycle)
when re-entry changes. The [December map-cycle result](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09)
is a single-client technical baseline.

## Gameplay Pilot And Follow-up

### 3. Observe two people playing

Prioritize this session as soon as two people with independent Steam accounts
are available and the fresh preflight passes. No new
addon release or CI timing study is required. Reserve 30-45 minutes for the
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
- Defer plugin packs, extra modes, paid advantages, cosmetics, economies and
  payments. Review source, license, compatibility, hooks, assets and rollback
  before considering any external plugin.
- Revisit more frequent backups, PITR or another production store only if the
  recovery objective changes. Service extraction, a broker, support for other
  engines and wider client access need a specific operational constraint.

Update this plan and the backlog together when priorities or dependencies
change. Put release results in their own dated records.
