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
two occupied slots, two bots and 30 free slots. The expected real case
of one human and one bot was not sampled. The
[join contract](../src/GoldSrcOps.Contracts/Monitoring/PublicServerJoinResponse.cs)
passes only occupied and maximum counts to the
[guide](../src/GoldSrcOps.Web/Components/Pages/Play.razor). It would
show `2 / 32` for both cases. This was a code review, without connecting
the public site to the lab.

If solo play remains a priority, test a separate practice round with
objectives and progression isolated. Require a clean handoff, useful
contact time, explicit human/bot counts and a review of directory rules
before considering public use. No public trial is proposed.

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
