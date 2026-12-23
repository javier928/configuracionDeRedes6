#!/usr/bin/env python3
"""Download and install Opera Browser on Debian-based Slax Linux."""

import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

KEY_URL = "https://deb.opera.com/archive.key"
KEYRING_PATH = Path("/usr/share/keyrings/opera-browser.gpg")
SOURCES_PATH = Path("/etc/apt/sources.list.d/opera-archive.list")
POOL_INDEX_URL = "https://deb.opera.com/opera/pool/non-free/o/opera-stable/"


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    print(f"+ {' '.join(cmd)}")
    return subprocess.run(cmd, check=check)


def detect_arch() -> str:
    machine = platform.machine().lower()
    mapping = {
        "x86_64": "amd64",
        "amd64": "amd64",
        "aarch64": "arm64",
        "arm64": "arm64",
    }
    if machine not in mapping:
        raise RuntimeError(f"Unsupported architecture for Opera .deb: {machine}")
    return mapping[machine]


def ensure_prereqs() -> None:
    missing = [tool for tool in ("gpg", "curl") if shutil.which(tool) is None]
    if missing:
        run(["apt-get", "install", "-y", "ca-certificates", *missing])


def setup_repo() -> None:
    KEYRING_PATH.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".asc", delete=False) as tmp:
        asc_path = Path(tmp.name)

    try:
        run(["curl", "-fsSL", KEY_URL, "-o", str(asc_path)])
        run(["gpg", "--dearmor", "--yes", "-o", str(KEYRING_PATH), str(asc_path)])
    finally:
        asc_path.unlink(missing_ok=True)

    repo_line = (
        f"deb [signed-by={KEYRING_PATH}] https://deb.opera.com/opera-stable/ "
        "stable non-free\n"
    )
    SOURCES_PATH.write_text(repo_line, encoding="utf-8")
    print(f"Wrote {SOURCES_PATH}")


def fallback_deb_install(arch: str) -> None:
    """Fallback if apt install opera-stable fails directly."""
    import re

    with urllib.request.urlopen(POOL_INDEX_URL, timeout=30) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    matches = re.findall(rf'href="(opera-stable_[^"]+_{arch}\.deb)"', html)
    if not matches:
        raise RuntimeError(f"Could not find an Opera .deb package for {arch}")

    deb_name = sorted(set(matches))[-1]
    deb_url = POOL_INDEX_URL + deb_name
    deb_path = Path("/tmp") / deb_name

    print(f"Downloading {deb_url} -> {deb_path}")
    urllib.request.urlretrieve(deb_url, deb_path)

    res = run(["dpkg", "-i", str(deb_path)], check=False)
    if res.returncode != 0:
        run(["apt-get", "install", "-f", "-y"])


def main() -> int:
    if os.geteuid() != 0:
        print("Please run as root (e.g., sudo python3 install_opera.py).", file=sys.stderr)
        return 1

    try:
        arch = detect_arch()
        print(f"Detected architecture: {arch}")
        ensure_prereqs()
        setup_repo()
        run(["apt-get", "update"])

        res = run(["apt-get", "install", "-y", "opera-stable"], check=False)
        if res.returncode != 0:
            print("Direct apt install failed; trying .deb fallback...", file=sys.stderr)
            fallback_deb_install(arch)

        ver = subprocess.run(
            ["opera", "--version"], capture_output=True, text=True, check=False
        )
        if ver.returncode == 0:
            print(f"Installed successfully: {ver.stdout.strip()}")
        else:
            print("Install finished; check 'opera --version' manually.")
        return 0
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
