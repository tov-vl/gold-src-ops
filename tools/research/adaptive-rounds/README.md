# Adaptive round timers (ROUND-7)

The default build runs only with a 32-slot engine bound to IPv4 loopback
in LAN mode. The [host installer](../../../docs/adaptive-rounds-installer.md)
requires a separate build for stock player storage. The public server runs
[Adaptive Rounds 0.1.0](../../../docs/adaptive-rounds-0.1.0.md).
The separate test plugins simulate players and must stay in the lab.

## Policy

- Use the engine's scored CT or T victory on a bomb map. Count joined T and
  CT players at the verdict, including dead players. Exclude spectators,
  bots and HLTV. Require a human on both teams for the short profile.
- With two to four players and the original five-second restart and freeze
  settings, use 0.8 seconds before the restart and two seconds of freeze.
  Preserve the native timings for larger games and custom settings.
  A roster change after the verdict affects only the next decision.
- For either profile, defer only GameDLL-owned auto-respawns that could
  fire before the next spawn. A zero deadline would rearm auto-respawn.
  Keep the original value per connection and release it at restart or
  when the transition loses ownership. Never change `mp_forcerespawn`.
- A full reset supersedes the pending freeze choice. The plugin respects
  the new deadline and keeps the normal freeze. It borrows `mp_freezetime`
  only inside the ordinary restart hook and restores it if still owned.
- Use the plain build with the stock storage addon. Compile with
  `GOLDSRCOPS_PRIVATE_PRACTICE=1` for the private practice build. Its
  scoring gate owns the entire drill, including the handoff. The plain
  build declines adaptation when the practice switch exists.
- The [combined host profile](../../../docs/solo-practice-installer.md)
  uses both `GOLDSRCOPS_ROUNDS_HOST=1` and `GOLDSRCOPS_ROUNDS_PRACTICE=1`.
  It requires the scoring native, checks for a controller and adapts
  only when the native returns zero. This includes ordinary play while
  practice is installed but disabled. The private flag remains lab-only.

## Local verification

Use the verified Engine Smoke cache, SDK, player storage 0.42.0 ZIP, team
spawns 0.1.0 ZIP and YaPB archive used by the
[private practice tests](../solo-practice/tests/integration.py).
Run from the repository root with the pinned Docker image already cached.

```bash
python -I -B tools/research/adaptive-rounds/tests/run.py \
  --cache "$CACHE" --steam-client "$STEAM_CLIENT" \
  --player-storage "$STORAGE_ZIP" --team-spawns "$SPAWNS_ZIP" --yapb "$YAPB"
```

Filter with `--map de_train` or `--map de_dust2`, and optionally `--case`:

| Case | Expected behavior |
| --- | --- |
| `baseline`, `ready` | Both uninstrumented plugin builds load with their matching addon. |
| `stop`, `handoff`, `fall` | Real YaPB session ends without a scored practice event. Ordinary elimination and defuse each get one short transition. Verify storage after process restart and check the event spool. |
| `admin`, `admin-host` | Five consecutive rounds with 4, 5, 5, 4 and 4 participants. Check combat respawn, two simultaneous deaths, one spawn each at restart, both reset commands, score reset and return to short rounds with the LAN and host build settings. |

The tests use disposable, networkless containers with read-only inputs.
The admin fixture times `sv_restart 1` against the native polling interval
without changing the polling clock. It also issues `sv_restartround 2`
after both victims have missed the ordinary one-second respawn. Durations
for admin commands start when the engine accepts them. Human reaction time,
camera readability and public-server compatibility are outside these tests.
