# Two-Player Gameplay Pilot

PLAY-0.1 was rehearsed on [the December 28 baseline](https://github.com/tov-vl/gold-src-ops/tree/e96a93632431f980ac4d9b784e70e3f1151cc5c0)
with Team Spawns 0.1.1. Use the [current preflight](#freeze-immediately-before-playing)
for the session.
This is a ready-to-use protocol, not a completed player acceptance record.
Use the [result template](templates/gameplay-pilot-result.md) for one session.
Share the [Russian participant brief](gameplay-pilot-participants-ru.md) with
actors A/B when arranging the session. It adds no automation or completed cases.

## Outcome And Boundary

Run one controlled 30-45 minute session with two consenting human participants
and independent Steam accounts. Confirm that the existing fast-reentry mode is
understandable and usable, record failures and select at most one follow-up.
Two people cannot establish busy-server balance, demand, retention or an SLO.

Use the existing game server, accepted addons and managed profile. No addon
release, bot, account sharing, Steam offline workaround, server restart,
administrative map change, CVAR change, vault edit, backup, queue mutation or
telemetry replay is part of this pilot. The accepted client lab remains a
visual regression tool; two clients on the same Steam account are not the two
participants. Preparation does not launch either client or book a session.

The [roadmap](roadmap.md#gameplay-pilot-and-follow-up),
[rules contract](v2.93-gameplay-rules.md),
[respawn guide](v2.99-respawn-rules.md),
[profile contract](v2.100-profile-loadout.md) and
[map menu](../samples/amxmodx-map-menu/README.md) define the baseline.
Automated [multiplayer](automated-multiplayer-acceptance.md),
[objectives](round-objectives-engine-acceptance.md) and
[telemetry isolation](telemetry-server-isolation-acceptance.md) remain technical
evidence, separate from the observations recorded here.

## Freeze Immediately Before Playing

Run the [server preflight](../tools/release/check-gameplay-pilot.py) immediately
before connecting the two clients. Use a new private JSON path such as
`preflight-20261228T120000Z.json`. Keep exact host
endpoints, Steam IDs, installation paths and unsanitized screenshots in that
private record. Public results use actors A/B and sanitized references.

```powershell
python -B ./tools/release/check-gameplay-pilot.py --profile $Profile --profile-sha256 $ProfileSha --execute --output $Report --prepare-record
```

Use a reviewed private JSON profile and its independently retained SHA-256.
The profile has `schema` equal to `1`, the existing [game acceptance profile](release-acceptance.md#game-and-control-plane-boundary)
in `acceptance`, the pinned `sshConfigSha256`, `mapAddon` with `version`,
`manifestSha256` and the four `payload` hashes (`plugin`, `config`, `loader`,
`dictionary`), and `engine` with `protocol`, `rehlds` and `build`. Freeze
those values from accepted install evidence. To validate both local files
offline, supply just `--profile` and `--profile-sha256`.

With `--prepare-record`, the same invocation saves the JSON, checks it
against the current profile and creates a sibling Markdown worksheet
only for a complete `ready` result aged 0-30 seconds. The command refuses
existing files, future timestamps and `--first-spawn` mode. Check for exit
code 0 and `recordCreated=true`. Keep the JSON alongside the worksheet.
The worksheet includes the exact preflight header. Fill in the participant
and client fields. All 17 scenarios start as `Not tested` and need evidence
or a reason. Without this option the JSON-only workflow still applies.

The command checks protected receipts and installed hashes, then uses the
existing control-plane RCON path with fixed read-only status, version and CVAR
queries. Both A2S_INFO samples must show the same allowed map, 32 slots,
zero players and zero bots. The accepted backup baseline must pin the
Team Spawns 0.1.1 plugin and loader. Both installed files must match
the pins in both samples. Use the [accepted Team Spawns upgrade](../samples/amxmodx-team-spawns/README.md#upgrade-an-existing-32-slot-server)
with [Player Storage 0.45.0](player-solo-hints-0.45.0.md#production-acceptance).
Refresh the private profile from the accepted 0.45.0 evidence. The player
upgrade changed the backup baseline and Adaptive Rounds checksum table.
Keep host digests private.
Finish this check before the players join.

The check reads at most 2,000 journal entries from the current service
invocation. It requires one Team Spawns marker after the last ReGameDLL
configuration start. All five maps require exact counts. Dust2 must report
`TEAM_SPAWNS map=de_dust2 original=20 per_team=20 added=0`. The previous
`skipped` signal is drift. Missing or ambiguous markers leave the check
unavailable, even when Operator retained the map change response. Check
the current map load before proceeding. Keep raw logs private. The profile, service
invocation and map must agree throughout the sample. The returned `ready`,
`drift` or `unavailable` result identifies the observed differences and missing
fields. Drift or unavailable evidence returns a nonzero exit status. The
engine's [`mp_timeleft`](https://github.com/rehlds/ReGameDLL_CS/blob/master/README.md)
is recorded at the time of the server sample. An unavailable collection also
returns a bounded reason for the failed stage, such as an SSH timeout or an
invalid response.

Record UTC start/end, server/profile identifier, current map and `/timeleft`,
installed weapon/map-addon versions and receipt/payload hashes, engine version,
effective gameplay values and both clients' renderer/language. Confirm that
these match the accepted target. A mismatch is a preflight blocker to inspect,
not permission to install or adjust anything during the pilot.

Expected reference values come from the accepted
[managed loadout profile](../ops/gameserver/fast-reentry-loadout-v1.cfg):

| Setting | Reference | Interpretation |
| --- | --- | --- |
| `mp_forcerespawn` | `1` | Configured automatic-respawn delay; observe death animation and engine scheduling separately |
| `mp_respawn_immunitytime` | `2` | Configured spawn protection duration |
| `mp_respawn_immunity_force_unset` | `2` | Primary/secondary attack removes protection; movement alone does not |
| `mp_freezetime` | `5` | Empty-server reference. [Adaptive Rounds](adaptive-rounds-0.1.0.md#what-players-should-see) uses a 2 s freeze after a scored win with 2-4 players across both teams on bomb maps. |
| `mp_friendlyfire` | `0` | Teammate shots do not cause ordinary friendly-fire damage |
| `mp_roundtime` / `mp_c4timer` | `2.5` minutes / `35` seconds | Normal engine-owned round and bomb timers |
| `mp_timelimit` | `25` minutes | A natural map change may occur during a longer pilot |
| `mp_autoteambalance` / `mp_limitteams` | `1` / `2` | Engine owns team admission and balancing |

Also capture actual addon enablement, healing amount, ammo-refill state and
read/write availability for saved preferences/stats. The source defaults
healing to 15 HP, caps health at 100 and refills owned loadout reserves; live
status must confirm the effective values. `/rules` must agree with those
values. Never overwrite a live setting to fit this table.

The exact map set remains `de_dust2`, `de_inferno`, `de_nuke`, `de_train`,
`cs_office`. Use an available `de_*` map for bomb cases. If a suitable map is
unavailable through the existing cycle/native vote, record those cases as
`Not tested`. Do not change mapcycle or introduce a test map. Check remaining
map time, do objective cases early and record any natural map transition.

### Server Preflight Evidence On 2026-11-22

The read-only sample completed at 16:48 UTC with `ready` and 77 matched
checks. It verified the accepted weapon addon 0.40.0, map addon 0.2.0,
their installed hashes, the nVault storage contract and the live gameplay
settings. The game service invocation and map stayed consistent across the
sample. Both A2S snapshots showed `de_inferno`, zero players and zero bots.
The observed map time remaining was `07:55`.

An initial attempt ended at the first SSH collection before A2S evidence or
any RCON request. The completed sample followed a transport check. The
fixture suite passed 28 acceptance tests and eight transport tests, including
drift, incomplete replies and a map change between snapshots. Player
scenarios remain pending until the two participants are available.

### Server Preflight Evidence On 2026-12-15

The read-only sample at 13:34 UTC returned `ready` with 87 matching checks.
Both samples showed `de_train`, 32 slots, zero players and zero bots.
Team Spawns matched its two file pins and reported 12 original starts
per team, 21 final starts per team and 18 additions in total. The check
confirmed player storage 0.42.0 and map menu 0.2.0. Time left was
`07:44`. Repeat the preflight immediately before the human pilot.

### Server Preflight Evidence On 2026-12-26

At 19:33 and 19:37 UTC, two read-only runs returned `ready` with all
87 checks matching in each run for Player Storage 0.43.0 and Map Menu
0.2.0. Both A2S samples in each run showed `cs_office`, 32 slots, no
players and no bots. The map and service invocation stayed stable during
each check. Time left decreased from `20:32` to `16:38`.

The report verifier rejected three earlier incomplete results. The
successful checks used terminal sessions for the relay and runtime
query with the same profile, host keys and acceptance criteria.
Repeat the full check just before the players join.

### Server Preflight Evidence On 2026-12-28

The [Team Spawns 0.1.1](team-spawns-0.1.1.md) upgrade changed the
accepted backup baseline. At 10:35 and 10:38 UTC, both reads passed
87 checks each. The server changed naturally from Inferno (21 starts
per team) to Nuke (24). Both samples within each read confirmed
32 empty slots, zero bots and the current map activation. Player
Storage 0.43.0 and Map Menu 0.2.0 matched throughout.

PLAY-0.1 replayed both saved observations offline at their recorded
times. Both produced blank worksheets and matched the original header.
The old profile, expired receipts and attempts to reuse a worksheet
were refused. Run a fresh check for the actual session.

## Session Order

| Elapsed time | Work |
| --- | --- |
| 0-5 minutes | Freeze baseline, connect A/B, choose opposite teams, capture initial saved/map stats and loadout |
| 5-11 minutes | Choose the next loadout, observe an ordinary win on each side and check rewards before the round reset |
| 11-21 minutes | On a bomb map prioritize the live C4 protection trials, natural explosion, separate defuse and timeout |
| 21-28 minutes | Repeat with exchanged roles where possible, then try the conditional exclusions and team behavior |
| 28-35 minutes | Reconnect, saved state and RU/EN guidance |
| 35-40 minutes | Native map menu/vote, time-left and any actual transition |
| 40-45 minutes | Stop testing, compare observations, prioritize one follow-up |

Check `/timeleft` at entry. Move the bomb block forward on a short map
or use the time for non-bomb cases on Office. Keep the configured timers.
At minute 45 stop and
mark unfinished cases `Not tested`. If a round/map transition interrupts a
case, record its boundary and restart only that player scenario if time remains;
do not use an administrative restart or erase prior results.

## Player Checks

For each row record actual actions, observed result, actors, map/round and a
sanitized evidence reference. A result based only on an earlier automated test
stays `Not tested` in this pilot. Repeat P03-P06 with actors exchanged when
possible and retain both observations.

For P01, A joins first. If the solo hint appears, note how A interprets it.
Record where A finds the invitation and whether A can share the localized
play link unaided. B tries to join independently. Note whether B reached
the guide, attempted to join and gained control. Record the first obstacle
before offering help and describe any assistance given.

### A two-player route for P04-P06

1. Use an ordinary round for P06. The future attacker fires safely and
   reloads **before** the comparison so the reserve actually drops. Take
   a nonlethal hit after protection expires. Record HP below 100, the gun,
   magazine and reserve on both sides of the kill, before the next spawn.
   A short private clip helps with the 0.8 s end delay. With MP5 expect
   up to +15 HP, at most 100 HP, a reserve of 120 and the normal cost of
   firing. An intervening reload or new loadout makes this sample unusable.
2. On a bomb map agree on the T start area. CT waits with sight of several
   starts. T plants normally, returns toward CT and dies to CT while the
   bomb is active. Only use a fresh T spawn **before** a verdict. Losing
   the last CT ends this attempt. To exchange actors, exchange teams in
   another round if the server allows it.
3. For P04, T stands, then steps without attacking. CT tests a controlled
   body hit before and after the two-second window. For P05, use two
   more fresh spawns. T fires away from CT on one and toggles the USP
   silencer or Glock burst mode on the other. Confirm each action and
   CT damage before two seconds elapse. Record times from the spawn.
4. Budget one planted round per trial. On Dust2 the lab T returned
   from B through the upper tunnel in about 19 s with a knife. Only
   1.8 s remained after trying all three in one round with a reload.
   Do not rely on a clear sightline,
   a round-start freeze, a character visible after the verdict or a miss.
   On Office defer P04-P05 to a bomb map. If the required setup never
   occurs, record the reason and leave the affected case `Not tested`.
   Preserve any observed failures. See the [GAME-19 limits](gameplay-product-review-ru.md#game-19).

### Results to collect

| ID | Actions and preconditions | Expected result / observation |
| --- | --- | --- |
| P01 | A/B join normally with separate accounts; capture initial `/profile`, `/ranks` and `/rules` | Both can play; views are private/readable and initial values are recorded |
| P02 | While alive, choose a different primary/pistol in `/guns`; inspect `/profile`, then die and respawn normally | Selection describes the next spawn, does not immediately replace the alive inventory and is applied on the next spawn; other actor is unchanged |
| P03 | A kills enemy B. Observe the win message, camera, next spawn and first controllable frame of the next live round. Repeat with roles exchanged | Automatic return works. Record at least three timings if time permits. Distinguish a round-deciding kill from a combat respawn. Record time to first contact separately |
| P04 | Immediately after a spawn, the protected actor stands/moves without attacking while the enemy attempts controlled damage; repeat after protection expires | Damage is blocked during protection and works afterward; movement alone does not cancel mode-2 protection; visuals alone do not prove immunity |
| P05 | On separate fresh spawns, use primary and secondary attack while protection is active; enemy then attempts damage | Each supported attack removes protection early; record weapon/action and observed damage; inability to arrange the timing is `Not tested` |
| P06 | An alive human attacker below 100 HP, with a depleted owned reserve, kills the enemy after protection expires; record HP, active weapon, clip and reserve | Enabled healing adds the effective eligible amount up to 100; enabled reserves top up to their loadout limits. A disabled reward leaves its value unchanged. No automatic clip reload or active-weapon replacement; account for the killing shot's normal clip consumption |
| P07 | Capture actor A's counters/HP/reserves; A uses ordinary client suicide once and respawns | No enemy-kill reward, kill increment or streak promotion for suicide; the victim death/life reset is separate from new-spawn equipment |
| P08 | If normal team admission permits, join the same team and attempt controlled teammate damage; then return to opposing teams | With friendly fire disabled, teammate shots cause no ordinary damage/reward. If admission/balancing prevents the setup, record `Not tested`; do not change team CVARs |
| P09 | If naturally reachable, one actor takes a world/environment death while the other observes | No enemy reward for the other actor; life/streak reset is observed. Do not enable cheats or add hazards to manufacture it |
| P10 | T plants C4 through normal player input; CT deliberately lets it explode | Native explosion ends the round; record visible outcome, next-round transition and usable loadout/protection afterward |
| P11 | On another ordinary round, T plants and CT defuses through normal input | Native defuse ends the round; record outcome and next-round continuity |
| P12 | On a bomb map, keep both teams alive without planting until normal round time expires | Engine produces its natural timeout verdict and next round; record actual result, not a fixture command or a forced end |
| P13 | Inspect map/session and saved counters after eligible enemy kills/deaths; open `/ranks` | Each panel matches its stated scope; saved progression and rank are consistent with actual eligible events. Rank promotion is only tested if a threshold is naturally crossed |
| P14 | Record saved state and selected loadout/language, disconnect one actor normally, reconnect the same account and inspect again | Previously confirmed saved fields are restored; preserve the distinction from connection/map-local counters. If storage says session-only/unavailable, do not claim persistence passed |
| P15 | A uses RU, B uses EN; read `/rules` and `/profile`, close normally and regain movement/input; try an alternate alias after the shared cooldown | Guidance is understandable, next-spawn/saved wording is correct and opening/closing one actor's panel does not alter the other's language, inventory or control |
| P16 | Open `/maps`, inspect the exact five entries/current-map exclusion, request another allowed map and query `/timeleft` | Menu delegates to native voting and time-left. Record the engine's admission/quorum/cooldown response; a submitted request is not proof of an accepted vote |
| P17 | If the native vote is admitted and reaches quorum, observe the actual map change and both clients afterward | Correct map loads, clients can rejoin/play and confirmed saved state remains consistent. Record the exact transition; valid engine refusal leaves this case `Not tested` |

Read-only operator telemetry is optional supporting evidence for P10-P12.
Record its event window and coverage separately; do not infer exact player
behavior, complete source data or successful ingestion just from a panel.
Do not replay events or edit counters to align the evidence.

## Stop, Classify And Select One Follow-up

Stop controlled scenarios if an unrelated player joins, either participant
withdraws, the account becomes busy elsewhere, a client/server crashes, state
is lost, or an unexpected authorization/configuration issue appears. Preserve
observations and let ordinary server operation continue. Kicking others,
restarting services and repairing durable state need their own reviewed action.

Use `Passed`, `Failed` or `Not tested` per row. A failed expected behavior is
not reclassified as untested. A blocked setup, insufficient time or unavailable
precondition is untested with its reason. Do not replace a failed attempt with
a later successful repeat; record both and explain the discrepancy.

Use the [offline report check](../tools/release/check-gameplay-pilot-report.py)
with the original preflight JSON and the filled Markdown record. The
generated worksheet already includes `## Server Preflight`. Only paste
`pilotHeader` manually when using the JSON-only path. Enter the UTC start,
end and elapsed minutes on the template line separated by ` / `. Use a whole number
or up to six decimal places for minutes. Round the difference between the UTC
timestamps to the stated precision, rounding halfway values up.

Enter distinct A and B pseudonyms separated by ` / `, record their consent and
readiness, and set `Independent Steam accounts confirmed` to `Yes` once both
accounts are confirmed. Apply these fields to complete and partial reports.
Account IDs and supporting evidence stay in the private session record.

```powershell
python -B ./tools/release/check-gameplay-pilot-report.py --preflight $PreflightJson --report $PilotMarkdown
```

The JSON result summarizes the record's completeness, timing and preflight
match. The participant checks use the declarations recorded in the report.
Complete the owner review of the underlying observations before accepting a
human session.

The core pilot requires P01-P06, P10-P16. P07-P09 and P17 are explicit
conditional cases; their missing evidence limits exclusions/map-transition
claims even if the core passes. Report `Core passed with limits`, `Partial`
or `Failed`, and list every failed/untested case. No session is already passed
by this preparation, and conditional cases do not silently become accepted.

Choose one follow-up using: correctness/state-loss or exploit impact first,
then repeated inability to resume combat or understand a rule, then observed
map/spawn friction. Record frequency, affected actors, evidence confidence,
player impact, smallest change, its acceptance criterion and rollback.
Measure time to the next encounter and repeated spawn kills as observations,
not universal numeric targets. Two people do not establish balance.

Prefer one reproducible issue supported by both actors or repeated evidence.
If no concrete issue is found, record `No change selected`; do not manufacture
a plugin or map change. A proposed map adjustment must preserve the five-map
contract. An external plugin requires its own source/license, compatibility,
hook/assets and rollback review. Publication of results uses a sanitized summary;
private identity mappings and raw evidence stay outside Git.
