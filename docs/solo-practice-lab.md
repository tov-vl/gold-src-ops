# BOT-1 - Solo practice on the five-map profile

**Decision on 2026-12-15. Keep the public server bot-free.** A departing
bot can leave an objective running. A second participant can then inherit
the result. This happened twice on Inferno. A low resource cost alone
does not justify a public trial.

## Scope and reproducibility

- Isolated ReHLDS, one CPU, 1 GiB RAM, loopback only, no published
  ports or external network. The five BSP files, engine, managed
  [game profile](../ops/gameserver/fast-reentry-loadout-v1.cfg),
  [Team Spawns 0.1.0](team-spawns-0.1.0.md) and
  [player storage 0.42.0](round-scoring-0.42.0.md) matched the local
  accepted inputs before instrumentation. Fresh, disposable vaults only.
- [YaPB 4.4.957](https://github.com/yapb/yapb/releases/tag/4.4.957)
  identified itself as build 957, revision `9b9d4b6`. The
  [source license](https://github.com/yapb/yapb/tree/9b9d4b655898744dcef1f3dfb87bcd4b4554b41e)
  is MIT. The locally measured Linux archive SHA-256 was
  `8c095ac89b9b2ccc70a66a71d608e1a570b5268c57c6083ced8c06161533a4b1`.
  It included a nonempty graph for each map. No separate graph downloads.
  No third-party binaries or graphs are included here.
- Use normal quota zero on load, one explicitly labeled `[BOT]` opponent
  during practice and zero on exit. Disable fake latency, avatars, chat,
  radio and graph downloads. The [native quota logic](https://github.com/yapb/yapb/blob/9b9d4b655898744dcef1f3dfb87bcd4b4554b41e/src/manager.cpp#L1216-L1231)
  excludes synthetic clients. A local controller counted test actors
  separately, checked the welcome flag and controlled quota. An instrumented
  copy of the addon treated only these actors as players with synthetic
  identities. This does not establish Steam behavior or native automatic
  admission. No real player participated.
- The two 40-second resource samples used the unchanged player addon
  and the same stationary fixture on Dust2. The bot sample includes
  quota activation and round startup. CPU is process time divided by
  elapsed time. RSS is the mean of quarter-second samples. Frame p95
  uses rounded game-clock deltas in milliseconds. One pair on a local
  container cannot establish production capacity. YaPB reported failures
  saving derived navigation caches. Treat these as cold runs.

| Dust2 | CPU, % of one core | RSS, MiB | Frames | p95, ms |
| --- | ---: | ---: | ---: | ---: |
| Without YaPB | 2.84 | 100.66 | 3,925 | 11 |
| One opponent | 7.36 | 112.45 | 3,822 | 11 |

## Admission and time to first contact

Empty, spectator-only and early second-arrival cases kept quota at zero.
After a lone participant joined CT, the controller waited at least 15
seconds and confirmed welcome handling before requesting one T opponent.
The controller observed no menu or screen pixels. Starting the game with
both teams populated triggered the native commencement and restart.

| Map | Second actor | Delay to quota request, s | Second join to bot exit, s | First unobstructed line of sight |
| --- | --- | ---: | ---: | --- |
| Dust2 | T | 15.080 | 0.187 | 69.977 s after request, after the verdict |
| Dust2 | CT | 15.057 | 0.466 | None in 14 s |
| Inferno | T | 15.035 | 0.363 | None in 63 s |
| Nuke | CT | 15.044 | 0.095 | None in 63 s |
| Train | T | 15.026 | 0.367 | None in 63 s |
| Office | CT | 15.021 | 0.159 | None in 63 s |

The observer sampled visibility between the two live entities at roughly
50 ms intervals. On Dust2 the only sighting in the long observation came
1.397 s after the objective verdict. No active-round encounter was
confirmed in this matrix. These bounded observations describe a stationary
participant. They give no estimate of contact time for a moving human.

## Handoff and integrity

- Both simulated participants kept their connections and selected sides.
  Joining the same side left them without an opponent. The controller
  issued no team switch, restart or result command.
- On Inferno the engine reported an objective win **6.885 seconds after
  bot exit**. In the follow-up it happened after **22.099 seconds**.
  Each case produced one local round record. The unchanged
  [event contract](round-ended-producer-engine-acceptance.md) counts
  connections at the verdict. That snapshot cannot establish that the
  whole round was human-only. Exclude all these runs from PLAY-1.
- The diagnostic scoring calls covered both directions of a mixed
  encounter. Rank, saved and map K/D, best streak and leaderboard stayed
  at their initial values. A simulated death cleared the current streak.
  The bot had no saved profile. The map menu rejected the bot and its
  native vote stayed at zero. Native vote threshold behavior with human
  voters remains unverified.
- After the second Inferno verdict the engine started a fresh round
  5.001 seconds later. With two simulated actors and no YaPB opponent,
  a scoring fixture then produced one saved kill, one saved death,
  best streak one and two leaderboard entries.
- On last exit the engine recorded a draw and A2S returned to 0/32
  with zero bots. A fixture that forced a spawn during slot reuse hit
  a ReAPI connection error even without YaPB. The stock addon passed.
  Moving fixture classification after client insertion and deferring
  its spawn by 250 ms passed reconnect and a new 15.073-second delay.
  Train to Dust2 cleared the roster and quota. After removing YaPB and
  restoring the original Metamod list, a fresh stock run showed 0/32,
  zero bots and no YaPB quota variable.

## Public status and next decision

The fixture and the opponent both carry the engine bot flag. A2S showed
two occupied slots, two bots and 30 free slots. [BOT-20](#bot-20---opengl-feedback-after-the-fix)
later sampled a private game client and one bot. The
[join contract](../src/GoldSrcOps.Contracts/Monitoring/PublicServerJoinResponse.cs)
passes only occupied and maximum counts to the
[guide](../src/GoldSrcOps.Web/Components/Pages/Play.razor). It would
show `2 / 32` for both cases. This was a code review, without connecting
the public site to the lab.

The [separate practice round](#bot-17---practice-lifecycle) below addresses
handoff in isolation. Useful contact time, explicit human and bot counts
and a review of directory rules still matter before considering public
use. No public trial is proposed.

## BOT-12 - Practice guidance

On 2026-12-16 the [isolated module and tests](../tools/research/solo-practice/README.md)
adopted the two compact lines at 8% from the left and 63% from the top.
The earlier OpenGL comparison at 1920 x 1200 favored this offset on the
edge of the bright Train cloud. Both offsets were legible on the sampled
Dust2 wall. The bright center of the cloud remains a difficult background.

The controller sent no hints on an empty server. With a synthetic
participant it issued the English block on Dust2 and the Russian block
on Train. A separate trace recorded 16 calls per map and none after
practice ended. At the configured hold and fade, the block would expire
0.52 s after exit on Dust2 and 0.48 s on Train, before the next message
in both cases. These are server-clock estimates. No new client frames
were captured. This test provides no evidence for PLAY-1.

## BOT-17 - Practice lifecycle

On 2026-12-16 the BOT-13 through BOT-16 handoff and shutdown logic moved
into a [lab-only module](../tools/research/solo-practice/README.md).
The early five-map decision still stands. This experiment covers Dust2
and Train with fresh disposable storage. The public profile stays bot-free.

The controller owns one practice pair at a time. It checks connection
serials, leaves team choice to the player and blocks scoring through bot
departure and the round restart. It cancels only its own timer. A roster
change can arrive before the next frame, during bot departure or just
before the round hook. Tests cover each ordering, including a replacement
timer that must neither be cancelled nor counted as a practice reset.

The repository fixtures ran on the local engine with 272 guidance checks,
702 lifecycle checks and 20 host checks. The host fixture exercises the
real player storage death handler and GameDLL clock on an empty server.
Five controlled faults in disposable copies all failed their expected
checks. See [local commands](../tools/research/solo-practice/README.md#run-the-regression-suite).

A separate engine experiment used simulated participants, YaPB 4.4.957
and the same controller and round adapter. These results require private
lab inputs beyond the repository fixtures.

| Scenario | Local evidence |
| --- | --- |
| BOT-13 and BOT-15 | 90 roster runs across 31 scenarios, including 28 reversed assignments. Covered team selection, owner departure, session replacement and a third arrival. |
| BOT-14 | 58 cycles in 12 runs. Checked slot reuse, ordinary scoring and independent readback of disposable player records. |
| BOT-16 | 95 transitions in 85 runs. Four used the full 25-minute limit. The other 91 shortened the limit and kept the native intermission. 37 reloaded the same map name. |
| Cleanup | No stale state or new hints across 92,622 observed server frames after closure. The controller removed 15 owned timers and preserved eight native countdowns. Each map series finished with one ordinary scoring control. |

In three Train attempts, two separately queued commands landed on
neighboring frames, 10.05-10.46 ms apart. They were checked separately
for session continuity and excluded from the simultaneous case. Sending
each departure and replacement in one command buffer produced two
same-frame refills under the original 10 ms limit.

## BOT-18 - One LAN client across maps

On 2026-12-17 one OpenGL client followed the native Train-to-Dust2
rotation in one process with a shortened map limit. The Russian hints
and boundary were gone at the first sample 1.708 s after Train ended.
Dust2 started with no bot, then admitted one new bot. The English hints
and boundary were gone at the first sample 1.666 s after the ordinary
round resumed. The server confirmed movement and unchanged team and
score. The Train chat incorrectly reported inactivity after just 2.134 s.

## BOT-19 - End feedback

The [scene feedback module](../tools/research/solo-practice/README.md#end-feedback)
now separates map shutdown from the 9 s wait deadline. Shutdown has
priority until the result is delivered. It keeps the cleanup and
diagnostic signal and sends no closing chat. On the same map the
original participant receives one idle message after an inactive wait.

Two local engine runs reproduced the original issue in Russian and
English. Two corrected runs reversed the locales between runs. Each
used one stationary synthetic participant per map and YaPB. Train
ended through the game clock. Dust2 ran the full wait in real time.
The test captured formatted chat at the server output.

| Exit | Russian | English |
| --- | --- | --- |
| Train intermission | `map_end`, zero closing messages | `map_end`, zero closing messages |
| Dust2 inactivity | `idle`, one message after 9.044 s | `idle`, one message after 9.057 s |

Both corrected cycles cleared the zone, returned to ordinary play
with zero scores on Dust2 and ended with no exported events. The
[repository suites](../tools/research/solo-practice/README.md#run-the-regression-suite)
passed 272 guidance, 702 controller, 246 feedback and 20 host checks.
Nine deliberate faults in temporary copies were detected. The build
without the fixture also passed an empty two-map startup and shutdown
check. BOT-19 did not repeat the live OpenGL observation. Neither run
establishes PLAY-1 acceptance or changes the public profile.

## BOT-20 - OpenGL feedback after the fix

On 2026-12-17 (MSK) one OpenGL client (1920 x 1200) followed the normal
Train-to-Dust2 rotation with a shortened map clock. One launch produced
ten client signals and nine captures. The controller matched the sources
in [PR #664](https://github.com/tov-vl/gold-src-ops/pull/664).

| Map and language | Server time from start of the wait | Client observations after the end signal |
| --- | --- | --- |
| Train, RU | `map_end` at 2.141 s | No idle line at +1.722 s or +3.790 s. The [BOT-18](#bot-18---one-lan-client-across-maps) line was visible at +1.708 s. |
| Dust2, EN | `idle` at 9.054 s without movement | One correct idle line visible at +1.662 s. |

The capture times describe the samples. They do not measure chat
latency. Both maps cleared the hints and boundary.
The client confirmed arrival on Dust2 21.217 s after the Train end
signal. A new drill started, then the server confirmed movement in
ordinary play with the same team and zero scores.

Private A2S samples showed two occupied slots including one bot on
each map, one occupied slot and zero bots after practice, then zero
occupied slots after disconnect. Capacity stayed at 32. The event producer
was disabled. Live event filtering, public counts, moving encounters
and the two-player pilot remain outside this run. See the
[BOT-21 integration plan](solo-practice-integration.md).

## BOT-22 - Same-map stop

On 2026-12-17 the [private host](../tools/research/solo-practice/README.md#stop-and-resume-on-one-map)
ran on ReHLDS with YaPB 4.4.957 and the 0.42.0 scoring and storage code.
Each disposable server stayed on one map with no network or published
ports. A synthetic participant killed the training bot. We waited for
its respawn and switched practice off just after the eleventh hint.

| Map and language | YaPB departed | Ordinary round and scoring resumed |
| --- | ---: | ---: |
| Train, RU | 0.19 s | 1.38 s |
| Dust2, EN | 0.21 s | 1.28 s |

These are game-clock samples from the stop frame. In both runs the
four walls disappeared, guidance stopped refreshing and no idle line
was sent. Scoring stayed blocked through bot departure, the nominal
visual lifetime and the restart. An earlier probe exposed a 10.76 ms
gap between frame start and text output. The host now waits for expiry
from the actual send. No graphical client took part in this check.

The training kill produced one engine frag and no addon kill. The frag
returned to its starting value. Team, round count, objective settings,
vote flags, HUD and weapon menu survived. The switch rejected an early
enable. A fresh opt-in after cleanup started a new wait that we cancelled.
A second synthetic participant reused the vacated slot and received the
welcome. One ordinary kill then added one kill, one death and one streak
increment. The LAN participants had no persistent profiles.

A2S counted both the synthetic participant and YaPB as bots. Occupancy
fell from two to one out of 32 before the guest joined. The map menu
correctly rejected the synthetic caller. Separate EN Train and RU Dust2
runs admitted that caller in a test-only menu adapter and opened both
`/maps` and `/guns`. A separate empty-server rotation confirmed that
the next map starts off even if the previous one was enabled.

The [regression suite](../tools/research/solo-practice/README.md#run-the-regression-suite)
passed 1,714 checks including 406 [stop checks](../tools/research/solo-practice/tests/stop-tests.inc).
The event producer stayed disabled in BOT-22.

## BOT-23 - Addon and telemetry

On 2026-12-17 the [private pair](solo-practice-integration.md#bot-23---integrate-with-the-addon-in-isolation)
ran with the event producer enabled throughout. The
[integration suite](../tools/research/solo-practice/README.md#run-the-addon-and-producer-together)
used fresh nVault files, the accepted 0.42.0 storage module and a local
queue with no network. The addon alone treated two synthetic connections
as eligible for persistent scores. The producer still saw the engine's
two simulated clients as `players=2` and `bots=2` in ordinary play.

| Cases | Local result |
| --- | --- |
| Cold starts and default-off play | The private build matched 19 startup status lines from 0.42.0 on each of the five maps without YaPB. An ordinary elimination counted once on each map. |
| Empty Train and Dust2 | The pair without test commands accepted enable and stop with zero bots and no changes to either vault. |
| Missing graph, dictionary or compatible producer | Admission failed. The HUD, weapon menu, ordinary scoring, voting and event queue still worked. |
| Second placement blocked | The controller removed the walls and the bot. Both ordinary rounds completed on the same map. |
| Active stop and guest handoff | With each plugin load order, a controlled verdict during practice or after YaPB left produced zero records. The guest retained the team choice. A late team point did not carry over. |
| Participant death | A world death ended practice with `down`. It left the participant's deaths and streak unchanged. |

During the drill, killing the labeled bot did not heal the participant,
refill ammunition, advance a rank or write a score. A deliberate weapon
change was saved once. The gate also blocked a simulated kill between
eligible opponents during handoff. No training event entered the spool.

The first ordinary elimination took the participant from 24 to 25 kills,
from streak 2 to 3, from rank index 0 to 1 and from second to first on
the leaderboard. The opponent went from 5 to 6 deaths. Healing restored
15 HP and the weapon reserve refilled. After a drill or interrupted setup,
a second round ended by native C4 defuse. GameDLL awarded one point per
round. Each verdict yielded one distinct `round.ended` envelope. Voting
retained the engine's quorum rule and then accepted one vote after a
teammate joined.

The [offline reader](../tools/player-data-recovery/load.py) checked all
eight records in the closed files. In eight additional stops before any
ordinary kill, every score and its timestamp stayed intact. Only an
explicit weapon choice changed its preference record and timestamp.
A new server process read the post-round scores, choice, streak and
standings without extra writes in all 23 scoring cases. Three temporary
negative controls caught a lost streak, a kill credited during handoff
and a practice verdict published after the bot left.

Across 35 cases the offline agent imported 35 ordinary records
(23 eliminations and 12 defuses) into disposable SQLite
queues with delivery disabled. An empty follow-up import added no rows.
This evidence excludes API delivery, real Steam authorization, client
input and PLAY-1.

## BOT-24 to BOT-36

On December 17, BOT-24 used one private OpenGL client. From the end of
freeze, first contact occurred at 0.16 s on Train and 0.62 s on Dust2.
The first deaths occurred at 3.78 s and 5.74 s, respectively. Ordinary
movement resumed on both maps. These measurements predate layout C.

BOT-25 through BOT-30 found that the first movement direction mattered
on Dust2. The lab moved the drill to the gate and limited retreat after
combat began. In BOT-30, map geometry obscured at least one sampled
silhouette point in 19 of 64 long-left trials with B and 0 of 64 with C.
C still allowed a rear pass in 14 of 32 separate approach trials. These
are scripted geometry checks, not player ratings.

BOT-31 through BOT-35 checked the view after a long left step. The earlier capture in BOT-33 missed the requested interval.
On December 20, BOT-35 bracketed frame 12 between 0.86317 and 0.96613 s
after protection ended. Both server observations showed 74 HP. The
1920 x 1200 OpenGL frame matched the acknowledged digest. The bot was
visible against the left edge of the right arch, with low contrast at
the head. This single frame cannot establish continuous visibility or
how quickly a new player recognizes the bot. A separate route still
allowed a flank.

The relay dropped three packets between exercises and reported
`tunnel_exited` after game cleanup. The counter stayed constant during
the measured exercise. Separate checks confirmed socket and container
closure. This was not a loss-free transport test.

BOT-36 adopts [layout C](../tools/research/solo-practice/README.md#dust2-gate)
in private practice only. Train remains the control. On December 20,
six local suites passed 4,087 assertions including 2,346 for opponent
control. All 35 isolated integration cases passed, including 23 storage
readbacks. Temporary copies with the previous approach point or a
shifted retreat threshold failed the corresponding tests. These runs
used the local spool without agent import or network delivery.

The next step is
[accurate occupancy](solo-practice-integration.md#before-any-public-trial).
PLAY-1 still requires two humans.
