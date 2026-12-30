# BOT-39 - Prepare a limited solo practice trial

**Hold public activation.** The [R2 release](v2.138-public-counts.md)
delivered separate human and bot counts. The [game preview](../tools/research/solo-practice/README.md#build-and-check-the-offline-preview)
is restricted to isolated testing. The [BOT-45 installer](solo-practice-installer.md)
requires a separate disabled host package and a target-specific R3 decision.
Run [PLAY-1](gameplay-pilot.md) on the ordinary bot-free profile as soon as
two people are available.

## Directory review on 2026-12-22

One human and one labeled opponent occupy two of 32 slots. A directory
may show both occupied slots if it distinguishes the bot. It must not
present the bot as a second person or credit it as human activity.
Questions went to all three on December 21. Delivery to HSZN was deferred.
No FragFPS reply was found by December 22. Keep public activation on hold.

| Directory | Evidence | Still to confirm |
| --- | --- | --- |
| [FragFPS](https://www.fragfps.com/trust.html) | Reads the bot field and weights sustained human activity at 40%. [Section 3](https://www.fragfps.com/terms.html) prohibits deceptive activity and scanner manipulation. | Confirm acceptance, how the card distinguishes the two occupants and whether a bot affects either human activity or populated samples. |
| [HSZN](https://hszn.ru/legal/terms) | Section 5.3 prohibits inflated online counts. Section 6.1 links online counts to ranking. [Developer methods](https://hszn.ru/developers/methods) describe current, average and peak counts. | Confirm permission, the human count in each metric, the impact on ranking and any required label. |
| [CS-Trackers](https://cs-trackers.ru/terms) | Support confirmed on December 21 that one labeled opponent may join the first human for a short drill and leave when a second human joins. A poll can show 2/32. A listing note is optional. | Confirm whether the card distinguishes the bot and whether it affects ranking. |

Record a dated answer or a specific published rule for each outstanding
point. A missed scan cannot establish exclusion. Keep the real bot flag,
a visible `[BOT]` name and unmodified query replies. Never simulate human
connections or extend the drill to get into a sample.

## BOT-43 and BOT-44 - Private A2S observations

On December 21, 2026 the private Train profile answered the Steam
connection handshake while `-nomaster` suppressed both A2S queries.
Keep that flag during admission. The lab enabled query handling only
after removing the external route. An independent container paired
A2S_INFO with A2S_PLAYER and counted the visible `[BOT]` labels.

At 400 ms per pair, challenge traffic exhausted the per-IP budget of
180 datagrams per minute. A separate empty control reproduced 113 blocked
requests. At two seconds, 35 control pairs succeeded without blocking.
During the faster visit one INFO response briefly reported two occupants
and zero bots while the player list already contained the labeled bot.

The [two-second check](../tools/research/solo-practice/README.md#independent-practice-counts-on-a-private-bridge)
confirmed all phases in a separate empty control and one Steam visit.
Times below measure completion of two successive matching pairs from
query activation for the first two rows and the independent engine
observation for each later row. The deadline was four seconds.

| Phase | Humans | Bots | Free of 32 | Second confirmation |
| --- | ---: | ---: | ---: | ---: |
| Empty control | 0 | 0 | 32 | 3.015 s |
| Admitted before practice | 1 | 0 | 31 | 3.974 s |
| Practice | 1 | 1 | 30 | 2.107 s |
| Ordinary play | 1 | 0 | 31 | 2.078 s |
| Empty after departure | 0 | 0 | 32 | 3.398 s |

All 44 complete live pairs agreed, including five during practice.
One sample crossed query activation. One timed out during shutdown,
5.365 s after the empty mark. Neither contributed to confirmation.
The application decoder and RU/EN component replay matched the complete
responses. The game restored control on the same team, kept the seeded
values and timestamps and emitted no gameplay events.

**Keep public activation on hold.** The short mismatch from BOT-43
can still affect an individual poll. A private visit cannot settle
directory ranking, a second human's arrival or ordinary multiplayer
scoring. The preview remains ineligible for deployment.

## Before installation

1. Confirm directory treatment above and review an actual release path.
   The [lab controller](../tools/research/solo-practice/controller/practice-runtime.inc)
   still requires loopback, LAN mode and private readiness in its private
   build. The separate [trial profile](../tools/research/solo-practice/trial/practice-trial.inc)
   requires Steam identity and omits the lab readiness signal. Keep simulated
   service receipts and the [private adapter](solo-practice-rollback.md)
   out of any release.
2. Pin the player and producer together. Match the actual loader, bot-free
   hashes and dependencies before selecting a package. Keep YaPB files
   read-only to the game account. Verify startup and backup guards and
   recovery after interruption. Preserve post-install player progress.
3. **Request a separate [R3 decision](release-process.md).** Freeze the exact
   candidate, target, time limit, observer, backup and rollback inputs, live
   process checks, allowed participants and stop conditions before installation.
   Require a fresh empty-server check before stopping the game and verify
   the existing player-data backup hook and independent Recover. Keep the
   bot disabled until the controlled session. Restart each map disabled.

## Evidence on 2026-12-21

- [BOT-38](https://github.com/tov-vl/gold-src-ops/pull/668) passed
  [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/50755632734)
  and [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/50757420590).
  Each paired installer archive matched its SHA-256, 17 source hashes
  and 127 receipt hashes. The six practice cases ran separately in the lab.
- After [API and Web v2.138.0](v2.138-public-counts.md), the public
  [API](https://api.goldsrcops.com/api/public/server) and all four pages
  matched the same de_nuke poll at 09:59:11 UTC. It had zero humans,
  zero bots and 32 free slots. This verifies the empty case only.
- A local poller consumed synthetic Source and GoldSrc packets on loopback.
  The API, PostgreSQL and Web agreed on all four rosters on both maps.
  Before cache refresh, both drill samples fell outside the requested
  window. A missing bot byte kept free slots available with unknown human
  and bot counts. An impossible count suppressed the entire breakdown.
  These tests use an accelerated local poll interval and the stock API cache.

## Offline preview on 2026-12-21

- A clean rebuild reproduced all 23 ZIP entries and the external SHA-256.
  The two unflagged plugins compiled with the same options matched
  [main](https://github.com/tov-vl/gold-src-ops/tree/7216dec774b0ea40e5f7d08b1d30caf058b315b9) byte for byte.
  No test plugin or fixture command is in the preview.
- [Engine Smoke](../tools/research/solo-practice/tests/trial.py) ran 16
  cases without network access or clients. Five cold starts and six
  successive map changes showed zero occupants, zero quota and ordinary
  scoring enabled. Both plugin orders were exercised. An explicit request
  on Train or Dust2 entered the waiting phase with no bot. On the other
  three maps the request was refused.
- The controller refused stale startup settings, a direct enable, a direct
  quota and match mode. It closed admission on loss of the human-presence
  safeguard or expiry of the 60 s waiting window. Missing names, graph,
  dictionary, YaPB module, configuration or a compatible producer each
  prevented admission. The dedicated test set `sv_lan=0` on loopback in
  the same isolated environment. This did not authenticate any user.
- A [separate fixture](../tools/research/solo-practice/tests/trial-window.sma)
  simulates the admission deadline and the transition out of a drill.
  The deadline blocks a new admission at 60 s but leaves an active drill
  on its own timer. A consumed admission cannot start another drill.
- The game account could not modify the packaged YaPB tree. The bot
  library reported an unwritable path cache and no training data on exit.
  The packaged files, eight synthetic vault records and timestamps stayed
  unchanged. The event spool stayed empty. The six [installer cases](solo-practice-rollback.md#paired-installer-rehearsal)
  passed with the same extracted payload on a disposable root.
- This offline run did not exercise a real Steam admission.

## Private Steam acceptance

On December 21, BOT-40 reached the drill on Dust2 but lost sight of the
opponent without an attack. Rechecking files when arming had overwritten
the map target with an untransformed offset. A second defect let an old
numbered poll satisfy the final empty-server query.

BOT-41 moved target assignment into [scene setup](../tools/research/solo-practice/integration/practice-scene.inc).
The [window fixture](../tools/research/solo-practice/tests/trial-window.sma)
checks the exact position and route before admission, after arming and
after rearming on both maps. The [collector](../tools/research/solo-practice/tests/console_response.py)
waits for a complete marker line after the command cursor. The rebuilt
23-entry preview passed the engine, window and paired installer checks.

BOT-42 used the same local ZIP for one authenticated Steam client on each
isolated map. The observer ran separately from the preview. Times to damage
and death start at its ready signal after sustained visibility. Spawn time
starts at drill shutdown. Movement latency starts at the first movement
input in the ordinary round.

| Map | First damage | Death | Ordinary spawn | Movement latency | Hits |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dust2 C | 3.045 s | 4.189 s | 0.813 s | 143 ms | 4 |
| Train | 2.946 s | 3.561 s | 0.816 s | 129 ms | 7 |

- OpenGL frames showed the opponent and practice boundary during movement.
  The boundary and training HUD cleared on return. The observer can sample
  a cleared menu just before or after the controller logs admission. Both
  markers preceded the first gated spawn in both logs.
- The labeled bot attacked without premature damage. The visitor returned
  to the same team with zero carried scores. Menus and scoring were enabled
  again. All eight seeded vault values and timestamps survived each visit.
  Only normal name metadata was added. No gameplay events entered the spool.
- Each final empty-server check completed after 74 numbered polls. Engine
  and observer counts went from empty to one human with one bot, one human
  alone and empty again. All four A2S probes per private map timed out with
  `-nomaster`. These counts do not verify external directory behavior.
- These single visits cannot establish balance, retention, handoff to a
  second human or the outcome of a scored multiplayer round. Keep PLAY-1
  on the ordinary public profile.

## One observation at a time

Use the [read-only check](../tools/research/solo-practice/tests/population.py)
to compare the public API with the four server-rendered pages. It reads no
operator data. The baseline accepts a fresh 32-slot observation with zero
bots, including when human players are present. It cannot authorize a stop.
Run the offline tests first. The second command makes one anonymous GET
per surface, with redirects refused.

```powershell
python -I -B tools/research/solo-practice/tests/test_population.py
python -I -B tools/research/solo-practice/tests/population.py --public baseline
```

The first baseline is diagnostic. For release acceptance add
`--from-utc $activated` using the confirmed UTC start of the new API
process. An older stored zero can come from the previous decoder even
when a legacy packet omitted the bot byte. Require a matching snapshot
from the new process before accepting zero.

For a future approved trial, record the actual UTC start and end of each
stable phase independently on the host. Pass both bounds and the map to
the probe. Use ISO 8601 UTC timestamps with `Z` or `+00:00`. Set `$start`
and `$end` to an observed interval, including its start and excluding its end.
Only claim time when the target roster and state were stable. The drill
window cannot exceed 24 s.

```powershell
python -I -B tools/research/solo-practice/tests/population.py --public drill --map de_dust2 --from-utc $start --to-utc $end
```

| Phase | Humans | Bots | Occupied / capacity | Free | Independent evidence |
| --- | ---: | ---: | ---: | ---: | --- |
| idle | 0 | 0 | 0 / 32 | 32 | No quota or pending admission on an empty server |
| drill | 1 | 1 | 2 / 32 | 30 | A single labeled opponent on Train or Dust2, real bot flag, no artificial latency |
| handoff | 2 | 0 | 2 / 32 | 30 | Guest chose their own side, no lingering opponent, clean ordinary restart |
| stopped | 1 | 0 | 1 / 32 | 31 | One remaining player after explicit stop, no re-entry into training |

A `matched` result (exit 0) covers the selected phase. Treat `blocked`
(exit 1) as an unmet prerequisite and inspect the per-surface reasons.
An `unobserved` result (exit 3) means the timestamps cannot establish the
phase. Invalid arguments exit 2 before network access.

The occupied total alone cannot distinguish the drill from the handoff.
The [population check](../tools/research/solo-practice/tests/population.py)
accepts both the original breakdown and the compact server card.
The compact card always shows occupied and free slots when known. A
nonzero bot count requires visible, matching player and bot counts.
With zero bots, require an explicit `data-bots="0"` on the same
observation. An unknown count must block the check.

Use the advertised server's observation time, never the fleet timestamp.
The [drill](../tools/research/solo-practice/controller/practice-controller.inc)
lasts at most 24 s. The [API](../src/GoldSrcOps.Api/Program.cs) caches
the public server response for 15 s. The [shared refresh script](../src/GoldSrcOps.Web/wwwroot/public-status.js)
checks the home and play pages every 60 s. A poll can miss the entire drill. Different polls,
an earlier sample or a missed window cannot establish correct or incorrect
counts for that phase. Record the gap. Do not extend the drill or change
polling to manufacture evidence.

## Stop and recovery

- Observe a single consenting visitor. If a guest arrives, let the guest
  choose. Keep the score gate shut through departure and restart. Without
  a guest, leave handoff unverified. Never count bots toward PLAY-1.
- Compare nonzero scores, streaks, rewards and leaderboard before and after.
  Preserve explicit changes to preferences. Require zero practice records
  in persistent statistics and telemetry, then one normal scoring decision
  and exactly one corresponding `round.ended` for the next eligible round.
- Stop new admissions at the agreed deadline or on misleading counts,
  an unexpected bot, a leaked event, broken controls or an unhealthy guard.
  Verify [same-map drain](solo-practice-integration.md#bot-22---prove-a-same-map-stop)
  with zero quota, bots and owned restart, cleared hints and restored scoring.
  A stop request alone does not establish cleanup.
- If cleanup fails, use the reviewed bot-free rollback for the release.
  Preserve the latest player data and any unresolved claim. Verify the
  original files and guards, a clean running process, normal menus, ordinary
  scoring and a fresh bot-free count. Reconcile uncertain state before retry.

A successful comparison covers one server-rendered observation only.
It cannot prove browser behavior after rendering, gameplay, independent
A2S capture, third-party ranking or release acceptance.

## Single-use Steam invitation

On December 24, 2026 the lab tested the player module with SHA-256
`a0707a28c67a25e3443f2d21d61c9b46af6fc7ab5b0237e29ca81ae52d8479d0`.
Use the [private console procedure](../tools/research/solo-practice/README.md#bot-62---invite-one-account-on-the-isolated-server)
only on an empty, ready Train or Dust2 map. Each map instance allows
one activation. The 60-second admission window and the 24-second
drill have independent deadlines. Do not retain the selector or Steam ID.

- **BOT-62.** Five helper tests and 13 isolated cases covered late
  authorization, wrong account, inconsistent storage key, a second arrival,
  expiry, cancellation, map change, handoff and reconnect. The quick
  reconnect used a synthetic identity on Dust2.
- **BOT-63.** A real Steam account did not match the synthetic invitee.
  It spawned normally on Train with scoring enabled and no bot. The
  attempted in-process retry did not yield a second verified connection.
- **BOT-64.** Three separate Steam launches produced distinct OpenGL
  receipts. The first reached ordinary play without an invitation.
  A relay limit then rejected a request before CS started. The lab was
  recreated. Only the last two launches are linked to the same account
  and the same running map. The client supplied a one-time comparison
  value in the lab. Steam authorization and the loaded storage key
  determined eligibility on the server.
- Steam matched the invitation after 8.446 s. The only drill began after
  13.946 s. The server observed one human and one labeled opponent.
  Movement worked during training and after death returned the player
  to the same team. Scoring resumed with zero deaths and zero frags.
  Eight seeded values and timestamps stayed unchanged. Name metadata
  was created separately and no events entered the telemetry queue.
- After an empty roster, the same account returned on a new connection
  about five minutes after the preceding launch. Ordinary play continued
  with no second drill. A separate A2S observer confirmed one human and
  zero bots in 35 samples and an empty server in three. The first query
  timed out. The observer started after the return, so the active drill
  count comes from the engine. This live reconnect was outside 60 seconds.

The [paired rc.2 build](solo-practice-installer.md#build-and-verify-the-host-package)
carries this player module. These checks cover neither a public installation
nor handoff between two real players. Keep the public switch off.

### BOT-69 and BOT-70

The [local rc.3 pair](solo-practice-installer.md#bot-68-local-0430-pair)
used Player Storage 0.43.0. On each map one invited Steam account launched
twice with OpenGL. The first visit started one drill with one labeled bot.
After the bot killed the visitor, movement resumed on the same team with
no bot and the HUD still showed zero kills and deaths. The observer opened
the English `/profile` on Train and Russian `/rules` on Dust2. On returning
to the empty server the same account spawned normally with scoring enabled.
Both vaults retained the original two statistics and six preference records
including timestamps. Connection metadata was checked separately.

| Private trial | Death to ordinary spawn | Telemetry at shutdown |
| --- | --- | --- |
| BOT-69 Train | 0.7643 s | Empty queue |
| BOT-69 Dust2 | 0.7823 s | Failed the empty-queue check. One record was lost with the disposable container. |
| BOT-70 Dust2 | 0.7352 s | One verified ordinary `round.ended` after rejoin |

All three runs had zero emissions during practice and at the rejoin check.
In the repeat, the client's completion receipt preceded the ordinary timeout
by about 41 seconds. The server still counted the connection. The saved
event and the engine's `ROUND_TARGET_SAVED` decision matched to the second.
Independent A2S samples before and after the event showed one human and
zero bots. An initial INFO timeout fell outside this interval. A connection
count alone does not establish active play. The first Dust2 record remains
unclassified.

The [offline regression](../tools/research/solo-practice/README.md#bot-71---review-a-dust2-timeout)
covers this specific return window. These checks end at the local producer
queue. They do not prove downstream delivery, a two-person handoff or a
public installation.
