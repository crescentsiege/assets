# The river campaign

This is the world that preceded Twinlight Vale. The last complete version is assets `b6572c08`. Only the top-level `package/` is built for players. Keep this directory out of the packer's input.

## What lived here

| ID | Scene | Role | Contracts | Shops |
|---|---|---|---:|---|
| 1 | Bellwater Reach | Market green, forest trail and ridge road | 9 | 1, 2 |
| 2 | Sedge Ferry | Ferry crossing, lockkeeper, rope landing and lower banks | 9 | 3–5 |
| 3 | Siltglass Weir | Nation battle and castle siege over three crossings | 1 | — |
| 4 | Lower Spillway | Scheduled waves during the drawdown | 1 | — |
| 5 | Chalkbank Reach | Quarry road, scales and class trials | 14 | 6, 7 |
| 6 | Lantern Fen | Lamp pools, towpath and Inkfen Narrows | 12 | 8, 9 |
| 7 | Copper Sluices | Splitter works, settling pans and deep trade routes | 19 | 10, 11, 16, 17 |
| 8 | Siltglass Outer Terrace | High works, toll road and clan battle ground | 21 | 12–15 |
| 9 | Stillmere Quay | Lunar home, first contracts and selection scene | 16 | — |
| 10 | Embercut Court | Solar home, first contracts and selection scene | 16 | 1 |
| 11 | Measured Ground | Instanced duel field, using `measure.cszsrv` | 0 | — |
| 12 | Sounding Court | Arena stadium, using `court.cszsrv` | 0 | — |

The two instances used one `match-court` map and walk mask. The twelve server records together refer to eleven maps, 118 contracts, 163 step variants and 17 shops.

## Reuse and checks

Start with `package/tables/zones.toml` here. Each row links the scene, server record and environment. The terrain descriptor points to the elevation samples, painted material transitions and distant colour. The server record specifies the walk grid, arrivals, events and spawns. Follow the template IDs into the NPC, quest and shop tables. The old profile retains nation starts, camera cuts, contest settings and campaign rules.

The earlier maps’ dedicated prop and terrain folders live under `archive/package/obj/` and `archive/package/terrain/` with their original provenance. Shared models, eight prop texture sheets, sound, fonts and tiles remain in the live package. The music folder holds the earlier scores. The former field recordings and loops are in `archive/package/sound/ambience/`. The Vale uses the four Reach loops and the weather pair. In shared folders the original provenance may cover files on both sides of the move. Reconstruct the two halves together to run their original generators. The Vale samples object families in their original order to keep placements stable.

The unused resident and creature looks are in `archive/package/npc/`. The former quest text, destination names and guide entries remain under `archive/package/strings/en/`. The overlay restores their tables, animation bindings and NPC budgets together.

The earlier source recipes under the top-level `src/` still describe this campaign. This folder includes the versions of the generators and layouts that diverged at the reset. The provenance paths use the root of the reconstructed tree.

Run `python3 tools/check_archive.py` from the repository root. It recreates the old tree in a temporary directory, overlays this snapshot on the shared assets and checks the combined provenance before running the old campaign checks. Use a separate checkout of `b6572c08` for authoring an older scene. Running older zone generators directly against the live package can restore retired files.
