"""Release a new version: set it, commit, tag and push.

    python3 packaging/release.py minor    # 1.0.0 -> 1.1.0
    python3 packaging/release.py patch    # 1.1.0 -> 1.1.1

Pushing the tag makes GitHub Actions build every installer and attach
them, with SHA256SUMS.txt, to a new GitHub Release.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION_FILE = ROOT / "app" / "__init__.py"


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True,
                          capture_output=True, text=True).stdout.strip()


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else ""
    if part not in ("major", "minor", "patch"):
        sys.exit(__doc__)
    if git("rev-parse", "--abbrev-ref", "HEAD") != "main":
        sys.exit("Switch to the main branch first")
    if git("status", "--porcelain"):
        sys.exit("Commit or stash your changes first")
    git("fetch", "origin", "main")
    if git("rev-parse", "HEAD") != git("rev-parse", "origin/main"):
        sys.exit("main is not the same as origin/main; pull or push first")

    text = VERSION_FILE.read_text()
    old = re.search(r'__version__ = "(\d+)\.(\d+)\.(\d+)"', text)
    major, minor, patch = (int(x) for x in old.groups())
    if part == "major":
        major, minor, patch = major + 1, 0, 0
    elif part == "minor":
        minor, patch = minor + 1, 0
    else:
        patch += 1
    new = f"{major}.{minor}.{patch}"

    VERSION_FILE.write_text(text.replace(old.group(0), f'__version__ = "{new}"'))
    git("commit", "-am", f"Release {new}")
    git("tag", "-a", f"v{new}", "-m", f"Version {new}")
    print(f"Version {new} committed and tagged v{new}")
    if input("Push to GitHub now? [y/N] ").strip().lower() == "y":
        git("push", "origin", "main", f"v{new}")
        print("Pushed. Installers appear on the Releases page in about 30 minutes.")
    else:
        print(f"Not pushed. Later: git push origin main v{new}")


if __name__ == "__main__":
    main()
