# Gameplay visits - inactive installation and rollback

**DATA-5, local rehearsal on 2026-12-26.** The installer loads the
[one-window observer](../tools/research/gameplay-visits/README.md#single-window-rehearsal)
with collection off. It has no command to start observation, operate a service,
open a port or restore player data. The package has no receiver, test driver,
identity list or automatic start. A build alone grants no permission to deploy
or measure visits.

## Reproduce the checks

Use Linux, Python 3.12, Docker and `systemd-analyze`. Choose a fresh local
directory outside the checkout for the output and an independent cache for the
second build. Run from the repository root.

```bash
work=$(mktemp -d)
lab=tools/research/gameplay-visits
python3 -IB -m unittest discover -s "$lab/tests" -p "test_*.py"
python3 -IB "$lab/release.py" build "$work/package" --cache "$work/build"
python3 -IB "$lab/release.py" verify "$work/package"
python3 -IB tools/smoke/test-gameplay-visits-install.py "$work/package"
python3 -IB "$lab/tests/host.py" "$work/package" --cache "$work/verify"
```

The [workflow](../.github/workflows/gameplay-visits.yml) passes one artifact
by ID between two runners. The second runner checks the three files, rebuilds
the plugin and ZIP independently, then uses the **downloaded** ZIP for both
file transitions. It does not publish a release or contact a game host.

- `gameplay-visits-v0.1.0-rc.1.zip` contains the AMXX binary, one loader
  and a manifest. The local ZIP is 5,500 bytes. Its SHA-256 is
  `8069b205d435deb8f621f26c0991cd136fe2ca3f5204e0dbe33ca277e84cf45a`.
- The adjacent `.zip.sha256` records that digest and filename.
  [Package verification](../ops/gameserver/gameplay_visits_package.py)
  enforces the pinned archive, payload, import set and canonical bytes.
- `installer.sha256` binds the twelve installer and guard sources in
  the reviewed checkout. Use `sha256sum --strict --check` from its root.
  Keep the original file order and bytes. The private plan binds the SHA-256
  of this inventory too. Check these files against an independently trusted
  revision before running any of them with privileges.

## Supported predecessor

The [installer](../ops/gameserver/gameplay-visits-install.py) accepts the
ordinary 32-slot profile with Player Storage 0.43.0 and its paired nVault,
Team Spawns 0.1.0, stock Adaptive Rounds 0.1.0, map menu and the persistent
event producer. It requires the five pinned maps and existing Sockets module.
It rejects extra plugin registrations, unexpected service overrides, YaPB
and a practice build. Reassess the dependency tables before a future plugin
upgrade or practice installation.

The file transition preserves the current service command, all previous
conditions, `modules.ini`, `plugins.ini`, player vaults and the eight-entry
Adaptive Rounds table. A previous `20-guarded-autostart.conf` can remain
only in its original form. The persistent condition in file 30 already
resets it. The reviewed plan binds its presence.

| Added file | Mode | Purpose |
| --- | --- | --- |
| `goldsrcops_visits.amxx` | 0640 | Inactive observer |
| `gameplay-visits.sha256` | 0640 | Binds the plugin, loader, Sockets, event producer, main plugin list, Adaptive Rounds table and condition |
| `70-gameplay-visits.conf` | 0644 | Adds a fourth startup condition without resetting the other three |
| `plugins-goldsrcops-visits.ini` | 0640 | Registers the plugin last |

The root-owned backup baseline keeps mode 0600. Four checksum lines follow
the exact 34 existing lines, including both repeated entries. The number of
distinct paths goes from 32 to 36. Rollback removes the loader first and
restores the original bytes only after checking the entire overlay.

## Operator boundary

Follow the [R3 process](release-process.md) under a separately reviewed plan.
Keep host details, operation identifiers, checksums of private files, recovery
evidence and receipts outside Git.

1. Recheck the approved release and host, service identity, actual network
   bindings, effective startup conditions, loaded plugins, protected paths,
   maintenance locks, empty roster and backup readiness. Exclude concurrent
   changes and the weekly slot. A prior host inspection expires.
2. Stage only reviewed sources and the verified ZIP in protected directories.
   Use isolated Python with bytecode writes disabled (`python3 -IB`) under the
   existing operator identity. The default `install` action plans only.
   Supply `--operation`, an absolute `--package`, and the reviewed
   `--package-sha256`, `--installer-sha256`, `--unit-sha256` and
   `--baseline-sha256`. Preserve the returned forward and reverse plan
   digests and the reserved rollback identifier.
3. Before any application, close admission, stop the game and check the
   closed vaults. Protect current progress and independently recover and
   compare the backup, including record values and timestamps. The installer
   cannot prove this external gate. Use the reviewed `--apply` digest only
   for the stopped server. A `staged` receipt proves a file transition.
4. Verify the effective unit and all four conditions after manager reload.
   With admission still closed, verify ordinary gameplay, empty event queues,
   service health and `VISITS_PILOT active=0 waiting=0 consumed=0`. Verify
   both closed vaults again and confirm a clean restart before reopening.
   Check the external server view and idle status on the next map.
5. On a confirmed installed profile, preserve the latest progress before
   a stopped-server `rollback`. Use the original input hashes, reserved
   `-undo` identifier and reverse digest. Check the original baseline,
   three effective conditions, absence of the observer, normal operation
   and latest player progress. Never replace live progress with an old seed.

After interruption, keep admission closed. Use the same action and pins
with `--reconcile` instead of `--apply`. It reads under the same locks,
does not remove claims and never resumes a write. Only a matching complete
journal, exact target and cleared claim return `staged`. An unfinished
transition returns `unresolved` and exit code 2. A missing or conflicting
record, a drifted file or a guard failure stops the check. Preserve evidence
and resolve the state before any new operation.

## Evidence and limits

In one disconnected Docker volume, the real installer core staged the ZIP.
The game stayed idle on Train, Dust2, Inferno, Nuke and Office and after a
cold restart on Train. The observer reported all three flags clear. The
event spool stayed empty and no receiver connection was seen at the probes.
After rollback the stock engine booted on Train without the observer.
Both closed vaults retained all eight synthetic records and timestamps.
A separate file test changed progress after installation and verified
rollback preserved the newer bytes.

The lab uses synthetic service state and guard callbacks. It checks systemd
syntax in a disposable root and uses the real package, engine and file
transition. Live service authorization, backup transport, host acceptance
and an actual observation window each require their own evidence. Keep
collection off unless real visits can answer the
[agreed question](gameplay-visits-design-ru.md).
