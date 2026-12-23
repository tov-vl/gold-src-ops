# GoldSrcOps roadmap

Planning baseline - [main at 1a1db36](https://github.com/tov-vl/gold-src-ops/tree/1a1db369c8afa8b2825d6d7c14e7e897cfc0ed01), reviewed on 2026-12-23.
The next goal is to help real players find the server, start a useful
session and choose to return. A proposed solo drill could give the first
visitor something to do while waiting. Only human visits can show whether it helps.
Keep operations on the existing schedule.

[Project boundaries](project-brief.md) | [Active tasks](backlog.md) |
[Community sessions](community-growth.md) | [Technical evidence](technical-acceptance.md)

## 1. Current release baseline

[Team Spawns 0.1.0](team-spawns-0.1.0.md) advertised 32 slots on all five
maps on the empty public server. The 32-client exercise ran in isolation.
Performance and balance with 32 people remain open questions.
[Player storage 0.42.0](round-scoring-0.42.0.md) governs round scoring.
[Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md) shortens the transition
after a scored win in small matches on bomb maps.
[API v2.138.0](v2.138-public-counts.md) supplies public counts.
[Web v2.140.0](v2.140-play-sharing.md) keeps the localized play link
available after joining while the server reports free places.
All three monitored listings showed 32 slots on December 22.

## 2. Make the first visit easy

**P0. Get to a shared round.** Invite one volunteer for a specific time
with a time zone and the localized play link. The host joins first.
Observe where the guest needs help, from opening the page to moving and
playing on opposite teams. Record the first obstacle before offering help.
Use the [gameplay review](gameplay-product-review-ru.md) to choose what
to observe. Search results and directory replies do not block PLAY-1.
[PLAY-0](gameplay-pilot.md#server-preflight-evidence-on-2026-12-15)
verified the 32-slot preflight. Repeat it immediately before the pilot.

**During the pilot.** Check whether the host can share the link unaided
after joining. On Dust2, observe the win message and camera after a
decisive kill. Measure time to control in the next live round and time
to first contact separately. The [earlier ten-second result](backlog.md#before-the-pilot)
used native timers. The new timings still need human observation.

**P0. Discovery.** [INDEX-1](backlog.md#discovery-and-outreach) covers all
six public URLs. Google and Yandex already listed them before the Web
update. Check the first crawl after release for each page, then compare
visibility of the play guide by language and query type. Keep page requests,
joins and voluntary returns separate. Review PLAY-2 before broader outreach.

**P0. Solo practice.** [Private trials](solo-practice-lab.md#bot-24-to-bot-36)
reached the Dust2 gate layout C with Train as a control. Close position
tuning here unless a reproducible problem or player feedback warrants it.
Keep the public profile bot-free while these steps remain open.

1. BOT-36 keeps layout C and its regression checks in the research module.
2. BOT-37 shipped [separate counts](v2.138-public-counts.md). The API and
   RU/EN pages matched a live empty-server poll. Nonzero counts were
   verified in isolation.
3. BOT-38 verified [installation and rollback](solo-practice-rollback.md)
   with updated player data intact in isolation.
4. BOT-39 has an [offline preview](solo-practice-trial.md) that starts
   disabled on every map.
5. [BOT-40 to BOT-42](solo-practice-trial.md#private-steam-acceptance)
   fixed lost contact and stale console responses. One private Steam visit
   on each map confirmed combat, return to ordinary play and unchanged
   saved scores. Pause further tuning unless a player reports a problem.
6. [BOT-44](solo-practice-trial.md#bot-43-and-bot-44---private-a2s-observations)
   confirmed the private Train transitions with independent two-second
   samples. A single directory poll can still catch a transient mismatch.
7. [BOT-45](solo-practice-installer.md) adds a separate disabled host
   profile with installation and removal rehearsed on synthetic data.
8. [BOT-46 and BOT-47](solo-practice-installer.md#host-review-and-local-rehearsal)
   checked the stock server without changes and rehearsed backup, recovery
   and rollback in isolation.
9. [BOT-48](solo-practice-installer.md#build-and-verify-the-host-package)
   reproduced the disabled ZIP locally. BOT-49 and BOT-50 verified the
   downloaded CI package and [signed candidate](https://github.com/tov-vl/gold-src-ops/releases/tag/solo-practice-v0.1.0-rc.1).
10. BOT-51 prepared the R3 plan. BOT-52 covers follow-up with HSZN
    and CS-Trackers. See [open decisions](backlog.md#private-practice-and-public-trial-criteria).
11. [BOT-53](solo-practice-installer.md#bot-53-compatibility-rehearsal)
    adds a separate practice build of Adaptive Rounds and replaces the
    old installer contract. Schema 4 plans cannot be reused.

Settle the [directory questions](solo-practice-trial.md) about permission,
counts and ranking before installation. Verify the companion artifact,
qualify the new runtime hook, refresh the BOT-51 baseline and rehearse
both plans with the final bytes. Repeat preflight and obtain an R3
decision for the disabled profile. Public activation is a separate step.
Live handoff and ordinary scoring with two people still need evidence.

## Gameplay pilot and follow-up

### 3. Observe two people playing

**P0.** During the pilot, note whether each player can share the page, join,
find the next action and use the console fallback if the Steam handoff
fails. Measure time to first movement separately from the earlier
single-client connection timing.

Run the [first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
when entry changes and the [map-cycle regression](../tools/client-lab/README.md#isolated-map-cycle)
when re-entry changes. The [December map-cycle result](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09)
is a single-client technical baseline.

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

**P1.** After a usable pilot, run a [small session series](community-growth.md).
The proposed starting sample is 3-5 sessions with 4-8 distinct human players
across the series. Look for independent returns, ask why people came back
or stopped and decide whether to repeat the series or fix one obstacle.
Keep pilot attendance and invited repeats separate from voluntary returns.

### 5. Decide what activity is worth measuring

After real visits, agree on the question, observation window and coverage
before implementing aggregation. Report how many people had an opportunity
to return, how many did and how many outcomes are unknown. Exclude synthetic
sessions and bots. A2S counts cannot establish identity or repeat visits.
Choose only measures that inform a decision. Candidates include distinct
humans, session duration, first-minute exits, seven-day returns, peak human
occupancy and practice-to-play transitions. Keep manual notes when sufficient.

## P2. Change one aspect of play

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
