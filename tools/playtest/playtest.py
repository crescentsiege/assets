#!/usr/bin/env python3
"""Build, sign and run the local Crescent playtest on Linux."""
import argparse
import csv
import fcntl
import functools
import hashlib
import http.server
import json
import os
from pathlib import Path
import platform
import re
import secrets
import shlex
import shutil
import socket
import signal
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PROGRAMS = ("cs-client", "cs-launcher", "cs-pack", "cs-server")
DEFAULT_STATE = Path.home() / ".local/state/crescent-playtest"
ACCOUNTS = {"SedgePilot": 0, "FerryClerk": 2}


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def output(*args, **kwargs):
    return run(*args, capture_output=True, text=True, **kwargs).stdout.strip()


def under_home(path):
    path = path.expanduser().resolve()
    if not path.is_relative_to(Path.home().resolve()) or path == Path.home().resolve():
        raise ValueError(f"Choose a directory inside your home: {path}")
    return path


def exclusive(path):
    lock = path.open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close()
        raise ValueError(f"A playtest is already using {path.parent}") from None
    return lock


def check_ports(port):
    sockets = []
    try:
        for number in range(port, port + 3):
            listener = socket.socket()
            sockets.append(listener)
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", number))
    finally:
        for listener in sockets:
            listener.close()


def project_origin():
    result = subprocess.run(["git", "-C", ROOT, "remote", "get-url", "origin"],
                            capture_output=True, text=True)
    return result.stdout.strip().rstrip("/") if result.returncode == 0 else ""


def realm_links(origin):
    url = urlsplit(origin)
    if url.scheme not in ("https", "http") or not url.hostname or url.username or url.password:
        return ""
    assets = origin.removesuffix(".git")
    org = assets.rsplit("/", 1)[0]
    return f'website = {json.dumps(org)}\nsupport = {json.dumps(assets + "/issues")}\n'


def install_engine(args, state):
    revision = args.engine_commit
    if revision is not None and not re.fullmatch(r"[a-fA-F0-9]{7,40}", revision):
        raise ValueError("Supply a Git commit hash of 7 to 40 hex digits")
    checkout = args.engine_checkout
    if checkout:
        checkout = checkout.expanduser().resolve()
        revision = revision or "HEAD"
        commit = output("git", "-C", checkout, "rev-parse", "--verify", revision + "^{commit}")
        if output("git", "-C", checkout, "rev-parse", "HEAD") != commit or output(
            "git", "-C", checkout, "status", "--porcelain", "--untracked-files=normal"
        ):
            raise ValueError("--engine-checkout must be a clean checkout at the requested commit")
    else:
        origin = project_origin()
        if not origin:
            raise ValueError("Configure the assets origin or supply --engine-checkout")
        engine = origin.rsplit("/", 1)[0] + "/crescentsiege.git"
        checkout = state / "engine"
        if not checkout.exists():
            with tempfile.TemporaryDirectory(dir=state) as tmp:
                clone = Path(tmp) / "engine"
                run("git", "clone", "--no-checkout", engine, clone)
                clone.rename(checkout)
        else:
            run("git", "-C", checkout, "remote", "set-url", "origin", engine)
        if revision is None:
            run("git", "-C", checkout, "fetch", "origin", "main")
            revision = "FETCH_HEAD"
        elif subprocess.run(["git", "-C", checkout, "cat-file", "-e", revision + "^{commit}"],
                          stderr=subprocess.DEVNULL).returncode:
            run("git", "-C", checkout, "fetch", "origin")
        commit = output("git", "-C", checkout, "rev-parse", "--verify", revision + "^{commit}")
        run("git", "-C", checkout, "checkout", "--detach", commit)
    binaries = state / "bin" / commit
    if not binaries.exists():
        target = under_home(Path(os.environ.get("CARGO_TARGET_DIR", state / "target")))
        run("cargo", "build", "--release", "--locked", "--target-dir", target,
            *[arg for program in PROGRAMS for arg in ("-p", program)], cwd=checkout)
        binaries.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=binaries.parent) as tmp:
            dest = Path(tmp) / "bin"
            dest.mkdir()
            for program in PROGRAMS:
                run("strip", "-o", dest / program, target / "release" / program)
            dest.rename(binaries)
    manifest = tomllib.loads((checkout / "crates/cs-client/Cargo.toml").read_text())["package"]
    version = manifest["version"]
    if isinstance(version, dict):
        version = tomllib.loads((checkout / "Cargo.toml").read_text())["workspace"]["package"]["version"]
    return binaries, commit, version


def signing_key(pack, state, kind):
    keydir = state / (kind + "-signing")
    if not keydir.exists():
        with tempfile.TemporaryDirectory(dir=state) as tmp:
            pair = Path(tmp) / "pair"
            pair.mkdir()
            entry = output(pack, "keygen", "--out", pair / "secret.pem").splitlines()[-1]
            tomllib.loads("public = " + entry)
            (pair / "public.toml").write_text(entry)
            pair.rename(keydir)
    return keydir / "secret.pem", (keydir / "public.toml").read_text()


def tls(state):
    dest = state / "tls"
    if not dest.exists():
        with tempfile.TemporaryDirectory(dir=state) as tmp:
            certs = Path(tmp) / "tls"
            certs.mkdir()
            def openssl(*args):
                run("openssl", *args, cwd=certs, stdout=subprocess.DEVNULL)
            openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "3650",
                    "-subj", "/CN=Crescent playtest CA", "-addext", "basicConstraints=critical,CA:TRUE",
                    "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                    "-keyout", "ca.key", "-out", "ca.crt")
            openssl("req", "-new", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=localhost",
                    "-keyout", "server.key", "-out", "server.csr")
            (certs / "extensions").write_text(
                "basicConstraints=critical,CA:FALSE\nsubjectAltName=DNS:localhost,IP:127.0.0.1\n"
                "extendedKeyUsage=serverAuth\nkeyUsage=digitalSignature,keyEncipherment\n")
            openssl("x509", "-req", "-in", "server.csr", "-CA", "ca.crt", "-CAkey", "ca.key",
                    "-CAcreateserial", "-days", "365", "-extfile", "extensions", "-out", "server.crt")
            certs.rename(dest)
    run("openssl", "x509", "-in", dest / "server.crt", "-checkend", "0", "-noout")
    return dest


def fingerprint(folder):
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            digest.update(os.fsencode(path.relative_to(folder)) + b"\0")
            with path.open("rb") as stream:
                digest.update(hashlib.file_digest(stream, "sha256").digest())
    return digest.hexdigest()


def pack_cache(pack, source, cache):
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=cache.parent) as tmp:
            built = Path(tmp) / "store"
            # A second playtest on this checkout can share the packer in sequence.
            with (ROOT / "package/package.toml").open("rb") as slot:
                fcntl.flock(slot, fcntl.LOCK_EX)
                run(pack, "build", source, "--out", built)
            built.rename(cache)
    return cache


def client_package(binaries, state, version, native):
    probe = output(binaries / "cs-client", "--formats")
    formats = json.loads(probe)
    if not native and "profile_api" in formats:
        if set(formats) != {"format", "kinds", "profile_api"}:
            raise ValueError("Unknown client format fields. Check engine #33 and --native-formats.")
        del formats["profile_api"]
        probe = json.dumps(formats)
    key = hashlib.sha256(probe.encode()).hexdigest()[:16]
    name = "client.linux-x86-64"
    cache = state / "packages" / (name + "-" + binaries.name + "-" + key)
    with tempfile.TemporaryDirectory(dir=state) as tmp:
        source = Path(tmp)
        (source / "bin").mkdir()
        os.link(binaries / "cs-client", source / "bin/cs-client")
        (source / "formats.json").write_text(probe + "\n")
        (source / "package.toml").write_text(
            f'name="{name}"\nversion="{version}"\n[kinds]\nraw=["**"]\n[roles]\nclient=["**"]\n')
        return pack_cache(binaries / "cs-pack", source, cache), name


def blob(store, digest):
    if not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid blob hash in package")
    return store / "blobs" / digest[:2] / digest


def publish(pack, store, name, version, key, realm, number, public, client=False):
    args = ["--client-minimum", version, "--client-recommended", version] if client else []
    run(pack, "release", "--out", store, "--realm", realm, "--channel", "live", "--number",
        str(number), "--created", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "--package", f"{name}@{version}", *args)
    release = store / "channels/live.release"
    run(pack, "sign", release, "--key", key)
    digest = (store / f"packages/{name}/{version}.manifest").read_text().strip()
    manifest = json.loads(output("zstd", "-dc", blob(store, digest)))
    blocked = set((store / "server-only.txt").read_text().splitlines())
    hashes = {digest} | {a["hash"] for a in manifest["assets"] if a["role"] != "server"}
    if hashes & blocked:
        raise ValueError("Public and server-only blob lists conflict")
    for h in hashes:
        dest = blob(public, h)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.link(blob(store, h), dest)
    (public / "channels").mkdir()
    for f in (release, release.with_suffix(".release.sig")):
        shutil.copyfile(f, public / "channels" / f.name)


def provision(server, config, state):
    run(server, "--config", config, "migrate")
    listing = output(server, "--config", config, "account", "list")
    accounts = {row["name"]: int(row["gm_level"]) for row in csv.DictReader(listing.splitlines(), delimiter="\t")}
    for name, level in ACCOUNTS.items():
        pw = state / (name + ".pw")
        if name not in accounts:
            if not pw.exists():
                pw.write_text(secrets.token_urlsafe(18) + "\n")
            run(server, "--config", config, "account", "create", name, "--password-file", pw)
        elif not pw.is_file():
            raise ValueError(f"Missing password file for existing account {name}: {pw}")
        if accounts.get(name, 0) != level:
            run(server, "--config", config, "account", "set-gm", name, str(level))


def serve(state, public, certs, binaries, port, realm_id):
    class PlaytestFiles(http.server.SimpleHTTPRequestHandler):
        def log_message(self, pattern, *args):
            with (state / "https.log").open("a") as stream:
                print(self.log_date_time_string(), pattern % args, file=stream)

    handler = functools.partial(PlaytestFiles, directory=public)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certs / "server.crt", certs / "server.key")
    server = binaries / "cs-server"
    config = state / "server.toml"
    link = f"csrealm://127.0.0.1:{port}/{realm_id}"
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        with (state / "server.log").open("a") as log, subprocess.Popen(
                [server, "--config", config, "run"], stdout=log, stderr=log) as child:
            try:
                for _ in range(120):
                    if child.poll() is not None:
                        raise ValueError(f"Server exited during startup. See {log.name}")
                    if (state / "server.sock").exists() and subprocess.run(
                        [server, "--config", config, "status"], capture_output=True, timeout=5
                    ).returncode == 0:
                        break
                    time.sleep(.5)
                else:
                    raise ValueError(f"Server did not become ready. See {log.name}")
                (state / "launch.json").write_text(json.dumps([str(binaries / "cs-launcher"), link]))
                command = [str(Path(__file__).resolve()), "launch", "--state", str(state)]
                print(f"\nRealm link: {link}\nLauncher command: {shlex.join(command)}"
                      f"\nSecond launcher: {shlex.join(command + ['--second'])}", flush=True)
                for name, level in ACCOUNTS.items():
                    print(f"{name} ({'GM' if level else 'player'}), password file: {state / (name + '.pw')}")
                print("Keep this terminal open. Ctrl-C stops both servers.", flush=True)
                if child.wait() != 0:
                    raise ValueError(f"Game server exited. See {log.name}")
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        child.kill()
                httpd.shutdown()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", choices=["start", "launch"], default="start")
    parser.add_argument("--engine-commit", help="pin a commit; defaults to the local checkout or engine main")
    parser.add_argument("--engine-checkout", type=Path, help="read an existing clean checkout at that commit")
    parser.add_argument("--state", type=Path, default=DEFAULT_STATE)
    parser.add_argument("--port", type=int, default=29460, help="HTTPS port; login and world use the next two")
    parser.add_argument("--native-formats", action=argparse.BooleanOptionalAction, default=True, help="ship the complete client format probe")
    parser.add_argument("--second", action="store_true", help="launch with separate player settings and cache")
    args = parser.parse_args()
    os.umask(0o077)
    state = under_home(args.state)
    state.mkdir(parents=True, exist_ok=True)
    if state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
        raise ValueError(f"Use a private directory owned by you (mode 0700): {state}")
    if args.mode == "launch":
        launcher, link = json.loads((state / "launch.json").read_text())
        env = dict(os.environ, SSL_CERT_FILE=str(state / "tls/ca.crt"))
        for key in ("CONFIG", "DATA", "CACHE", "STATE"):
            env[f"XDG_{key}_HOME"] = str(state / ("second" if args.second else "first") / key.lower())
        os.execve(launcher, [launcher, link], env)
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("This playtest publishes a linux-x86-64 client")
    if not 1024 <= args.port <= 65533:
        raise ValueError("Choose a base port in 1024..65533")
    with exclusive(state / "run.lock"), tempfile.TemporaryDirectory(dir=state) as public_path:
        check_ports(args.port)
        binaries, commit, version = install_engine(args, state)
        pack = binaries / "cs-pack"
        certs = tls(state)
        secret, pub = signing_key(pack, state, "content")
        build_secret, build_pub = signing_key(pack, state, "build")
        source = ROOT / "package"
        package = tomllib.loads((source / "package.toml").read_text())
        content = pack_cache(pack, source, state / "packages" / (commit + "-" + fingerprint(source)))
        builds, client_name = client_package(binaries, state, version, args.native_formats)
        counter = state / "release-number"
        number = int(counter.read_text()) + 1 if counter.exists() else 1
        counter.with_suffix(".next").write_text(str(number))
        counter.with_suffix(".next").replace(counter)
        public = Path(public_path)
        template = ROOT / "src/realm/dev/crescent-dev.csrealm.in"
        realm_id = tomllib.loads(template.read_text())["id"]
        address = f"https://127.0.0.1:{args.port}"
        realm = state / (realm_id + ".csrealm")
        realm.write_text(template.read_text() + realm_links(project_origin())
                         + f'\nchannel="live"\ncontent_url="{address}/content"\n'
                         f'build_url="{address}/builds"\ncontent_keys=[{pub}]\nbuild_keys=[{build_pub}]\n'
                         f'login={{host="127.0.0.1", port={args.port + 1}}}\n')
        publish(pack, content, package["name"], package["version"], secret, realm_id, number, public / "content")
        publish(pack, builds, client_name, version, build_secret, "builds", number, public / "builds", client=True)
        run(pack, "verify", content, "--realm-file", realm, "--channel", "live")
        build_realm = state / "build-verification.csrealm"
        build_realm.write_text(f'id="builds"\nname="Playtest builds"\nchannel="live"\n'
                               f'content_url="{address}/builds"\nbuild_url="{address}/builds"\n'
                               f'content_keys=[{build_pub}]\nbuild_keys=[{build_pub}]\n'
                               f'login={{host="127.0.0.1", port={args.port+1}}}\n')
        run(pack, "verify", builds, "--realm-file", build_realm, "--channel", "live")
        shutil.copyfile(realm, public / realm.name)
        shutil.copyfile(ROOT / "src/realm/dev/news.json", public / "content/news.json")
        q = lambda path: json.dumps(str(path))
        config = state / "server.toml"
        config.write_text(
            f'[login]\naddress="127.0.0.1"\nport={args.port+1}\n[world]\naddress="127.0.0.1"\nport={args.port+2}\n'
            f'[tls]\ncert={q(certs/"server.crt")}\nkey_file={q(certs/"server.key")}\n[content]\npath={q(content)}\n'
            f'realm_file={q(realm)}\nrealm="{realm_id}"\nchannel="live"\n[storage]\npath={q(state/"game.sqlite")}\n'
            f'[server]\nstatus_socket={q(state/"server.sock")}\nshutdown_countdown="0s"\n')
        provision(binaries / "cs-server", config, state)
        serve(state, public, certs, binaries, args.port, realm_id)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        main()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f"Playtest: {error}")
