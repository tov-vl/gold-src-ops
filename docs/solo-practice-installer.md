# Install or remove disabled solo practice with Adaptive Rounds

**Local qualification only.** No release, host change or public session is
authorized by a successful build or rehearsal. Follow the [trial gates](solo-practice-trial.md)
and [R3 procedure](release-process.md). The public server runs
[Player Storage 0.44.0](player-first-visit-0.44.0.md#production-acceptance)
with stock Adaptive Rounds 0.1.0. The rc.3 rehearsal below targets 0.43.0.
Keep it offline. Installation on 0.44.0 requires a new compatible pair,
directory decisions, target checks and an approved rollback plan.
The previous schema 4 plans predate Adaptive Rounds. Retire both directions
of those plans.

## Build and rehearse offline

Use the [locked practice inputs](../tools/research/solo-practice/README.md#build-and-check-the-offline-preview)
and the [paired runtime](solo-practice-rollback.md). Supply the exact previous
guard retained by 0.43.0, independently checked against `GUARD_042`.
With the frozen assets already local, the build and rehearsals use networkless
containers. Choose a new output file.

```powershell
$inputs = @('--cache', $cache, '--steam-client', $steamClient, '--player-storage', $pair,
            '--team-spawns', $spawns, '--yapb', $yapb, '--notices', $notices)
$lab = 'tools/research/solo-practice'
python -I -B "$lab/trial/host_package.py" @inputs --output $zip
python -I -B "$lab/tests/combined.py" @inputs --package $zip --stock-rounds $stockRounds --output $companion
python -I -B "$lab/tests/host_installer.py" @inputs --runtime $runtime --package $zip --previous-guard $guard --stock-rounds $stockRounds --rounds $companion
python -I -B "$lab/tests/trial.py" @inputs --runtime $runtime --package $zip --sha256 $zipHash --host --only engine
```

Record the ZIP digest separately from the digest of its `manifest.json`.
The [host package](../ops/gameserver/practice_payload.py) includes the reviewed
build record for traceability. That nested record still identifies the private
preview. Only the exact outer host profile, starting off at quota zero, binds
the approved game bytes, predecessor and new startup guard. The installer
never extracts arbitrary paths. It checks all 23 members including the notices.
Preserve the notices with the archive. Keep the installer sources and guard
frozen alongside the ZIP. Supply the verified [Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md)
archive as `$stockRounds`. The combined test independently rebuilds stock,
requires an exact match and writes the separate practice companion only
after engine acceptance. The installer fixture rebuilds both variants again.
Keep the companion out of the stock installer.

## Plan contract

[solo-practice-install.py](../ops/gameserver/solo-practice-install.py) uses the
[paired coordinator](../ops/gameserver/paired-addon-upgrade.py). Its separate
entry point accepts only schema 5. Prepare two **different** hash-bound plans
in a protected operator directory. Do not copy fixture receipts or hook scripts.

| Field | Required input |
| --- | --- |
| `schema`, `operationId`, `action` | Integer 5, unique lowercase identifier, `install` or `remove` |
| `previous`, `candidate` | Stock then practice for installation. Reverse them for removal. |
| Stock descriptor | `directory` of the verified 0.43.0 pair and `sha256` of its manifest |
| Practice descriptor | `archive` file reference and `sha256` of the host manifest inside it |
| `rounds` | File reference for the complete practice companion ZIP, bound to the reviewed Solo Practice archive. |
| `stockInputs` | File references for the original `producer`, Metamod `loader`, `guard`, persistent `marker`, backup `baseline` after ROUND-11 and stock `rounds` AMXX extracted from the verified stock ZIP. Reuse these exact files for removal. |
| `hooks` | File references for reviewed `probe`, `backup` and `runtime` scripts |

Each file reference contains only an absolute `path` and lowercase `sha256`.
Keep these root-owned inputs outside the mutable game tree. Pin the plan digest
independently. The 16 KiB plan must fit the private operation journal. Check the
actual loader bytes, plugin ownership, 32-slot team spawns, nVault module,
marker and both guard copies. The private journal and both game destinations
must share a filesystem. Reject any preexisting unmanaged YaPB or dictionary
path. Preserve the original pilot manifest, activation state and agent.

Stage both package readers (`adaptive_rounds_package.py` and
`team_spawn_package.py`) alongside the installer. Preserve the two loaders
and service overrides. Derive all eight entries of `adaptive-rounds.sha256`
from the frozen baseline in their original order. Change just the rounds
and weapon plugin hashes in that file and track the new file and both
plugins in the backup baseline. Replace them under the same closed-server
claim. Never disable the checksum condition or derive pins from modified files.

Run the entry point with `python3 -IB`, `--plan` and `--plan-sha256` in the
reviewed operator context. The default checks identity, locks, pending state,
frozen inputs, active guards and consumers. It neither claims an operation
nor stops the game. It does not prove runtime health or the backup transport.
Only an approved R3 operation may add `--apply`. The installer has no arm action.

## Acceptance and recovery

- Freeze the three target hooks separately. The coordinator passes phase,
  private directory, plan hash and manifest hash. All three must implement
  the paired receipt contract. The runtime hook must also return `map`,
  `maxPlayers` (32), `botQuota` (0), `botCount` (0) and `practiceState`.
  Verify the running service, actual loaded plugins, independent A2S counts
  and a fresh console response. Stock requires `absent`. Practice requires
  `disabled` on Dust2 and Train and `unavailable` on the other rotation maps.
  Require a zero request, off phase, no owned restart and enabled scoring.
  An unavailable controller on a supported map fails admission.
- Require `roundsHooks=5` and a fresh `goldsrcops_rounds_status` from the
  same engine. Verify version 0.1.0, 32 slots, LAN zero and the map's bomb
  flag. Stock requires `practice=0`, no gate line, `roundsProfile=stock`
  and `roundsGate=absent`. Combined requires `practice=1` (controller present),
  exactly one `ADAPTIVE_GATE version=1 blocked=0`, `roundsProfile=practice`
  and `roundsGate=open`. Reject absent, duplicate or stale evidence.
  Update the operator hook before preparing a new plan.
- Verify one live engine in the service cgroup and match the mapped nVault
  and YaPB device, inode and path. Reject stale or unexpected mappings.
  Check the agent identity across the transition. Refuse an occupied server.
- Require a closed backup, independent off-host recovery and agreement from
  both native readers. Recheck inputs before changing files. Move only the
  reviewed tree and dictionary under the claim. Both startup and backup
  guards check the practice inventory, including the producer and loader.
  Reopen and verify again after the second closed backup.
- A classified rejection can reverse a known transition. Once the candidate
  ran, back up current progress before reversing static files. An accepted
  install requires a new removal plan to return to stock. Never overwrite
  current vaults with the pre-install copy as an ordinary rollback.
- On interruption, ambiguous state, changed bytes or a missing receipt, stop.
  Preserve the pending claim, phase, hook results, staged files, originals,
  baseline and closed data. Reconcile against both pinned sets and actual
  process state. Do not replay a claimed operation or clear its marker
  automatically. Resolve partial state under a separate reviewed decision.

## BOT-53 compatibility rehearsal

The original plan predates Adaptive Rounds. Its weapon replacement breaks
one of the eight startup checks. The stock rounds plugin also declines
adaptation whenever the practice switch exists, including when off.
On the isolated 2v2 fixture that gave a 5 s pause, a 5 s freeze and two
intermediate spawns on both Train and Dust2.

The new companion keeps the 0.1.0 timing policy and requires the same
scoring native as the practice producer. An unknown or blocked gate
cannot opt into shorter timers. The stock archive rebuild is identical.
The [combined test](../tools/research/solo-practice/tests/combined.py)
loads the real plugin and loader over five maps, rejects a missing
native and runs two kinds of instrumented matches on Train and Dust2.

- A live YaPB opponent and simulated team members exercise manual stop
  and handoff. The packaged producer must omit practice results. The
  ordinary elimination and defuse must both score, emit events and
  restore 0.8 s + 2 s. The fixture checks the vaults after a fresh start.
- A separate match with the packaged player and event plugins counts
  the synthetic roster as humans only inside the rounds test. It checks
  four to five to four participants, both admin reset commands, combat
  respawn, absence of intermediate spawns and both timer profiles.
  The unmodified server still reports synthetic clients as bots.

On December 23 the two 2v2 transitions per map took 2.802-2.807 s on
Train and 2.810-2.813 s on Dust2 from verdict to thaw, with zero
intermediate spawns. Five players retained 5 s + 5 s. Combat respawn
took 1.000-1.009 s. The training restart kept its own delay of 0.60 s
for handoff and 0.65 s for manual stop. The local companion ZIP matched
the installer input byte for byte with SHA-256
`4e4833f7341718eecbdfa0eed6bb7c233a428450e4e16934ef6d423d3563052e`.

All 22 installer cases passed with synthetic services, local recovery,
real file replacements, native readers and the exact checksum command.
The offline projection preserved every old baseline path, including
duplicate rows. Install expanded 34 rows to 53 and removal restored all
34. Missing dependencies, stale pins and damaged inputs must fail.
The operator must still qualify a fresh target plan and runtime hook.
These checks do not establish Steam client behavior, public player counts
or directory eligibility.

## Local results on 2026-12-21

Independent rebuilds produced the same 23-entry ZIP. All 22 non-manifest
members matched BOT-44 byte for byte.

| Item | SHA-256 |
| --- | --- |
| Local host ZIP | `d5e6dafa52fb5bde4bf0723d455ead696359ae52336dd1ef598f0b119767ef96` |
| Host manifest | `ece4bc96c730e969ca338629e57276eab34d700335f27abf35acc4a9d236bc11` |

All 17 host cases, 47 paired storage cases, six private installer cases
and the persistent workflow smoke passed. Both vaults retained new data
after removal and after a rejected reopen. An interrupted asset move
retained the pending claim. Both guards rejected changed files.

Separately, 16 engine cases passed with the host ZIP. Five cold starts and
a seven-map sequence stayed bot-free at startup. The remaining cases covered
startup overrides, dedicated mode, policy loss, missing assets, an old
producer and admission expiry. No client connected.

The installer fixture used synthetic vaults, simulated service state,
process maps and runtime responses. Transport stayed local with encrypted
readback and two native readers. Live host admission, real external Recover,
directory policy and multiplayer evidence remain open.

## Host review and local rehearsal

On December 22, 2026, BOT-46 passed 23 read-only checks against the stock
0.42.0 profile with Team Spawns. All 28 distinct baseline files and eight
installation targets matched. YaPB was absent. Only vault metadata was
inspected. Two A2S samples two seconds apart agreed with the API and both
languages of the home and play pages on de_nuke (0 humans, 0 bots, 32 free).
Repeat admission before any stop.

BOT-47 exercised six isolated cases on the same day. Installation and
removal preserved newly earned points. A rejected reopen restored stock.
An occupied server refused the stop. An uncertain transition retained the
claim for reconciliation. A changed reader receipt blocked replacement.
Failed removal returned to disabled practice with current progress intact.

The lab ran 19 runtime checks against ReHLDS and recovered 14 encrypted
backups through a separate container with read-only repository access.
Every archive matched its SHA-256 and both native readers passed. The
longest backup took 9.02 seconds against a 120-second hook budget. These
measurements used synthetic data, local storage and simulated service and
agent state. The target still requires real hooks and off-host recovery.

## Build and verify the host package

BOT-65 targeted `solo-practice-v0.1.0-rc.2.zip` and
`adaptive-rounds-practice-v0.1.0-rc.2.zip` together for schema 5.
The earlier rehearsal hashes above describe rc.1. Its open admission
policy is unsuitable for an invited player. The rc.2 build
started off with zero quota. Only the player binary and manifest changed
inside Solo Practice. The companion manifest binds the new ZIP while its
plugin and loader remain identical. Never mix the two generations.

| Reviewed input | SHA-256 |
| --- | --- |
| Solo Practice rc.2 | `90ffd176fad94d82b9691c4870c4796bcfc3b6e0b0918d80cd419ba4448c9ad6` |
| Host manifest | `1da055bbc3f396c98e5cae7057857a21cb1e600d86778fdd05417f56fefc1e52` |
| Practice-aware Adaptive Rounds rc.2 | `65253c5d1595af3cb0ad6ca6a9db8201e0c79735228e42a197d0d0f096ee9365` |

### BOT-68 local 0.43.0 pair

Use the [builder](../tools/research/solo-practice/trial/release.py) with
the 0.43.0 player source and dictionary. The local rc.3 archives are
unsigned. Keep both earlier generations out of the installation plan.
The stock Adaptive Rounds ZIP still describes its original 0.42.0
installation. For removal, restore its unchanged plugin and loader with
the 0.43.0 player and the matching eight checksums.

| Local input | SHA-256 |
| --- | --- |
| Solo Practice rc.3 | `a314d738b50443b1271ceec338b1defd393c5d4f836b2eb0fabd13ffe62f2f80` |
| Host manifest | `1df8a91aab7de603387d1096fea18f5c04e7cb9871499adac238ddece5fbad4b` |
| Practice-aware Adaptive Rounds rc.3 | `bbb624133beace96f4aceabc7351502b3320410f365fc4f300c71189db8801c5` |

The 13 invitation cases used synthetic identities. They checked one
admission, refusal on rejoin, expiry and account mismatch. Refusal
checks now compare values and timestamps in both closed vaults.
A deliberate weapon choice survives rejoin. Training produced no
scored kills or round events. Ordinary scoring resumed on handoff
and on manual stop. The paired rehearsal rejected a missing gate
and exercised all five Adaptive Rounds hooks on Train and Dust2.

All 24 schema 5 installer tests passed with simulated services.
Only the player and rounds rows changed in the eight-entry startup
table. Removal restored the exact table and backup baseline.
Four engine rollback cases covered both plugin orders on both maps
and preserved the records written during ordinary play. The
[private Steam checks](solo-practice-trial.md#bot-69-and-bot-70) used
the same archives. Target installation remains pending.

Require the [invitation checks](solo-practice-trial.md#single-use-steam-invitation)
before planning any host change. Use Python 3.11 or later and Docker with Linux
containers. Run from the repository root with a new output directory.

```sh
tool=tools/research/solo-practice/trial/release.py
python3 -IB "$tool" build ./package
python3 -IB "$tool" verify ./package
python3 -IB tools/research/solo-practice/trial/companion.py build ./rounds --practice ./package
```

The [package workflow](../.github/workflows/solo-practice.yml) builds on
relevant pull requests and pushes to main. It retains two artifacts for
seven days. One runner checks Solo Practice on its own. Another downloads
both artifacts by distinct IDs from the same build. Extract each into a
fresh directory with just its ZIP and checksum. Keep the two directories
separate even when repeating the checks locally.

```sh
python3 -IB tools/research/solo-practice/trial/release.py rehearse ./download
python3 -IB tools/research/solo-practice/trial/companion.py verify ./download-rounds --practice ./download
python3 -IB tools/research/solo-practice/trial/companion.py rehearse ./download-rounds --practice ./download
python3 -IB tools/research/solo-practice/tests/invitation.py --rounds ./download-rounds --practice ./download --cache ./inputs
```

`verify` works offline and checks both files against the source pins,
the manifest, inventory and plugin contents. `rehearse` checks these
before fetching dependencies, rebuilding and running the downloaded
package on the isolated engine. Both build and rehearsal accept an
optional `--cache` directory and recheck cached inputs by digest.

The paired rehearsal also checks the published stock rounds ZIP against
an independent rebuild and compares the practice companion byte for byte
before loading the downloaded plugin and loader. Require the missing-gate
refusal, five map starts and the Train and Dust2 transition tests. Record
the source revision, run, artifact IDs and both ZIP hashes together.
The [companion](../tools/research/solo-practice/trial/companion.py) is
for schema 5 only. Keep the stock ZIP for removal.

On December 22 the local build matched the BOT-45 ZIP and manifest.
The rebuilt package passed all 16 engine cases. The workflow has read-only
repository access. It cannot publish a release or install the package.
Verify the main artifact independently before signing any candidate.
Check the published asset again before planning the target operation.
