# Team Spawns 0.1.1 - starting directions

On 2026-12-28 the production server accepted
[0.1.1-rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/team-spawns-v0.1.1-rc.1)
with 32 slots. Seven native and six additional starts now face new directions
on Dust2, Inferno, Nuke and Office. Train is the unchanged control. The
[layout](../samples/amxmodx-team-spawns/README.md#starting-directions)
preserves every start position, map file and team rule.

## Package and verification

[Gameplay #704](https://github.com/tov-vl/gold-src-ops/pull/704) and
[installer #705](https://github.com/tov-vl/gold-src-ops/pull/705) reached
[main at a883d0f](https://github.com/tov-vl/gold-src-ops/commit/a883d0f383bb1d5e9d3b1180b7693c49b3d8e017).
[Installer CI](https://github.com/tov-vl/gold-src-ops/actions/runs/52248763981) and
[main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/52251211513) passed.
On 2026-12-28 the [stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/team-spawns-v0.1.1)
reused both candidate assets under their original names without rebuilding
or redeploying. A separate fetch verified both signed tags at the same
commit. Independent downloads of the stable ZIP and checksum file matched
the accepted candidate byte for byte. The ZIP also matched the inner ZIP
from both CI builds. Checks covered the exact three members, file modes,
loader, compiled plugin, manifest and five BSP hashes. The installer uses
14 files from the same commit.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `team-spawns-v0.1.1-rc.1.zip` (5,438 bytes) |
| ZIP SHA-256 | `eef88aa18fe8ab996662b6c76ffcc0a1a71b3882dae2fd67e5d615e1e00c25f4` |
| Checksum file SHA-256 | `70919eeac13f3c1c2c3164d7a37d3c3d2243c0a1cfa5e267507537b32b7b201b` |
| Manifest SHA-256 | `26539d26803a1723c1814564b3d811a9e235d7503bb0035b2563641369ea636d` |
| Installer inventory SHA-256 | `c6d596baac5dae671fba8a0879f56bd07f9913285c1c723076e8713743997378` |

GitHub reported release immutability disabled. Verify the signed stable
tag and compare both downloaded files with the SHA-256 values in its
message. Keep the candidate filename when checking the ZIP.

## Production acceptance

The R3 upgrade preserved [Player Storage 0.43.0](player-interface-0.43.0.md)
and [Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md). The five-plugin
profile had neither Solo Practice nor Gameplay Visits. Admission was closed
for 13 minutes and 12 seconds. The empty-server check passed before each stop.
One backup and a separate Recover reproduced the closed archive byte for byte,
including its manifest and both vaults. Their contents and timestamps
matched after the rotation. Both journals were empty.

The first A2S identity check failed during startup of the previous version.
One subsequent control-plane read returned a nonzero status without a
diagnostic. A fresh read confirmed readiness within 90 seconds on the same
process before backup. The upgrade then replaced the plugin and three
checksum inventories once. The candidate was ready in 21.84 seconds.
All 29 host checks passed before and after the map rotation.

| Operator transition | Original per side | Final per side | Added in total | Confirmed within |
| --- | ---: | ---: | ---: | ---: |
| Inferno | 16 | 21 | 10 | 20.26 s |
| Nuke | 10 | 24 | 28 | 17.74 s |
| Train | 12 | 21 | 18 | 19.65 s |
| Office | 10 | 21 | 22 | 18.66 s |
| Dust2 | 20 | 20 | 0 | 18.18 s |

All five commands succeeded on one game process. Operator recorded one
second per command at whole-second precision. Confirmation times include
reading the receipts and two A2S samples from each of two hosts. Each
transition stayed within the 60-second limit. Map counts matched the
current Operator response. On Dust2 the plugin reported `added=0` at
startup and on return. A skip would fail acceptance.

The agent stayed up. The original network policy was restored. Two external
A2S observations and the public status confirmed 32 free slots on Dust2.
No rollback was needed. The [upgrade rollback](../samples/amxmodx-team-spawns/README.md#upgrade-an-existing-32-slot-server)
restores [0.1.0](team-spawns-0.1.0.md) with 32 slots and preserves player
progress. Check dependencies pinned to 0.1.0 before their next upgrade.

## Claim limits

The isolated engine covered all 214 starts and two 16-vs-16 rotations.
An isolated Steam client checked the first T spawn on Nuke and Dust2.
The initial view matched on both. Nuke travel during the first half second
exceeded the simulation by 11.58 engine units. Service configuration in
the rollback rehearsal was simulated. Production checks used an empty server.
The [two-player pilot](gameplay-pilot.md) and performance with 32 people
remain open.
