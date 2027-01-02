# GoldSrcOps roadmap

Planning baseline - [main at 208a0a1](https://github.com/tov-vl/gold-src-ops/tree/208a0a19290ac4be6a4cc0d38a474f79e247361c), reviewed on 2027-01-02.
The next goal is to help real players find the server, start a useful
session and choose to return. The solo hint is live. Only human visits
can show whether it helps the first player decide what to do next.
Keep operations on the existing schedule.

[Project boundaries](project-brief.md) | [Active tasks](backlog.md) |
[Community sessions](community-growth.md) | [Technical evidence](technical-acceptance.md)

## 1. Current release baseline

[Team Spawns 0.1.1](team-spawns-0.1.1.md) changed the starting view at
13 positions and retained 32 slots on all five maps on the empty public
server. The 32-client exercise ran in isolation.
Performance and balance with 32 people remain open questions.
[Player Storage 0.45.0](player-solo-hints-0.45.0.md) waits for the menus
to close and the freeze to end before suggesting a short exercise with
the current weapon or a walk around the map. The invitation address
stays in `/help`. The addon retains the [`/guns` timing hint](player-first-visit-0.44.0.md),
[0.43.0 interface](player-interface-0.43.0.md) and
[0.42.0 round scoring rule](round-scoring-0.42.0.md).
[Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md) shortens the transition
after a scored win in small matches on bomb maps.
[API v2.138.0](v2.138-public-counts.md) supplies public counts.
[Web v2.140.0](v2.140-play-sharing.md) keeps the localized play link
available after joining while the server reports free places.
[Web v2.141.0](v2.141-play-actions.md) counts five anonymous actions on the public pages.
[Web v2.142.0](v2.142-mobile-layout.md) keeps the invitation in view on
short screens and gives the guest menu more room with enlarged text.
[Web v2.143.0](v2.143-play-share.md) adds system sharing for the
localized play link and keeps the copy button available.
[Web v2.144.0](v2.144-player-pages.md) puts the map and free places by
the Steam button and opens mobile search above the leaderboard.
On December 26, [five directories](community-outreach-ru.md) showed 32
slots. The corrected MonWave description now matches its 32-slot counter.

## 2. Make the first visit easy

**P0. While PLAY-1 is deferred.** Keep the name, listings and join page
stable through the measurements. All times below are Moscow time.

- January 3 from 15:17 - review [OUTREACH-9](backlog.md#discovery-and-outreach)
  once both weeks of game observations and the separate week of tagged
  guide requests are available. Keep the [last 53 minutes](community-outreach-ru.md#outreach-9)
  of tagged requests in the Web comparison only. Show listing visibility, visits and shared
  rounds separately. Report gaps and the effect of excluding tests and maintenance.
- January 4 from 00:30 - check [JOIN-5](v2.141-play-actions.md#first-full-week)
  across [four intervals](v2.144-player-pages.md#join-5-measurement-boundary)
  before considering a Web restart. A Steam click records an attempt.
- January 5 - recheck the English weekly canonical and Yandex listing.

**P1 JOIN-8 and JOIN-9.** [PR #731](https://github.com/tov-vl/gold-src-ops/pull/731)
keeps connection help in the loaded guide after a tagged visit.
[PR #733](https://github.com/tov-vl/gold-src-ops/pull/733) offers a
[console fallback](invitation-journey-ru.md#join-9) after a Steam attempt.
Both are on main. Plan their Web release after the JOIN-5 review.
The [signed candidate](next-game.md#release-boundary) predates both changes.

**Local trials.** [JOIN-10](invitation-journey-ru.md#join-10) highlights
sharing on touch screens. [PRODUCT-20](invitation-journey-ru.md#product-20)
links to the meeting time in the single-column guide. Check the phone-to-PC
handoff with a guest. Keep the public schedule empty until an open game
is approved after PLAY-2 and two participants agree on a time.

[PRODUCT-9](player-solo-hints-0.45.0.md#production-acceptance) and
[JOIN-6](gameplay-product-review-ru.md#join-6) are live. In PLAY-1 record
the versions used, how the host interpreted any hint and where they found
the invitation. If the guest starts on a phone, observe the move to a PC.
If Steam does not open, can they find the console command? Record the
first obstacle before helping. Ask when they expect weapon selection
to take effect.

**P0. Get to a shared round when the pilot resumes.** Suggest two start times to one volunteer
and specify the time zone. Once both agree and preflight passes, the host
joins first and shares the localized play link.
Follow the guest through first movement and a round on opposing teams.
Use the [gameplay review](gameplay-product-review-ru.md) to choose what
to observe. Search results and directory replies do not block PLAY-1.
[PLAY-0.1](gameplay-pilot.md#server-preflight-evidence-on-2026-12-28)
uses the Team Spawns 0.1.1 baseline. Run a fresh check immediately
before the pilot to create the private worksheet.

**During the pilot.** Check whether the host can share the link unaided
after joining. On Dust2, observe the win message and camera after a
decisive kill. Measure time to control in the next live round and time
to first contact separately. The [earlier ten-second result](backlog.md#before-the-pilot)
used native timers. The new timings still need human observation.

**P0. Discovery.** Both search engines list all six public pages. Google
grouped both daily history URLs and the Russian weekly URL with the
intended home pages. [INDEX-1](backlog.md#discovery-and-outreach)
tracks the remaining search checks.
Yandex still describes the 32-slot server as having four slots.
Measure guide visibility separately by engine, language and query type.
Some directories omit the referrer or open Steam directly.
Ask the guest how they found the server if they are willing to share.
Keep page requests, actions, joins and voluntary returns separate. Review PLAY-2
before broader outreach.

**P0. Solo practice - hold installation.** The public server still runs
stock Adaptive Rounds without bots. The proposed drill gives one visitor
a labeled opponent for up to 24 seconds. The bot leaves when a second
person joins. An empty server must stay empty.

The [private trials](solo-practice-lab.md#bot-24-to-bot-36) settled on
Dust2 layout C with Train as the control. Keep that layout unless a player
reports a problem or a test reproduces one. The [schema 5 installer](solo-practice-installer.md)
requires a matched pair. The [local 0.43.0 pair](solo-practice-installer.md#bot-68-local-0430-pair)
passed isolated invitation and rollback tests. [Private Steam checks](solo-practice-trial.md#bot-69-and-bot-70)
confirmed one drill and ordinary play on reconnect on Train and Dust2.
BOT-72 verified both archives from main. BOT-73 published the signed
[rc.3 prerelease](https://github.com/tov-vl/gold-src-ops/releases/tag/solo-practice-v0.1.0-rc.3)
and verified both downloads. That pair targets 0.43.0.
[BOT-74](solo-practice-installer.md#bot-74-local-0440-pair) qualified
a new **local, unsigned** pair on Player Storage 0.44.0 and Team Spawns
0.1.1. [BOT-75](solo-practice-installer.md#bot-75-private-steam-acceptance)
confirmed one admission, ordinary play and refusal on rejoin with the
same ZIPs on Train and Dust2. [BOT-76 to BOT-78](solo-practice-installer.md#bot-76-to-bot-78---confirmed-client-departure)
confirmed both Train disconnects before client cleanup.
[BOT-79 and BOT-80](solo-practice-installer.md#bot-80-private-steam-checks-on-0450)
qualified the 0.45.0 pair on Train and Dust2. [PR #728](https://github.com/tov-vl/gold-src-ops/pull/728)
and the [signed rc.5 release](https://github.com/tov-vl/gold-src-ops/releases/tag/solo-practice-v0.1.0-rc.5)
preserved the tested ZIPs. BOT-84 checked the stock host on December 31.
Keep public practice off. Arrange an ordinary
session through [OUTREACH-1](backlog.md#discovery-and-outreach).
A two-person handoff and ordinary scoring still need live evidence.

1. Close the [remaining directory questions](backlog.md#private-practice-and-public-trial-criteria).
   HSZN counts one human. CS-Trackers shows two occupied slots without
   a ranking benefit. Occupied slots may include the labeled bot.
   Confirm with FragFPS through private support whether the
   drill is allowed and how each metric treats a labeled bot.
2. Record the directory decisions and recheck the released pair against
   the [tested rc.5 digests](solo-practice-installer.md#bot-79-local-0450-pair). Then
   repeat preflight and seek R3 approval for disabled practice and zero bot quota.
   Preserve the stock fallback. Retire both directions of the schema 4 plan.
3. Decide activation separately. Stop if a bot counts as a human or
   practice changes persistent scores or telemetry. Keep PLAY-1 available
   on the ordinary server while these questions are open.

## Gameplay pilot and follow-up

### 3. Observe two people playing

**P0.** During the pilot, note whether each player can share the page, join,
find the next action and use the console fallback if the Steam handoff
fails. Measure time to first movement separately from the earlier
single-client connection timing. Check [P06 rewards](gameplay-pilot.md#a-two-player-route-for-p04-p06)
before an ordinary round resets. Reserve separate bomb rounds for
P04 and the two P05 actions. For protection tests, CT
eliminates T while the planted bomb keeps the round live. The
[GAME-19 rehearsal](gameplay-product-review-ru.md#game-19) used synthetic
clients. The human observations still belong to PLAY-1.

Run the [first-spawn regression](../tools/client-lab/README.md#first-spawn-with-manual-team-selection)
when entry changes and the [map-cycle regression](../tools/client-lab/README.md#isolated-map-cycle)
when re-entry changes. The [December map-cycle result](client-lab.md#map-cycle-steam-acceptance-on-2026-12-09)
is a single-client technical baseline.

Prioritize this session as soon as two people with independent Steam accounts
are available and the fresh preflight passes. No new
addon release or CI timing study is required. Reserve 30-45 minutes for the
[pilot](gameplay-pilot.md). Use the [Russian participant brief](gameplay-pilot-participants-ru.md)
and the [result form](templates/gameplay-pilot-result.md) generated by preflight.

Observe re-entry, protection, team interaction, round objectives, progression
and reconnect. When reviewing progression, use the [0.42.0 scoring rule](round-scoring-0.42.0.md).
The deciding event counts. Later deaths during the transition do not add
credit. Cover the 13 core cases P01-P06 and P10-P16. Record the
conditional P07-P09 and P17 separately, with reasons for all omissions.
Review the report and choose at most one reproducible issue. If there is no
such issue, record `No change selected`. Resolve a critical defect before
inviting more people.

### 4. Test voluntary return

**P1.** After PLAY-2, try one hosted evening before a [small session series](community-growth.md).
The [Next game candidate](next-game.md#release-boundary) has a signed
tag and verified images. R2 deployment needs separate approval and a
fresh preflight. Leave the schedule empty during acceptance. Use the
announcement only after the host and guest agree on a time and the owner
approves an open session. Include the date, time and zone in the chat.
The shared link always opens the current guide. Count attendance separately.
The [channel review](community-outreach-ru.md) favors DTF first and
Coop-Land as an alternative. Check posting rules at the time. Ask players
what they expect from "GoldSrcOps Respawn" before considering a rename.
The proposed starting sample is 3-5 sessions with 4-8 distinct human players
across the series. Look for independent returns, ask why people came back
or stopped and decide whether to repeat the series or fix one obstacle.
Keep pilot attendance and invited repeats separate from voluntary returns.

### 5. Decide what activity is worth measuring

After real visits, agree on the question, observation window and coverage
before enabling any collection on the game host. The [measurement proposal](gameplay-visits-design-ru.md)
separates unlinked lab counts from a possible opt-in study.
In the private Steam test, both a normal disconnect and a timeout
produced the same server drop flag. Report time to slot release separately
from any confirmed reason for leaving. A loss of observation before spawn
leaves the outcome unknown. Exclude such windows from completed-visit rates.

DATA-3 prepares [one private observation](../tools/research/gameplay-visits/README.md#single-window-rehearsal)
of ordinary connections. Start empty, stop within 15 minutes or at the map
boundary and keep the result in memory for at most 15 more minutes. Use it
to choose between investigating entry friction and arranging a shared play
time. Keep collection off until there is a real occasion and a separate
game-host rollout decision.

DATA-4 checked the ordinary game profile. DATA-5 rehearsed an
[inactive installation and rollback](gameplay-visits-installer.md) on the
isolated server. Keep the public host unchanged until a session and a
decision that would use the result are both identified.

For an opt-in study, report how many people had an opportunity to return,
how many did and how many outcomes are unknown. Exclude synthetic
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
  The [2027-01-01 R3 cutover](archive-trigger-rollout.md#forward-archive-resumption-on-2027-01-01)
  restored hourly Archive. Independent Recovery verified both scheduled
  slots. The preceding 341 hours of Archive coverage remain unconfirmed.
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
