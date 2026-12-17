# Solo practice lab

The [isolated experiment](../../../docs/solo-practice-lab.md) separates
[round and session transitions](controller/practice-controller.inc),
[private hints](practice-visuals.inc) and [end feedback](controller/practice-feedback.inc).
Both message paths use the same [translations](goldsrcops-practice.txt).
No public plugin, server configuration or release package loads them.

## Stop and resume on one map

The private host starts **off** on every map. Wait for
`PRACTICE_HOST ready=1` before using the server console.

| Server console | Effect |
| --- | --- |
| `goldsrcops_practice_enabled 1` | Allow a fresh admission wait on a ready profile. |
| `goldsrcops_practice_enabled 0` | Cancel admission immediately or drain the current drill. Safe to repeat. |
| `goldsrcops_practice_status` | Read the request, phase, reason, quota, bot count, owned restart and scoring state. |

Only the exact value `1` enables practice. An invalid value requests
a stop. An enable during cleanup is rejected and reset to `0`.
The phase progresses from `waiting` to `active` during admission and play.
After a stop, `requested=0` can still mean `phase=draining`. Wait for
`phase=off reason=disabled quota=0 bots=0 owned_restart=0 scoring=1`.
Re-enable explicitly to run another eligible drill.

The `bot` and `scene` reasons cover departure and visual cleanup.
`round` covers the ordinary restart. A delay of 5 s after release or
5 s past the expected restart reports `blocked` and keeps observing.
There is no forced team choice, kick or score release on timeout.
The host keeps the ordinary HUD and welcome tasks throughout.
See the [same-map checks](../../../docs/solo-practice-lab.md#bot-22---same-map-stop).

## Lifecycle

- A single playing human must keep the same connection and team for at
  least 3 s. Wait for welcome, closed menus and an idle round. A vacant server, a
  pending verdict or a pre-existing bot quota cannot start practice.
- Request one bot on the other team. Recheck both slots, connection serials
  and sides before opening the zone. Recheck the roster every 0.1 s and
  review a pending 0.30 s restart on each frame and on roster changes.
- On a guest join, owner departure, team change, setup failure or the 24 s
  limit, close the zone and request quota zero. Wait for actual departure.
  Never kick by slot or choose a guest's team. A guest may stay in the
  team menu. The limit bounds the drill, not the time to make that choice.
- Keep scoring blocked through the drain and restart. Restore the saved
  settings and owner counters only for the same session. Let the game
  start a match when opponents are present. A late join can turn a local
  restart into a native countdown. A replacement timer belongs to the game.
- Re-evaluate the current roster after the normal round starts. A remaining
  participant can qualify on a fresh wait. The session that timed out or
  failed setup cannot trigger the same drill again. Intermission, change
  of level and plugin unload share one idempotent shutdown.

### Private scene integration

Include [practice-host](controller/practice-host.inc) once in a **private
scene plugin** with the controller directory, ReAPI and
[the player storage source](../../../samples/amxmodx-weapon-selection)
on the compiler include path. It embeds the unchanged 0.42.0 source and
binds its single `DeathMsg` handler. Loading the stock plugin alongside
this host would create a second score path. The
[round adapter](controller/practice-round.inc) owns ReGameDLL and YaPB
calls. The host checks 32 slots, loopback, LAN mode, disabled transfers,
lab admission and the map and bot cvars. Practice runs on Dust2 and Train
only. Keep telemetry disabled and use fresh, disposable vaults.

The scene supplies the following callbacks. An
[empty test scene](tests/host-test.sma) illustrates the interface. Geometry,
bot navigation, client control and the private transport stay outside the
controller. Test rosters and their simulated clocks live only in the tests.

| Callback | Responsibility |
| --- | --- |
| `PracticeInitScene()`, `bool:PracticeLoadScene()` | Register scene hooks and check the map before enabling roster polling. |
| `bool:PracticeReady(id)` | Confirm a playable session and scene prerequisites. |
| `bool:PracticeOpenZone()`, `PracticeCloseZone()` | Open only for a valid pair, unwind even a partial start and tolerate repeated cleanup. |
| `bool:PracticeSceneClean()` | Read-only. Require no walls, pending feedback or active scene and `GuidanceCleared(get_gametime())`. Also used before admission. |
| `PracticeSceneFrame(Float:now)` | Drive the active scene and refresh eligible hints. |
| `PracticeSignal(kind, id)` | Observe lifecycle changes. `PracticeFresh` follows a clean restart and `PracticeEnded` follows map shutdown. |

### End feedback

Include `practice-feedback.inc` after the host in the private scene.
The scene owns the clock and the controller owns shutdown.

1. Call `PracticeBeginFeedback()` once when measurement starts.
2. While waiting for the exercise and outside freeze time, call
   `PracticeWaitExpired(now, liveSince, travel, inViewSince)`. Use the live
   signal as the time origin and the measured path in game units. A true
   result ends the wait. Only this deadline (9 s) can select `B6_IDLE`,
   and only with at most 8 units of travel. A failed setup or an early
   cancellation alone cannot select it.
3. In `PracticeCloseZone()`, keep the input stop and HUD cleanup. Call
   `PracticeFinishFeedback(id, fallen, limitReached)` for the measured
   trial, passing zero for an invalid participant. Log the returned
   index through `PRACTICE_END_TAGS`. Repeated calls return the first
   result without another message. Finish removing the scene in all cases.

When `PracticeEndMap()` has begun, pending feedback resolves to `map_end`
without a chat message. This also covers a deadline that fired just before
intermission. An operator stop takes precedence over pending inactivity
and resolves to `disabled` silently. In an uninterrupted drill the original
participant gets one localized message for actual inactivity. A reused
slot cannot receive it.

## Guidance

| Language | First line | Second line |
| --- | --- | --- |
| RU | Без рейтинга | Голубые линии - граница |
| EN | Unranked practice | Blue boundary lines |

### Visual contract

The controller supplies the active cycle, roster, session IDs, wall count,
zone center, player language and HUD preference. It includes the module
once after those declarations. The module owns the beam sprite precache.
The [test plugin](tests/guidance-test.sma) provides a minimal example.

- Call `InitGuidance()` from plugin initialization. Put the UTF-8 dictionary
  in `addons/amxmodx/data/lang/`.
- Call `StartGuidance()` after the active pair and all four walls are ready.
  Each positive cycle number admits one start. The private chat introduction
  is separate from the HUD preference.
- Call `GuidanceTick(get_gametime())` each frame. The two-line block starts
  at 8% from the left and 63% from the top. It refreshes every 0.90 s on
  the first eligible frame, independently of the 0.30 s beam timer.
  Hiding the HUD stops text refresh and clears the edge warning.
- Call `StopGuidance()` on every exit. Losing admission already stops further
  sends for this cycle. Only the original connection may receive a clear
  for its synchronized warning. Individual Director messages cannot be
  cleared selectively. The compact block expires by itself after a nominal
  0.94 s hold and 0.04 s fade from the last send. `GuidanceCleared`
  accounts for that lifetime and the last 0.5 s beam, including when
  text is hidden. It uses send time, which can differ from frame start.

## Run the regression suite

Use Python 3.12+, Docker with Linux amd64 containers, the cached Engine Smoke
archives, the engine image and the 32-bit `steamclient.so` specified in
[the lock file](../../smoke/engine-ci-lock.json). From the repository root,
set `$cache` to the archive directory and `$steamClient` to the library file.

```powershell
python -I -B tools/research/solo-practice/tests/run.py --cache $cache --steam-client $steamClient
```

The offline runner compiles all three fixtures with warnings as errors.
It runs the [guidance](tests/guidance-test.sma) and
[controller](tests/controller-test.sma) suites in a disposable container
with no network or published ports. AMXX formats the actual translations.
A controlled clock, simulated slots and captured HUD calls exercise
refresh, suppression, edge warnings, repeated cleanup and slot reuse.
The controller suite covers guest choices, repeated drills, transfer,
third arrivals, callback ordering, failed setup and ten map exit points.
The [feedback cases](tests/feedback-tests.inc) exercise the same shutdown
and roster callbacks in RU and EN. They check the exact idle text, the
timer boundary, intermission during a pending timeout, other exit causes,
repeated cleanup and slot reuse.
The [stop cases](tests/stop-tests.inc) exercise default-off admission,
stop during a restart, late occupants, a stuck bot, visual cleanup,
guest choice, interrupted feedback and re-enabling on the same map.

To also run [the host fixture](tests/host-test.sma), set `$playerStorage`
to a local copy of the [0.42.0 pair ZIP](../../../docs/round-scoring-0.42.0.md).
The runner pins its SHA-256 and reads only the nVault module and dictionary.

```powershell
python -I -B tools/research/solo-practice/tests/run.py --cache $cache --steam-client $steamClient --player-storage $playerStorage
```

Expect one `=passed failures=0 checks=N` line per requested suite with
a positive count. The default checks `PRACTICE_GUIDANCE`,
`PRACTICE_CONTROLLER`, `PRACTICE_FEEDBACK` and `PRACTICE_STOP`. The additional
`PRACTICE_HOST_TEST` verifies the
actual score callback, replacement of a restart timer and task cleanup on
an empty GameDLL server. Missing or duplicate results, engine errors and
failed assertions fail the run.

These commands do not launch a graphical client or install YaPB. Verify
rendering, automatic reconnection and input separately before drawing
conclusions about the player experience.
