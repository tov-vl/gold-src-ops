# BOT-38 - Private rollback rehearsal

## Inputs and distribution

Use the [pinned Linux package](solo-practice-lab.md#scope-and-reproducibility)
with the existing engine lock and the verified player storage and team spawns
packages. The [upstream packaging script](https://github.com/yapb/yapb/blob/9b9d4b655898744dcef1f3dfb87bcd4b4554b41e/package.py)
fetches graphs from a moving branch. Keep using the exact archive verified
by the runner. Do not fetch replacement graphs at startup.

- Preserve the [MIT notice](https://github.com/yapb/yapb/blob/9b9d4b655898744dcef1f3dfb87bcd4b4554b41e/LICENSE)
  for YaPB 4.4.957 in any distributed copy. The Linux archive inspected
  here did not include that license file.
- The five rotation graphs matched the Git blobs in the
  [graph database](https://github.com/yapb/graph/tree/e5a3d1025c546d722c9796c56149583c971077c0/graph).
  Preserve creator credits, the original source and the
  [graph license](https://github.com/yapb/graph/blob/e5a3d1025c546d722c9796c56149583c971077c0/LICENSE-GRAPH).
  Identify changes and share distributed adaptations under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
  Restrict a future package to reviewed assets. The lab uses the pinned
  archive without publishing third-party files.

| File | SHA-256 inside the Linux archive |
| --- | --- |
| yapb.so | `624519512b30bde6ce1d2c9937ae39195fcbdb24458614af21e91ac862dda275` |
| de_train.graph | `afec48acabd7f94d63573b46f76e436cb7c0190eb0331d5ad3b82fb2c624db10` |
| de_dust2.graph | `215f7fa0a08c55c95ad68a74d4c17f92960960fab4315598db84482e65a49a18` |
| de_inferno.graph | `f4c71927bcc8ef128deeeae51b716cf213abd4887ea5b045d310a9cc0130d48a` |
| de_nuke.graph | `bb6da7451bd140efef2f13101ae10193e912c34530f85f335df2fe0bdaaa7208` |
| cs_office.graph | `e9c936188fee916d1ecd4dfdb3d2e45c607a2f848830c751751f90524f7d5393` |

## Directory review

Keep the public server bot-free. An idle server must have zero bots.
During training use one clearly labeled opponent, preserve its engine bot
flag, disable simulated latency and never manipulate query replies.
The website's own counts cannot determine how an external ranking treats bots.

| Directory | Evidence and remaining decision |
| --- | --- |
| [FragFPS](https://www.fragfps.com/terms.html) | Forbids deceptive connections and manipulated activity. Its [directory](https://www.fragfps.com/) separates bot counts and has a bot filter. Verify actual classification before counting a trial as successful. |
| [HSZN](https://hszn.ru/legal/terms) | Sections 3.1 and 5.3 cover server queries and prohibit inflated online counts. Confirm whether a labeled training bot affects ranking before a public trial. |
| [CS-Trackers](https://cs-trackers.ru/terms) | Section 6.3.8 concerns automated site access. It does not answer how a game bot is classified. Confirm treatment of labeled opponents before a trial. |

No operator approval was obtained from the directories. No listing changed.

## Local results

The initial runner passed 10 cases on Train and Dust2 with synthetic
participants. Two cold switches used the ordinary private build. Four
mid-drill stops and four guest handoffs exercised both plugin orders.
Ordinary scoring resumed and the local agent accepted the expected
events into temporary SQLite queues without external delivery.

The new rollback case passed all four map and plugin order combinations.
Each run rejected the missing graph and restored the bot-free profile.
All eight synthetic records survived with their post-game timestamps.
An independent fixture check accepted an unchanged vault pair and
rejected a value edit and a timestamp edit in each of the two files.

## Rehearsal boundary

The [optional rollback case](../tools/research/solo-practice/tests/rollback.sh)
runs in a networkless, disposable container. It boots the stable player addon
and ordinary producer, verifies the trial file set, rejects a missing graph,
then exercises the instrumented training stop and ordinary scoring. The
original startup files return without copying old player data back. A
fresh process opens the same vaults. The offline reader compares all
keys, values and timestamps with the closed files before rollback.

## Paired installer rehearsal

The [runner](../tools/research/solo-practice/tests/installer.py) cold-boots
the stable and private builds on Train and exports those same player and
producer binaries and Metamod loader files. It pins the generated inputs
before starting a second networkless container. The disposable Linux root
uses the [paired coordinator](../ops/gameserver/paired-addon-upgrade.py)
with a [private adapter](../tools/research/solo-practice/tests/installer_fixture.py).
It verifies the stable 0.43.0 package, keeps nVault unchanged and stages a
second overlay with the same fixture agent. The receipt binds the package
index. Both the overlay and backup baseline cover the loader, producer,
dictionary, YaPB library, configuration and five rotation graphs.
The marker binds the player plugin and overlay. The original pilot
manifest stays intact.

The 0.42.0 rehearsal passed all 47 original installer tests and six private cases locally.

| Case | Observed result |
| --- | --- |
| Install and reopen | Both guards passed. Each independently rejected edits to the player plugin, producer, Metamod loader, dictionary, YaPB library, configuration and both practice graphs. |
| Broken staged graph | Refused before the first stop. |
| Changed overlay after backup | Returned to the original profile before installing the candidate. |
| Failure after replacing the loader | Reversed the partial installation and started the original profile. |
| Rejection after reopening | Captured the updated data for rollback. Both synthetic vaults retained the new values and timestamps byte for byte. |
| Unexpected YaPB bytes after startup | Retained the pending claim for reconciliation. Both guards refused the altered profile. |

Service control and runtime receipts use the existing fixture adapter.
The startup and backup scripts, local encrypted archive readback and two
native readers execute on the disposable root. The host fixture simulates
off-host transport locally. The earlier engine tests exercise gameplay
separately. No real player data or external storage participates.

The private plan has no public CLI admission. Its temporary file moves
are specific to a disposable root. A public release would require its own
reviewed package, crash recovery procedure, live process checks, directory
decision and separate R3 approval. Keep the LAN-only admission checks.
