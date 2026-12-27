# Client lab tooling

Repository-owned source for a bounded Windows Counter-Strike 1.6 acceptance
runner. The controller prepares an isolated local HLDS fixture and requests work
from a second laptop through a fixed SSH command handler. No cloud VM is needed.

See [the runbook](../../docs/client-lab.md) before preparing a local profile.
The example profile is synthetic and cannot be used as an installed activation.
Generated bundles, keys, machine configuration, game assets and raw evidence stay
outside tracked source. This directory does not provision Windows access.

Entry points:

| File | Purpose |
| --- | --- |
| `New-LabBundle.ps1` | Validate a private profile and render a fresh nine-file runner and controller bundle |
| `New-LabRun.ps1` | Prepare a fresh RU or EN fixture from hash-pinned local assets and matching activation |
| `New-GunsBaselines.ps1` | Bind eight reviewed native weapon-menu baseline frames for signed adoption |
| `Invoke-LabCampaign.ps1` | Prepare and manage a six-case matrix with Steam hold, one-attempt dispatch, same-ID reconciliation and separate review |
| `Invoke-LabLanRejoin.ps1` | Run or independently verify the two-launch EN LAN acceptance on the pinned 0.40.0 fixture |
| `verify_first_spawn.py` | Verify a retained two-frame first-spawn MOTD run and its server observation offline |
| `Test-FirstSpawnEvidence.ps1` | Verify the same evidence together with process-bound OpenGL from the pinned receipt |
| `Build-FixtureHelper.ps1` | Rebuild and hash-check the fixture-only helper with the pinned offline AMXX toolchain |
| `lab_fixture.py` | Explicit plan/start/relay/stop lifecycle, with no client dispatch |
| `New-ArchivePlan.ps1` | Select exact completed requests for signed queue maintenance without deleting evidence |
| `New-UpdaterRecovery.ps1` | Prepare a predecessor-bound local trust-engine migration for receipt-bound inbox retirement |
| `Test-ClientLab.ps1` | Offline policy, parser, native compilation and screenshot replay on Windows |
| `fixture_vgui_guard.sma` | Fixture-only join-menu suppression, synthetic leaderboard data and independent panel/movement markers |

Run policy checks from a fresh PowerShell 7 process on Windows:

```powershell
./tools/client-lab/Test-ClientLab.ps1 -OutputDirectory (Join-Path $env:TEMP ('client-lab-check-' + [guid]::NewGuid()))
python -B -m unittest discover -s tools/client-lab/tests -p test_*.py
```

Renderer identity is a separate [process-bound evidence gate](../../docs/v2.108-client-renderer-evidence.md).
`Test-LabRenderer.ps1` validates a fresh engine report into a new private receipt;
it never changes historical `rendererVerified=false` or visual review results.

The native harness targets .NET Framework 4.8 and C# 5 to preserve compatibility
with Windows PowerShell 5.1. Tests use mocked process/task/SSH operations,
synthetic pixels and a redacted screenshot replay. They never activate a desktop
window or send input. A matching
Windows Desktop runtime enables an additional PowerShell 7 compilation check;
its absence does not skip the mandatory target-runtime compilation.
Normal .NET dependency restore may use NuGet; no lab endpoint, Steam or Docker
runtime is contacted by the policy suite.

For the unified controller workflow and its explicit live gate, see
[campaign operations](../../docs/client-controller.md) and
[readiness](../../docs/client-controller-readiness.md).
The separate [weapon-menu scope](../../docs/client-guns-acceptance.md) defines
its two-case matrix, required baselines and nine retained frames per trial.
The [LAN rejoin scenario](../../docs/client-lab.md#two-launch-lan-rejoin) checks
round transition and a new LAN connection without F5 or F8.

## Offline first-spawn evidence

Keep the original `result.json`, `image-1.bin` and `image-2.bin` in the
private client evidence directory. Point to the fixture evidence directory
that contains `server-final.log` and `amxx-errors.json`. Supply the job ID and
the recorded SHA-256 values from the operator record independently of these files.

```powershell
python -B tools/client-lab/verify_first_spawn.py $evidenceDirectory --job-id $jobId --receipt-sha256 $receiptSha256 --fixture-evidence $fixtureEvidenceDirectory --server-log-sha256 $serverLogSha256 --amxx-errors-sha256 $amxxErrorsSha256
```

To require OpenGL as part of the same offline command, run the PowerShell
entry point with the same inputs.

```powershell
./tools/client-lab/Test-FirstSpawnEvidence.ps1 -EvidenceDirectory $evidenceDirectory -JobId $jobId -ReceiptSha256 $receiptSha256 -FixtureEvidenceDirectory $fixtureEvidenceDirectory -ServerLogSha256 $serverLogSha256 -AmxxErrorsSha256 $amxxErrorsSha256
```

The PowerShell entry point reuses the process-bound renderer review. It reports
OpenGL only when both the frame checker and renderer review read the same
receipt SHA-256. The result still requires visual review.

In this mode the checker reads the raw fixture log, verifies the order of the
five events and binds the player events to the same client. Its output includes
evidence hashes and the verification result. Player names, addresses and
authentication identifiers stay in the private logs.

For a previously collected projection, keep `server-observation.json` in the
client evidence directory and use its recorded digest.

```powershell
python -B tools/client-lab/verify_first_spawn.py $evidenceDirectory --job-id $jobId --receipt-sha256 $receiptSha256 --server-observation-sha256 $serverObservationSha256
```

The checker verifies the owned BMP frames, before/after MOTD markers and
the binding of the click to the first frame. Both forms verify the supplied
digests and the fixture's UTC connect, enter, MOTD, team and disconnect events
against the client run window. Both require zero observed `/guns` invocations
and AMXX error files. The exit code is nonzero if required evidence is missing
or differs.

The verified 0.40.0 isolated scenario used native auto-team assignment.
The recorded first spawn was visible under the MOTD. One click closed the MOTD
and exposed the automatic weapon menu.

## First spawn with manual team selection

For `mp_auto_join_team=0` and `humans_join_team=any`, use `New-LabBundle.ps1`
with `-FirstSpawnPlanPath` and the eight reviewed `-GunsBaselinePath` entries.
The private JSON plan has `schema` 1, one fresh `id`, a UTC `expiresUtc` within
45 minutes, the exact IPv4 `address`, `port` and A2S `name`. The builder binds
32 slots to the public endpoint on port 27015 and four slots to the LAN
controller on port 27025. It rejects a supplied `maxPlayers` field. Generate
a fresh plan and bundle whenever the exact server name changes, including
on rollback. Review and sign the generated runner with the existing
updater workflow. The plan is bound to the code bytes and expires independently
of the access lease. The usual owned desktop and renderer log checks apply.

For a public run, verify the approved server profile with the dedicated
read-only check immediately before dispatch.

```powershell
python -B tools/release/check-gameplay-pilot.py --profile $pilotProfile --profile-sha256 $pilotProfileSha256 --first-spawn --execute --output $preflightReport
& (Join-Path $bundle 'kit/Invoke-Panel.ps1') -Operation public-first-spawn -JobId $jobId -FirstSpawnPreflightPath $preflightReport
```

Proceed on `ready` with the reviewed endpoint and an empty server. The
controller checks freshness, the endpoint digest and capacity in the A2S
summary and both preflight samples. The worker independently requires the
capacity bound to the signed plan on every A2S check. It expects no bots,
zero players before launch and one during observation.
The fixed broker command is `public-first-spawn <id>`, with no
payload or target arguments. For the LAN fixture use the same operation
without the public report argument. The fixture must use the manual-join
profile and show the native admission menus.
Use the same ID to reconcile the result after transport interruption. The
scenario records first spawn, `/rules` and `/guns`, then observes the owned
window for at least 22 seconds. Review the three frame hashes and the separate
renderer evidence before accepting the result.

For `server_admission_failed`, use `diagnostics.publicObservation.serverAdmission`
in the terminal receipt. It records the failing A2S step and distinguishes
socket errors (including a timeout before the initial or challenge response),
invalid replies, identity or map mismatches, and unexpected occupancy. For
a parsed reply it includes only player, bot and capacity counts alongside the
bounded reason and step.

The startup program emits only the renderer marker and dump. It does not
schedule `jointeam` or `joinclass`. After the MOTD the runner selects the first
item of each verified admission menu once. A fresh frame containing evidence of
spawn locks both choices, including under a late overlay. The Windows policy
suite exercises this behavior with an inert window and a frame captured during
the late `CHOOSE A CLASS` failure.

## Fixture observer checks

To check the fixture's active-menu observer without a client, compile its test
binary and use the existing isolated server harness:

```powershell
./tools/client-lab/Build-FixtureHelper.ps1 -CacheDirectory <compiler-cache> -OutputPath <new-test.amxx> -MenuTest
./tools/client-lab/Build-FixtureHelper.ps1 -CacheDirectory <compiler-cache> -OutputPath <new-ammo-test.amxx> -AmmoTest
./tools/client-lab/Build-FixtureHelper.ps1 -CacheDirectory <compiler-cache> -OutputPath <new-continuity-test.amxx> -ContinuityTest
python -B tools/client-lab/tests/run_fixture_menu.py --compiled <new-test.amxx> --ammo-compiled <new-ammo-test.amxx> --continuity-compiled <new-continuity-test.amxx> --cache <engine-assets> --output <new-output>
```

The compiler cache is the pinned Windows AMXX/ReAPI toolchain. The engine asset
cache and both digest-pinned images must already exist; this test refuses missing
inputs instead of downloading them. It runs the actual Pawn observer with real
AMXX menu resources. Client state, network-message writes and diagnostic capture
are substituted in the menu test binary. The optional ammo test runs the included
observer with real inventory/ammo natives and carried weapon entities. Its fresh
synthetic player has a full inactive pistol, then an explicitly emptied magazine
as a negative control. No ammo or inventory change is allowed during either
observation. The optional continuity test exercises the server state machine
against synthetic identities, expired receipts and duplicate events. The
product plugin is not loaded by these observer tests. The disposable server has no
network or published ports;
no Steam login, game client, second laptop or native input is used. The test
binary does not match the helper pin and cannot be used by `New-LabRun.ps1`.

Helper 1.6.2 uses direct ReAPI clip/reserve getters for the strict post-respawn
check and its eight-field `FIXTURE_GUNS_LOADOUT` report. One separate fixed
`FIXTURE_GUNS_CACHE` line retains both AMXX return codes and cached ammo values.
Weapon-presence terms and required AK-47 30/90 and Desert Eagle 7/35 counts are
unchanged. The read-only observer never repairs state or retries. The isolated
harness covers every single-term mismatch, stale-cache independence, exact
ordered reports and dead/non-respawn refusal. The test switches are mutually
exclusive; their binaries cannot satisfy the ordinary helper pin.
## Isolated Map Cycle

The fixed `map-cycle` operation keeps one Steam client connected across a
natural timer transition from `de_inferno` to `de_dust2`. It shares the signed
updater, queue limits, process ownership and renderer checks of the other
autonomous commands. It takes only a job ID and uses the existing private relay
address. It sends map and time-left chat requests and never votes or changes
the map.

Build the observer with `Build-FixtureHelper.ps1 -MapCycleObserver`. Generate
the fixture with `New-LabRun.ps1 -Scenario map-cycle -Language en`, the current
guard binary, the accepted 0.40.0 weapon addon and nVault, and
`-MapMenuDirectory` pointing to the verified map-menu 0.2.0
`cstrike/addons/amxmodx` directory. Pass the built observer with
`-MapCycleObserverPath`. The fixture starts alone with the managed 25-minute
timer and validates the exact five-map cycle. The server admits the approved
Steam account once on each map. After the recorded destination load it accepts
a new entry event only for the same engine user ID and Steam account. The
private client bootstrap allows one team/class entry on each map. Weapon
selection runs only on the source map.

Start the prepared fixture and relay with `lab_fixture.py`. Dispatch once
using its `Invoke-Panel.ps1 -Operation map-cycle -JobId <guid>` when the fixture
has 230-340 seconds remaining. The controller checks a fresh clock sample
before drawing on the existing worker budget. Wait on the same ID and retrieve
its three frames through `-Operation image`. After the run, preserve the
receipt and stop only the fixture and relay owned by the run directory.

Review the maps and native time-left frames against the fixture's menu
key mask and clock. The observer records the first authorized spawn inventory
and controlled movement on the new map. Subtract the new map's
`destinationLoadedGameTime` from the movement event's `gameTime` to report
the measured interval. Both times use the same server map clock. Verify a
single Steam admission, verified OpenGL and cleanup, and compare the second
map's loadout with the selection made before the transition.
