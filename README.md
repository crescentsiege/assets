# Crescent Siege content

This repository contains `crescent.base`, the playable world and rules for Crescent Siege. Players can join the Lunar Accord or Solar Dominion, follow the river settlements from Bellwater to the Weir, advance four classes to level 30, and take part in clan and nation warfare. The package includes the zones, characters, equipment, quests, sounds, interface and server gameplay data.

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
./tools/playtest/playtest.py start --engine-checkout ../engine
# Second terminal
./tools/playtest/playtest.py launch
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
