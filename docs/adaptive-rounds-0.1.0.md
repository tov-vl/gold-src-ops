# Adaptive Rounds 0.1.0

Released on 2026-12-23 for the public 32-slot server with
[Player Storage 0.42.0](round-scoring-0.42.0.md) and
[Team Spawns 0.1.0](team-spawns-0.1.0.md). The server remains bot-free.

## What players should see

On bomb maps, a scored win with two to four joined players across both
teams uses a 0.8 s restart delay and a 2 s freeze under the stock settings.
The decision includes eliminated players and excludes spectators. Five or
more players keep the usual 5 s delay and 5 s freeze. The module defers
intermediate automatic respawns after a scored win in both profiles.
Combat respawn stays enabled. Office keeps its native timing.

These are timer settings. In [PLAY-1](gameplay-pilot.md), measure the
time from death to control in the next live round and to first contact
separately. Check the win message and camera with both players.

## Release evidence

- [Module PR #679](https://github.com/tov-vl/gold-src-ops/pull/679) passed
  [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51303137063)
  after a Browser Smoke rerun and passed [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51308954342).
- [Installer PR #680](https://github.com/tov-vl/gold-src-ops/pull/680)
  passed [PR CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51312598537)
  and [main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51315114828).
  The [isolated rehearsal](adaptive-rounds-installer.md) covered 18 engine
  cases and five cold starts. CI uses a synthetic plugin for installer tests.
- The signed [candidate](https://github.com/tov-vl/gold-src-ops/releases/tag/adaptive-rounds-v0.1.0-rc.1)
  and [stable release](https://github.com/tov-vl/gold-src-ops/releases/tag/adaptive-rounds-v0.1.0)
  point to [1a1db36](https://github.com/tov-vl/gold-src-ops/commit/1a1db369c8afa8b2825d6d7c14e7e897cfc0ed01).
  Stable reused the accepted ZIP, checksum and installer inventory under
  their original names. There was no rebuild or second deployment.

| Item | Verified value |
| --- | --- |
| ZIP | `adaptive-rounds-v0.1.0-rc.1.zip` (3,283 bytes) |
| ZIP SHA-256 | `889a0fc1d6a5f347f3d525c4715f7fb0bfb70009c6ae0bc7d868bb5a0acb469c` |
| Manifest SHA-256 | `eb9573ed54704fa9b774ec76394863de0e02bc83635c238545b16e8050fe09d4` |
| Installer inventory SHA-256 | `2c309e8ac1bfb15d30c13295bdefc087e2852c12d92690383106cc2f8597f2b8` |

GitHub reported release immutability disabled. Verify the signed tag and
compare all three asset hashes with the tag message. Independent downloads
matched the deployed candidate byte for byte. Checks covered both signatures,
the three ZIP entries, CRCs, metadata, manifest, plugin, loader and all
11 installer inputs from the tagged source. All 11 Linux installer tests,
including rollback and refusal cases, passed with the downloaded stable ZIP.

## Production acceptance

The first read-only check missed one of two startup conditions because
the observer kept only the last repeated field. After correcting the
observer, both conditions and all 28 preflight checks passed.

The R3 check confirmed an empty server before each stop. Public admission
was closed for about 4 min 12 s. Archive took 17.66 s. Independent Recover
of the same snapshot took 11.33 s. The TAR matched byte for byte, including
the manifest and both vaults. Records and timestamps were unchanged
across the installation.

The new baseline verified 32 distinct files. On Dust2 the engine loaded
all five hooks and reported version 0.1.0, 32 slots, public mode, practice
off and a bomb target. Team Spawns, both vaults, the leaderboard, player
lookup and the event producer passed. The agent kept running. No AMXX
error, pending transition or rollback was observed. After admission was
restored, external A2S and a fresh public observation agreed on Dust2,
zero humans, zero bots and 32 slots.

The [rollback procedure](adaptive-rounds-installer.md) preserves current
player progress. The earlier solo practice plan predates this baseline.
Review compatibility and rollback together before any practice rollout.
A match with human opponents remains unverified.
