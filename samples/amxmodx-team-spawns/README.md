# GoldSrcOps Team Spawns 0.1.0

Local prototype for a 32-slot dedicated server. It adds standard team start
entities at map initialization. ReGameDLL retains team selection, round starts,
balancing and respawns. The plugin does not change any cvars, player state or
BSP files. Other slot counts and maps outside the four profiles are skipped.

| Map | Original per side | Added per side | Result per side |
| --- | ---: | ---: | ---: |
| de_dust2 | 20 | 0 | 20 |
| de_inferno | 16 | 5 | 21 |
| de_nuke | 10 | 14 | 24 |
| de_train | 12 | 9 | 21 |
| cs_office | 10 | 11 | 21 |

The extra positions accommodate temporary 17/15 splits before autobalancing
with the [fast re-entry profile](../../ops/gameserver/fast-reentry-loadout-v1.cfg).
On stock de_inferno, 16/16 passed but only 31 clients stayed alive at 17/15.
The counts include clearance margin. They do not promise an arbitrary team split.

## Validation and failure behavior

[Profile data](team_spawn_points.inc) pins each BSP SHA-256, native counts,
coordinates and yaw. Before registration the plugin checks the native counts,
the planned totals, a standing hull on level world geometry within eight units
and at least 88 horizontal units between each new point and all earlier points
on the same side. It checks the GameDLL entity index after registering each side.
If registration fails it removes the entities created by this invocation and
marks the plugin failed. A failure leaves the server running with stock capacity.
Treat it as a failed 32-slot admission and inspect the server log.

## Local regression

Use the [Engine Smoke versions](../../tools/smoke/engine-ci-lock.json) with
AMX Mod X 1.10.0.5481, ReAPI 5.24.0.300, ReGameDLL 5.30.0.814 and ReHLDS
3.15.0.896. From the repository root, with the compiler on PATH and both
include directories supplied, build the sample and the separate test fixture.
For the Windows CI build, run `tools/smoke/amxx-team-spawns.ps1 -CacheDirectory <cache>`
with the map menu compiler cache. It uses relative source and include paths
to keep local paths out of debug information. The manual commands below
use the supplied include paths, which can change the binary hash.

```sh
python3 -B tools/smoke/test-team-spawn-cycle.py
(cd samples/amxmodx-team-spawns && amxxpc goldsrcops_team_spawns.sma -i"$AMXX_INCLUDE" -i"$REAPI_INCLUDE" -o"$OUT/goldsrcops_team_spawns.amxx")
(cd tools/smoke && amxxpc amxx-team-spawns.sma -i"$AMXX_INCLUDE" -i"$REAPI_INCLUDE" -o"$OUT/amxx-team-spawns.amxx")
```

Use absolute paths for the variables and an existing empty output directory.
Prepare a disposable Linux engine container with only loopback, no published
ports, an unprivileged user, a fresh writable /tmp/server and the five maps.
Set HOME and LD_LIBRARY_PATH to /tmp/server. Use the paired player storage
0.42.0 addon and nVault module, ReAPI, Fakemeta and Ham Sandwich. Load the
sample before the map menu 0.2.0, game events and the smoke fixture. Enable
the map menu and list the maps in table order in cstrike/goldsrcops-mapcycle.txt.
Use sv_lan 1, an empty RCON password, disabled uploads and downloads and the
unmodified fast re-entry profile in server.cfg. Mount the smoke driver
read-only and run it inside this container.

```sh
cd /tmp/server
python3 -I -B /lab/team-spawn-cycle.py
```

The [driver](../../tools/smoke/team-spawn-cycle.py) uses one process and five
explicit changelevel commands, including the return to de_dust2. On each load
the [fixture](../../tools/smoke/amxx-team-spawns.sma) creates 32 fake clients
on the empty server and issues jointeam and joinclass through the engine.
It checks visibility between opposing starts involving new points. Expect
16 clients on each team, all 32 joined and alive, no deaths or solid hulls,
one round restart, five seconds of freeze and horizontal movement of at least
eight units per client. Success ends with TEAM_SPAWN_CYCLE_OK after a clean
exit and unchanged map hashes. Fake clients are recreated after level changes.
Live Steam session continuity and real network load remain untested.

## Release boundary

The Map Menu Compile job builds both binaries with the pinned compiler and
runs the transcript tests. The full five-map rotation runs separately in the
offline lab. This sample is outside the deployed profile. Package only
goldsrcops_team_spawns.amxx with its version and checksums for a future
reviewed rollout. Keep the fixture and its server command confined to the lab.
Before raising the public slot limit, verify the expected BSPs, capacity,
plugin order and registration markers on each map. Record the previous slot
limit and plugin list. Rollback restores both and restarts the server so
temporary entities cannot survive the change.
