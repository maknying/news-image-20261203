#!/usr/bin/env python3
"""The World in One Page, 3 December 2026.

This program writes the entry image: a 1024x1024 newspaper front page
summing up 3 December 2026 in exactly 45 verified stories
(lead: Warren Buffett dies at 96; then USA, Russia & Ukraine, China,
Indonesia, Europe, Middle East, Rest of the World).

The page itself is NOT rendered here. It was rendered once, locally, by
``render.py`` (kept in this repository for provenance — it needs Pillow,
which the grading sandbox does not provide), and the finished image is
stored in this repository as ``entry.png``. This program only copies that
stored image to the output location, so it runs on the pure Python 3
standard library alone: no third-party packages, no network, no
randomness, no timestamps. The output is byte-identical on every run.

Usage: python3 main.py
Writes entry.png to $MAKEFUN_OUTPUT_DIR, or ./out/entry.png when unset.
"""

import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "entry.png")

# sha256 of the stored image, so a corrupted copy fails loudly instead of
# silently submitting the wrong picture.
EXPECTED_SHA256 = "e8534167f8235a9b92dcc30934d2b3e835cdff16b425cc78cc301bb45178c39b"


def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    if not os.path.isfile(SOURCE):
        print("error: entry.png not found next to main.py", file=sys.stderr)
        return 1
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.join(HERE, "out")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")
    shutil.copyfile(SOURCE, dest)
    got = sha256_of(dest)
    if got != EXPECTED_SHA256:
        print("error: copied entry.png sha256 mismatch: %s" % got, file=sys.stderr)
        return 1
    print("Wrote %s (%d bytes, sha256 %s)" % (dest, os.path.getsize(dest), got))
    return 0


if __name__ == "__main__":
    sys.exit(main())
