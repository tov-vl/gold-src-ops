# BOT-45 - Install or remove disabled solo practice

**Local qualification only.** No release, host change or public session is
authorized by a successful build or rehearsal. Follow the [trial gates](solo-practice-trial.md)
and [R3 procedure](release-process.md). Keep the original 0.42.0 profile
until the directory decisions, release, target checks and rollback are approved.

## Build and rehearse offline

Use the [locked practice inputs](../tools/research/solo-practice/README.md#build-and-check-the-offline-preview)
and the [paired runtime](solo-practice-rollback.md). Supply the exact previous
guard from the 0.42.0 installation, independently checked against `GUARD_042`.
With the frozen assets already local, the build and rehearsals use networkless
containers. Choose a new output file.

```powershell
$inputs = @('--cache', $cache, '--steam-client', $steamClient, '--player-storage', $pair,
            '--team-spawns', $spawns, '--yapb', $yapb, '--notices', $notices)
$lab = 'tools/research/solo-practice'
python -I -B "$lab/trial/host_package.py" @inputs --output $zip
python -I -B "$lab/tests/host_installer.py" @inputs --runtime $runtime --package $zip --previous-guard $guard
python -I -B "$lab/tests/trial.py" @inputs --runtime $runtime --package $zip --sha256 $zipHash --host --only engine
```

Record the ZIP digest separately from the digest of its `manifest.json`.
The [host package](../ops/gameserver/practice_payload.py) includes the reviewed
build record for traceability. That nested record still identifies the private
preview. Only the exact outer host profile, starting off at quota zero, binds
the approved game bytes, predecessor and new startup guard. The installer
never extracts arbitrary paths. It checks all 23 members including the notices.
Preserve the notices with the archive. Keep the installer sources and guard
frozen alongside the ZIP.

## Plan contract

[solo-practice-install.py](../ops/gameserver/solo-practice-install.py) uses the
[paired coordinator](../ops/gameserver/paired-addon-upgrade.py). Its separate
entry point accepts only schema 4. Prepare two **different** hash-bound plans
in a protected operator directory. Do not copy fixture receipts or hook scripts.

| Field | Required input |
| --- | --- |
| `schema`, `operationId`, `action` | Integer 4, unique lowercase identifier, `install` or `remove` |
| `previous`, `candidate` | Stock then practice for installation. Reverse them for removal. |
| Stock descriptor | `directory` of the verified 0.42.0 pair and `sha256` of its manifest |
| Practice descriptor | `archive` file reference and `sha256` of the host manifest inside it |
| `stockInputs` | File references for the original `producer`, Metamod `loader`, `guard`, persistent `marker` and backup `baseline`. Reuse these exact files for removal. |
| `hooks` | File references for reviewed `probe`, `backup` and `runtime` scripts |

Each file reference contains only an absolute `path` and lowercase `sha256`.
Keep these root-owned inputs outside the mutable game tree. Pin the plan digest
independently. The 16 KiB plan must fit the private operation journal. Check the
actual loader bytes, plugin ownership, 32-slot team spawns, nVault module,
marker and both guard copies. The private journal and both game destinations
must share a filesystem. Reject any preexisting unmanaged YaPB or dictionary
path. Preserve the original pilot manifest, activation state and agent.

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

BOT-48 proposes `solo-practice-v0.1.0-rc.1.zip` for the disabled profile.
The [build tool](../tools/research/solo-practice/trial/release.py) uses the
reviewed hashes above. Use Python 3.11 or later and Docker with Linux
containers. Run from the repository root with a new output directory.

```sh
tool=tools/research/solo-practice/trial/release.py
python3 -IB "$tool" build ./package
python3 -IB "$tool" verify ./package
```

The [package workflow](../.github/workflows/solo-practice.yml) builds on
relevant pull requests and pushes to main. It retains a ZIP and checksum
for seven days. A separate runner downloads that build by artifact ID.
To repeat the check, extract the Actions artifact into a fresh directory
containing only the inner ZIP and its checksum. Run the same rehearsal
on that directory.

```sh
python3 -IB tools/research/solo-practice/trial/release.py rehearse ./download
```

`verify` works offline and checks both files against the source pins,
the manifest, inventory and plugin contents. `rehearse` checks these
before fetching dependencies, rebuilding and running the downloaded
package on the isolated engine. Both build and rehearsal accept an
optional `--cache` directory and recheck cached inputs by digest.

On December 22 the local build matched the BOT-45 ZIP and manifest.
The rebuilt package passed all 16 engine cases. The workflow has read-only
repository access. It cannot publish a release or install the package.
Verify the main artifact independently before signing any candidate.
Check the published asset again before planning the target operation.
