# Solo practice lab

The [isolated experiment](../../../docs/solo-practice-lab.md) separates
[round and session transitions](controller/practice-controller.inc),
[private hints](practice-visuals.inc) and [end feedback](controller/practice-feedback.inc).
Both message paths use the same [translations](goldsrcops-practice.txt).
The [separate host package](../../../docs/solo-practice-installer.md)
starts disabled. The stock public profile does not load the practice module.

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

The [integration runner](#run-the-addon-and-producer-together) compiles
the [player addon](../../../samples/amxmodx-weapon-selection) and
[event producer](../../../samples/amxmodx-game-event-producer) with
`GOLDSRCOPS_PRIVATE_PRACTICE=1`. Omit this definition in ordinary builds.
The [private include](integration/practice-addon.inc) uses the addon's
single death handler and storage instance. The [old host wrapper](controller/practice-host.inc)
is only for the empty-host fixture. Never load a second player addon.

The [runtime](controller/practice-runtime.inc) requires 32 slots, loopback,
LAN mode, disabled transfers, explicit lab admission, the map plugin and
a running, enabled producer that advertises the filter. The
[scene](integration/practice-scene.inc) checks the dictionary, YaPB name
prefix, per-map graph, floors and paths on Dust2 and Train. The
[opponent controls](integration/practice-opponent.inc) apply to the assigned
bot on its original connection. The [round adapter](controller/practice-round.inc)
owns the temporary game rules. Use disposable storage with no outgoing transport.

### Dust2 gate

Layout C starts the player at (520, -280) facing north and the bot at
(680, 360) moving toward (592, 216). The original protection still
requires more than eight units of movement, 2.25 s after movement and
2.50 s of uninterrupted visibility. After release, only the assigned
bot's positive world Y input is limited. Each unit remaining to Y=230
allows six units/s of retreat. Momentum can carry the bot farther.
Lateral movement, closing distance, aim and fire remain under YaPB
control. Train keeps its previous layout and movement rules.

### Scene callbacks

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

The offline runner compiles the fixtures with warnings as errors.
On Linux, run as a regular user. The container uses the same UID and GID
to read its private staging directory through a read-only mount.
The [guidance](tests/guidance-test.sma), [controller](tests/controller-test.sma)
and [departure](tests/departure-test.sma) tests run in a disposable container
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

To run the [host](tests/host-test.sma) and [retreat](tests/retreat-test.sma) fixtures, set `$playerStorage`
to a local copy of the [0.45.0 pair ZIP](../../../docs/player-solo-hints-0.45.0.md).
The runner pins its SHA-256 and reads only the nVault module and dictionary.
When using that pair, also cache the [rc.1 player source](https://raw.githubusercontent.com/tov-vl/gold-src-ops/4d9726eeac2f77bb8a36e2ec2ad56e0671581a77/samples/amxmodx-weapon-selection/goldsrcops_weapon_selection.sma)
as `goldsrcops_weapon_selection.sma` in the same asset cache. The release
builder downloads it automatically. Both paths verify the source digest
before staging it with the signed dictionary. Keep the observer cache separate.
It contains the 0.43.0 source under the same filename.

```powershell
python -I -B tools/research/solo-practice/tests/run.py --cache $cache --steam-client $steamClient --player-storage $playerStorage
```

Expect one `=passed failures=0 checks=N` line per requested suite with
a positive count. The default checks `PRACTICE_GUIDANCE`,
`PRACTICE_CONTROLLER`, `PRACTICE_FEEDBACK` and `PRACTICE_STOP`. The additional
`PRACTICE_HOST_TEST` verifies the
actual score callback, replacement of a restart timer and task cleanup on
an empty GameDLL server. `PRACTICE_RETREAT` exercises the opponent code
with simulated inputs, including stale slots, freeze, interrupted sight,
damage protection and eight view directions on both layouts. The integrated
drills also verify actual scene coordinates and protection before combat.
Missing or duplicate results, engine errors and
failed assertions fail the run.

These commands do not launch a graphical client or install YaPB. Verify
rendering, automatic reconnection and input separately before drawing
conclusions about the player experience.

## Run the addon and producer together

Use the same inputs plus the pinned [YaPB Linux archive](../../../docs/solo-practice-lab.md#scope-and-reproducibility)
and [Team Spawns 0.1.1 ZIP](../../../docs/team-spawns-0.1.1.md). Set `$yapb`
and `$teamSpawns` to those local files. The [runner](tests/integration.py)
checks digests and creates a fresh networkless server per case. It never
uses an existing data directory or starts a delivery worker.

```powershell
python -I -B tools/research/solo-practice/tests/integration.py --cache $cache --steam-client $steamClient --player-storage $playerStorage --yapb $yapb --team-spawns $teamSpawns
```

Expect `TOTAL 35` for the full matrix. Repeat `--case` to select cases.
Use `--map de_train` or `--map de_dust2` to narrow the run. With `stop`
or `handoff`, `--order events` loads the producer first and `--order player`
loads the player addon first. Both orders run by default.

| Cases | What they check |
| --- | --- |
| `baseline`, `private` | Compare cold startup on the five maps without YaPB. Run these two together in this order to compare status lines. |
| `ready` | Toggle the uninstrumented pair with YaPB loaded on an empty server. |
| `off`, `no-graph`, `no-dictionary`, `old-producer` | Verify ordinary scoring with no practice or a refused enable. |
| `partial` | Fail the second placement after opening the walls. Check cleanup and both ordinary verdicts. |
| `rollback` (explicit only) | Repeat `stop` between two ordinary boots on the same files. Verify a missing graph blocks admission, restore the original payload, then compare both vaults including timestamps. |
| `stop`, `handoff`, `fall` | End a drill during a verdict, on a guest join or on a world death. Check voting, scoring, closed vaults and the spool. |

Only the [test player](tests/integration-player.sma) supplies synthetic
identities and counts writes. The producer uses the actual engine roster.
The [server script](tests/integration.sh) checks the queue before ordinary
play, takes exactly one record per round and reopens both vaults in a new
process. The offline checks compare all eight keys, values and timestamps
and parse the event envelopes. See [BOT-23 results](../../../docs/solo-practice-lab.md#bot-23---addon-and-telemetry).

For the agent boundary, build [GameEventAgent](../../../src/GoldSrcOps.GameEventAgent)
in Debug and add `--import-spool`. For example, to check both handoff orders
on both maps, run the following from the repository root.

```powershell
dotnet build src/GoldSrcOps.GameEventAgent/GoldSrcOps.GameEventAgent.csproj -p:AuditPipeline=true
python -I -B tools/research/solo-practice/tests/integration.py --cache $cache --steam-client $steamClient --player-storage $playerStorage --yapb $yapb --team-spawns $teamSpawns --case handoff --import-spool
```

The one-shot importer receives the original bytes of each ordinary event
in order. The runner reads the temporary SQLite queue after each import
and once more after an empty pass. It compares sequence, UTC time, map,
event type, player and bot counts, pending state and zero delivery attempts.
The test never submits events to a server.

### Rehearse a private rollback

Use the integration command above with `--case rollback --import-spool`
in place of `--case handoff --import-spool`. Both practice maps and both
plugin orders run by default for this case. See the [limits of the fixture](../../../docs/solo-practice-rollback.md).

### Run the paired installer on a disposable root

Use the same five inputs as the integration runner. Set `$runtime` to
the output directory of the [paired storage rehearsal](../../smoke/paired-storage-rehearsal.py)
with the pinned `tooling/jq`, `probe-inputs` and `runtime32` files.
The Python and Engine Smoke images must already be cached. The runner
only mounts temporary copies. It never mounts a live game installation.

```powershell
python -I -B tools/research/solo-practice/tests/installer.py --cache $cache --steam-client $steamClient --player-storage $playerStorage --yapb $yapb --team-spawns $teamSpawns --runtime $runtime
```

Append `--stock` for the original paired installer suite. The private
plan is confined to the container fixture.

## Build and check the offline preview

This is an isolated [BOT-39 preparation](../../../docs/solo-practice-trial.md).
Keep the archive off the public server. It has no production installer or
service plan. The builder writes a new ZIP and prints its SHA-256. The
verification command rebuilds into a fresh directory, checks the external
digest and compares the entire ZIP including its metadata. It tests the
extracted bytes in Engine Smoke and the disposable paired installer.
A separate [window fixture](tests/trial-window.sma) runs in its own empty
process. It simulates a consumed admission and tests the deadline without
connecting a client. It never ships in the ZIP. Add `--only window` to
the verification command to run just that fixture after the rebuild.
Neither command publishes or sends anything.

Supply the five integration inputs and the installer runtime above. Create
a local `$notices` directory with the original bytes of the upstream
[LICENSE](https://github.com/yapb/yapb/blob/9b9d4b655898744dcef1f3dfb87bcd4b4554b41e/LICENSE)
and [LICENSE-GRAPH](https://github.com/yapb/graph/blob/e5a3d1025c546d722c9796c56149583c971077c0/LICENSE-GRAPH).
Use those exact file names. Both SHA-256 values are pinned. The archive
preserves the five unmodified graphs with [attribution](trial/CREDITS.md).
Use the same Python and zlib versions for the two ZIP encodings.

```powershell
$lab = 'tools/research/solo-practice'
$inputs = @('--cache', $cache, '--steam-client', $steamClient, '--player-storage', $playerStorage,
            '--yapb', $yapb, '--team-spawns', $teamSpawns, '--notices', $notices)
python -I -B "$lab/tests/test_console_response.py"
python -I -B "$lab/tests/test_trial_package.py"
python -I -B "$lab/tests/test_population.py"
python -I -B "$lab/tests/test_isolated_a2s.py"
python -I -B "$lab/trial/package.py" @inputs --output $newZip
# Use the digest printed by the successful build, saved separately as $pin.
python -I -B "$lab/tests/trial.py" @inputs --package $newZip --sha256 $pin --runtime $runtime
```

The [builder](trial/build.sh) compiles both ordinary entry points with
`GOLDSRCOPS_TRIAL_PRACTICE=1`. No test entry point, synthetic Steam ID or
fixture command belongs in the ZIP. Keep the existing nVault, player
configuration, player dictionary and team spawns. The manifest identifies
those prerequisites and the exact single-entry Metamod loader used here.
A different loader needs a separate reviewed plan. Never overwrite it
from the preview.

The window test compares the world-space approach target before arming,
after arming and after the invitation closes on both maps. To isolate
that check, add `--only window` to the last command.

### BOT-62 - Invite one account on the isolated server

The local [rc.5 build](../../../docs/solo-practice-installer.md#bot-79-local-0450-pair) compiles the [invitation policy](invitation/admission.inc)
into the player addon. The published rc.1 accepted the first eligible player.
Keep it out of an invitation-only pilot. The [runner](tests/invitation.py)
checks both ZIPs and compares a fresh invitation build with the packaged
player. The [private Steam checks](../../../docs/solo-practice-installer.md#bot-80-private-steam-checks-on-0450)
on Train and Dust2 confirmed one drill per invitation with rc.5 and
ordinary play on rejoin.
The matching Adaptive Rounds companion binds the new Solo Practice digest.

Run from the repository root with the two release directories (each ZIP and
its checksum) and the existing engine asset cache.

```sh
python -IB tools/research/solo-practice/tests/test_invite.py
python -IB tools/research/solo-practice/tests/invitation.py \
  --practice <practice-directory> --rounds <companion-directory> --cache <cache-directory>
```

In the isolated variant, use the server console on an empty, ready Train or
Dust2 map. Run `goldsrcops_practice_arm challenge`. This prints a fresh salt
and leaves admission off. Within 60 seconds, run
`python -IB tools/research/solo-practice/invitation/invite.py` in a private
terminal, enter the salt and supply the consenting player's Steam ID at the
hidden prompt. Enter only the resulting command in the server console.
Keep both values private. A salted comparison limits reuse and linkability
but does not hide an account from someone who can guess its ID. Never put
an ID, selector or activation command in chat, config files or evidence.

One successful arm consumes the map's only attempt. Admission lasts at most
60 seconds from that command. Pending Steam authorization cannot start a
drill. The current connection must match the invited account and its loaded
storage key. The standard team, welcome, spawn and menu checks still apply.
A mismatch, second arrival, disconnect, policy failure, expiry or manual
stop closes admission. The controller handles an already active drill under
its separate 24-second limit and drains the bot on a second arrival.
Use `goldsrcops_practice_enabled 0` to stop and check
`goldsrcops_practice_status` for zero quota, zero bots and restored scoring.
Changing maps discards the request. No invitation survives reconnect.

The dedicated cold checks use the uninstrumented player build. Match tests
use synthetic Steam identities and a real YaPB opponent in networkless
containers. External Steam authentication and directory behavior require
separate observation.

On 2026-12-24 the five operator helper tests and 13 engine cases passed
locally. An empty Train map timed out without a bot. Replay after expiry
or cancellation failed. A wrong account, inconsistent storage key, second
arrival before admission and disconnect during the wait all closed the
window. A four-second delay in authorization held the bot back until the
same account passed with the alternate Steam universe prefix. Train then
returned to ordinary scoring after handoff. On Dust2 a new connection for
the same account in the same slot could not start a second drill. The
original trial passed its window checks on both maps and the combined
stop and ordinary round checks on Train.

### Console behavior in the disposable trial

For a private observer, record the console length before sending a query.
End each query with a unique echo. Use [response_after](tests/console_response.py)
on the same log and cursor until a complete matching line arrives or the
query times out. In particular, a numbered roster poll such as
`CHECK_EMPTY0_` cannot finish the final `CHECK_EMPTY` query.

Both the switch and YaPB quota start at zero on every map. Normal
scoring stays enabled. The console rejects direct enablement and bare
`goldsrcops_practice_arm`. Use the [invitation procedure](#bot-62---invite-one-account-on-the-isolated-server)
only in an approved session. Never add it to startup files. The
[private switch](#stop-and-resume-on-one-map) remains loopback-only.

The [engine test](tests/trial.sh) makes YaPB read-only, waits past the
normal five-second join delay, checks both engine and controller counts,
then compares the bot file inventory and the contents and timestamps
of both synthetic vaults. Cold pathfinding can warn about a cache it
cannot write. Do not grant the game account write access to packaged
assets. A separate writable cache would need its own reviewed boundary.

## Independent practice counts on a private bridge

Run the [UDP observer](tests/isolated_a2s.py) in a second Linux container
on the internal bridge. Mount only the observer code read-only. Keep host
ports unpublished. Pass the engine's private IPv4 address, expected name
and map to this entry point. The game port is fixed at 27025.

```python
import json
import runpy
import sys

observe = runpy.run_path('/isolated_a2s.py')['observe']
print(json.dumps(dict(observer='udp', isolated=True, separate=True)), flush=True)
for sample in observe(sys.argv[1], sys.argv[2].encode(), sys.argv[3], 260):
    print(json.dumps(sample), flush=True)
```

Each A2S_INFO and A2S_PLAYER pair takes up to four requests every two
seconds including challenges. Use one observer per IP. A timeout occupies
its sample. The observer retains counts, the number of names starting
with `[BOT]` and packet digests. It discards the names. The optional
`retain_info=True` adds raw INFO for private parser replay only. Keep both
captures and controller logs out of Git.

Use a separate empty control and one live visit. Run the observer before
query activation. Keep `-nomaster` during Steam admission. Require the
controller to verify that the engine has lost its external route, with
only the two peers on an internal network, before activating queries.
Never restore egress to this process. A negative sample before isolation
is expected. Both containers must share a clock.

Write `ROSTER_NS <epoch_ns> <occupied> <bots>` after the engine and the
private game observer agree. Capture the initial empty roster, then the
drill, ordinary play and final empty roster. Leave the engine up for five
seconds after the last observation. In the control, record only the initial
and final empty checks with at least four seconds of active queries.
Preserve the Steam admission, isolation, activation and cleanup markers
checked by [review_a2s.py](tests/review_a2s.py). Replay both captures offline.

```powershell
$review = 'tools/research/solo-practice/tests/review_a2s.py'
python -I -B $review control de_train $controlWire $controlLog
python -I -B $review live de_train $liveWire $liveLog
```

Require two consecutive matching pairs fully inside each four-second
window. The empty control and the single visitor before practice start at
`QUERIES_NS` in their respective runs. Later windows start at the independent
roster marks. Each window ends early if the next phase begins.
Delays include both responses. Exit 0 confirms the phases, 1 means evidence
was insufficient and 2 means input was invalid. Inspect incomplete and
inconsistent samples separately. A transient mismatch can affect a single
directory scan even if the stable phases pass.

### BOT-71 - Review a Dust2 timeout

Use the [offline verifier](tests/review_rejoin.py) only for the private
two-launch case that deliberately spans one ordinary bomb-map timeout.
Keep the controller log `live.log`, the independent two-second UDP capture
`live.wire` with retained INFO packets and the original single spool file
in `live-events/` under one private directory. Copy the file before the
container exits. Record its filename and SHA-256 as `B70_PAYLOAD` on first
observation and after shutdown. The server post-hook emits `B70_END` with
UTC, game time, winner, reason, gate, roster and returning account match.
Keep the raw files outside Git.

```powershell
python -IB tools/research/solo-practice/tests/review_rejoin.py $trialDirectory
python -IB tools/research/solo-practice/tests/test_rejoin.py
```

The queue must stay empty through the consumed-invitation check. The
producer can precede the post-hook by one UTC second. Require the exact
record at shutdown and one matching timeout before server disconnect.
The surrounding A2S samples must confirm one human and no bot. Other
scenarios retain their own expected counts. The [fixtures](tests/test_rejoin.py)
use synthetic records and require no network or Steam account.

### BOT-78 - Confirmed departure

The [two-visit trial](../../../docs/solo-practice-installer.md#bot-76-to-bot-78---confirmed-client-departure)
ends each connection while the owned game process is still alive.
These components belong to the private fixture. Neither ZIP, the
ordinary client runner nor the public server loads them.

1. In the signed scenario, include [PracticeDeparture.ps1](tests/PracticeDeparture.ps1).
   Keep the private job allowlist, expiry, ownership checks and console
   reader. Append `New-LabPracticeExitAlias $Job` once to the private
   program. Call `Confirm-LabPracticeDeparture $Context` after the nine
   practice captures or the single return panel, before cleanup. It
   waits at most 28 s for the job marker and observes the same process
   for 18 s. The alias clears itself before issuing `disconnect`.
2. In the private AMXX observer, include [practice-departure.inc](tests/practice-departure.inc)
   in place of its disconnect callback. Register `b77_leave` only via
   `register_srvcmd("b77_leave", "ConfirmedExit")`. The admitted actor,
   return visitor, user IDs, motion, panel tasks and practice state
   come from the observer. A reused slot must have a new user ID.
3. On the controller, load [Departure.ps1](tests/Departure.ps1). Check
   the expected job and isolated container identity. Save
   `$watch = New-PracticeDepartureClaim $result $job $index $step` for
   index 0 or 1. Only a successful exclusive write permits creating
   the corresponding empty `exit77-1` or `exit77-2` signal once inside
   that fresh container. Reconcile any uncertain outcome. Never retry
   the signal, the command or the job.
4. Instantiate one [DepartureProbe](tests/departure.py) with the map,
   console writer, checked cumulative log reader and bounded wait
   function. Log the return value of `probe.leave(1)` after practice
   and `probe.leave(2)` after the consumed-invitation check. Keep the
   callback, state and console fences in the filtered log. Discard
   names and raw drop text. Each visit requires an explicit drop
   within 7 s and two new empty rosters at least 450 ms apart within
   14 s. A round timer or an A2S timeout is not a disconnect reason.
5. Poll `Add-PracticeDepartureWitness $watch $log $readCurrentResult`
   until true within the existing visit deadline. The local reader
   must fetch the current job result. Only two advancing heartbeats
   after the empty roster allow `exit-live.json` to be written. Keep
   the original result, terminal receipt and normal cleanup checks.

Run the fixture tests from the repository root. The [engine suite](tests/run.py)
also runs the observer with simulated occupants and no network.

```powershell
$tests = 'tools/research/solo-practice/tests'
python -IB "$tests/test_departure.py"
pwsh -NoProfile -File "$tests/Test-PracticeDeparture.ps1"
```

For offline review, keep `plan.json`, `live.log`, the original
`kit/controller-results/<job>/result.json` files and both step folders
private. Each of `step0` and `step1` contains `exit-claim.json`,
`exit-live.json`, `terminal.json` and `receipt.json`. Replay with
`pwsh -NoProfile -File "$tests/Review-PracticeDeparture.ps1" -TrialDirectory $trialDirectory`.
The report checks identity, timing, SHA-256, OpenGL and cleanup.
Older trials without the server verdict cannot establish an explicit exit.
