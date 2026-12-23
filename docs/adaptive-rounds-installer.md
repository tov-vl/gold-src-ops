# ROUND-8 - Adaptive rounds host installer

See [0.1.0 release and production acceptance](adaptive-rounds-0.1.0.md)
for the signed package and the outcome of the R3 rollout.
The [module](../tools/research/adaptive-rounds/README.md) shortens the transition
on bomb maps for two to four joined humans across both teams. The normal
one-second combat respawn remains enabled. After a scored win, eligible auto-respawns
wait for the restart even in the larger profile. Office keeps native behavior.

## Build and rehearse

Use the verified Engine Smoke cache and Steam client library, the pinned
[player storage 0.42.0](round-scoring-0.42.0.md) and [Team Spawns 0.1.0](team-spawns-0.1.0.md)
archives and the matching cached engine image. Use Python 3.11 or later.
Choose a fresh ZIP destination. Run from the repository root.

```sh
lab=tools/research/adaptive-rounds/tests
python3 -IB "$lab/host.py" --cache "$cache" --steam-client "$steam" \
  --player-storage "$pair" --team-spawns "$spawns" --output "$zip"
python3 -IB tools/smoke/test-adaptive-rounds-install.py --archive "$zip" -v
python3 -IB "$lab/run.py" --cache "$cache" --steam-client "$steam" \
  --player-storage "$pair" --team-spawns "$spawns" --yapb "$yapb"
```

The build pins the compiled binary, canonical ZIP, loader and manifest structure.
The builder starts the exact plugin through its loader on five maps with
networking disabled. It expects one status response and all five hooks.
The host build requires 32 slots and checks `sv_lan 0` for each decision.
The unit pins `-ip`. The console variable `ip` can still read `localhost`.
This installer accepts only the stock build. The [practice installer](solo-practice-installer.md)
owns the companion variant, its scoring dependency and both changes to
the startup checksum file. Keep the bot-free profile until R3 approval.

Full CI runs the Linux installer suite with a synthetic plugin. Supply
`--archive` as shown above to test the candidate ZIP instead.
Both runs use a temporary filesystem, simulated guards,
synthetic predecessor binaries, maps and vaults. It checks systemd syntax
with an isolated root when systemd-analyze is available. The separate engine
suite simulates human participants in instrumented builds. These tests do
not establish live client behavior, host permissions or real backup transport.

On December 23, 2026 two local builds produced identical 3,283-byte ZIPs
with SHA-256 `889a0fc1d6a5f347f3d525c4715f7fb0bfb70009c6ae0bc7d868bb5a0acb469c`.
All five cold starts and 18 engine cases passed. The 11 installer tests
included service definition validation, exact baseline restoration and
preservation of progress earned after installation. The 12 existing
Team Spawns installer tests also passed.

## Prepare a separate R3 decision

Freeze the reviewed installer, its local dependencies and the guard scripts
together. Preserve the signed package identity, existing unit, effective
drop-ins, startup checks, original backup baseline and independent recovery
inputs. Confirm the effective service command, user, permissions and map
profile on the actual host. Keep the approved inputs root-owned and outside
the server tree. Never derive an expected digest from unexplained live drift.

The [entry point](../ops/gameserver/adaptive-rounds-install.py) stages files
only. In the reviewed operator context its default mode validates identity,
acquires the existing locks and verifies the active game and agent. It does
not claim a transition, reload systemd, stop the game or run a backup.

```sh
python3 -IB ops/gameserver/adaptive-rounds-install.py install \
  --operation "$operation" --package "$zip" --package-sha256 "$zip_sha" \
  --unit-sha256 "$original_unit_sha" --baseline-sha256 "$stock_baseline_sha"
```

Use a new lowercase operation identifier of at most 43 letters, digits
and hyphens, beginning with a letter or digit. Save the plan digest,
installed baseline digest and reverse operation ID and digest before any stop.
Both directions use the same ZIP, original unit and **stock** baseline pins.

1. Require separate rollout approval, an empty server, blocked new joins,
   no pending operation and no maintenance overlap. Check the agent, close
   the game, back up current progress and verify an independent Recover.
2. Only a stopped host accepts `--apply` with the reviewed plan SHA-256.
   The installer rechecks the stock files and existing startup guards.
   It adds the plugin, inventory and a checksum condition, extends the
   baseline and writes the loader last. The result `staged` covers files only.
3. Before reopening, reload systemd, check effective conditions and validate
   the new baseline. Check the running service, agent and external population.
   Query `goldsrcops_rounds_status` on a fresh console. Require version 0.1.0,
   32 slots, LAN and practice both zero, and a bomb flag matching the map.
   Verify the original storage, scoring and spawns and backup postflight.
4. For a known staged installation that fails acceptance, close the game and
   preserve current progress. Use action `rollback` with `rollbackOperation`
   and `rollbackSha256`. The loader is removed first. Verify exact restoration
   of the stock baseline and repeat reload, runtime and backup checks.
   Never roll back player progress with the plugin.
5. On interruption or ambiguous status, keep admission closed and reconcile
   the pending addon claim, private journal, both baselines and files before
   any further action. A repeated operation ID is refused.
