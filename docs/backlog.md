# GoldSrcOps backlog

Reviewed on 2026-12-22 at [main 557542b](https://github.com/tov-vl/gold-src-ops/tree/557542b9d63f5b9d60620be9a754dfbe9120153b).
The [roadmap](roadmap.md) defines the sequence. The items below describe
open decisions and their acceptance criteria. [Milestone history](milestone-history.md)
retains the previous backlog by revision. See the [release index](release-index.md) for individual milestones.

## Next Priorities

### First priority when a second player is available

- **PLAY-1 - Complete the [pilot](gameplay-pilot.md).** Two humans, two
  independent Steam accounts, 30-45 minutes and a fresh
  [preflight](gameplay-pilot.md#freeze-immediately-before-playing).
  If the first player joins alone, note whether the [welcome hint](solo-welcome-0.41.0.md)
  is readable and suggests a clear next action.
  Record P01-P17, including failed repeats and untested reasons. Check the
  [private report](templates/gameplay-pilot-result.md) with the
  [offline verifier](../tools/release/check-gameplay-pilot-report.py).
  The owner reviews the underlying observations and classifies the session
  as `Core passed with limits`, `Partial` or `Failed`.
- **PLAY-2 - Review the result.** Preserve any limitations. Stop on a
  critical defect, record its impact and verify a correction before inviting
  more people. Select at most one follow-up, or record `No change selected`.
  Do not infer multiplayer balance from two participants.

### Discovery and outreach

- **P0 INDEX-1 - Site checked December 21, 2026.** The [sitemap](https://goldsrcops.com/sitemap.xml)
  contains six URLs. All six returned HTTP 200 with matching canonical
  URLs on December 21. The robots file permits crawling. The last search
  console review was December 20. Google processed the sitemap on
  December 18. Individual inspections confirmed all six URLs were indexed
  with their own canonical.
  Yandex processed all six requests on December 14. The crawler received
  HTTP 200 for each URL. The search and exclusion lists were empty.
  Sitemap processing in Yandex is unconfirmed.
  Recheck both lists and the sitemap after the next data refresh. Investigate
  any explicit exclusion before requesting another crawl.
- **P0 OUTREACH-1.** Review CS-Trackers, HSZN and FragFPS for accurate
  capacity, description, links and available traffic data. Questions about
  practice opponents went to all three on December 21. CS-Trackers permits
  the short drill. [Display and ranking questions](solo-practice-trial.md)
  remain open. A cached CS-Trackers mention showed 32 slots.
  An older SOURHOST listing showed four. Verify the current cards before
  reporting an error. Neither a cached count nor silence grants permission.
  Use the [personal invitation](community-outreach-ru.md) to recruit one
  volunteer for the ordinary bot-free profile. Record the source where
  known and keep search clicks separate from joins. Broader posts follow PLAY-2.

### Private practice and public trial criteria

- **P0 BOT-36 - Verified locally.** Keep [Dust2 C](solo-practice-lab.md#bot-24-to-bot-36)
  with the Train control, movement protection and regression tests.
  Reopen placement only for a reproducible problem.
- **P0 BOT-37 - Released.** [API and Web v2.138.0](v2.138-public-counts.md)
  matched one empty-server poll on the home and play pages in both
  languages. The December 21 recheck matched all five surfaces at
  13:39:25 UTC on Inferno with 32 free slots. Nonzero counts, missing
  bot counts and inconsistent or stale observations have isolated coverage.
- **P0 BOT-38 - Verified in isolation.** [Private rollback and directory review](solo-practice-rollback.md)
  covers both maps and the paired coordinator with startup and backup
  guards.
- **P0 BOT-39 - [Offline preview verified](solo-practice-trial.md).**
  All five maps started bot-free.
- **BOT-40 to BOT-42 - [Private Steam checks passed](solo-practice-trial.md#private-steam-acceptance).**
  After the first preview lost contact on Dust2, BOT-41 preserved the
  approach target during admission and isolated each console response.
  BOT-42 confirmed one fight and a return to the same team on each of
  Dust2 and Train. No early damage, score carryover or emitted events.
- **BOT-43 and BOT-44 - [Independent A2S counts verified on Train](solo-practice-trial.md#bot-43-and-bot-44---private-a2s-observations).**
  Two-second sampling confirmed one visitor, the labeled opponent,
  ordinary play and an empty server. A single scan can still catch
  inconsistent counts during a transition.
- **BOT-45 to BOT-47 - [Installer accepted and rehearsed](solo-practice-installer.md#host-review-and-local-rehearsal).**
  [PR #673](https://github.com/tov-vl/gold-src-ops/pull/673) added the
  installer. The stock host passed read-only checks. Six isolated cases
  covered installation, removal, rollback and refusal with synthetic data.
- **BOT-48 - [Disabled package reproduced locally](solo-practice-installer.md#build-and-verify-the-host-package).**
  Compare the downloaded CI ZIP and manifest with the reviewed digests.
  Verify a signed candidate separately and freeze the target hooks before
  requesting an R3 installation.
- **Public practice - On hold.** Confirm permission, public counts and
  ranking treatment with all three directories. Review the real installer,
  release and fallback before a separate R3 decision. Verify guest handoff
  and ordinary scoring with two people. Stop on misleading counts or
  leaked practice events.

### Technical baseline

- **PLAY-0 - Verified locally and on the empty server.** Both A2S
  packet formats, a four-slot regression, mid-check drift, stale and
  missing activation signals and mismatched files have fixture coverage.
  The [December observation](gameplay-pilot.md#server-preflight-evidence-on-2026-12-15)
  confirmed the accepted 32-slot profile. Repeat just before PLAY-1.
- **BOT-1 - Lab decision recorded.** [Five-map results](solo-practice-lab.md)
  rule out adding a bot to the public round as tested. The bot can leave
  before the objective verdict. Public occupancy also omits bot identity.
- **BOT-2 - Split across BOT-23, BOT-24 and the public trial criteria above.**

- **BOT-12 - [Practice guidance](solo-practice-lab.md#bot-12---practice-guidance) verified in isolation.**
  Regression tests cover the compact RU/EN hints and their removal on exit.
  The lab change leaves the public profile unchanged.
- **BOT-17 - [Practice lifecycle](solo-practice-lab.md#bot-17---practice-lifecycle) verified in isolation.**
  The research module covers guest handoff, repeated cycles, owner changes
  and map cleanup. The 95 map transitions used simulated participants.
- **BOT-18 - [One private client across maps](solo-practice-lab.md#bot-18---one-lan-client-across-maps) verified.**
  Train-to-Dust2 re-entry, OpenGL hint expiry and movement passed.
  Map shutdown triggered a false inactivity message.
- **BOT-19 - [End feedback](solo-practice-lab.md#bot-19---end-feedback) corrected in isolation.**
  Map shutdown is silent. Actual inactivity sends one message in the
  selected language. RU and EN passed with a synthetic participant.
- **BOT-20 - [OpenGL recheck](solo-practice-lab.md#bot-20---opengl-feedback-after-the-fix) passed on 2026-12-17.**
  One client followed Train to Dust2. Two Train frames showed no false
  Russian warning. The English warning appeared after real inactivity on
  Dust2. Movement resumed with zero bots and unchanged score.
- **BOT-21 - [Integration plan](solo-practice-integration.md) prepared.**
  Keep the public profile bot-free. PLAY-1 remains open.
- **BOT-22 - [Same-map stop](solo-practice-lab.md#bot-22---same-map-stop) verified in isolation.**
  Train and Dust2 returned to ordinary play after YaPB left and the
  guidance lifetime elapsed. The next ordinary kill counted once.
- **BOT-23 - [Addon and telemetry](solo-practice-lab.md#bot-23---addon-and-telemetry) verified in isolation.**
  Training left saved scores and the event queue untouched. Ordinary
  eliminations and defuses each produced one point and one `round.ended`.
- **BOT-24 through BOT-35.** [Private evidence](solo-practice-lab.md#bot-24-to-bot-36)
  covers contact, input, return to play and visibility on one real client.
  No conclusion about voluntary returns or two-human play follows.

### After the pilot

- **P1 GROUP-1 - Test a reason to return.** Depends on PLAY-2 and a usable
  baseline. Agree on a window and run the [small series](community-growth.md).
  Report distinct participants, return opportunities, voluntary and prompted
  returns, unknowns, critical errors and one decision for the next series.
- **P1 DATA-1 - Decide on activity reporting.** Requires real visits and an
  agreed use for the result. Define population, time window, opt-in matching,
  missing coverage, exclusions and retention. Use anonymous totals. Keep
  manual notes if automation would not change the decision.
- **P2 GAME-1 - Validate one improvement.** Requires a documented player
  problem from PLAY-2 or GROUP-1. Compare the same scenario before and after,
  test the relevant technical boundary and record player confirmation and
  rollback criteria. A pilot blocker can advance ahead of GROUP-1.

## Decisions and maintenance

| Item | Trigger | Completion |
| --- | --- | --- |
| SUPPORT-1 | Owner decision on [supported versions](../.github/SECURITY.md) | Explicitly name the maintained lines and preserve private reporting. A release tag alone does not grant support. |
| CI-1 | Completed on 2026-12-12 after [three comparable runs](technical-acceptance.md#ci-timing-after-prs-633-635) | Keep the current jobs. The maximum possible savings with unchanged browser timings were 24, 45 and 79 s. Revisit on a sustained slowdown. |
| CI-2 | Another unmarked HTTP 400 in [Browser Smoke](v2.137-play-capacity.md) | Capture the failing stage and sanitized header presence on the exact runner. Distinguish a missing fixture response from a missing browser header before changing tests. Keep timeouts and assertions intact. |
| OPS-1 | A new warning or missed receipt | Use the [warning runbook](game-host-warning-triage.md) or [Archive checks](v2.117-archive-reliability.md#first-checks-for-the-external-timer). Preserve prior claims and distinguish export gaps from missing source data. |
| LAB-1 | A client change or interrupted updater operation | Run the affected [client scenario](../tools/client-lab/README.md) or [offline reconciliation](client-updater-recovery.md#offline-reconciliation-after-interruption). Keep the signed package and previous evidence. |

## Current Status

- **32 slots verified on 2026-12-15.** [Team Spawns 0.1.0](team-spawns-0.1.0.md)
  passed the five-map rotation on an empty public server. The live counter
  showed 32 slots. [Web v2.137.0](v2.137-play-capacity.md) removed the
  duplicate four-slot label. Both versions of `/play` showed the live
  32-slot limit. CS-Trackers, HSZN and FragFPS also showed 32 slots.

- **Player outreach prepared on 2026-12-14.** The [comparison](community-benchmark-ru.md)
  covers 18 server listings. The [invitation kit](community-outreach-ru.md)
  starts with one volunteer for PLAY-1. [Web v2.136.0](v2.136-community-site.md)
  passed production checks for both languages, the labeled test frame
  and the invitation link. This release established no attendance baseline.
- **Public links verified on 2026-12-13.** [Web v2.135.0](v2.135-public-links.md)
  serves localized previews and a six-URL sitemap. The two-player pilot
  remains open.

- **JOIN-3 completed on 2026-12-12.** [Web v2.134.0](v2.134-play-invite.md)
  brings connection options forward and offers a localized page link.
  Check whether both players can find and use it during PLAY-1.

- **JOIN-2 completed on 2026-12-12.** Both public [guide pages](v2.133-play-guide.md)
  passed the layout and connection checks. The human pilot remains open.
- **REL-2 completed on 2026-12-12.** [Application v2.133.0](v2.133-play-guide.md)
  reused the accepted digests after recovery of the skipped publication jobs.
- **JOIN-1 completed on 2026-12-12.** The [entry review](technical-acceptance.md#first-entry-review-on-2026-12-12)
  identified missing command guidance and line breaks inside short labels.
- **REL-1 completed on 2026-12-12.** [Application v2.132.0](v2.132-archive-trigger-source.md)
  matched the accepted API and Web digests. Both rollback images were available.
  Stable publication left the deployment unchanged.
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
