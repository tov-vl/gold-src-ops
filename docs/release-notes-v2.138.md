# v2.138.0 - Public server counts

The [home page](https://goldsrcops.com/) and [play guide](https://goldsrcops.com/play?lang=en) now show human players, bots and free slots next to total occupancy in Russian and English. The [public API](https://api.goldsrcops.com/api/public/server) keeps `players` as occupied slots and adds `humanPlayers`, `bots` and `freeSlots`.

When the server omits its bot count, the site shows unknown human and bot counts. Free slots remain available for a valid current total.

This release updates API and Web. The game server stays bot-free.

[GitHub Release](https://github.com/tov-vl/gold-src-ops/releases/tag/v2.138.0) | [Verification](v2.138-public-counts.md)
