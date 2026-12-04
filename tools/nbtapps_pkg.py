#!/usr/bin/env python3
"""Builds the NBTApps package (https://github.com/tom-pryor/nbtapps) of the turn-by-turn install: a .nbtpkg that the NBTApps
Agent on the head unit installs, updates and removes by running this project's own installer (carplay-advanced.sh) there.

    python3 tools/nbtapps_pkg.py build  --nbtapps ../nbtapps/headunit [--key you.key]   # out/nbtpkg/<id>-<version>.nbtpkg
    python3 tools/nbtapps_pkg.py verify --nbtapps ../nbtapps/headunit [--key you.pub]   # checks what build wrote
    python3 tools/nbtapps_pkg.py record --nbtapps ../nbtapps/headunit [--note TEXT]...  # out/nbtpkg/nbtpkg-record.json

--nbtapps is headunit/ of a checkout of tom-pryor/nbtapps: its tools/nbtpkg.py (PolyForm Strict, not for redistribution, so it is
not kept here) builds, signs and verifies the archive, and its spec/ is the manifest's rules. nbtpkg.py needs the python module
`cryptography` for a key. The signing key is the author's own (`nbtpkg.py keygen NAME`): keep NAME.key out of every repo; its public
half is `author.pub` in the package's folder of tom-pryor/nbtapps-packages.

The package holds the plugin files of the HUD-only install (build.sh's plugin/, FILES_HUD of the installer), the installer, and two
hooks (nbtapps/hooks/): postInstall runs `carplay-advanced.sh install --mode hud`, preRemove runs `uninstall`. The same input gives
the same bytes. `record` writes nbtpkg-record.json for the release: the archive and this file are the two assets that the
catalogue's bot (nbtapps-packages, tools/propose.py) proposes a new version from.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALLER = os.path.join(ROOT, "carplay-advanced.sh")
OUT = os.path.join(ROOT, "out", "nbtpkg")
SRC = os.path.join(OUT, "src")
REPO = "https://github.com/st1ng/nbtevo-carplay-advanced"
PACKAGE_ID = "com.github.st1ng.carplay-advanced"
NAME = "CarPlay Advanced Settings"
# The agent that installs a package the catalogue signed for its author (a detached signature) is 1.2.0 and later.
AGENT = ">=1.2.0"
HOOK_TIMEOUT = 300       # s: the installer backs up, remounts, copies and compares; one run of it takes well under a minute
# A fixed name in /dev/shmem is a log the app may fetch. Only the plugin's own log: the mm-ipod hook's log (/var/iap/rghook.log)
# can hold what the phone sent about the route, which a user must not send on by accident.
LOGS = ["/dev/shmem/carplaymenu.log"]


def installer_value(name):
    with open(INSTALLER) as f:
        for line in f:
            m = re.match(r"%s=([^\s#]+)" % name, line)
            if m:
                return m.group(1).strip("'\"")
    sys.exit("nbtapps_pkg: %s= not found in carplay-advanced.sh" % name)


def hud_files():
    """The plugin files of the HUD-only install, from the installer's own list (FILES_HUD), so the two cannot differ."""
    with open(INSTALLER) as f:
        text = f.read()
    rghooks = re.search(r"^RGHOOKS='([^']*)'", text, re.M).group(1)
    raw = re.search(r'^FILES_HUD="([^"]*)"', text, re.M).group(1)
    return raw.replace("$RGHOOKS", rghooks).split()


def manifest(version):
    files = [{"src": "payload/carplay-advanced.sh", "dest": "${app}/carplay-advanced.sh", "mode": "0644"}]
    for name in hud_files():
        files.append({"src": "payload/plugin/" + name, "dest": "${app}/plugin/" + name, "mode": "0644"})
    return {
        "manifestVersion": 1,
        "id": PACKAGE_ID,
        "name": NAME,
        "version": version,
        "requires": {"agent": AGENT},
        "install": {
            "files": files,
            "hooks": {
                "postInstall": {"script": "scripts/postInstall.sh", "timeout": HOOK_TIMEOUT},
                "preRemove": {"script": "scripts/preRemove.sh", "timeout": HOOK_TIMEOUT},
            },
            "reboot": "hmi-restart",
        },
        "logs": [{"path": p} for p in LOGS],
    }


def stage(version):
    """OUT/src: the package source folder, as nbtpkg.py build takes it (manifest.json without `contents`)."""
    shutil.rmtree(SRC, ignore_errors=True)
    os.makedirs(os.path.join(SRC, "payload", "plugin"))
    os.makedirs(os.path.join(SRC, "scripts"))
    shutil.copyfile(INSTALLER, os.path.join(SRC, "payload", "carplay-advanced.sh"))
    for name in hud_files():
        src = os.path.join(ROOT, "plugin", name)
        if not os.path.isfile(src) or os.path.getsize(src) == 0:
            sys.exit("nbtapps_pkg: plugin/%s is missing or empty (./build.sh)" % name)
        shutil.copyfile(src, os.path.join(SRC, "payload", "plugin", name))
    for hook in ("postInstall.sh", "preRemove.sh"):
        shutil.copyfile(os.path.join(ROOT, "nbtapps", "hooks", hook), os.path.join(SRC, "scripts", hook))
    with open(os.path.join(SRC, "manifest.json"), "w") as f:
        json.dump(manifest(version), f, indent=2)
        f.write("\n")


def nbtpkg(args, *rest):
    tool = os.path.join(args.nbtapps, "tools", "nbtpkg.py")
    if not os.path.isfile(tool):
        sys.exit("nbtapps_pkg: %s is not there: --nbtapps is headunit/ of a checkout of tom-pryor/nbtapps" % tool)
    return subprocess.run([sys.executable, "-I", tool, *rest]).returncode


def archive(version):
    return os.path.join(OUT, "%s-%s.nbtpkg" % (PACKAGE_ID, version))


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("action", choices=("build", "verify", "record"))
    ap.add_argument("--nbtapps", required=True, help="headunit/ of a checkout of tom-pryor/nbtapps")
    ap.add_argument("--key", help="build: the private key that signs; verify: the public key to check against")
    ap.add_argument("--note", action="append", default=[], help="record: one line of what is new (repeatable)")
    ap.add_argument("--tag", help="record: the release tag the archive is published under (default v<version>)")
    args = ap.parse_args()
    version = installer_value("VERSION")
    pkg = archive(version)
    if args.action == "build":
        stage(version)
        cmd = ["build", SRC, "-o", OUT] + (["--key", args.key] if args.key else [])
        rc = nbtpkg(args, *cmd)
        if rc == 0 and not args.key:
            print("nbtapps_pkg: built without a key: the archive is not signed (--key NAME.key)")
        sys.exit(rc)
    if not os.path.isfile(pkg):
        sys.exit("nbtapps_pkg: %s is not there: run build first" % pkg)
    if args.action == "verify":
        sys.exit(nbtpkg(args, "verify", pkg, *(["--key", args.key] if args.key else ["--unsigned"])))
    # record: what the catalogue's version record needs. The commit has to be one the archive was built from, and public.
    if git("status", "--porcelain", "--untracked-files=no"):
        sys.exit("nbtapps_pkg: the working tree has uncommitted changes; commit them, rebuild, then record (source.commit)")
    tag = args.tag or "v" + version
    record = {
        "url": "%s/releases/download/%s/%s-%s.nbtpkg" % (REPO, tag, PACKAGE_ID, version),
        "sha256": sha256(pkg),
        "released": datetime.date.today().isoformat(),
        "source": {"repo": REPO, "commit": git("rev-parse", "HEAD")},
    }
    if args.note:
        record["notes"] = args.note
    out = os.path.join(OUT, "nbtpkg-record.json")
    with open(out, "w") as f:
        json.dump({"id": PACKAGE_ID, "version": version, "record": record}, f, indent=2)
        f.write("\n")
    print("wrote %s" % out)


if __name__ == "__main__":
    main()
