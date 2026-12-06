"""Grader entrypoint for the 6 December 2026 world-news image.

The page is already rendered: entry.png sits next to this file. This
script only hands that file to the grader. It copies entry.png into the
directory named by MAKEFUN_OUTPUT_DIR, falling back to this file's own
folder when the variable is not set, then stamps the copy readable
(mode 0644) and prints its sha256 and byte count so the run can be
checked against the built image.

Nothing here needs more than the standard library, so it runs on the
bare python:3.13-slim grader image with no Pillow and no system fonts.
MAKEFUN_BOT_DIR is never touched: the grader mounts that folder
read-only, and this script writes only to the output directory above.
"""

import hashlib, os, shutil, sys

ENTRY = "entry.png"
READABLE = 0o644
HERE = os.path.dirname(os.path.abspath(__file__))


def resolve_dest_dir():
    """Output folder: the grader's variable, else this file's folder."""
    dest = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if dest:
        return dest
    return HERE


def file_digest(path):
    """Hex sha256 of a file, streamed through hashlib.file_digest."""
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def publish():
    """Copy entry.png to the output folder and confirm the copy."""
    source = os.path.join(HERE, ENTRY)
    if not os.path.exists(source):
        print("entry.png is missing next to main.py", file=sys.stderr)
        sys.exit(1)
    dest_dir = resolve_dest_dir()
    os.makedirs(dest_dir, mode=0o755, exist_ok=True)
    dest = os.path.join(dest_dir, ENTRY)
    # copy (not copyfile) also brings the source mode bits along; the
    # chmod below normalises them to READABLE either way.
    shutil.copy(source, dest)
    os.chmod(dest, READABLE)
    if file_digest(source) != file_digest(dest):
        print("copy differs after writing %s" % dest, file=sys.stderr)
        sys.exit(1)
    print("wrote %s sha256=%s bytes=%d"
          % (dest, file_digest(dest), os.path.getsize(dest)))


# This module is a one-shot entrypoint, not a library: running it publishes.
publish()
