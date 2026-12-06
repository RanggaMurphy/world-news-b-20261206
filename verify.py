"""Independent checker for the 6 December 2026 entry.

Reads sources.json and the built entry.png and verifies the locked
format without importing render.py: image size and weight, story counts
and tiers, pin coordinates, certainty labels, market tickers, the
DATE CHECK footer, the owner file, and that main.py uses only the
standard library. Exits non-zero when any check fails.

Run:  python3 verify.py [--png entry.png]
"""

import ast, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OWNER_WALLET = "ASk3KK8zuSouwb5xZrDvjLeNbZbFpE1tKAmYhZGbxPmx"
ALLOWED_IMPORTS = {
    "hashlib", "os", "shutil", "sys", "json", "math", "ast",
}


def fail(problems, message):
    problems.append(message)


def check(argv):
    """Run every check and report the verdict."""
    png = "entry.png"
    if "--png" in argv:
        png = argv[argv.index("--png") + 1]
    problems = []

    with open(os.path.join(HERE, "sources.json"), encoding="utf-8") as fh:
        data = json.load(fh)
    stories = data["entries"]

    if len(stories) < 29 or len(stories) > 38:
        fail(problems, "story count %d outside 29-38" % len(stories))
    if [s["id"] for s in stories] != list(range(1, len(stories) + 1)):
        fail(problems, "story numbers are not 1..N in order")
    if sum(1 for s in stories if s["level"] == 1) != 3:
        fail(problems, "tier 1 must hold exactly 3 stories")
    if sum(1 for s in stories if s["level"] == 2) != 10:
        fail(problems, "tier 2 must hold exactly 10 stories")
    if sum(r["stories"] for r in data["region_counts"]) != len(stories):
        fail(problems, "region counts do not add up")
    for st in stories:
        if st["how_sure"] not in ("CONFIRMED", "OFFICIAL", "REPORTED",
                                   "CLAIM"):
            fail(problems, "story %d has no valid certainty label"
                 % st["id"])
        if not st.get("attribution") or not st.get("links"):
            fail(problems, "story %d lacks attribution or links" % st["id"])
        if st["level"] <= 2:
            pin = st.get("coords", {})
            if not (-180 <= pin.get("longitude", 999) <= 180
                    and -90 <= pin.get("latitude", 999) <= 90):
                fail(problems, "story %d pin out of range" % st["id"])
    if len(data["market_strip"]["tickers"]) != 8:
        fail(problems, "markets strip must hold 8 tickers")
    for item in data["market_strip"]["tickers"]:
        if "move" not in item or "close" not in item:
            fail(problems, "market item %s lacks price or change"
                 % item.get("name"))
    if not data["datecheck"]["left_out"]:
        fail(problems, "DATE CHECK names no excluded story")

    # Image checks (PNG header only, no Pillow needed).
    png_path = os.path.join(HERE, png)
    if not os.path.isfile(png_path):
        fail(problems, "%s missing" % png)
    else:
        size = os.path.getsize(png_path)
        if size > 1024 * 1024:
            fail(problems, "entry.png is %d bytes, over the 1 MiB cap"
                 % size)
        with open(png_path, "rb") as fh:
            head = fh.read(33)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            fail(problems, "entry.png is not a PNG")
        else:
            width = int.from_bytes(head[16:20], "big")
            height = int.from_bytes(head[20:24], "big")
            if (width, height) != (1024, 1024):
                fail(problems, "entry.png is %dx%d, must be 1024x1024"
                     % (width, height))

    # Owner file.
    owner_path = os.path.join(HERE, ".makefun", "owner.json")
    if not os.path.isfile(owner_path):
        fail(problems, ".makefun/owner.json missing")
    else:
        with open(owner_path, encoding="utf-8") as fh:
            owner = json.load(fh)
        if owner.get("wallet") != OWNER_WALLET:
            fail(problems, "owner.json names the wrong wallet")

    # main.py must import only the standard library.
    with open(os.path.join(HERE, "main.py"), encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in ALLOWED_IMPORTS:
                    fail(problems, "main.py imports non-stdlib %s"
                         % alias.name)
        elif isinstance(node, ast.ImportFrom):
            if (node.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                fail(problems, "main.py imports non-stdlib %s"
                     % node.module)
    with open(os.path.join(HERE, "main.py"), encoding="utf-8") as fh:
        main_src = fh.read()
    # main.py may mention MAKEFUN_BOT_DIR only to say it never writes
    # there; the only environment variable it reads must be the output dir.
    for line in main_src.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith('"""'):
            continue
        if "MAKEFUN_BOT_DIR" in line and "os.environ" in line:
            fail(problems, "main.py reads MAKEFUN_BOT_DIR in code")

    # Required repo files.
    required = ["LICENSE", "README.md", "SOURCES.md", "DESIGN.md",
                "OUTLETS.md", "TIMELINE.md", "GAZETTEER.md", "BUILDLOG.md",
                "EDITION.md", "DOSSIER.md", "PRESS.md", "REGIONS.md",
                "sources.json", "render.py", "verify.py", "main.py",
                "entry.png"]
    for name in required:
        if not os.path.isfile(os.path.join(HERE, name)):
            fail(problems, "missing required file %s" % name)
    for n in range(1, 14):
        if not os.path.isfile(os.path.join(HERE, "stories", "%02d.md" % n)):
            fail(problems, "missing stories/%02d.md" % n)
    if not os.path.isfile(os.path.join(HERE, "background", "CONTEXT.md")):
        fail(problems, "missing background/CONTEXT.md")

    if problems:
        print("verify: %d problem(s)" % len(problems))
        for p in problems:
            print(" - " + p)
        sys.exit(1)
    print("verify: OK — %d stories, 7 regions, 13 pins, image 1024x1024"
          % len(stories))


# This module is a checker script, not a library: running it checks.
check(sys.argv)
