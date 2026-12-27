# Public pages, connection actions and game activity

Run one read-only comparison for the [JOIN-5 review](../../../docs/v2.141-play-actions.md#first-full-week).
The output is for the operator. Page requests, browser actions, game
polls, events and disconnections have no common visitor key. Do not
divide them to estimate conversion or credit a directory for a player.

## Run

Use the reviewed checkout with Python 3.11 or newer and OpenSSH. The
private profile is a JSON object with `acceptance.sshConfig` (absolute
path), `acceptance.controlPlaneAlias`, `acceptance.gameAlias` and
`sshConfigSha256`. Use a trusted, self-contained SSH configuration with
pinned host keys. Obtain the profile SHA-256 separately from the owner.
Keep both files and all output outside tracked paths. No passwords or
application credentials belong in the profile.

The two existing operator routes must support noninteractive
`sudo -n python3 -I -B` for the reviewed readers. They return only
fixed counters, flags or status codes. The control plane reads local
Docker logs, the local Prometheus endpoint and PostgreSQL through
the database container. The game host reads its service journal.
There is no deployment, scheduled job, public request or client launch.

From the repository root in PowerShell, with `$profilePath` and
`$profilePin` set privately, read the first complete Moscow week after
the control probes.

```powershell
python -I -B tools/research/engagement/report.py read `
  --profile $profilePath --profile-sha256 $profilePin `
  --start 2026-12-28T00:00:00+03:00 --end 2027-01-04T00:00:00+03:00 `
  --out artifacts/engagement/week
```

Choose a new directory. Use explicit offsets and whole hours (1-168)
between minute boundaries. Allow time for samples and log entries after
the end. About 30 minutes is a practical first check. The comparison
time stays fixed. Events use `[start, end)` and Prometheus uses
`(start, end]`. The end above is `2027-01-03T21:00:00Z`.

```powershell
python -I -B tools/research/engagement/report.py verify artifacts/engagement/week
python -I -B tools/research/engagement/test_report.py
```

Both commands are offline. Verification validates the JSON projection,
rebuilds the Russian Markdown and compares the bytes of both files and
`SHA256SUMS`. Use the same tool revision. The manifest detects local
changes but does not authenticate the hosts or guarantee completeness.

| Exit | Meaning |
| --- | --- |
| 0 | All four coverage checks passed and the report reproduced. |
| 2 | A saved report reproduced with incomplete or unknown coverage. Invalid CLI syntax also exits 2 without a report. |
| 1 | The run stopped. Check local inputs, checkpoint consistency or output integrity. |

## Read the result

- **Pages.** Only GETs for the public home page, `/play` and
  `/leaderboard` are considered. Redirects and errors stay separate.
  A browser-like 200 response requires a browser signature and an HTML
  or document signal without a recognized automation marker. This is a
  heuristic. A missing referrer does not establish a direct visit.
  Language describes the guide URL. No raw address, header, URL or
  search term is included in the projection.
- **[Actions](../../../docs/observability.md#public-play-actions).**
  Require a continuous Web process, a successful scrape target and one
  series per action with no resets and the expected 15-second samples
  (40,320 per week). Otherwise all five estimates are withheld. Prometheus
  extrapolates increases. Collector scrapes cannot prove that every Web
  export or browser report arrived. Check known tests and export incidents
  separately before interpreting a zero.
- **Game.** One read-only snapshot counts distinct minutes, extra and
  failed polls, uncertain populations and received round ends. Occupancy
  subtracts reported bots. Multiple server IDs in the interval invalidate
  that source. Short visits can fall between polls. Missing events do
  not prove that no round took place.
- **Journal.** Count generic disconnect markers only. Require records
  before and after the interval and in every hour. A disconnect cannot
  establish a reason or a person's identity. These coverage checks do
  not rule out short interruptions within an hour.

## If proxy logs rotate

The report estimates one week's logical log volume from covered hours.
Driver framing, compression, traffic changes and container replacement
affect the actual horizon. Consider taking an intermediate report with
the same start, an earlier end (for example `2027-01-01T00:00:00+03:00`)
and `--out artifacts/engagement/midweek`. Use the same checkout, profile
and hosts. Add `--checkpoint artifacts/engagement/midweek` to the final read.

Only previously covered Caddy hours can fill gaps. Overlap must match,
and partial rows must be subsets of the earlier counts. Conflicts stop
the run. Hours are never added twice. The other three sources are read
over the full window. Do not combine independent Prometheus increases
or use the checkpoint to turn an unavailable source into a zero.
