# GoldSrcOps Team Spawns 0.1.1

The [accepted addon](../../docs/team-spawns-0.1.1.md) adjusts starting
directions on a 32-slot dedicated server.
It preserves the positions and capacity of 0.1.0. ReGameDLL retains team
selection, round starts, balancing and respawns. The plugin only edits spawn
entities at map initialization. It leaves cvars, player state and BSP files
untouched. Other slot counts and maps outside the five profiles are skipped.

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

## Starting directions

Version 0.1.1 changes yaw at seven native and six additional starts. Numbers
are one-based within a team, with BSP entities before added entities. On
Nuke (T03 and T18) and Inferno (T10 and T21) the two nearby starts face
nearly parallel directions to avoid blocking teammates on their first step.
Train is the unchanged control.

| Map | Native starts | Added starts |
| --- | --- | --- |
| de_dust2 | T01, T03 | None |
| de_inferno | CT03, CT09, T10 | T21 |
| de_nuke | T01, T03 | CT23, CT24, T18, T19 |
| cs_office | None | T21 |

On Dust2 the plugin validates all 40 entities and logs `added=0`. It never
creates a replacement for a native start. Only 0.1.0 expects the original
skip marker on this map.

An isolated Steam session tested the proposed angles on top of 0.1.0.
The first T spawn on Nuke faced 345 degrees and the first on Dust2 faced
220 degrees. The server measured 84.11 and 84.38 units of forward movement
in the first half second, respectively. The weapon menu stayed open on
Nuke. Only the two first starts were observed with a real client.
Separate engine tests of the compiled addon reproduced the proposed
angles and movement at all 214 starts and in two 16-vs-16 rotations.

## Validation and failure behavior

[Profile data](team_spawn_points.inc) pins each BSP SHA-256, native counts,
coordinates and yaw. Before registration the plugin checks the native counts,
the planned totals, a standing hull on level world geometry within eight units
and at least 88 horizontal units between each new point and all earlier points
on the same side. It checks the GameDLL entity index after registering each side.
Before applying any native turn, it verifies the slot, origin and original yaw
for every affected native start. On failure it removes the entities created
during registration, leaves existing directions intact and marks the plugin
as failed. Block 32-slot admission and inspect the server log.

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
(cd samples/amxmodx-team-spawns && amxxpc goldsrcops_team_spawns.sma -E -d1 -i"$AMXX_INCLUDE" -i"$REAPI_INCLUDE" -o"$OUT/goldsrcops_team_spawns.amxx")
(cd tools/smoke && amxxpc amxx-team-spawns.sma -E -d1 -i"$AMXX_INCLUDE" -i"$REAPI_INCLUDE" -o"$OUT/amxx-team-spawns.amxx")
```

Use absolute paths for the variables and an existing empty output directory.
Prepare a disposable Linux engine container with only loopback, no published
ports, an unprivileged user, a fresh writable /tmp/server and the five maps.
Set HOME and LD_LIBRARY_PATH to /tmp/server. Use the paired player storage
0.43.0 addon and nVault module, ReAPI, Fakemeta and Ham Sandwich. Load the
sample before the map menu 0.2.0, game events, player storage, Adaptive Rounds
0.1.0 and the smoke fixture. Enable the map menu and list the maps in table
order in cstrike/goldsrcops-mapcycle.txt.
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
It checks visibility between opposing starts involving new points. The
`SPAWN_LAYOUT` digests cover all 214 starts across the five maps. For each
map, hash the ASCII rows `side,index,x,y,z,yaw` with a final LF per row,
CT (0) before T (1), in entity order with coordinates and yaw rounded to
integers. Review any change to the rows before updating the expected digest.
Expect 16 clients on each team, all 32 joined and alive, no deaths or solid hulls,
one round restart, five seconds of freeze and horizontal movement of at least
eight units per client. Success ends with TEAM_SPAWN_CYCLE_OK after a clean
exit and unchanged map hashes. Fake clients are recreated after level changes.
This test measures engine behavior. It cannot establish Steam continuity or
real network load.

## Reproducible test package

On Windows with the pinned map menu toolchain cache already populated, use a
new output path. The build compares two compilations of each binary with
warnings as errors and runtime checks enabled. The packer pins the reviewed
plugin digest and emits a fixed-order ZIP with the plugin, a dedicated
loader and a manifest. The test fixture and its server command stay in the lab.

```powershell
./tools/smoke/amxx-team-spawns.ps1 -CacheDirectory $cache
python -I -B ops/gameserver/team_spawn_package.py --preview "$cache/team-spawns/goldsrcops_team_spawns.amxx" "$out/team-spawns.zip"
```

The Map Menu Compile job retains the unsigned test package for seven days.
Compare the downloaded inner ZIP with a clean build. Review any binary or map
hash change before updating the pins. The full five-map rotation runs separately
in the offline lab. Run the file transition and journal tests on Linux with
`python3 -I -B tools/smoke/test-team-spawn-install.py`. They exercise temporary
roots and stub the host checks. With systemd-analyze present the tests also
verify the unit syntax.

## Upgrade an existing 32-slot server

The [upgrade tool](../../ops/gameserver/team-spawn-upgrade.py) accepts only
the reviewed 0.1.0 and 0.1.1 ZIPs. Its starting profile has Player Storage
0.43.0, Adaptive Rounds 0.1.0 and five active plugins. Keep practice and
the visits observer absent. Verify the signed package and inventory before
an R3 upgrade. The package builder uses `--preview` to select the pinned
0.1.1 binary. Its default still targets 0.1.0.
Run `python3 -IB tools/smoke/test-team-spawn-upgrade.py` on Linux.

1. From the reviewed revision, run `python3 -IB ops/gameserver/team-spawn-upgrade.py --inventory`.
   Verify every listed file before running the root-owned bundle. Pin the
   SHA-256 of the inventory bytes, including the final LF. Use the existing
   SSH operator and privileged maintenance procedure for host checks.
2. Plan with `install`, a fresh `--operation`, both absolute ZIP paths
   (`--previous` and `--package`), `--installer-sha256`, `--unit-sha256`,
   the original 0.1.0 `--baseline-sha256` and `--until` (UTC epoch seconds,
   at most one hour ahead). The default plan checks the running service.
   Use `--stopped` to plan with the service already down. Both checks require
   the loaded unit and drop-ins to match disk with no reload pending. Keep
   the plan and host fingerprints private.
3. Before writing, verify the player backup and independent recovery, confirm
   zero players, close admission, check again and stop the service. Repeat the
   reviewed inputs with `--apply PLAN_SHA256`. Keep admission closed throughout
   acceptance. The tool takes the existing four locks and records the sources
   and closed vault digests. It stages the plugin, Team Spawns checks, backup
   baseline and Adaptive Rounds checks in that order. It never starts the service.
4. With the same action and original inputs, use `--reconcile` without
   `--until` to inspect the journal and files. Only a staged receipt with
   no pending claim permits startup. Verify both startup checks, the backup
   baseline, 32 slots, all five plugins and all five maps, including the
   Dust2 signal with zero additions. Check the vaults and event producer.
5. To undo a completed installation, plan `rollback` under the same operation
   with the original 0.1.0 baseline digest and a fresh deadline. Bind it to
   the successful installation receipt. Apply that plan with the service
   stopped. Check all three inventories and the restored 0.1.0 runtime.
   Rollback writes in reverse order and preserves player progress.

After an interruption keep the service stopped and inspect the original
action with `--reconcile`. Exit 2 means unresolved. A recognized pending
transition can yield a fresh `restoreSha256` when reconciled with `--until`
and unchanged closed data. Review it before using `--restore RESTORE_SHA256`
with that deadline. This restores the starting files of the interrupted
action. Check the restored receipt, inventories and runtime before reopening.
Stop on drift, missing evidence or interrupted restoration. Never replay a
write, clear a claim manually or use the initial four-slot rollback here.

An offline rehearsal with Player Storage 0.43.0 and Adaptive Rounds 0.1.0
changed the plugin and three checksum files. The Team Spawns inventory
changed one entry, the Adaptive Rounds inventory two and the backup baseline
three. All five maps and a cold restart passed. Restoring the four original
files preserved 32 slots and the contents and timestamps of both synthetic
vaults. This rehearsal used a simulated service configuration. Dependent
installers pinned to 0.1.0 still require separate compatibility review.

## Initial 0.1.0 installation and return to four slots

This overlay requires a separate reviewed R3 rollout. The
[installer](../../ops/gameserver/team-spawn-install.py) stages files only.
It leaves the original four-slot unit, freeze time, game rules and vault
contents intact. Use the reviewed root-owned operations bundle with its
sibling guards and Python modules through the prepared SSH operator and sudo.

1. Freeze the independently verified ZIP, original service unit and original
   backup baseline SHA-256 values. Each action takes the same arguments
   `--package <absolute-root-owned-zip> --package-sha256 <zip> --unit-sha256 <unit> --baseline-sha256 <original>`.
   Use `python3 -I -B team-spawn-install.py plan` with these arguments while
   the service is running. Inspect the effective unit and all drop-ins,
   plugin order, map rotation and spare capacity. Confirm a recoverable backup.
2. Confirm zero players, close admission and stop the service. Run `install`
   with the frozen arguments. It records both baselines, adds the plugin,
   loader and startup checksums, extends the backup baseline and writes the
   32-slot override last. The startup condition checks both payload files,
   the map cycle, profile and five BSPs before the engine starts.
3. Reload systemd, verify the effective start command and existing guards,
   start the service and check the slot limit independently via A2S. Check
   plugin status, registration counts on the four extended maps, the expected
   skip on de_dust2, player storage and telemetry before opening admission.
4. For a completed install that fails acceptance, stop the service and run
   `rollback` with the original arguments. It verifies all four added files,
   removes the override first and restores the exact original baseline.
   Reload systemd, start and confirm four slots and the original checksums.
   If a transition was interrupted or files drifted, keep admission closed
   and reconcile the pending record, journal and actual files before any
   further action. Never rerun a partially completed transition blindly.
