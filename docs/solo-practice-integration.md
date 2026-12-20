# BOT-21 to BOT-23 - Solo practice integration

**Status, 2026-12-17.** The [private host](../tools/research/solo-practice/README.md#stop-and-resume-on-one-map)
can stop practice mid-map and restore ordinary play without reinstalling
the addon. [BOT-22](solo-practice-lab.md#bot-22---same-map-stop)
covered the research module. [BOT-23](solo-practice-lab.md#bot-23---addon-and-telemetry)
covered the private addon pair with an isolated event queue. Keep the public
five-map profile bot-free and the [two-player pilot](gameplay-pilot.md)
independent.

## Why stopping needs its own path

On [the accepted tree](https://github.com/tov-vl/gold-src-ops/commit/c032d7f407c160aa6111ada031a0db626f449959)
temporary RU/EN probes exercised the unchanged
[controller](../tools/research/solo-practice/controller/practice-controller.inc)
with simulated connections, bot quota and time. The existing
[host fixture](../tools/research/solo-practice/tests/host-test.sma)
also ran on the empty engine with the 0.42.0 storage module. No live bot
or client took part in these probes.

| Attempt | Observed result |
| --- | --- |
| Make `PracticeReady` false after admission | The zone stayed open. The function only gates admission. |
| Set quota to zero while the bot slot is occupied | The pair remained active until departure. Scoring resumed after the ordinary restart. |
| Deny the session while a pair restart is scheduled | The owned deadline survived the first removal tick. |
| Deny the session after the idle timer fires | The pending idle line still reached the original session in both languages. |
| Call `PracticeEndMap()` | Map shutdown kept scoring blocked. The host also removed normal HUD and welcome tasks. |

## BOT-22 - Prove a same-map stop

The private host on Train and Dust2 retains the loopback and LAN checks.
The switch `goldsrcops_practice_enabled` and read-only status command
`goldsrcops_practice_status` use the server console. No client command
or new remote access is required.

- Start each map off. Only an explicit `1` on a ready private profile can
  start a fresh three-second wait. Invalid values request a stop.
  Require one eligible player on the same connection and team, welcome
  completed and no open selection menu.
  Refuse an existing bot, nonzero quota, pending verdict or native restart.
  Preserve the 24 s drill limit and the denied-session rule.
- On `0`, reject new starts immediately. Check the stop before opening
  a zone, running the next scene frame or sending feedback. Waiting for
  the next 100 ms roster tick could miss a restart hook. Keep the host
  running through cleanup. Repeated stops must be harmless. Reject `1`
  during cleanup and require a fresh enable after `off`.
- Report requested state, actual phase, reason, quota, bot count,
  outstanding owned restart and score gate. Expose no player identifiers.
  Distinguish `off`, `waiting`, `active`, `draining` and `blocked`.

| Stop point | Required behavior |
| --- | --- |
| Idle or waiting for the first player | Clear the candidate and wait clock. Leave the round, HUD, menus and unrelated timers alone. |
| Bot requested, scheduled or active | Prevent a late zone open, cancel only a still-owned pair restart, stop scene input and hints, remove the walls and request zero quota once. Check for late arrivals. Never kick by slot. |
| Bot leaving, team menu or restart in progress | Finish the existing handoff once. Preserve player choice, connection and native countdown. Keep scoring blocked until the bot has left and the ordinary round has started. |
| Intermission, level change or unload | Map shutdown wins. Use the existing terminal path, with no same-map restart or pending message. |

For an undelivered result, `map_end` takes priority over `disabled`,
which takes priority over `idle`. The first two are silent. Never
repeat a delivered result. An uninterrupted wait still reports inactivity
once after at least 9 s with at most 8 units of travel, in the original
participant's language.

For a drill that started, confirm `off` only after quota and bot count
are zero, scene resources and owned timers are gone, and `PracticeFresh`
confirms ordinary scoring is available. Verify the [round adapter](../tools/research/solo-practice/controller/practice-round.inc)
restored menu and vote settings, objective rules, bot side and the
correct round count. Restore personal state only for the same connection.

Report `blocked` if the bot or scene is still present 5 s after release
or a restart is 5 s overdue. Keep observing cleanup.
These are diagnostic thresholds. A player choosing a team has
no deadline. Never force a choice or resume scoring on timeout.

**Exit test.** Run the [engine fixtures](../tools/research/solo-practice/README.md#run-the-regression-suite)
with every row above, including both teams, a reused slot, a guest
choosing a side, a late third arrival, a replaced engine deadline,
repeated off/on and RU/EN timeout races. Repeat with YaPB on a disposable
server. Show one clean round on the same map with the bot gone, normal
HUD, welcome, `/guns`, `/maps` and voting available. Verify one ordinary
scoring event and a fresh opt-in after cleanup. Keep the fixtures and
the real-bot results distinct.

## BOT-23 - Integrate with the addon in isolation

The [local procedure](../tools/research/solo-practice/README.md#run-the-addon-and-producer-together)
checks the following contract. Define `GOLDSRCOPS_PRIVATE_PRACTICE`
only for the private pair. The producer imports the zero-argument
`goldsrcops_practice_gate_v1` native from player storage. A nonzero
result blocks the current verdict before deduplication or publication.
The addon checks for the running producer, its enabled switch and the
`goldsrcops_practice_events_v1` library before admitting a drill.
It keeps scoring closed during a synchronous recount and any resulting
native countdown. An ordinary build has no dependency on either symbol.

- In a disposable build, include the controller directly. Keep the
  [player addon](../samples/amxmodx-weapon-selection/goldsrcops_weapon_selection.sma)
  as the only owner of storage and `DeathMsg`. Use a direct check in
  `OnMapStatsDeath` before `RecordMapDeath`, preserving HUD cleanup.
  `RecordMapDeath` clears streaks before filtering bot encounters.
  Keep the [lab wrapper](../tools/research/solo-practice/controller/practice-host.inc)
  out of the shipped plugin list. Bring over only the scene callbacks
  and assets required for play. Exclude fixture commands and test clients.
  A missing practice asset should disable the drill and leave storage,
  the ordinary HUD and menus operational.
- Compare default-off behavior with [0.42.0](round-scoring-0.42.0.md)
  on all five maps without YaPB. With it present, allow one labeled
  opponent only on Train and Dust2. Verify a missing graph, dictionary
  or partial layout cannot leave a bot, objective, vote or changed rule.
  Test late objective outcomes and native voting with simulated players.
  Preserve team choice and session identity.
  Compare nonzero scores, streaks, rewards, leaderboard and both vaults
  before and after the drill. Preserve explicit preference changes.
- Run the [producer](../samples/amxmodx-game-event-producer/goldsrcops_game_events.sma)
  against a disposable spool. Expose a read-only practice flag to it
  through an AMXX native. Require a compatible producer before admission.
  Set the flag before requesting the bot. Suppress event publication
  through departure and restoration until a confirmed clean round. Test
  both orders of the restart hooks. A late verdict can arrive [after bot exit](solo-practice-lab.md#handoff-and-integrity).
  Require zero practice records and exactly one `round.ended` for the
  next observable ordinary verdict. Preserve the existing event schema
  and keep the producer enabled throughout this test.

## Before any public trial

1. **BOT-24 to BOT-36.** [Private client evidence](solo-practice-lab.md#bot-24-to-bot-36)
   covers contact, input and return to ordinary play. Keep bots and lab
   sessions out of PLAY-1.
2. **BOT-37.** Local checks cover both A2S formats, the
   [public response](../src/GoldSrcOps.Contracts/Monitoring/PublicServerJoinResponse.cs)
   and the RU/EN home and play pages. In `GET /api/public/server`,
   `players` counts occupied slots including bots. For a fresh observation
   with 2 occupied out of 32 and 1 bot, the API reports `humanPlayers = 1`,
   `bots = 1` and `freeSlots = 30`. Only a matching poll can supply the bot
   count. If the [GoldSrc packet](../src/GoldSrcOps.Infrastructure/A2S/GoldSrcServerQueryClient.cs)
   omits that byte, bots and humans stay unknown while free slots remain
   available. An explicit zero is valid. Stale, future, offline and
   inconsistent observations expose no counts. A failed page refresh
   clears the breakdown until the next successful update.
3. **BOT-38 and BOT-39.** Review licensing, pinned assets and a separate R3 deployment decision.
   The [paired installer](paired-player-storage-installer.md#refresh-the-accepted-pair-to-0420)
   checks the existing payload and guards. Cover the new assets and loader
   in the package, receipt and backup baseline. Rehearse switch-off first,
   then rollback of the complete file set with current player data intact.
   Verify the original startup and backup guards and the bot-free profile.
