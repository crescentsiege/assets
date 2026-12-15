# Local Crescent Siege playtest

The playtest starts a Linux x86-64 realm, serves a signed content release and client build over local HTTPS, and opens the launcher against that realm.

## Start and play

Install Git LFS, Python 3.11 or newer, rustup, a C/C++ toolchain, pkg-config, GNU strip, OpenSSL and zstd. The Linux build also needs the engine’s audio and window-system development libraries. The client needs a graphical session and Vulkan support. Run from a normal user account in the assets checkout.

```sh
git lfs pull
./tools/playtest/playtest.py start --engine-checkout ../engine --state "$HOME/.local/state/crescent-twinlight-dawn"
```

Use a new state directory for Twinlight. Do not reuse a database from the earlier campaign. Use a clean local engine checkout. Without `--engine-checkout`, the script fetches engine main from the same organisation as the assets origin. Use `--engine-commit <hash>` to select a particular compatible revision. The first run builds four programs and creates two signed releases. Later runs reuse cached programs and packages. To reuse existing Cargo outputs, set `CARGO_TARGET_DIR` to a target directory under your home.

In a second terminal, run the printed launcher command, accept the local realm, then choose **Install** and **Play**. For this save directory run

```sh
./tools/playtest/playtest.py launch --state "$HOME/.local/state/crescent-twinlight-dawn"
```

Sign in as **SedgePilot** for ordinary play. Run `./tools/playtest/playtest.py launch --state "$HOME/.local/state/crescent-twinlight-dawn" --second` for a separate launcher profile and sign in as **FerryClerk** for GM level 2. The hosting terminal prints the path to each password file. Both nations begin in Bellrest. Right-click Lio near the bell tower, follow the pennants to Tavi and look for waxwing moths northwest of the village. Press **I** for inventory. The fourth quest ends at Pella’s stall west of the tower. Visit Orin at the east forge next. Leave two empty spaces for his clothes and equip both pieces. Talk to Nara to start the ridge patrol. The party lesson can be finished solo. Each traveller should take a bell pin from a ram and a clapper from Hushback.

## Ports and saved state

The default realm link is `csrealm://127.0.0.1:29460/crescent-dev`. HTTPS uses the selected base port, login uses base + 1, and the world uses base + 2. Use `--port 29560` if the default ports are occupied. The launcher command trusts the local CA for this session.

Ctrl-C in the hosting terminal stops the game and file servers. Player progress, passwords, TLS credentials, signing keys, logs and cached packages stay in the selected state directory, here `~/.local/state/crescent-twinlight-dawn/` (mode 0700). Each launcher has its own settings and installation. To start a separate world, pass a new directory under your home with `--state`. Use the same directory when launching, or copy the command printed by the host.
