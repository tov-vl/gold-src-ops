# First-spawn screenshot replay

`late-class-menu.bmp.gz` is a 1920×1200 BMP projection of the retained
`CHOOSE A CLASS` frame from the 2026-12-04 acceptance work. SHA-256 of the
original frame is `34339F4755D27BD8809F1C5B489A14A8A2E21F72C47A15E15E82B827EA79E61A`.
SHA-256 of the decompressed projection is
`BCA29A3B9121A9751ED26CEEDA24B5266ED753A52C20C819FB3EBEE263CF1F70`.

The projection keeps pixels matching the classifiers' color ranges in the
menu title, first option, auto-select label and live weapons-menu text. All
other pixels are black, including the scene and chat. The replay verifies that
a class button matching its initial layout still cannot claim or send input
when the underlying weapons menu shows that the player has spawned.

`russian-first-spawn-menu.bmp.gz` projects the Russian weapons menu from the
2026-12-04 first-spawn deadline frame. SHA-256 of the original is
`1A8F1F268BEB1D0B96B017C79D7D968D73E709B1485B8369B3FF95F387C8CB02`.
SHA-256 of the decompressed projection is
`A51B84A4863E64F60AE11F08889413FB0647F3BD477E6C2CC53544F55069FE3E`.

The projection keeps candidate title and white text pixels inside the six
reviewed regions. It omits the surrounding scene and chat. The replay verifies
that the dimmer title still confirms spawn, and that a missing weapon label
or unexpected yellow pixels still make the fallback reject the frame.

`russian-first-spawn-bright-background.bmp.gz` projects the Russian weapons
menu from the 2026-12-05 public first-spawn deadline frame. The original
SHA-256 is `3679E188029DC13F269A850783FC069DC87DC4B50823DBDA0C3C5C025A8F624E`.
The decompressed projection SHA-256 is
`EE4FDC7B552CCAE437BB64B2468B2F14535AA6FD6D5741E1CD2917B2AD1D47E3`.

The projection keeps candidate title, bright-background and white text pixels
inside the six menu regions. It omits the surrounding scene and chat. The
replay confirms spawn under localized glare and rejects one-sided glare,
glare spanning the title and a missing weapon label.

`russian-first-spawn-ak47.bmp.gz` projects the Russian weapons menu from
the 2026-12-06 public first-spawn deadline frame. The original SHA-256 is
`4256AF8D50239EA2177A4E232410857DC18B2A646171303373B9A54B821F3FF6`.
The decompressed projection SHA-256 is
`45A73FD4957D5C1AC9641DE75E746719D36950B71EAFECB84D6B1D86080E1F1E7`.

The projection keeps candidate title, bright-background and white text
pixels in the six menu regions, including near-white pixels in the AK-47
label. The scene and chat are omitted. On this frame, the AK-47 label has
238 of 272 exact-white pixels and 246 matches with a per-channel minimum of
251. The replay verifies that this closes initial selection admission and
rejects dim text, a bright background and a dimmed adjacent label.
