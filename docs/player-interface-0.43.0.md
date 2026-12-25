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

## Pending release

The signed [rc.1](https://github.com/tov-vl/gold-src-ops/releases/tag/player-storage-v0.43.0-rc.1)
from [PR #686](https://github.com/tov-vl/gold-src-ops/pull/686) passed
[main CI](https://github.com/tov-vl/gold-src-ops/actions/runs/51767084426).
Independent download verified all 29 entries and ZIP SHA-256
`274a539dbe0c30d826a37bd672bfd5bba2fdd966adc5b6dd4c48f0655b2a4581`.
Do not deploy it. The stock Adaptive Rounds startup check still pins
the previous weapon plugin. An isolated checksum check reproduced
the refusal. The host remained on 0.42.0.

Prepare `player-storage-v0.43.0-rc.2` from the next reviewed main
using the [paired installer](paired-player-storage-installer.md).
The R3 transition replaces the plugin and dictionary together.
Keep the nVault module, native proof, configuration, loader, installed
guards and storage contract 1. No API, Web or database change is needed.

The earlier disabled Solo Practice candidate remains bound to its
reviewed player source and 0.42.0 dictionary. It cannot be installed
on this pair. A future practice release needs a new compatible build
and its own checks.

Before installation, verify the published candidate and the actual
empty host, including the active Adaptive Rounds and team spawn files,
receipt, guards and backup baseline. Require an independent recovery
of the pre-change backup. Verify both starts, effective rules and player
data. On failure restore the previous plugin, dictionary, receipt,
marker, Adaptive Rounds checksum table and baseline while retaining
live player progress. Promote the same accepted bytes as
`player-storage-v0.43.0` only after host acceptance.
