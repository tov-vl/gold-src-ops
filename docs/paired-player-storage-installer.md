# Paired Player Storage Installer

The [R3 plan](player-data-durability-rollout-plan.md) owns the rollout boundary.
The first candidate was rolled back after the persistent guard refused a module
whose SHA-256 differed from the stock pin in the pilot overlay. The second
candidate pairs storage with the guard and its persistent marker in one plan.
[Stable 0.40.0](player-storage-0.40.0-release.md) records production acceptance
and same-byte promotion of rc.2.

## Package And Frozen Plan

`tools/release/build-player-storage-pair.py` assembles existing verified CI
bytes. It does not compile the addon or replace a published manifest. It checks
the native and fixture source identities against the checkout, retains native
source/licenses, and selects the fixture's exact compiled addon. Its output has
purpose `paired-player-storage`, package schema 1 and process contract 1.

### Prepare a refresh from 0.44.0 to 0.45.0

Use the signed [0.44.0 archive](player-first-visit-0.44.0.md#release-on-2026-12-29)
and the verified gameplay fixtures from the reviewed 0.45.0 revision.
Point `STABLE_PAIR` at the extracted `pair/` directory, `FIXTURES` at the
fixture directory and `OUTPUT` at a new path.

```sh
python3 -B tools/release/build-player-storage-pair.py \
  --from-paired-044 --previous "$STABLE_PAIR" \
  --fixtures "$FIXTURES" --output "$OUTPUT"
```

The [solo hints](player-solo-hints-0.45.0.md) change the plugin and its
dictionary together. Require the exact 0.44.0 manifest and both reviewed
dictionary hashes. Retain the 32-slot profile, five baseline changes and
eight-entry Adaptive Rounds table described below. Use schema 3 with
0.44.0 as the predecessor and rollback target. Check 0.45.0 at both
candidate starts. Keep the 0.44.0 practice build off this profile.
Use the matching source revision when assembling an older version.

### Prepare a refresh from 0.43.0 to 0.44.0

Use the [signed 0.43.0 archive](player-interface-0.43.0.md#release-on-2026-12-25)
and the verified gameplay fixtures from the reviewed 0.44.0 revision.
Set `STABLE_PAIR` to the extracted `pair/` directory with its proof files,
`FIXTURES` to the verified fixture directory and `OUTPUT` to a new path.

```sh
python3 -B tools/release/build-player-storage-pair.py \
  --from-paired-043 --previous "$STABLE_PAIR" \
  --fixtures "$FIXTURES" --output "$OUTPUT"
```

The [first-visit update](player-first-visit-0.44.0.md) requires the stock
32-slot profile with [Team Spawns 0.1.1](team-spawns-0.1.1.md) and
[Adaptive Rounds 0.1.0](adaptive-rounds-0.1.0.md). Check the complete
Team Spawns inventory and both startup conditions before staging. Keep
Solo Practice and Gameplay Visits absent. A plan for the older Team
Spawns binary, an absent rounds profile or an incomplete table must fail
before a stop. The earlier 0.42.0 transition still requires its original
Team Spawns binary when Adaptive Rounds is installed.

Use the schema-3 procedure below with the 0.43.0 manifest as predecessor.
Build the candidate baseline from the old rows. Change exactly five pins
for the player plugin, dictionary, receipt, Adaptive Rounds table and
persistent marker. Only the player plugin entry changes in the eight-row
table. Leave the Team Spawns inventory, nVault module and both installed
guards intact. Check 0.43.0 before installation and after rollback, and
0.44.0 at both candidate starts. Preserve the latest valid player data.

### Prepare a refresh from 0.42.0 to 0.43.0

Use `--from-paired-042 --previous <stable-pair> --fixtures <verified-fixtures>
--output <fresh-directory>` with the signed 0.42.0 ZIP's `pair/` directory.
The [player interface release](player-interface-0.43.0.md) replaces the
plugin and its RU/EN dictionary together. Require the exact predecessor
manifest, the reviewed dictionary digest and the unchanged module, native
proof, loader and configuration. Use plan and receipt schema 3. Preserve
both installed guards, the original pilot overlay pin and live player data.
Without Adaptive Rounds the four changed baseline rows cover the plugin,
dictionary, receipt and persistent marker. With stock Adaptive Rounds
0.1.0 and Team Spawns 0.1.0 a fifth row covers `adaptive-rounds.sha256`.
Do not install rc.1 on that profile. Its installer leaves the previous
weapon plugin hash in the startup condition.

For rc.2 derive the extra change from the frozen predecessor baseline.
Use Linux paths for the server and configuration directories. On Windows,
use `pathlib.PurePosixPath` for both paths when preparing the plan.
Pass the returned tuple alongside the guard and marker to the baseline builder.

```python
rounds = pair.rounds_changes(before, server, config, previous["sha256"], old, new)
after = pair.transition(before, server, config, old, new, old_receipt, new_receipt,
                        (guard, marker, *rounds))
```

The installer independently reconstructs the eight entries in installation
order. Only the weapon plugin hash changes. Require the exact startup
condition, both stock plugins and loaders, the Team Spawns bindings and
the unchanged nVault hash. Reject partial profiles, an untracked rounds
file, unexpected table permissions or a stale candidate baseline before
stopping the game. Keep both startup conditions enabled.

The table participates in the same journal as the other replacements.
Write it before the baseline and final marker. Restore in reverse order
on a classified failure. Preserve pending on uncertain writes. Verify
0.42.0 before the transition and after rollback, and 0.43.0 at both
candidate starts. The original Adaptive Rounds removal tool requires
0.42.0. Return to that pair first if removing Adaptive Rounds.

### Refresh the accepted pair to 0.42.0

Use `--from-paired-041 --previous <stable-pair> --fixtures <verified-fixtures>
--output <fresh-directory>` with the signed 0.41.0 ZIP's `pair/` directory
and the accepted main build. This [scoring fix](round-scoring-0.42.0.md)
changes only the plugin in the five-file payload. The assembler verifies the
embedded version and rejects a different dictionary, module, native proof,
configuration or loader. The paired options are mutually exclusive.

Use operation plan schema 3 without `previousModule` and receipt schema 3.
The 0.41.0 manifest points to an already paired module. The pilot overlay
still has the original stock SHA-256 from the signed 0.40.0 manifest. Check
these identities separately. Preserve both installed guards and update only
the plugin pin in the persistent marker. Exactly three backup baseline rows
change - the plugin, installation receipt and persistent marker.

Require 0.41.0 before installation and after rollback, and 0.42.0 at both
candidate starts. All starts use process contract 1. Rollback restores the
plugin, receipt, marker and baseline while retaining live player progress.
Keep all backup, independent recovery and refusal checks below.

### Refresh the accepted pair to 0.41.0

Use `--from-paired-040 --previous <stable-pair> --fixtures <verified-fixtures>
--output <fresh-directory>` with the `pair/` directory of the signed 0.40.0
ZIP and the accepted main build. This mode rejects external module inputs.
It pins the predecessor manifest and copies its exact nVault and source proof.
The new AMXX and dictionary must match the fixture manifest. The only new
dictionary entries are the two translations of `GS_WELCOME_SOLO`.

Freeze **operation plan schema 3** with the fields below except `previousModule`.
Keep both receipt schemas at 3. Use identical reviewed bytes for both installed
guards and `candidateGuard`. The stable manifest supplies the original stock
module hash for the pilot overlay check. The active storage pins must already
match the stable plugin and module. Only the plugin pin changes in the marker.
The baseline changes the plugin, dictionary, receipt and marker bindings.
The coordinator checks the guards without rewriting them. Runtime hooks must
confirm 0.40.0 before installation and after rollback, and 0.41.0 on both
candidate starts, always with process contract 1. Rollback restores both
payloads, receipt, baseline and marker while retaining live player progress.

### Original stock migration to 0.40.0

The five payloads are the weapon addon, production nVault module and the three
unchanged configuration/loader/dictionary files. Proof manifests bind both
binaries and the corresponding native source ZIP. The predecessor binds the
old standalone addon manifest and stock module hash. Wrong payload paths,
duplicate JSON fields, unknown schema, testing/fault-hook modules, non-i386
binaries, changed source/payload hashes and unsafe links/permissions are rejected.

The existing standalone installer stays blocked for 0.40.0. The new paired
installation receipt is schema 3, including the module hash and native contract.
Do not force it through the old schema-2 baseline refresher or standalone updater.
The independent release checker accepts schema 3 only when its five payload
hashes match the frozen baseline and its process contract is 1; existing schema-2
acceptance remains supported.

The original operation plan has schema 2 and these fields:

| Field | Required meaning |
| --- | --- |
| `operationId` | Bounded neutral operation name |
| `previous`, `candidate` | Absolute staged package directory and exact manifest SHA-256 |
| `previousModule` | Absolute retained stock-module path and SHA-256 |
| `baselines.previous`, `baselines.candidate` | Absolute frozen files and SHA-256 for the exact old/new baseline bytes |
| `hooks.probe`, `hooks.backup`, `hooks.runtime` | Absolute reviewed root-script paths and SHA-256 |
| `persistent.previousGuard`, `persistent.previousMarker`, `persistent.previousBackupGuard` | Absolute retained startup guard, marker and installed backup guard library from the preflight, with SHA-256 |
| `persistent.candidateGuard` | Absolute staged candidate guard and SHA-256. The bytes must equal the reviewed persistent workflow shipped beside the coordinator. |

The library `ops/gameserver/player_storage_pair.py` computes the baseline from
the reviewed old rows and frozen package, receipt, guard and marker bytes. Exactly
the module, plugin, receipt, guard and persistent marker rows can change.
Identical repeated rows and their ordering are preserved. Conflicting duplicates
are rejected. Every unrelated row must match the host before replacement,
acceptance and rollback.

The coordinator derives the candidate marker by changing `guard_sha256` and
adding `storage_module_sha256` and `storage_plugin_sha256`. It verifies that
the current pilot overlay has exactly one standard nVault entry pinned to the
frozen stock binary. The overlay manifest and its hash chain stay intact.
The installed game guard uses the new marker only for the exact nVault entry,
checks the addon hash as well, and retains the overlay checks for all other
entries. A marker with no storage pins retains the stock behavior.
The coordinator installs the same guard library in the existing backup tool
directory and validates its exact bytes as part of the pair. This keeps the
scheduled backup and independent acceptance readers compatible with the
selected marker. The old library bytes are retained for rollback.

Stage tools/packages/hooks root-owned without group/other write access. The
Linux root entry point is `ops/gameserver/paired-addon-upgrade.py`, with required
`--plan` and `--plan-sha256`. Without `--apply` it verifies the frozen plan and
predecessor under the ordinary locks, without claiming an installation. This
mode can create lock files; it is distinct from the earlier direct read-only
host inventory. Execution requires explicit `--apply` and the concrete R3 decision.

## Coordinator And Data Boundary

The coordinator takes the existing schedule, capture and transition locks in
that order. It uses the existing addon pending marker so scheduled capture and
other upgrades cannot observe a half-installed pair. One immutable plan claim
prevents repeating the same operation, including after terminal refusal.

Before the first stop it verifies the predecessor, consumers, baseline,
runtime and storage probe, then immediately rechecks empty A2S. While the game
is closed it creates the existing four-file bundle and requires verified
encrypted readback and independent old/new-reader semantics through the frozen
backup hook. It invokes the real baseline/quiescence shell guard under the
already-held locks; it does not reacquire them through the standalone capture
command. A target backup gate cannot be replaced by a live inventory hash.

Both binaries, receipt, both guard copies, baseline and persistent marker have separate
compare-before-replace operations with fsynced intent and exact metadata.
While those writes are in progress, the coordinator checks quiescence, vault
bytes and the recognized static set. The startup guard refuses a partial
transition. The coordinator writes the candidate marker last, then runs the
full quiescent guard before the candidate start. It restores components in
reverse order and runs the full guard again before a predecessor start.
Closed player bytes must remain unchanged throughout installation. Unexplained
changes retain pending and require reconciliation.

Runtime acceptance requires the actual engine process from its service cgroup,
the verified mapped module inode/device, no restart and a frozen read-only
version/storage probe. It also evaluates the installed backup preflight.
The service MainPID may be a wrapper and is insufficient.
A second empty-server stop/capture/reopen compares private semantic digests
of sorted records and timestamps. This permits checkpoint ordering changes
without claiming equality from record counts or rewriting player data.

Known completed failures can restore exact predecessor binaries, receipt and
baseline with their original static metadata. Latest valid player data stays
in place and is checked with both readers before a post-start rollback. A new
player blocks any further stop. Unknown file state, interrupted commands,
unclassified hook failure or changed closed semantics require reconciliation.
No operation retry, player-data restore, pending reset or recovery-file deletion
is performed automatically. Pending is cleared only when its identity matches.

## Frozen Hook Protocol

Each reviewed synchronous hook receives `phase`, `evidence-directory`,
`plan-sha256` and `package-manifest-sha256` as separate arguments. It must emit
one bounded JSON response with schema 1, matching phase/plan identity and state
`verified`, `refused` or `uncertain`. A classified refusal exits successfully
with `state=refused`; a nonzero exit, invalid/unclassified response or timeout
is uncertain. Responses have closed field sets and must contain no credentials,
player identities, raw vault records or provider responses.
Each hook must also verify the hashes of any executable or secondary input it
uses, including the staged probe/readers. An outer script hash does not freeze
an unchecked dependency at another path.

- Probe success adds `samples=10000`, integer `p99Us <= 2000` and diagnostic
  `maxUs`. Maximum latency is not a separate SLA.
- Backup success binds `plaintextSha256`, `restoredSha256`, `semanticSha256`,
  `oldReaderSemanticSha256`, `newReaderSemanticSha256`, plus true `encrypted`,
  `offHost` and `independentRecovery` evidence. The hook must implement the
  existing approved owner transport and independent copy/reopen checks.
- Runtime success binds `manifestSha256`, `addonVersion`, `storageHealthy`
  and `processContract`, checking the selected 0.39.0/stock, 0.40.0/contract-1,
  0.41.0/contract-1, 0.42.0/contract-1, 0.43.0/contract-1, 0.44.0/contract-1
  or 0.45.0/contract-1
  runtime without writing game state.

No permissive production hook or provider credential is shipped. The exact
environment-specific scripts, secret transport and timeout fit must be reviewed
and frozen in the execution bundle. Hook result fields are evidence bindings,
not independent proof that an arbitrary script performed the promised work.

## Native Probe And Local Rehearsal

`tools/native/build-player-storage-probe.py` builds separate Linux i386 tools
from verified upstream/module sources, without rebuilding the accepted module.
Its package retains hashes, builder identity and corresponding source/licenses.
The new tool probes only a newly created private synthetic directory under the
service identity: 10,000 commits, checked checkpoint, fresh-instance reopen and
synthetic orphan retention using `renameat2(RENAME_NOREPLACE)`. Cleanup removes
only its known created files. A failed probe retains its scratch directory.
Old/new tools can reopen explicitly named private restored copies; neither has
fault controls. Closed copies must be parsed and compared privately around
each reopen, not applied to live vaults.

`tools/smoke/paired-storage-rehearsal.py` freezes source and probe inputs, uses
digest-pinned Python and i386 runtime images and a SHA-256-pinned jq binary.
The fixture runs without network or ports. It retains per-phase receipts, measured probe
p99/maximum, source hashes and the test log. The root fixture exercises actual
file replacement, baseline/quiescence checks and the installed guard with a
stock-pinned pilot overlay and fast-reentry profile. It also checks encrypted
readback in a separate local directory with the actual old/new readers. Service
state, process identity and owner transport are fixtures. Provider availability,
engine startup and target-host acceptance are separate checks.

CI builds and retains the probe/source artifact and runs the frozen rehearsal
on the full path. Documentation/stable fast paths and the existing addon-only
path remain bounded. New paired tooling changes require full CI.

The first candidate's local acceptance passed 35 paired-workflow/contract cases with the real i386
readers/probe, actual backup guards and frozen source inputs. It includes partial
pair replacement, uncertainty and no replay, new-progress retention, metadata,
occupancy, conflicting/identical baseline repeats, mapped engine identity and
the existing weekly capture's pending refusal. All 14 backup-transport tests,
18 release-acceptance tests, 19 browser-coordinator helper tests and CI fast-path
checks passed separately. Python/shell/YAML syntax and documentation checks
are separate from hosted CI. No C# changed; the .NET suite and InspectCode were
not run. No remote publication, game restart or deployment was performed.

The first candidate's local assembly also matched the preserved installed receipt and
computed the exact 26-row baseline transition: three changed rows, unchanged
inventory order and identical repeats. This is a proposal, not an applied
production baseline. For the second candidate, the new guard and marker
account for two additional changed rows. The separately frozen backup guard
library is outside that baseline's inventory.

For rc.2, full PR/main CI, signed ZIP verification, the schema-2 execution
freeze and independent production acceptance passed. The published
[release evidence](player-storage-0.40.0-release.md) records both rollout
attempts and stable verification.
