# Autonomous client acceptance lab

The lab runs the real Steam Counter-Strike 1.6 client on a dedicated second
Windows laptop and a disposable HLDS fixture on the controller laptop. Its
reusable source lives in `tools/client-lab`. Local machine configuration,
licensed game files, credentials, generated packages and raw evidence stay in
owner-controlled storage outside Git, or in the ignored `artifacts/` directory.

```mermaid
flowchart LR
    C[Controller and private profile] -->|Fixed SSH commands| B[Restricted broker]
    B --> Q[Bounded request queue]
    Q --> W[Limited interactive worker]
    W --> G[Owned CS window]
    G -->|Restricted LAN relay| F[Disposable HLDS fixture]
    W --> E[Native frames and structured result]
    F --> M[Independent alias and movement markers]
    E --> R[Evidence review]
    M --> R
```

## Supported scope

- Protocol 2, runner revision 16, manual lease, Windows PowerShell 5.1 worker.
- Fixed client area 1920x1200. Fixture generation pins addon 0.39.0. The profile
  pixel baselines are refreshed from reviewed 0.39.0 RU/EN captures; other MOTD
  profiles retain their unchanged reviewed content. Different text, fonts,
  layout or dimensions require a new reviewed profile and real-client evidence.
- Autonomous `/rules`, `/ranks`, `/profile` and `/topall` interaction: capture, guarded OK, returned movement,
  reopening with the alternate alias, guarded final OK and returned movement.
  Five native frames are retained. A successful result remains
  `autonomous_captured_unreviewed` until evidence is assessed.
- Single-panel capture also supports `ranks`, `profile`, `topall`, `rules`,
  `primary` and `pistol`. This does not provide autonomous interaction coverage
  for the weapon-selection menus.
- The separate fixed weapons workflow adds four-frame `capture-guns` baseline
  setup and reviewed-profile-gated `auto-panel ... guns ...` interaction.
  See [the weapon-menu boundary](client-guns-acceptance.md); five main frames
  plus four checkpoints and independent inventory/respawn evidence are required.
- Gameplay input goes only to the owned game window. Focus denial,
  a locked desktop, a competing game, changed process identity, unexpected
  pixels or expired/revoked authorization stop the attempt. There is no global
  keyboard/mouse fallback and no automatic retry after uncertain dispatch.

This is project test infrastructure. It does not belong in the public monitoring
API or the production game addon. PvP behavior, real player activity, 24-hour
aggregation remain separate acceptance gates. New campaigns also require
[process-bound renderer evidence](v2.109-campaign-renderer-evidence.md) alongside
visual review; historical UI-only campaigns do not gain that claim retroactively.

The fixed `/profile` fixture uses a LAN identity with unavailable saved results
and zero connection/map counters. With addon 0.39.0 it also shows the default
next-spawn MP5 + USP and connection-only wording. Native saved-record variants
and other weapon pairs are outside this fixed visual profile; their product
behavior has separate engine coverage. `/topall` uses exactly three synthetic stored
rows (Lab Alpha, Lab Bravo and Lab Charlie), including distinct ranks, kills and
deaths; the connected client's saved place is unavailable. No identity is forged
and no real player data is imported. These profiles do not cover arbitrary live
statistics. See [panel scope and verification](client-panel-acceptance.md).
All six additional MOTD panel/language cases passed native interaction acceptance
with 30 reviewed frames by 2026-11-01. Their capture-only baselines are separate
from that interaction proof. The weapons workflow has its own adoption gates.

## Provisioning contract

The repository prepares bundles; it does not install SSH, create accounts,
firewall rules, keys or scheduled tasks. Before using a bundle, separately
review and provision the target against the following contract:

1. Pin the controller/client private IPv4 pair, uppercase host identity, interactive user
   SID/session and game/Steam paths in a private profile based on
   `tools/client-lab/examples/profile.example.json`.
2. Use the limited `gso-lab-link` transport account on port 2222 with pinned host
   key and one fixed command handler. Disable arbitrary shell, forwarding and
   user-supplied file/command paths. The broker exposes only its parsed protocol;
   the separate updater gateway exposes status and framed signed staging.
3. Protect `C:\ProgramData\GsoClientLab\code`, policy and the nine-file hash
   manifest against writes by the transport and interactive accounts. Grant only
   the reviewed queue/result access. Run `GsoClientLab-Worker` in the exact
   limited interactive user session through the hidden fixed launcher. Preserve
   the worker task invariant and finite watchdog. The legacy expiry task stays
   disabled for a manual lease; stopping the runner must still be possible.
   `policy.example.json` describes the game/transport scope, not OS ownership.
   Preserve locally recorded service ownership and account SID fields in the
   installed policy; never replace that policy with the example file.
4. If signed updates are enabled, protect
   `C:\ProgramData\GsoClientLabUpdater` and its trust/configuration/state with
   administrator-only writes. Pin the signing public key, target, lease,
   predecessor hashes and task invariant. Signing private material remains
   DPAPI-protected under the controller user and is never transferred.
5. Independently record `activation.json` after installation. The generator
   checks its consistency with the profile; that check alone does not establish
   that installation, ACLs or task principals are trustworthy.
6. Authorize UDP 27025 only between the selected two laptops. No host Docker
   port is published. Existing SSH/firewall approval does not authorize a new
   address, key, account or broader access.

The controller expects its existing pairing, SSH config, pinned `known_hosts`
and key in `%USERPROFILE%\.ssh\gso-client-lab`. A bundle contains none of these.
Keep Steam logged in and free of another game session, the target awake and
unlocked, and CS closed before a run. The worker can attempt supported activation
of its own window, but cannot guarantee activation under every desktop policy.

Before claiming a launch, the worker checks that its interactive session is
active and the default input desktop is available. The shell desktop window,
the configured `steam.exe` executable and a confirmed idle taskbar can admit a
launch. Taskbar admission requires the shell-owned taskbar itself in the
foreground, at least 30 seconds without input in the same session, and
no GUI menu, capture, move or resize, caret, or visible owned popup. Other or
unverified foreground windows leave the request untouched. Broker `status` also
reports the same check on idle worker cycles in `worker.desktopPreflight`.
Use its own `utc` and require a fresh `ready=true` before freeing queue capacity
or staging a request. `desktop_busy` means the foreground does not meet the
launch conditions.
`desktop_unavailable` means the default input desktop could not be confirmed,
including on a locked or secure desktop. `desktop_session_inactive`,
`desktop_foreground_unverified` and `worker_blocked` describe the other refusals.
`ownerCategory` reports a fixed label from the same foreground observation.
`shell_desktop`, `configured_steam` and `idle_taskbar` can be ready.
`explorer_taskbar`, `explorer_folder`, `explorer_desktop_surface`,
`explorer_desktop_host`, `explorer_process`,
`steam_web_helper`, `other_steam`, `windows_terminal` and `other_application`
describe busy windows. `unverified` and `not_observed` cover unavailable
observations. The sample contains no process identifiers, paths, arbitrary
process names or window titles.
For an active signed first-spawn plan, `worker.firstSpawnDesktopPreflight`
reports admission for that job ID. A Steam WebHelper foreground window must
be visible, top-level and idle for at least 120 seconds. The worker verifies
its process ancestry to the configured `steam.exe`, the interactive session
and user SID of every process, and the Valve signatures on the executables.
It rechecks the same window and input timestamp after verifying the processes.
An inaccessible signature, changed foreground or unknown ancestry defers the
launch. Other requests continue to use `worker.desktopPreflight`.
`worker.launchAdmission` reports the waiting request and its reason. The next
worker cycle rechecks it within the existing three-minute request lifetime.
Expiry or cancellation produces a terminal preflight result without launching
Steam or CS. These results can be archived through the existing signed flow.
The worker rechecks the desktop immediately before dispatch. A
change after the claim rejects that attempt and removes its temporary config.
Game input still requires the owned game window to be in the foreground.

On the fixed client-lab target, `Invoke-Panel.ps1 -Operation desktop-show -JobId <guid>`
asks the interactive worker to minimize the verified foreground window.
It reports whether Windows then gave focus to an allowed desktop or Steam
window. Use a new request ID and read the outcome with
`-Operation desktop-show-status -JobId <guid>`. The request expires after three
minutes and uses one separate slot outside the game queue. The worker checks
that there is no active game or incomplete game request, the desktop is
unlocked, and the foreground window belongs to the interactive user and has
had no input for two minutes. A changed window or input timestamp cancels
the operation. An already-ready desktop requires no action.

A durable claim precedes the window action. A `claimed` or
`desktop_show_uncertain` receipt keeps the slot reserved for operator
reconciliation. Read it with `desktop-show-status`. The broker admits a new
request only after a conclusive receipt, and the worker leaves the request
file in place. A final `ready` receipt means the
ordinary desktop admission check passed after the window action. The next
game launch still requires its own fresh admission.

When Windows already reports a minimized foreground window, the worker can
make one activation request for the visible main window of the configured,
Valve-signed Steam process. It rechecks the interactive user, session,
foreground and input timestamp before the request. Windows can deny
activation. The worker reports `ready` only after observing configured Steam
in the foreground.

`Invoke-Panel.ps1 -Operation desktop-show-steam -JobId <guid>` explicitly
requests Steam activation from the idle Windows shell, taskbar or Windows
Terminal. It accepts the same fixed request ID and receives its receipt
through `desktop-show-status`. The worker rechecks two minutes of idle input,
the interactive session and foreground ownership before requesting focus
for the verified Steam window. For Windows Terminal, the worker requests
Steam focus directly and records `activate_steam_from_terminal`. An active
menu, caret or input capture blocks the request. Windows can deny the
activation. A ready receipt requires observing the verified Steam window
in the foreground afterward.
If the Steam executable has no verified main window, this mode can target
one unambiguous Steam WebHelper main window. The worker verifies its Valve
signature, process ancestry, interactive session and owner. The separate
`desktopSteamPreflight` projection reports verified Steam focus. Ordinary
game launch admission continues to use its original gate.
The explicit mode can request one restore of the verified minimized window.
The worker still verifies foreground after Windows processes the request.

The idle worker publishes a separate read-only `desktopShowDiagnosis` field
in `status` while the game is closed. It gives the first failed foreground
check as a fixed code and reports the existing owner category. The projection
omits window handles, process IDs and input timestamps.

## Local preparation

Controller prerequisites: Windows, PowerShell 7, Python 3.12, Docker Desktop in
Linux-container mode and a locally retained fixture image/assets. No preparation
command downloads games or authenticates to Steam. The target uses its already
installed licensed client. `New-LabRun.ps1` and `run_fixture.py.in` record the
exact accepted image, addon, dictionary, SDK and server-library hashes.

The cache contains the hash-pinned AMXX 1.10 build 5481 base/cstrike archives.
The runtime directory contains the reviewed ReHLDS, ReGameDLL, Metamod and ReAPI
trees. The local Docker image contains `/opt/cs16/serverfiles-base`, Python and
the `steam` user. Retain these prerequisites privately; they are not redistributed
by this repository. Use `Build-FixtureHelper.ps1` with the retained AMXX/ReAPI
cache and a fresh output file. It pins the Windows compiler/DLL and uses `-d0 -E`,
then requires the exact helper hash in `New-LabRun.ps1`. It never downloads a
toolchain. This source-built helper differs from the historical debug binary;
fresh EN/RU real-game validation passed during the 2026-10-31 adoption recorded
in [the readiness record](client-lab-readiness.md).

The following variables refer to private, operator-selected local paths:

```powershell
$tool = Join-Path (Get-Location) 'tools/client-lab'
& "$tool/Build-FixtureHelper.ps1" -CacheDirectory $toolchainCache -OutputPath $fixtureHelper
& "$tool/New-LabBundle.ps1" -ProfilePath $privateProfile -OutputDirectory $bundle
& "$tool/New-LabRun.ps1" -BundleDirectory $bundle -ActivationPath $activation `
    -AddonDirectory $acceptedInputs -HelperBinaryPath $fixtureHelper `
    -Language en -OutputDirectory $run
python -B "$tool/lab_fixture.py" plan --run-directory $run
```

`$acceptedInputs` contains `goldsrcops.amxx` and `goldsrcops.txt` with the pinned
accepted hashes. Preparation creates fresh output only, without installing the
bundle, connecting to the laptop or starting Docker/Steam/the game. Review the
generated hashes against the installed predecessor before any target update.

## One bounded run

After validating the prerequisites and authorized LAN access:

```powershell
python -B "$tool/lab_fixture.py" start --run-directory $run --execute
# Read evidence/runtime.json; proceed only when status=ready and runtimeVerified=true.
python -B "$tool/lab_fixture.py" relay --run-directory $run --execute
# Read relay-lan.json; proceed only when status=ready and the exact LAN pair matches.
$job = [guid]::NewGuid().ToString('D')
& "$run/Invoke-Panel.ps1" -Operation status
& "$run/Invoke-Panel.ps1" -Operation auto-rules -JobId $job -Language en
& "$run/Collect-Autonomous.ps1" -JobId $job
# Stop the fixture in a finally block, including after any failure.
python -B "$tool/lab_fixture.py" stop --run-directory $run --execute
```

For one of the other fixed MOTD panels, use `-Operation auto-panel -Panel ranks`
(or `profile`/`topall`) with the same language/job parameters. The controller
checks the installed capability before dispatch. The fixed protocol rejects all
other panels, extra text and manual step acknowledgements for autonomous jobs.
Each panel/language pair needs its own fresh fixture, request and reviewed result.

Use a fresh run directory and job ID for the other language. Start/relay/dispatch
claims are retained permanently. A timeout is an uncertain attempt: query its
existing ID, collect any result and reconcile cleanup. Do not clear claims or
submit the same action under a fresh ID to bypass a failure. Fixture startup
failure may leave its recorded internal network/container; cleanup verifies
their exact IDs, names, image and labels before removal. An interrupted cleanup
requires inspection of the recorded resources before a further mutation.

The relay expires after 25 minutes and the fixture has a 40-minute process
bound. The worker watchdog and collector deadline are finite. These guards do
not replace explicit cleanup or establish that the remote process stopped when
the read channel is lost. Stop the fixture even if client collection fails;
confirm target cleanup independently through result/status before a new run.

## Evidence and acceptance

Use [the campaign controller](client-controller.md) for a persisted six-case
matrix, Steam hold and same-ID reconciliation over these existing primitives.
Its [offline readiness and pending live gate](client-controller-readiness.md)
are tracked separately from installation and real-client acceptance.

Review all five frames, their byte lengths/hashes, job identity/language and
ordered interaction result. Require `fixtureEvidenceComplete=true` in cleanup,
actual boolean `cleanupVerified` and
`configCleanupVerified`, confirmed final game-process absence, restored owned
configuration, fixture removal and stopped relay. Review the bounded final
server log for both rules aliases, cooldown and movement markers. The helper
observes both input buttons and actual movement distance; it does not simulate
movement or close the rules panel. Require zero fixture AMXX error files in
`evidence/amxx-errors.json`. Missing evidence remains an incomplete gate.

The collector intentionally writes `acceptancePassed=false`: complete transport
does not equal client acceptance. CI uses synthetic frames and mocked providers;
it cannot prove real rendered panel recognition, focus behavior, Steam readiness
or the new generated bundle's deployment. Retain raw evidence privately and put
only a sanitized result/identity summary in milestone documentation.

## Updates, queue maintenance and rollback

The runner updater accepts exactly nine filenames. Five may change through a
signed runner package. `Lab.Common.ps1`, `Expire.ps1`, `Uninstall.ps1` and
`Worker-Quiet.js` are pinned. Changes to pinned runner files require a reviewed
local administrator migration.

An enrolled client can separately update `Gateway.ps1` and
`Update.Engine.ps1` using [the engine release channel](client-updater-recovery.md#enroll-autonomous-engine-releases).
It uses the same restricted SSH connection with an independent signing key,
sequence, trial and rollback. Changes to the protected launcher, release core
or signing trust still require the local administrator path. The
[2026-12-09 pilot](client-updater-recovery.md#engine-release-target-acceptance-on-2026-12-09)
verified the complete remote delivery path and preserved the runner.

For routine updates use generated `Invoke-FramedUpdate.ps1 -Operation status`,
save the predecessor state privately, then use `New-UpdatePackage.ps1` with
`-SigningKeyDirectory`, `-CodeDirectory`, `-PredecessorState`, `-Revision` and a
fresh `-OutputPath`. Review the package identity before staging it once with
`Invoke-FramedUpdate.ps1 -Operation stage -Id ... -PackagePath ...`. Query the
same ID and independently verify installed hashes/task state. A signed package
expires after 24 hours. Signing and staging do not authorize a new permission.

The active queue allows eight requests and each archive generation holds
128 requests. Status lists exact
completed request IDs/hashes. `New-ArchivePlan.ps1 -InventoryPath ...
-ResultDirectory ... -Id ... -OutputPath ...` creates an advisory plan for at
most eight jobs. Pass it as `-ArchivePlan` when signing maintenance. The engine
rechecks identity, cleanup, terminal status, worker idleness and request hashes.
It moves requests only. Results, images, checkpoints, claims and acceptance
status stay in place. Check `requestArchive.entries` and `requestArchive.held`
in `status` before selecting jobs. If the active archive is full, use
[signed rotation](client-updater-recovery.md#rotate-a-full-generation)
first. Rotation alone does not remove any job from the active queue.
Keep the generation-aware Broker in subsequent signed bundles so held
results stay accessible through `result`, `image` and `checkpoint`.
The repository engine adds both interaction/autonomous unreviewed terminal
states and strict cleanup booleans. The adopted lab has exercised this support
with one completed autonomous request while preserving its result and image.
Other existing installations require local engine adoption before relying on it.

Partial update failures restore recorded code, hash manifest, sequence, requests
and worker budget. Uncertain rollback leaves the worker disabled and the claim
retained for local reconciliation. Never replace keys, relax pins or erase
evidence to force a retry. Use the recorded known-good predecessor only inside
the same reviewed target, policy and task boundary.

For an exhausted signed-package inbox, see [updater recovery](client-updater-recovery.md).
The reviewed engine can retire at most eight receipt-bound successful packages
per idle tick into protected retention while preserving used IDs and all evidence.
Older installations require the separately reviewed local administrator migration;
increasing gateway limits or resending a refused package is not a recovery.

## Two-launch LAN rejoin

The fixed EN scenario uses the signed 0.40.0 player-storage addon and its
matching Linux i386 nVault module. The first CS process opens `/guns`, checks
the selected loadout through a round transition with two bots, then closes
through the worker's normal cleanup. The fixture observes the disconnect,
removes its bots and verifies zero players and bots through A2S. Only then can
the controller queue the second normal CS launch on the same server. Menu
frames come from the owned game window. Engine callbacks supply the spawn and
round acknowledgements. The scenario uses neither F5 nor F8.

Prepare a fresh runner bundle with eight reviewed guns baselines. Install its
reviewed runner hashes through the existing signed update procedure once for
this version. Every run uses two fresh job IDs and requires two free queue
slots. Use the signed queue maintenance procedure above if space is needed.
Leave Steam available and the target desktop ready for both launches.

If renderer recoveries already preserved failed requests that still occupy
queue slots, pass their reviewed receipts in a private JSON array via
`-RetainedRendererReceiptsPath`. Use the archived recovery fields and add
`resultSha256` from each previously preserved `result.json`. The controller
matches the exact expired queue entries and verifies the downloaded reports
before allowing either launch. Keep these receipts outside Git.

```powershell
$tool = './tools/client-lab'
& "$tool/Build-FixtureHelper.ps1" -CacheDirectory $compilerCache -OutputPath $guard
& "$tool/Build-FixtureHelper.ps1" -CacheDirectory $compilerCache -OutputPath $observer -Continuity
& "$tool/New-LabRun.ps1" -BundleDirectory $bundle -ActivationPath $activation `
    -AddonDirectory $addon0400 -HelperBinaryPath $guard -ContinuityHelperPath $observer `
    -NVaultPath $nvault0400 -NavPath $dust2Nav -Scenario guns-rejoin -Language en -OutputDirectory $run
& "$tool/Invoke-LabLanRejoin.ps1" -RunDirectory $run -PythonPath $python -Execute
& "$tool/Invoke-LabLanRejoin.ps1" -RunDirectory $run -PythonPath $python -VerifyEvidence
```

The addon directory supplies `goldsrcops.amxx` and `goldsrcops.txt` from the
accepted release. `$dust2Nav` is the matching local `de_dust2.nav`; the harness
checks its hash before starting Docker. Use fresh private paths for `$guard`,
`$observer` and `$run`. Running the controller without `-Execute` shows the
prepared job identities without starting anything.

Success requires two distinct owned processes in the same Windows session,
verified OpenGL for each, matching downloaded frames, and the ordered server
records of round transition, disconnect, new connection and spawn. The
`REJOIN-ACCEPTANCE.json` receipt records that a LAN identity starts with MP5 and
USP after rejoin. Steam-identity persistence is a separate acceptance case.
Each new launch has a single dispatch claim. On interrupted execution, reconcile
those IDs and the fixture status from the retained run directory.

## Steam post-authorization inventory observation

Use the fixed second-launch operation **guns-observe** on the isolated Steam
fixture with the 0.40.0 weapon addon. Keep the first launch on the same map
and server. After selecting the initial loadout, arm the observer from the
fixture's server console with the human client still connected and alive.

    gso_fixture_steam_observe_arm

Require one **FIXTURE_STEAM_OBSERVE_ARMED** and then one
**FIXTURE_STEAM_OBSERVE_DISCONNECT** in that server's private log. After the
first CS process closes and the fixture is vacant, dispatch the second launch
with a fresh job ID.

    ./Invoke-Panel.ps1 -Operation guns-observe -JobId $secondJobId

The generated client program has only a team/class join alias and a one-shot
snapshot alias. It sends no weapons menu input. The server-hook post callback
runs after the weapon addon. On the first live spawn after authorization, it
requires the same normalized Steam account and a new server userid. It
records the full weapon bitmask before requesting the native frame. Bit N
means CS weapon ID N. For example, AK-47 and Desert Eagle are bits 28 and 26.
A different inventory is recorded as observed. Raw Steam IDs and userids are
excluded from the observer receipt. With delayed authorization, spawns before
the authorization callback are skipped. If no eligible spawn occurs within
the armed window, the observer expires without a spawn receipt.

Build the observer with **Build-FixtureHelper.ps1 -SteamObserver**.
Prepare the arena with **New-LabRun.ps1 -Scenario guns-steam-rejoin**
and pass the compiled observer via **-SteamObserverPath**. The profile uses
a disposable Docker bridge for anonymous Steam server logon, zero Docker
port publications, and **-nomaster**. The existing bounded UDP relay admits
the fixed test client. The local console proves server identity and vacancy.
The worker checks the native Steam challenge on the pinned relay address.
Team join is released only after a genuine ReHLDS validation record and the
corresponding connection entering the game. The fixture tracks the account
and userid in memory and publishes only counts and inventory.

After verifying the signed runner through the existing updater, start the
fixture and use **Invoke-LabSteamRejoin.ps1 -Execute** to launch the two
jobs. The fixed first job selects the weapon pair and verifies its next
round. The second uses **guns-observe**. The acceptance receipt requires both
OpenGL results, both validated connections, the server's inventory record,
and verified client cleanup.

For offline verification, compile **-MenuTest** and **-SteamObserverTest**
with the pinned toolchain and pass their paths to **run_fixture_menu.py**
as **--compiled** and **--steam-observer-compiled**. Provide **--cache**
with the locked engine assets and **--output** with a fresh directory.
The Docker test uses synthetic authorization and exercises the first-spawn
hook with real inventory in the engine, with no Steam account or open ports.

### Live Steam acceptance on 2026-11-22

The isolated 0.40.0 addon and its paired i386 nVault passed the EN two-launch
scenario. ReHLDS validated the same Steam account on two distinct server
connections. The first client selected AK-47 and Desert Eagle and verified
the pair on the next round. The first eligible spawn after the second
validation carried AK-47, Desert Eagle and the knife (mask 0x34000000).
The server's inventory record preceded the passive snapshot. The server log
contained no new weapon-selection event between disconnect and that record.

An independent readback bound OpenGL to both owned client processes and
verified the SHA-256 of all five first-launch frames and the single
observation frame. Both client processes and their temporary configs were
cleaned up. The owned container, network and relay were removed.

An earlier attempt had stopped after the first launch because the
controller reused an aged desktop heartbeat. The accepted retry delegated
the second launch's immediate desktop check to the worker. The original
collector expected four frames for the observation job. The six downloaded
frames, renderer receipts and server sequence were independently reconciled.
The collector now expects one frame for the Steam observation mode.

This acceptance covers one Steam account on one isolated server. The
[two-player gameplay pilot](gameplay-pilot.md) has its own protocol.

## Map-cycle Steam acceptance on 2026-12-09

One Steam-authorized client completed the EN scenario on the isolated 0.40.0
fixture with the paired i386 nVault. The five-map `/maps` menu and the native
`/timeleft` response (305 seconds) matched the server events. The fixture
changed from `de_inferno` to `de_dust2` on its normal timer. ReHLDS logs
confirmed that the same Steam account and engine user ID entered both maps.
The fixture released team and class entry once on each map.

| Observation on `de_dust2` | Result |
| --- | --- |
| Map load to first authorized spawn | 3.441 s |
| Map load to first acknowledged movement | 7.303 s |
| First spawn to first acknowledged movement | 3.862 s |
| First-spawn inventory | AK-47, Desert Eagle and knife (`0x34000000`) |

The server recorded one destination spawn before movement and no destination
weapon-selection event. Independent readback correlated the client markers
with the server events, confirmed OpenGL, verified the SHA-256 of all three
frames, and reviewed the map menu and destination frame. The isolated fixture
and relay were removed, and all nine original runner file hashes matched
after restoration.
