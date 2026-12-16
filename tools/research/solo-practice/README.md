# Solo practice guidance

[Practice visuals](practice-visuals.inc) belong to the isolated
[solo lab](../../../docs/solo-practice-lab.md). The public addon and server
do not load this include or its [dictionary](goldsrcops-practice.txt).

| Language | First line | Second line |
| --- | --- | --- |
| RU | Без рейтинга | Голубые линии - граница |
| EN | Unranked practice | Blue boundary lines |

## Controller contract

The controller supplies the active cycle, roster, session IDs, wall count,
zone center, player language and HUD preference. It includes the module
once after those declarations. The module owns the beam sprite precache.
The [test plugin](tests/guidance-test.sma) provides a minimal example.

- Call `InitGuidance()` from plugin initialization. Put the UTF-8 dictionary
  in `addons/amxmodx/data/lang/`.
- Call `StartGuidance()` after the active pair and all four walls are ready.
  Each positive cycle number admits one start. The private chat introduction
  is separate from the HUD preference.
- Call `GuidanceTick(get_gametime())` each frame. The two-line block starts
  at 8% from the left and 63% from the top. It refreshes every 0.90 s on
  the first eligible frame, independently of the 0.30 s beam timer.
  Hiding the HUD stops text refresh and clears the edge warning.
- Call `StopGuidance()` on every exit. Losing admission already stops further
  sends for this cycle. Only the original connection may receive a clear
  for its synchronized warning. Individual Director messages cannot be
  cleared selectively. The compact block expires by itself after a nominal
  0.94 s hold and 0.04 s fade from the last send.

## Run the regression suite

Use Python 3.12+, Docker with Linux amd64 containers, the cached Engine Smoke
archives, the engine image and the 32-bit `steamclient.so` specified in
[the lock file](../../smoke/engine-ci-lock.json). From the repository root,
set `$cache` to the archive directory and `$steamClient` to the library file.

```powershell
python -I -B tools/research/solo-practice/tests/run.py --cache $cache --steam-client $steamClient
```

The runner verifies local inputs, compiles the fixture with warnings as
errors and runs it in a disposable container with no network or published
ports. Expect one `PRACTICE_GUIDANCE=passed failures=0` line with a positive
check count. Missing or duplicate results, engine errors and failed
assertions fail the run.

AMXX formats the actual translations. A controlled clock, simulated slots
and captured HUD calls exercise appearance, refresh, suppressed output,
edge entry and exit, repeated cleanup and slot reuse. The tests check
message parameters and timing. Pixel contrast and the exact client frame
where the last glyph disappears require separate rendering evidence.
