# Connection observations in the private engine lab

This is the first, unlinked part of the [measurement proposal](../../../docs/gameplay-visits-design-ru.md).
It answers a limited question. Did a connection reach a normal spawn and
have a live opponent at the same time? One connection can contribute once
to each milestone. Reconnecting, including after a map change, starts a new
connection. These totals cannot measure unique people or returns.

## Boundaries

- The [observer](goldsrcops_visits.sma) starts **off**. A server command
  opens one window per map on a 32-slot loopback fixture. The default LAN
  build refuses a practice profile. The practice build requires the scoring
  native. Both require an empty server, including connecting slots.
  The separate Steam test build handles an automatic map reconnect as
  described below. The [host package](../../../docs/gameplay-visits-installer.md)
  uses the separate single-window build. Collection stays off
  after installation.
- Each of 32 [slots](visit-counters.inc) holds a transient engine connection
  number for ownership checks, time counters and flags. No name, IP, Steam
  identity, disconnect message, per-player log, storage key or cross-map
  join. Disposal clears the slot. There is no authorization dependency.
- Only a qualifying live T/CT spawn outside the scoring block advances the
  spawn count. Both sides need a current spawn and a live, joined opponent
  outside freeze, round verdicts and scheduled restarts in a started game.
  A short overlap between samples can be missed. This does not prove that
  either player saw the other, moved or fired.
- A blocked scoring gate includes cleanup and restart. A second participant
  can see the block without training. Count a later ordinary spawn only
  after actually observing one. Do not equate this with drill completion.
- The clock is map game time rounded to centiseconds. The observer reads
  the server frame in `RG_CSGameRules_Think` and uses that timestamp for
  all events in the frame. ReHLDS can temporarily set global time to the
  [player's command time](https://github.com/rehlds/ReHLDS/blob/3.15.0.896/rehlds/engine/sv_user.cpp#L659-L662).
  It restores [server time at StartFrame](https://github.com/rehlds/ReHLDS/blob/3.15.0.896/rehlds/engine/sv_phys.cpp#L1472-L1476),
  when the game DLL [runs the rules](https://github.com/rehlds/ReGameDLL_CS/blob/5.30.0.814/regamedll/dlls/client.cpp#L3918-L3924).
  Team and blocked intervals use the last observed state, sampled every
  0.1 s and on spawn.
  Team time includes dead time on a team. Spectators can contribute to
  presence. Totals sum concurrent connections and can exceed wall time.
- End on a map signal or the stop command. Seal an incomplete window on
  profile or ownership loss, pause, unannounced unload, clock reversal,
  sampling gaps above one game second, more than two seconds of clock drift,
  over 24 hours or capacity exhaustion (65,535 entries). A process crash
  can erase the whole window. A missing report means missing evidence.
  There are no disk checkpoints or public projections. Only the single-window
  build sends its closed summary to a local receiver.

## Reproduce

Use Python 3.12, Docker with the [Engine Smoke image](../../smoke/engine-ci-lock.json)
already present and the [observer baseline](tests/run.py).
Use a separate disposable cache for these inputs. The practice lab now
uses a different player source under the same filename. Keep the locked
engine assets, Steam library, signed 0.43.0 player source, 0.43.0 player
ZIP, Team Spawns 0.1.0 ZIP and YaPB archive together. The runner checks each asset against repository pins and
runs the server without a network or writable host mount. From the repository
root, set `$cache` and choose a new local report path.

```powershell
python -IB -m unittest discover -s tools/research/gameplay-visits/tests -p "test_*.py"
python -IB tools/research/gameplay-visits/tests/run.py `
  --cache $cache --steam-client "$cache/steamclient.so" `
  --player-storage "$cache/player-storage-v0.43.0-rc.2.zip" `
  --team-spawns "$cache/team-spawns-v0.1.0-rc.1.zip" `
  --yapb "$cache/yapb-4.4.957-linux.tar.xz" `
  --output "$cache/visit-results.json"
```

Omit `--output` to skip writing the local fixture summary. Repeat `--case`
to select cases. The default run checks the following.

| Case | Expected observation |
| --- | --- |
| unit | Counter boundaries and slot cleanup in Pawn, exact native imports for all four observer builds |
| stock | Unmodified observer excludes the synthetic bot |
| refuse, disabled | No collection with LAN disabled or an occupied server, no output before a successful start |
| steam-refuse, steam-seal | The Steam build refuses a missing fixture and marks lost coverage when the private gate closes. These two tests use no Steam connection. |
| reuse, map, loss | Same slot used by a spectator then a player. Only the first server drop enters the histogram. Distinguish manual stop, Train to Dust2 and interrupted coverage |
| minute | Real elapsed delay above 60 s. One short spectator drop and one longer player drop |
| late, interrupted | A late team selection after a long empty period counts only occupied time. A lost sample before spawn leaves one unknown outcome. |
| callback, reversal | An earlier player command timestamp leaves the visit open. The same reversal in the server frame seals it. |
| gap, drift, owner | A missing sample, a clock discrepancy or a reused connection number seals the window with the corresponding fault. |
| handoff, stop | Train and Dust2 with Solo Practice, YaPB and Adaptive Rounds. Two simulated humans, ordinary elimination and defuse, no practice events or score leakage, independent vault readback |

The [driver](tests/visit-driver.sma) and [fixture](tests/visit-fixture.sma)
explicitly admit synthetic connections to exercise the human path.
They never ship. A positive synthetic result does not verify a Steam
client, public availability, human behavior or total real-world coverage.

## Single-window rehearsal

DATA-3 uses a separate [pilot build](visit-pilot.inc) with `VISITS_PILOT=1`
and the bundled AMXX sockets module. It cannot be combined with the practice
or Steam fixture builds. It requires 32 slots, `sv_lan 0`, no practice or
fixture cvar and the launcher's default `ip` cvar. Verify the actual socket
binding separately. The cvar alone does not establish network isolation.

1. In a private, unrecorded Linux terminal, start
   `python3 -IB tools/research/gameplay-visits/pilot.py`. The [receiver](pilot.py)
   accepts one connection on IPv4 loopback port 39743 within 60 seconds.
   The one-byte ready signal confirms liveness only. Both local peers must
   be trusted. Do not use a shared host where another process can take
   either role. Verify terminal handling, recording, swap and dump settings
   before considering a separate host installation.
2. On the empty server, issue `goldsrcops_visits_pilot` without arguments.
   The three-second handshake rechecks connecting slots. Once attempted,
   the connection cannot be retried on this map. Use
   `goldsrcops_visits_status` to see only active, waiting and consumed flags.
3. Use `goldsrcops_visits_end` for a normal stop. Map end or 900 seconds
   also closes the window. No automatic restart. Use
   `goldsrcops_visits_cancel` to discard, including on any test traffic.
   A broken window, loss of the receiver or an interrupted handshake also
   discards the result. Play continues. Check for an inactive observer,
   cleared wait and consumed attempt after stop. A fresh map starts off.
4. The plugin sends at most 767 bytes once without waiting. `VISITS_SENT`
   means only that the local socket accepted the write. Count a result
   only if the receiver displays the complete validated summary. Enter
   clears the alternate screen early. Otherwise it closes after 900 seconds.
   Neither process writes the summary to a file or the game console. This
   does not erase recordings or guarantee screen cleanup after a hard kill.

For the isolated tests add `adaptive-rounds-v0.1.0-rc.1.zip` to the cache
and have the Python image pinned below available locally. Append one
option to the engine command above, using a fresh output path for each run.
Only synthetic results may be saved by this test harness.

- `--pilot` covers default off, refused or lost handshakes, bot exclusion,
  stop, cancellation, missed samples, changes of slot owner or server profile,
  receiver loss, map transition and opposing teams on Train and Dust2.
  The driver checks player state around stop and witnesses another spawn.
- `--pilot-long` runs two separate Dust2 servers in parallel for 15 minutes.
  Compare the off control with automatic expiry. Require five ordinary
  round events in each queue with matching counts, schema and cadence.
  Read both seeded vaults independently in each case.

Check the receiver with a real Linux pseudo-terminal and synthetic data.
Omit `--expiry` for just redirection, Enter and termination checks.

```powershell
$lab = (Resolve-Path tools/research/gameplay-visits).Path
$python = 'python@sha256:b18b261e1b4974b4f321451ad5251ded85abb22c2b8b262da527dda1d031ab30'
docker run --rm --pull=never --network=none --user=1000:1000 --read-only `
  --cap-drop=ALL --security-opt=no-new-privileges --pids-limit=16 --memory=96m `
  --mount "type=bind,source=$lab,target=/lab,readonly" --entrypoint /usr/bin/timeout `
  $python 950 python -IBu /lab/tests/pilot-terminal.py --expiry
```

## Private Steam check

The [witness](tests/steam-witness.sma) belongs in a disposable, unlisted,
loopback-only instance. Its join instructions and menu filtering are specific
to the test client. Never install it on a game host. Compile the observer
with `VISITS_STEAM_LAB=1` and load both test plugins with the ordinary
player addon and Adaptive Rounds. Use `sv_lan 0`, `-nomaster`, no published
ports, no practice or event delivery and a temporary relay restricted to
one test client. The Steam build requires the private fixture flag,
32 slots and loopback. A connecting slot can survive changelevel. An
already admitted player blocks a new window.

1. On empty Dust2 issue `goldsrcops_visits_begin`. Use a normal Steam
   launch. Verify authorization and one human in the engine before issuing
   `visit_fixture_admit`. Confirm the spawn on both sides. Issue
   `visit_fixture_leave` only after the fixture's ready signal. The
   first launch alone supplies the single-use `g6_leave` alias to
   acknowledge and execute the normal client `disconnect`. Confirm
   the client command, engine reason and empty roster before closing CS.
   Separately test a window close without the command. Do not assume
   closing the process delivers a disconnect packet.
2. Launch again on the same instance and check a new authorization for the
   test account. Admit it and confirm the second spawn. Use
   `visit_fixture_map` to change to Train without exiting the client.
   The witness requests a new window during map configuration, before
   put-in-server. Verify the continued authorized account and admit it.
3. After the new spawn, drop traffic in both directions in the private
   relay only. Confirm that the relay discarded traffic both ways and
   the server timed out while the client was still open. Keep the
   timeout setting and this delay separate from time since first spawn.
   Verify zero players, then issue `goldsrcops_visits_end`. Check the
   separate client receipts for OpenGL, ordered map acknowledgements,
   process identity and cleanup. Restore the original runner.

Check authorizations in the disposable fixture. Capture a fresh console
offset just before each disconnect command or traffic cut. Use
[`observed_drop`](tests/steam_signals.py) only on complete lines after
that offset. The previous map emits its own `OUT drop=0` after sealing.
Counting all previous callbacks can therefore satisfy a timeout wait
immediately. When the reason arrives, use `classify` in the fixture on
the same slice. An absent, ambiguous or unknown reason fails the check.

Keep the raw console in disposable memory. Never feed it to the report
reader. Supply only the ordered `VISITS_*` output, the witness rows for
`IN`, `SPAWN`, `LEAVE`, `OUT`, `CHANGE` and the two numeric `ENGINE_REASON`
lines (after each `OUT drop=1`) to
`python -IB tools/research/gameplay-visits/tests/verify_steam.py` on stdin.
The test expects the client to stay on CT after each spawn and the fixture
to close the Train window within seven seconds of the drop. It compares
the counters with independent callbacks on the same game clock.
It cannot certify Steam authorization or network loss by itself.

For the second private trial, run the same verifier with `--trial`. Supply
only the ordered numeric records whose lines begin with `VISITS_`,
`WITNESS_`, `DATA2_`, `ENGINE_REASON ` or `B64_EMPTY`. Keep the account
check in the independent fixture. Its three admission markers assert that
the fixture validated the same account on each connection. The stricter
check requires both empty-roster boundaries, a new spawn on Train, packet
loss in both directions after that spawn and a timeout consistent with
the elapsed time and both clocks. Missing or reordered evidence fails.
These checks replay the fixture's assertions. The observer never correlates
accounts. A query-only preflight with no connection yields zero visits
and null milestone means, even if the server answers the query.

## Checking one LAN visit

On the isolated 32-slot Dust2 fixture, load the default observer and
[LAN witness](tests/visit-lan-witness.sma) with `sv_lan 1` and
`sv_timeout 12`. The witness uses the independent `FM_StartFrame`
forward. Confirm the empty roster with `visit_fixture_read`. Send
`clock_start; goldsrcops_visits_begin` as a single console line.
Connect one test client, join a team and wait for a playable spawn.
After the engine drops the connection, verify the disconnect reason
with [steam_signals.py](tests/steam_signals.py) and confirm an empty
roster with `visit_fixture_read`. Send `clock_read; goldsrcops_visits_end`
as a single console line. Separate lines can reach different frames and
invalidate the comparison of the full window, even with a valid visit.

Pass the ordered lines beginning with `WITNESS_`, `VISITS_` and
`ENGINE_REASON ` to [verify_lan.py](tests/verify_lan.py) on stdin.
It checks the two empty rosters, the spawn, the drop, coverage and
elapsed time within the clocks' rounding precision. Preserve any
early seal in place. A later spawn cannot repair a lost interval.
The witness also reports the first backward step in the old callback
clock. The codes are 1 for start, 2 for sample, 3 for entry, 4 for
spawn, 5 for disconnect and 6 for stop. Zeros mean no reversal.
This fixture does not establish Steam identity.

## Reading the result

The three original lab profiles open with `goldsrcops_visits_begin` and close with
`goldsrcops_visits_end` or a map or loss signal. Only the four final lines
from `VISITS_V1` through `VISITS_DROPS` belong on standard input to
`python -IB tools/research/gameplay-visits/report.py`. The reader rejects
extra fields, incomplete output and inconsistent totals. The test runner
uses that reader directly. Keep the report private, especially with small
groups. The observer never appends to the game-event spool or player vaults.

An optional `VISITS_LOSS cause=N` line precedes the four summary lines only
when the observer terminates a broken window. Keep this numeric diagnostic
separate from the summary. Codes 1 through 4 mean frame reversal, sample
gap, duration limit and UTC drift. Codes 5 through 10 mean profile loss,
entry limit, invalid slot ownership, ineligible participant, pause and
unannounced unload. A missing diagnostic in an older recording leaves
the cause unknown.

- The denominator for each time to milestone is the number of connections
  reaching that milestone. No observations give a null mean.
- `serverDrops` measures time to an explicit engine drop, which can include
  kicks and timeouts. Its stages are before a normal spawn, spawned without
  an observed opponent and with an observed opponent. The same order applies
  to drops before 60 seconds. Bin starts are 0, 60, 180, 600 and 1800 seconds.
  The median field is the lower bound of the bucket containing observation
  number ceil(N/2). It is null for an empty histogram.
- The separate `censored` totals cover map signals, manual stops and unknown
  endings. They contribute observed time only up to the boundary. Do not
  add them to short drops. The confirmed early-exit rate is always null.
  There is no inference of intent from a disconnect.
