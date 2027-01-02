# GoldSrcOps backlog

Reviewed on 2027-01-02 at [main 208a0a1](https://github.com/tov-vl/gold-src-ops/tree/208a0a19290ac4be6a4cc0d38a474f79e247361c).
The [roadmap](roadmap.md) defines the sequence. The items below describe
open decisions and their acceptance criteria. [Milestone history](milestone-history.md)
retains the previous backlog by revision. See the [release index](release-index.md) for individual milestones.

## Next Priorities

### First priority when a second player is available

- **P0 PLAY-1 - Complete the [pilot](gameplay-pilot.md).** Two humans, two
  independent Steam accounts, 30-45 minutes and a fresh
  [preflight](gameplay-pilot.md#freeze-immediately-before-playing).
  If the first player joins alone, note whether the [solo hint](player-solo-hints-0.45.0.md)
  is readable and suggests a clear next action.
  Record P01-P17, including failed repeats and untested reasons. Check the
  [private report](templates/gameplay-pilot-result.md) with the
  [offline verifier](../tools/release/check-gameplay-pilot-report.py).
  The owner reviews the underlying observations and classifies the session
  as `Core passed with limits`, `Partial` or `Failed`.
- **P0 PLAY-2 - Review the result.** Preserve any limitations. Stop on a
  critical defect, record its impact and verify a correction before inviting
  more people. Select at most one follow-up, or record `No change selected`.
  Do not infer multiplayer balance from two participants.

### Before the pilot

The [gameplay review in Russian](gameplay-product-review-ru.md) records
the local checks and individual timings. These tasks do not block PLAY-1.

- **P0 JOIN-4 - [Web v2.140.0 shipped](v2.140-play-sharing.md).** Web now
  keeps the link visible on wide screens after joining while fresh status
  confirms free places. Only an empty server gets the invitation prompt.
  See the [original rule](v2.134-play-invite.md) for prior behavior.
  Chromium covered both languages, five widths, keyboard focus, manual
  copying and loss of availability. Both public guides passed with an
  empty server. In PLAY-1 check whether the host can share the link
  unaided after joining.
- **JOIN-6 - [Web v2.143.0 shipped](v2.143-play-share.md).**
  The system chooser showed the exact Russian and English play URLs on
  an Android emulator. Cancellation and reopening worked on both pages.
  In the [Windows 11 follow-up](v2.143-play-share.md#windows-11-follow-up-december-30),
  Chrome and Edge both reopened the menu after cancellation on each
  page. We verified both localized URLs in Edge on first opening and
  rechecked only the Russian preview on the second opening.
  A manual link remains available without JavaScript.
  Check unaided sending and receipt in
  [PLAY-1](gameplay-product-review-ru.md#join-6).
- **PRODUCT-18 and JOIN-7 - [Guest walkthrough](invitation-journey-ru.md) completed locally.**
  Four simulated transfers to a fresh browser preserved the language and
  removed the referral and fragment. With the Steam handoff intercepted,
  both guides led back to the correct command. On short screens the
  help link required scrolling. Observe the first obstacle in PLAY-1.
  Keep the prototype separate from the release. Never infer launch
  success or a missing client from a click, focus change or timeout.
- **P1 JOIN-8 - [Connection help](invitation-journey-ru.md#join-8) merged, release pending.**
  In both languages the guide stayed loaded for direct and tagged visits.
  Keyboard focus moved to help and back to the command. Back and forward
  navigation preserved the original entry and produced no extra help
  action. With scripts disabled or history writes blocked the ordinary
  link still works and may need a network request. After JOIN-5, verify
  both languages and directory links in the next Web release that includes
  the fix. The pilot can use the plain guide link.
- **P1 JOIN-9 - [Steam connection hint](invitation-journey-ru.md#join-9) merged, release pending.**
  [PR #733](https://github.com/tov-vl/gold-src-ops/pull/733) passed full CI
  in the PR and on main. Verify both languages with JOIN-8 after JOIN-5.
  After a Steam attempt, both languages offer a retry and console steps
  for the same address. No new metric or automatic retry. The local browser
  intercepted the handoff. Check whether a guest can find the command
  unaided in PLAY-1 if the game does not open. No deployment.
- **JOIN-10 - [Phone-to-PC invitation](invitation-journey-ru.md#join-10) checked locally.**
  Highlight sharing on a small touch screen and copying when the menu
  is unavailable. With one free place the neutral link label and both
  actions fit at 320 x 568 in both languages. In PLAY-1 check whether the
  guest can transfer the link without prompts and tell which device to use.
- **UX-4 to UX-6 - [Web v2.144.0 shipped](v2.144-player-pages.md).**
  The home page and play guide
  share a [compact server card](../src/GoldSrcOps.Web/Components/Pages/PublicServerCard.razor).
  The invitation stays available after joining. On narrow screens the
  [player search](../src/GoldSrcOps.Web/Components/Shared/PlayerSearch.razor)
  opens above the leaderboard and retains the query when collapsed.
  Without JavaScript the form is always visible. Keep the existing
  search URLs, ranking rules, anonymous action limits and
  [population checks](solo-practice-trial.md) across the transition.
  [Live checks](v2.144-player-pages.md#public-acceptance) covered both
  languages. The two-player invitation check remains part of PLAY-1.
- **P0 ROUND-1 - Isolated comparison complete.** Twelve pre-plant deaths
  on Dust2, three per side in each format, with native timers. Median
  time to movement in an undecided round was 10.06 s after the last
  player on a side died in 1v1 and 1.03 s when a teammate survived in
  1v2. First movement alone took about 1.03 s in both. These measurements
  predate Adaptive Rounds.
- **ROUND-7 to ROUND-12 - [Adaptive Rounds 0.1.0 released](adaptive-rounds-0.1.0.md).**
  The empty 32-slot server passed R3 acceptance. Combat respawn remains
  enabled. A scored win with two to four players across both teams on
  a bomb map uses a 0.8 s pause and 2 s freeze. For PLAY-1, repeat the
  preflight against the accepted baseline and check P03-P05. Record
  the camera, win message, return of control and time to contact.
- **GAME-3 through GAME-18 - [Player interface 0.43.0 released](player-interface-0.43.0.md).**
  The compact HUD, score-first `/profile` and RU/EN `/rules` passed
  [server acceptance](player-interface-0.43.0.md#production-acceptance).
  During PLAY-1, check whether players can read the counters against
  the bright Dust2 sky and find the exact score in `/profile`.

- **GAME-19 - [Two-player route rehearsed](gameplay-product-review-ru.md#game-19).**
  On four bomb maps the last T respawned in 24 of 24 trials with C4
  active and CT alive. Movement preserved protection. Primary fire and
  a USP silencer toggle ended it early on separate spawns. The lab also
  reproduced the HP and reserve rewards on all five maps. The synthetic
  clients needed a diagnostic eligibility override. In PLAY-1 schedule
  [separate attempts](gameplay-pilot.md#a-two-player-route-for-p04-p06)
  and record missed setups as untested. Keep the public settings.
- **GAME-20 - [First visit 0.44.0 released](player-first-visit-0.44.0.md).**
  The first hint explains when the weapons change. The empty public server
  passed [R3 acceptance](player-first-visit-0.44.0.md#production-acceptance).
  In [isolated Steam checks](gameplay-product-review-ru.md#game-20) the
  invitation appeared once after leaving the menu on Nuke (RU) and Dust2
  (EN), and never after keeping it open for 33.88 s. In PLAY-1 check
  what the guest expects to happen after choosing a weapon.
- **PRODUCT-4 to PRODUCT-9 - [Solo hints 0.45.0 released](player-solo-hints-0.45.0.md).**
  The first player can get one suggestion after the weapon menus close
  and the freeze ends. The invitation remains in `/help`. Both restores
  and all 37 [host checks](player-solo-hints-0.45.0.md#production-acceptance)
  passed. The stable ZIP matched the accepted candidate byte for byte.
  In PLAY-1 observe whether the host treats the exercise as optional
  and finds the address without prompting.

### Discovery and outreach

- **P0 INDEX-1 - Verify the English weekly URL and Yandex refresh.**
  On December 29, 2026, both engines listed all six [sitemap](https://goldsrcops.com/sitemap.xml)
  pages. All ten URLs returned HTTP 200. Titles, descriptions, headings,
  canonicals and language links matched [Web v2.139.0](v2.139-public-search.md).
  Keep the four history URLs crawlable and outside the sitemap.
  - **Google.** Search Console confirmed successful sitemap processing
    on December 23. Google chose the intended home pages for both daily
    URLs (December 28 crawl) and the Russian weekly URL (December 25).
    The [English weekly URL](https://goldsrcops.com/?range=7d&lang=en)
    is excluded as "Crawled - currently not indexed". Its last crawl was
    October 14, before the release. The December 26 copy of the English
    home page links to it. On January 5, 2027, check the last crawl date
    and whether Google has selected `/?lang=en` as canonical.
  - **Yandex.** All six requests were processed. The crawl log showed
    five HTTP 200 responses on December 22. The last visible visit to
    `/play?lang=en` was December 14. All six titles and a four-slot home
    snippet matched the December 13 copy. The site advertises 32 slots.
    Sitemap processing remains unconfirmed. Recheck the English guide,
    titles, capacity and sitemap by January 5, 2027.
  - **Guide visibility.** Google crawled both updated guides on December 22.
    The first 28 full days run from December 23, 2026 through January 19,
    2027 in Search Console's Pacific time. The available data starts on
    December 13, leaving nine days before the crawl. Compare equal periods
    where possible. Leave missing dates unfilled. For Yandex, start
    counting the day after the first confirmed crawl of each updated
    language version. Separate branded and unbranded queries. Leave
    hidden queries unclassified.
- **P0 JOIN-5 - [Web rollout](v2.141-play-actions.md) verified.**
  Collection is active on the public site. The deployment default stays off.
  Review December 28 through January 3 inclusive (MSK) from 00:30 on
  January 4, after the [first full week](v2.141-play-actions.md#first-full-week).
  Keep the [four periods](v2.144-player-pages.md#join-5-measurement-boundary)
  separate. The first three cover 39, six and 18 complete hours. Check
  the fourth from December 30 at 18:00 MSK. The interim check through
  December 31 covered 93 of 93 eligible hours. Replace the initial 30
  hours of interval four with its full 102 hours. Exclude all three restart
  hours and withhold full-week action totals. The [offline review](../tools/research/engagement/README.md#review-action-counts-across-web-restarts)
  checks each capture against the schedule, digest and coverage rules.
  Use the [read-only report](../tools/research/engagement/README.md)
  for the other weekly sources. Interpret the [five actions](observability.md#public-play-actions)
  only within a verified interval. Compare page
  requests and game observations separately. No user matching,
  conversion rate or directory attribution.
- **P0 OUTREACH-1 - Arrange one ordinary session when PLAY-1 resumes.** Send one volunteer
  [a private invitation with two start times](community-outreach-ru.md). Record
  whether the guest reached the guide, attempted to join, gained control
  and played a round with the host. Broader posts follow PLAY-2.
  - In the seven days ending December 26 at 21:40 MSK, 25 browser-like
    requests reached `/play`. Fourteen had no referrer, ten came from
    the site and one named Google. Seven of 10,064 successful polls saw
    one occupied slot each. No poll reported two occupied slots. Eleven
    minutes had no poll and five polls failed. The game log recorded
    eight disconnects. There were no round-end events with participants.
    Short visits can fall between polls. A disconnect count does not
    identify distinct players or measure time spent playing.
  - After the cutoff, three test clicks reached the guide. CS-Trackers
    and HSZN omitted the referrer. MonWave sent it. Its public listing
    initially described a four-player server. After the December 26 edit,
    the description and counter both showed 32 slots. The play link and
    three tags stayed unchanged. FragFPS and SOURHOST offer direct Steam links.
    No directory can be credited with a game connection from these data.
  - Two synthetic `ref` requests reached the access log on December 26.
    Localized canonical and invitation URLs stayed clean.
- **OUTREACH-3 to OUTREACH-5 - Directory baseline recorded.**
  The December 27 [listing review](community-outreach-ru.md) found the
  server in the general CS-Trackers list and in neither mode filter.
  After the DeathMatch and description edit it appeared eighth of eight
  in DeathMatch. Free tracking exposed occupancy and availability.
  Card impressions and clicks remain unknown.
- **OUTREACH-6 and OUTREACH-7 - Tagged guide requests checked.**
  Real clicks preserved the CS-Trackers and HSZN labels. Only direct
  navigation verified the FragFPS label. Its public card still lacked
  a clickable site link on December 30. The December 27 request about
  Community Website visibility was still open without a reply.
- **OUTREACH-8 and BRAND-1 - Shortlist prepared.** Keep "GoldSrcOps Fast
  Re-entry" during measurement. Ask players to interpret "GoldSrcOps
  Respawn" before any rename. Consider one hosted evening on DTF after
  PLAY-2, with Coop-Land as an alternative. No public post yet.
- **P0 OUTREACH-9 - Review both sources on January 3, 2027 from 15:17 MSK.**
  Compare the 168 hours ending December 27 at 13:53 with the 168 hours
  starting at 13:54 MSK. The first week had six empty-to-occupied
  transitions across 10,048 valid adjacent pairs (5.97 per 10,000).
  Check listing visibility, coverage, shared occupancy and played rounds.
  Report both raw and adjusted counts. Exclude both edges of a test,
  maintenance or missing minute. Never bridge a gap. The category and
  copy changed together, and the second week includes a holiday.
  - Start the tagged comparison at 14:47 MSK on December 27, after
    setup. The first 23 h 7 min had complete coverage and no tagged
    requests. A copied link may be shared and a Steam join can bypass Web.
  - In the first 24 h there was one raw transition. After excluding one
    test minute and 14 minutes affected by maintenance, the single
    occupied observation had no eligible predecessor. No sample showed
    two non-bot occupants. No round end was recorded. Do not infer the
    number of sessions or the effect of the change from this sample.
  - On December 30 the server was visible in the CS-Trackers
    DeathMatch list. The CS-Trackers and HSZN links retained their
    referral tags. The first seven full days of tagged traffic end
    on January 3 at 14:47 MSK. Allow 30 minutes after each cutoff.
    The game comparison is ready to compute from 14:24. Preserve the
    remaining 40 Web hours first. Check the [separate boundaries](community-outreach-ru.md#outreach-9)
    so the last 53 minutes appear only in the Web totals.
  - Interim evidence on January 2 covers different periods. The first
    120 game hours had four eligible transitions across 7,156 adjacent
    pairs and six round ends with two participants on one day. The
    first 128 Web hours had one browser-like HSZN-tagged request.
    The offline replay passed 69 tests on January 2. Neither sample
    identifies a player's source. Complete both windows before considering
    listing changes or paid placement.
  - The first day projected 25.78 MiB of proxy log payload for a week.
    Four full segments allow about 40 MiB before storage overhead and
    compression. Verify both boundaries and hourly coverage on review.
    Keep the [JOIN-5](v2.141-play-actions.md#first-full-week) window separate.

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
- **BOT-48 to BOT-50 - Disabled candidate verified.** [PR #674](https://github.com/tov-vl/gold-src-ops/pull/674)
  added the [package check](solo-practice-installer.md#build-and-verify-the-host-package).
  The ZIP inside the [CI artifact](https://github.com/tov-vl/gold-src-ops/actions/runs/51027194103)
  and the independently downloaded [signed candidate](https://github.com/tov-vl/gold-src-ops/releases/tag/solo-practice-v0.1.0-rc.1)
  matched the reviewed bytes. This is a prerelease only.
- **BOT-51 and BOT-52 - Original plan retired, inquiries sent.**
  The original plan predates Adaptive Rounds. Its weapon replacement
  fails the startup check and the stock rounds plugin declines adaptation
  even with the practice controller switched off. Do not reuse the
  schema 4 installation or removal plan.
- **BOT-53 - [Combined profile](solo-practice-installer.md#bot-53-compatibility-rehearsal).**
  Schema 5 pairs the frozen practice ZIP with a separate rounds build
  that respects the scoring gate. Keep the existing stock release.
- **BOT-54/55 - Steam acceptance and paired artifacts.** A private Train
  run with one Steam client confirmed the gate during practice, return
  to the same team, unchanged scores and separate human and bot counts.
  [PR #682](https://github.com/tov-vl/gold-src-ops/pull/682) integrated
  the two profiles. [PR #683](https://github.com/tov-vl/gold-src-ops/pull/683)
  added the paired build. Both schema 5 plans and the updated runtime
  checks passed offline qualification.
- **BOT-56 - Signed companion published.** [Main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51369894272)
  and the [paired build](https://github.com/tov-vl/gold-src-ops/actions/runs/51369894197)
  passed. Both downloads matched the private trial inputs. The isolated
  engine covered all five maps and the return to ordinary play on Train
  and Dust2. The [Adaptive Rounds practice candidate](https://github.com/tov-vl/gold-src-ops/releases/tag/adaptive-rounds-practice-v0.1.0-rc.1)
  matched the signed hashes after download. Keep stock 0.1.0 for rollback.
- **BOT-57 - Stock preflight passed.** On December 23 the read-only
  check confirmed all three startup conditions in order. The host,
  control plane and public API agreed on Train with 32 free slots and
  no bots. The practice controller remains absent.
- **BOT-58 - Directory review, updated December 31.** These findings
  supersede the [December 22 review](solo-practice-trial.md#directory-review-on-2026-12-22).
  They apply to one labeled bot for up to 24 seconds with one human.
  Remove the bot on the next human join. Keep A2S replies unmodified.
  - **HSZN - confirmed.** Support permits the drill while the bot is
    identified as a bot. A sample contributes one human to current,
    average and peak online counts and ranking. The bot is listed
    separately. A description note is optional. Support closed the
    conversation on December 28.
  - **CS-Trackers - partial.** Support permits the drill and confirmed
    that 2/32 means occupied slots. The bot adds no ranking points and
    does not affect default placement. Support referred the follow-up
    to the public interface. How the chart, average and peak treat
    bots remains unconfirmed.
  - **FragFPS - pending.** The December 24 warm-up request was still
    open without a reply when we checked [private support](https://www.fragfps.com/support.html#support-desk)
    on December 31. Permission, labeling, counts and the effect on both
    [ranking factors](https://www.fragfps.com/trust.html) for human
    activity and consistency of populated samples remain unconfirmed.
- **BOT-62 to BOT-64 - [One invitation verified in isolation](solo-practice-trial.md#single-use-steam-invitation).**
  One real Steam account completed one drill on Train. Its next
  connection reached ordinary play. A separate mismatched invitation
  stayed closed. Two independent people still need to exercise handoff.
- **BOT-65 - [Paired rc.2 inputs](solo-practice-installer.md#build-and-verify-the-host-package).**
  Solo Practice rc.2 depends on the previous player addon and dictionary.
  Exclude rc.1 because it admits an uninvited player.
- **BOT-68 - [Local 0.43.0 pair](solo-practice-installer.md#bot-68-local-0430-pair).**
  Synthetic clients exercised single-use admission, storage isolation,
  Adaptive Rounds and rollback on Train and Dust2.
- **BOT-69 to BOT-71 - [Steam rejoin and telemetry](solo-practice-trial.md#bot-69-and-bot-70).**
  Train and Dust2 preserved the score and refused a second drill.
  The Dust2 repeat matched a single event to an ordinary timeout after
  rejoin. The offline check now requires both server and A2S evidence.
- **BOT-72 - Verified the pair from main.** [PR #689](https://github.com/tov-vl/gold-src-ops/pull/689)
  merged as `c40b559`. [Full CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51804722058/attempts/2)
  passed after one Browser Smoke retry. Both [package downloads](https://github.com/tov-vl/gold-src-ops/actions/runs/51804722056)
  matched the reviewed PR and private Steam builds byte for byte.
- **BOT-73 - [Signed rc.3 published](https://github.com/tov-vl/gold-src-ops/releases/tag/solo-practice-v0.1.0-rc.3).**
  Independent downloads of Solo Practice and its Adaptive Rounds companion
  matched the signed checksums, manifests and main builds. The updated
  schema 5 install and removal plans passed offline checks against the
  0.43.0 baseline. No host changes or public activation took place.
- **BOT-74 - [Local 0.44.0 pair](solo-practice-installer.md#bot-74-local-0440-pair).**
  The unsigned rc.4 builds passed isolated invitation, first-visit,
  scoring, schema 5 installation and rollback checks with Team Spawns
  0.1.1. The rc.3 Steam results cover 0.43.0 only.
- **BOT-75 - [Private Steam acceptance](solo-practice-installer.md#bot-75-private-steam-acceptance).**
  Four launches on Train and Dust2 verified the same rc.4 ZIPs with
  OpenGL, a single admission per invitation and ordinary play on rejoin.
  Separate client exit from delayed server removal in visit measurements.
  Independent A2S counts and a two-person handoff remain unverified here.
- **BOT-76 to BOT-78 - [Confirmed departure](solo-practice-installer.md#bot-76-to-bot-78---confirmed-client-departure).**
  Two Train exits left the roster empty in 754 and 761 ms before client
  cleanup. The private observer checks the engine reason, two separate
  empty rosters and two fresh process observations. Reconcile an
  uncertain exit without replaying it. Keep the 60 s timeout unchanged.
- **BOT-79 - [Local 0.45.0 pair](solo-practice-installer.md#bot-79-local-0450-pair).**
  The unsigned rc.5 pair passed isolated checks for early and late
  bot entry, private `/help` links, single-use admission, ordinary
  scoring and rollback.
- **BOT-80 - [Private Steam checks on 0.45.0](solo-practice-installer.md#bot-80-private-steam-checks-on-0450).**
  On Train and Dust2 the same rc.5 pair admitted one drill per map.
  Four Steam launches confirmed ordinary play on rejoin, OpenGL hints
  and explicit departure before cleanup. The orange chat line was
  harder to read against bright sand on Dust2. Treat that as a visual
  follow-up. These client checks used the unsigned inputs.
- **BOT-81 to BOT-84 - Published pair, installation on hold.**
  [PR #728](https://github.com/tov-vl/gold-src-ops/pull/728) passed
  [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/52978900591).
  Both [main artifacts](https://github.com/tov-vl/gold-src-ops/actions/runs/52978900651)
  matched the independently downloaded [signed rc.5 pair](https://github.com/tov-vl/gold-src-ops/releases/tag/solo-practice-v0.1.0-rc.5)
  for Player Storage 0.45.0. BOT-84 checked the stock host on December 31.
  The FragFPS practice question is separate from website link visibility.
- **Public practice - on hold.** Keep practice off and quota zero.
  Record the remaining directory answers or applicable rules before
  installation. Silence grants no permission.
  Repeat preflight immediately before requesting R3 approval for the
  disabled profile. Decide activation separately. Verify guest handoff
  and ordinary scoring with two people. Stop if a bot counts as a human
  or practice events reach permanent scores or telemetry.

### Technical baseline

- **PLAY-0 - Verified locally and on the empty server.** Both A2S
  packet formats, a four-slot regression, mid-check drift, stale and
  missing activation signals and mismatched files have fixture coverage.
  The [December 28 checks](gameplay-pilot.md#server-preflight-evidence-on-2026-12-28)
  passed 87 checks each on Inferno and Nuke with Team Spawns 0.1.1.
- **PLAY-0.1 - Private worksheet generation rehearsed.** Use
  `--prepare-record` with a new standard preflight immediately before
  PLAY-1. It checks the current baseline and age, copies the header
  verbatim and leaves all 17 outcomes untested. The offline verifier
  still requires both participants' observations and reasons for omissions.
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

- **P1 PRODUCT-14 to PRODUCT-17 - [Next game candidate](next-game.md#release-boundary) published.**
  [PR #729](https://github.com/tov-vl/gold-src-ops/pull/729) reached main.
  The signed API and Web candidate passed CI and independent image checks.
  The January 1 read-only review and local migration rehearsal support
  an R2 plan only. Recheck access, backup and recovery before any
  approved rollout. Keep the public schedule empty during acceptance.
- **PRODUCT-19 - [Visitor review](invitation-journey-ru.md#product-19) completed locally.**
  The time required scrolling at 320 x 568 and 360 x 640. A local
  summary linked to the full card without moving the Steam button.
  Check whether a guest can identify the date, Moscow time and current
  occupancy independently. Announce a game only after PLAY-2, approval
  for an open session and agreement between host and guest. Send changes
  in the original chat. The link carries no booking or fixed time.
- **PRODUCT-20 - [Meeting shortcut](invitation-journey-ru.md#product-20) checked locally.**
  In a single column the subtitle links to the full card until the window
  ends. The same refresh removes both on cancellation or failure. Check
  that a guest understands Moscow time and distinguishes a scheduled game
  from current occupancy. This change is outside the signed candidate.
- **P1 GROUP-1 - Test a reason to return.** Depends on PLAY-2 and a usable
  baseline. Agree on a window and run the [small series](community-growth.md).
  Report distinct participants, return opportunities, voluntary and prompted
  returns, unknowns, critical errors and one decision for the next series.
- **P1 DATA-1 - Decide on activity reporting.** Requires real visits and an
  agreed use for the result. Define population, time window, opt-in matching,
  missing coverage, exclusions and retention. Use anonymous totals. Keep
  manual notes if automation would not change the decision.
  The [isolated prototype](../tools/research/gameplay-visits/README.md)
  measures connections and possible encounters with synthetic participants.
- **DATA-2 - Private Steam check completed.** The [two cycles](gameplay-visits-design-ru.md)
  covered window close, explicit disconnect, reconnect, map change and
  bidirectional packet loss. A timeout and a client disconnect both set
  the drop flag. Report time to slot release and keep voluntary early
  exits unknown. A map change closes one window and opens another.
  Replay now checks all three admission markers and both directions of
  packet loss. A server query without a connection recorded zero visits.
  The December 26 LAN check caught a clock reversal during team selection.
  The observer now uses server frame time. The [independent check](../tools/research/gameplay-visits/tests/verify_lan.py)
  confirmed one spawn at 10.12 s and slot release at 58.34 s. The largest
  difference across the window, spawn and slot measurements was 4.8 ms.
  Keep the earlier interrupted and unsynchronized windows out of the totals.
  No public collection or cross-visit matching is enabled.
- **DATA-3 - Single-window rehearsal completed.** The [isolated profile](../tools/research/gameplay-visits/README.md#single-window-rehearsal)
  limits observation to one map and 15 minutes. A local operator can stop
  with partial connections marked separately or discard the whole window.
  Keep the private summary in memory for at most 15 more minutes. No disk
  history, public reporting or automatic restart. Both Dust2 runs produced
  five ordinary round events, 160 seconds apart. Before a separate R3
  decision, agree on the session and exclude test traffic. Skip collection
  when the result would not change the next play session.
- **DATA-4 / DATA-5 - Inactive package rehearsed locally.** The read-only
  host review established the ordinary 32-slot profile. The
  [installer rehearsal](gameplay-visits-installer.md) kept observation off
  across five maps and a cold restart. Rollback preserved both synthetic
  vaults and restored the original baseline. Verify the downloaded CI
  artifact before proposing R3. Installation and observation are separate
  decisions.
- **P2 GAME-1 - Validate one improvement.** Requires a documented player
  problem from PLAY-2 or GROUP-1. Compare the same scenario before and after,
  test the relevant technical boundary and record player confirmation and
  rollback criteria. A pilot blocker can advance ahead of GROUP-1.
  If players miss their personal progress, try a short summary in the
  existing profile. If coordination fails, try a timed invitation mockup.
  Keep both ideas conditional. Preserve rank thresholds and combat rewards
  unless repeated observations justify a separate comparison.

## Decisions and maintenance

| Item | Trigger | Completion |
| --- | --- | --- |
| SUPPORT-1 | Owner decision on [supported versions](../.github/SECURITY.md) | Explicitly name the maintained lines and preserve private reporting. A release tag alone does not grant support. |
| CI-1 | Completed on 2026-12-12 after [three comparable runs](technical-acceptance.md#ci-timing-after-prs-633-635) | Keep the current jobs. The maximum possible savings with unchanged browser timings were 24, 45 and 79 s. Revisit on a sustained slowdown. |
| CI-2 | Another unmarked HTTP 400 in [Browser Smoke](v2.137-play-capacity.md) | Capture the failing stage and sanitized header presence on the exact runner. Distinguish a missing fixture response from a missing browser header before changing tests. Keep timeouts and assertions intact. |
| OPS-1 | A new warning or missed receipt | Use the [warning runbook](game-host-warning-triage.md) or [Archive checks](v2.117-archive-reliability.md#first-checks-for-the-external-timer). Preserve prior claims and distinguish export gaps from missing source data. |
| LAB-1 | A client change or interrupted updater operation | Run the affected [client scenario](../tools/client-lab/README.md) or [offline reconciliation](client-updater-recovery.md#offline-reconciliation-after-interruption). Keep the signed package and previous evidence. |

## Current Status

- **Five-map upgrade accepted on 2026-12-28.** [Team Spawns 0.1.1](team-spawns-0.1.1.md)
  adjusted 13 starts across four maps. The five-map production check
  preserved 32 slots and both vaults. During PLAY-1, record any blocked
  first step with the map and team. Multiplayer balance remains unverified.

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
- **OPS-1 - [Archive resumed on 2027-01-01](archive-trigger-rollout.md#forward-archive-resumption-on-2027-01-01).**
  Both scheduled slots reached `Verified`. Two independent Recovery jobs
  matched the object hashes, sizes and reports. Keep the `Unknown` claim and the
  341-hour coverage gap in the record. Retain the earlier
  [November](archive-trigger-rollout.md#forward-archive-resumption-on-2026-11-30)
  and [December](archive-trigger-rollout.md#forward-archive-resumption-on-2026-12-05)
  gaps alongside the [2.132.1 acceptance](archive-trigger-progress.md#21321-r3-acceptance-on-2026-12-08).
- The [daily PostgreSQL decision](postgresql-backup.md#production-cadence-decision)
  and [weekly player schedule](game-player-data-schedule.md) stand.
  The one-hour RPO was tested in isolation. No change of provider or cadence
  is queued.
