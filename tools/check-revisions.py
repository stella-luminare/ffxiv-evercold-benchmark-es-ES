"""Check that a change to the patched content raises its revision in PatchInstaller.cs.

Installed copies are only rebuilt when Revision (client and native packages) or
LauncherRevision (launcher) grows, so a release that changes the Spanish texts or
artwork without raising the matching constant would leave existing copies stale.
The content is compared with the latest release tag reachable from HEAD.
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = "src/Core/PatchInstaller.cs"
CATALOG = "assets/data/catalog.json"
# Each group lists the catalogue section and the files embedded in that part of the patch.
GROUPS = {
    "Revision": {"catalog": "native", "paths": ["assets/game/"]},
    "LauncherRevision": {"catalog": "launcher",
                         "paths": ["assets/launcher/", "assets/agreement/agreement-es.rtf"]},
}


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout


def base_tag():
    """Return the newest v* tag in HEAD's history that does not point at HEAD itself."""
    head = git("rev-parse", "HEAD").strip()
    for tag in git("tag", "--merged", "HEAD", "--list", "v*", "--sort=-v:refname").decode().split():
        if git("rev-list", "-n", "1", tag).strip() != head:
            return tag
    return None


def read(ref, path):
    return git("show", f"{ref}:{path}") if ref else (ROOT / path).read_bytes()


def files(ref, prefix):
    if ref:
        listed = git("ls-tree", "-r", "--name-only", ref, "--", prefix).decode().splitlines()
    else:
        listed = git("ls-files", "--", prefix).decode().splitlines()
    return sorted(listed)


def revisions(ref):
    source = read(ref, INSTALLER).decode()
    found = {}
    for name in GROUPS:
        match = re.search(rf"\bconst int {name} = (\d+);", source)
        if not match:
            raise SystemExit(f"{INSTALLER}: {name} not found at {ref or 'the working tree'}.")
        found[name] = int(match.group(1))
    return found


def digests(ref):
    catalog = json.loads(read(ref, CATALOG))
    result = {}
    for name, group in GROUPS.items():
        digest = hashlib.sha256()
        section = json.dumps(catalog[group["catalog"]], ensure_ascii=False, sort_keys=True)
        digest.update(section.encode())
        for prefix in group["paths"]:
            for path in files(ref, prefix):
                digest.update(path.encode() + b"\0" + hashlib.sha256(read(ref, path)).digest())
        result[name] = digest.hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.parse_args()

    tag = base_tag()
    if tag is None:
        print("No earlier release tag; nothing to compare.")
        return
    old_revisions, new_revisions = revisions(tag), revisions(None)
    old_digests, new_digests = digests(tag), digests(None)

    errors = []
    for name in GROUPS:
        old, new = old_revisions[name], new_revisions[name]
        if new < old:
            errors.append(f"{name} went down from {old} to {new} since {tag}.")
        elif old_digests[name] != new_digests[name] and new == old:
            errors.append(f"The content behind {name} changed since {tag}; "
                          f"raise {name} in {INSTALLER} to {old + 1}.")
        else:
            state = "changed" if old_digests[name] != new_digests[name] else "unchanged"
            print(f"{name}: {old} -> {new}, content {state} since {tag}.")
    if errors:
        for error in errors:
            print(f"::error::{error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
