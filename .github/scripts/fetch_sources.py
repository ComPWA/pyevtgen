# /// script
# requires-python = ">=3.12"
# ///
"""Download the source archives that ``CMakeLists.txt`` pins with FetchContent.

The archives are stored under their file names in the given directory, which CMake
uses as its download directory, so that builds skip the downloads. Archives that are
already there with the pinned SHA256 hash are kept.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import sys
import time
import urllib.request
from pathlib import Path

CMAKE_LISTS = Path("CMakeLists.txt")
ATTEMPTS = 5


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Directory for the archives")
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for url, checksum in pinned_archives(CMAKE_LISTS.read_text()):
        path = args.directory / url.rsplit("/", maxsplit=1)[-1]
        if path.exists() and sha256(path) == checksum:
            sys.stdout.write(f"Cached {path.name}\n")
            continue
        download(url, path)
        if sha256(path) != checksum:
            path.unlink()
            msg = f"SHA256 of {url} does not match the pin in {CMAKE_LISTS}"
            raise ValueError(msg)
        sys.stdout.write(f"Downloaded {path.name}\n")


def pinned_archives(cmake: str) -> list[tuple[str, str]]:
    variables = dict(re.findall(r"set\((\w+) ([^\s)]+)\)", cmake))
    archives = []
    for url, checksum in re.findall(
        r"URL (\S+)\s+URL_HASH SHA256=([0-9a-f]{64})", cmake
    ):
        resolved = re.sub(r"\$\{(\w+)\}", lambda match: variables[match.group(1)], url)
        archives.append((resolved, checksum))
    return archives


def download(url: str, path: Path) -> None:
    """Download with retries, because the servers of the sources are not always up."""
    for attempt in range(1, ATTEMPTS + 1):
        try:
            urllib.request.urlretrieve(url, path)  # ruff: ignore[suspicious-url-open-usage]
        except OSError:
            if attempt == ATTEMPTS:
                raise
            time.sleep(10 * attempt)
        else:
            return


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    main()
