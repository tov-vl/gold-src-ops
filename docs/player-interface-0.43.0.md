# Player interface - game addon 0.43.0

## Player behavior

The optional HUD shows one line of kills and deaths for the current
connection on this map. Each counter above 999 displays as 999+.
The display limit never changes stored or session values. Use `/profile`
to see the exact score, K/D, reset condition and streaks first, followed
by saved results, rank progress and the next loadout. Turning off the HUD
does not change the profile. The existing preference and cooldowns apply.

The Russian and English `/rules` panels show the combat respawn delay
from live settings. On the supported Adaptive Rounds bomb-map profile
they also explain the wait after a win. The standalone addon and Office
omit this hint. Client Lab recognizes both previous and updated panels
with exact language, body and OK checks.

## Isolated verification

- Client Lab recognized ten saved rules frames across the previous
  and updated versions. The earlier HUD above the ammo display overlapped
  pickup notices in 2/9 and 5/9 frames at the two resolutions. Layout G
  places the score above and to the right of the timer.
- The gameplay fixture checks one HUD message per refresh, placement,
  toggle behavior, both counter limits and the order of profile sections.
  A separate 48-case comparison covered both languages, Train and Dust2,
  HUD on and off, available and unavailable saved data and large scores.
- The pre-version-bump Steam visit at 1920x1200 showed the English
  profile on Train and Russian profile on Dust2 without scrolling.
  Seven HUD views covered both hands, movement, reloads and money awards.
  Contrast remains limited against very bright sky. The extra MOTD
  observer missed both native panels. Isolated controls reproduced that
  limitation. Client frames verified visibility and engine fixtures
  checked the exact text. No two-player acceptance is claimed.
- The local 0.43.0 refresh rehearsal used the signed 0.42.0 payload.
  Installation, refusal and rollback checks included a simulated
  failure after each of five replacements. The fixture emulates the
  service and backup transport.
- GAME-14 added the stock Adaptive Rounds and Team Spawns startup
  checks. Six isolated tests also ran with the published plugins and
  loaders and the 0.42.0 and 0.43.0-rc.1 payloads. Both simulated starts
  passed the checksum commands. Failure after each of six writes
  restored the previous files in reverse order. A runtime refusal
  retained new player progress. An interrupted table write kept the
  operation pending and blocked replay. No production service was stopped.

## Release on 2026-12-25

The signed [rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.43.0-rc.1)
from [PR #686](https://github.com/tov-vl/gold-src-ops/pull/686) passed
[main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51767084426).
Independent download verified all 29 entries and ZIP SHA-256
`274a539dbe0c30d826a37bd672bfd5bba2fdd966adc5b6dd4c48f0655b2a4581`.
Do not deploy it. The stock Adaptive Rounds startup check still pins
the previous weapon plugin. An isolated checksum check reproduced
the refusal. The host remained on 0.42.0.

[PR #687](https://github.com/tov-vl/gold-src-ops/pull/687) added the
checksum table to the [paired installer](paired-player-storage-installer.md)
and rollback. The [PR checks](https://github.com/tov-vl/gold-src-ops/actions/runs/51774456869)
and [full main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51776094504)
passed. The main run covered 26 engine scenarios and 58 installer tests.
Six local cases also passed with the published plugins and loaders.

The signed [rc.2](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.43.0-rc.2)
and [stable](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.43.0)
tags point to [the same commit](https://github.com/tov-vl/gold-src-ops/commit/20282b500a43b0cf5c45f3309600770497b85d36).
Promotion reused both accepted files without rebuilding or redeploying.

| Artifact | Verified identity |
| --- | --- |
| ZIP | `player-storage-v0.43.0-rc.2.zip` (25,267,691 bytes) |
| SHA-256 | `93f099dda73265e8b42f7c88372fae3de3fa2cfa8c7cf9c68a2e3e3a467939c3` |
| Pair manifest SHA-256 | `5d4502abd2feec790bdc5c1672367910ccd12620267b94689a6b33523778b806` |

The independently downloaded stable ZIP and checksum matched rc.2 byte
for byte. All 29 entries passed path, mode and content checks against
the manifest, source and verified build outputs. The embedded manifest
retains the candidate tag and its pre-deployment status. GitHub reported
release immutability disabled. Verify the digest against the signed tag.

## Production acceptance

The R3 upgrade from [0.42.0](round-scoring-0.42.0.md) used schema 3.
The map changed after preflight, so the first window closed before
any upgrade claim or service stop. A fresh check confirmed an empty
server on Inferno.
The single upgrade updated the plugin, dictionary, receipt, Adaptive
Rounds checksum table, backup baseline and activation marker. The
nVault module, storage contract 1, loader, configuration and both guards
stayed unchanged.

Independent restores of two distinct encrypted snapshots matched the
SHA-256 of their respective closed archives. Both native readers agreed
on player values and timestamps before and after the transition.
Both starts on Dust2 passed. The coordinator and relay accepted the
upgrade. No rollback was needed.

Independent checks verified 32 baseline paths, all eight Adaptive Rounds
entries, the player lookup, 11 live settings and the server signals for
the single-line HUD, `/profile` and `/rules`. The event agent stayed
running. No pending operation or AMXX error remained. A2S and the
public site agreed on 32 free slots and zero bots. Client visuals and
two-person gameplay were outside production acceptance.

The earlier disabled Solo Practice candidate remains bound to its
reviewed player source and 0.42.0 dictionary. It cannot be installed
on this pair. A future practice release needs a new compatible build
and its own checks.
