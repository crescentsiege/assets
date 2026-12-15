![Crescent Siege — a crescent and water gauge beside the gates of Siltglass Weir. Title banner with concept art.](media/crescent-siege.webp)

# Crescent Siege

Crescent Siege is an open-source online RPG. Someone has stolen the clapper from Bellrest’s dawn bell. Travellers from the Lunar Accord and the Solar Dominion start together in Twinlight Vale. Look for Lio below the tower, follow the red pennants to Captain Tavi and find out what stirred up the moths.

The walkable valley spans about 400 metres in each direction. Follow the two road loops from Bellrest to Glasswater and the Crown Elm. Ten quests lead from Lio’s missing bell rope to Hushback at Split Crown. Wear the clothes Orin fits for you and take field dressings for the climb. See [the playtest guide](tools/playtest/README.md) and [work still in progress](docs/gaps.md). Start in a new save directory. The village has moved since the first playtest. The default window is 1600 × 900.

## Gallery from the earlier campaign

The images below show the [archived river campaign](archive/README.md). Its zones, contracts and battles are retired.

| **Bellwater Reach** | **Stillmere Quay** |
| --- | --- |
| ![In-game view of travellers and market stalls around the well on Bellwater Green](media/bellwater-green.webp) | ![In-game view along the Stillmere waterfront, with a Lunar traveller, moored boats and the limestone weigh house](media/stillmere-quay.webp) |
| Meeting by the well on Bellwater Green, where Pella Reed keeps her stall. | A Lunar traveller on the quay, with the weigh house and boat landing behind her. |
| **Embercut Court** | **Equipment** |
| ![In-game view of a Solar warrior using Gate Step beside the court smith](media/gate-step.webp) | ![In-game inventory showing a traveller with a drawn blade and a filled pack](media/travel-pack.webp) |
| A Solar warrior uses Gate Step at the Cistern Stair. | Equipped armour and a blade on the left, the contents of the travel pack on the right. |

## Concept art

| The crossing at Siltglass Weir | The Third Light |
| --- | --- |
| ![Concept art of the two nations facing each other across a chain-operated river gate](media/crossing.webp) | ![Concept art of a copper lantern glowing above the plank causeway in Lantern Fen](media/third-light.webp) |
| **Concept art.** Lunar standards and Dominion banners meet above the open spillway. | **Concept art.** The lamp house comes back to life in this painting from the Lantern Fen journal. |

## People of the river

![Four character model renders, from left to right: Moon Herald, Bridge Smith, Sun Herald and Court Banker](media/people-of-the-river.webp)

From left, Sela Oren and Harl Tern of Stillmere, then Korr Issan and Orra Dask of Embercut. These are model renders of the heralds, smith and banker players met in the two home towns. [Image credits and provenance](CREDITS.md#readme-gallery)

## Requirements

Use Git LFS to download the meshes, textures, audio and fonts. Keep a compatible checkout of the engine repository, `crescentsiege/crescentsiege`, alongside this one. The examples below use `../engine`. Building the engine requires rustup with the toolchain pinned in its `rust-toolchain.toml`, a C/C++ toolchain, and the engine’s platform development libraries. The game server runs on Linux and needs persistent storage for SQLite. On Linux the client and viewer need a graphical session and a Vulkan-capable GPU and driver.

## Build the package

From this checkout, fetch the binary sources, build the programs in the engine checkout, then pack the game data. The output directory must be outside `package/`.

```sh
git lfs install --local
git lfs pull
(cd ../engine && cargo build --locked --release -p cs-pack -p cs-server -p cs-client -p cs-launcher)
export PATH="$(cd ../engine/target/release && pwd):$PATH"
cs-pack build package/ --out out/realm-1/
cs-pack inspect out/realm-1/ --package crescent.base@0.1.0
```

## Quick local playtest

On Linux x86-64, the playtest script prepares a signed realm on loopback with a player account and a GM account. It prints the launcher command, realm link and paths to the passwords. Keep the first terminal open and run the launcher in a second terminal.

```sh
./tools/playtest/playtest.py start --engine-checkout ../engine --state "$HOME/.local/state/crescent-twinlight-dawn"
# Second terminal
./tools/playtest/playtest.py launch --state "$HOME/.local/state/crescent-twinlight-dawn"
```

Choose **Install**, then **Play**. The default ports are 29460 for HTTPS, 29461 for login and 29462 for the world. Ctrl-C in the first terminal stops the realm. [Playtest requirements, accounts and controls](tools/playtest/README.md)

## Host a realm

1. **Sign the content.** Create a private signing directory on the publishing machine. Generate the key once and save the public key entry printed by `keygen`. For example, after the package build above:

   ```sh
   install -d -m 700 "$HOME/.config/crescent"
   cs-pack keygen --out "$HOME/.config/crescent/content.pem"
   cs-pack release --out out/realm-1 --realm river --channel live --number 1 \
     --created "$(date -u +%FT%TZ)" --package crescent.base@0.1.0
   cs-pack sign out/realm-1/channels/live.release --key "$HOME/.config/crescent/content.pem"
   ```

2. **Prepare the launcher’s realm file.** In `river.csrealm`, set `id = "river"`, a display name, `channel = "live"`, the HTTPS `content_url`, the public `content_keys` and the login host and port. For self-hosted client builds, supply a signed client build channel, its `build_url` and its separate public `build_keys`. Verify with `cs-pack verify out/realm-1 --realm-file river.csrealm`. Serve the realm file over HTTPS. For example, a file at `https://play.example.org/river.csrealm` opens in the launcher as `csrealm://play.example.org/river`.

3. **Publish the downloads.** Keep the complete release store on the game host. On the HTTPS host, upload public blobs and manifest blobs first, excluding the hashes in `server-only.txt`. Publish the signed channel files last. Enable byte-range requests and serve the stored bytes without HTTP content encoding. The optional launcher news is in [news.json](src/realm/dev/news.json).

4. **Configure the server.** In `server.toml`, set the login and world TCP addresses and ports, a TLS certificate chain and key, `[content].realm_file`, `[content].release_dir` pointing to the complete signed store, and `[storage].path` pointing to a writable SQLite file. The world address must be reachable by players. Allow HTTPS and the configured game ports through the firewall. The engine checkout’s `docs/hosting.md` includes example configuration, TLS requirements, client build publishing, and systemd and container deployment.

5. **Provision and start.** Run these commands as the server’s service user. Supply the account password on standard input. Grant GM privileges only to the operator account.

   ```sh
   cs-server --config server.toml check-content
   cs-server --config server.toml migrate
   cs-server --config server.toml account create RealmKeeper
   cs-server --config server.toml account set-gm RealmKeeper 2
   cs-server --config server.toml run
   ```

For an update, build into a new directory, increment the release number, sign, verify and publish. Point the server at the new complete store, run `check-content`, then restart. Keep the previous release available during the change. For an online SQLite backup, run `cs-server --config server.toml backup /path/to/new-backup.sqlite`. Verify the copy with `sqlite3 /path/to/new-backup.sqlite 'PRAGMA integrity_check;'`, then keep a copy on separate storage.

## Licences and contributing

The original content is licensed under [CC BY 4.0](LICENSE). Bundled fonts are licensed under SIL OFL 1.1, with a licence notice beside each font. [Credits and source provenance](CREDITS.md)

Editable sources and generators are in `src/`. Export package inputs under `package/` and record authorship, sources and licences in the adjacent `provenance.toml`. Run `tools/check` to check budgets, references, reproducibility and packing before submitting a change.

### Measure a folder package

Run `python3 tools/measure_quality.py package/` with Python 3.11 or newer. It reads the folder package directly using the standard library. It accepts folder tables and compiled `.cstbl` files, and reads placement, terrain and walk data from the corresponding package binaries or available zone and terrain recipes. The 50 m regions are estimates from road-labelled cells, respawn areas, starts and binds. The JSON lists the tables found and the area and count for each region. It writes `quality.md` and `quality.json` in the current working directory. Run it outside the input folder so the reports stay out of the package. The reader decodes embedded `EXT_meshopt_compression` attribute, triangle and index streams, including the three attribute filters. Unreadable accessors appear in `unresolved` with their asset path and reason. Geometry counts come from metadata, while density excludes any primitive whose attributes or indices fail to decode. The Markdown summary gives the distributions and measurement definitions. Follow each model’s `animation_library` key into `animations` in the JSON for its individual clips. Run `python3 tools/test_measure_quality.py` to check the small fixture independently.
