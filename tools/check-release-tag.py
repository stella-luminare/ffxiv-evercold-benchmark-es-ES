"""Check that a release tag matches the version in src/Directory.Build.props."""

import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROPS = ROOT / "src/Directory.Build.props"
# Major.minor.patch with an optional pre-release suffix such as -rc.1.
SEMVER = re.compile(r"\d+\.\d+\.\d+(-[0-9A-Za-z.-]+)?")


def project_version():
    versions = [node.text for node in ET.parse(PROPS).iter("Version")]
    if len(versions) != 1 or not versions[0]:
        raise SystemExit(f"Expected one <Version> in {PROPS.relative_to(ROOT)}.")
    return versions[0].strip()


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("tag", help="tag name, for example v1.0.1")
    args = parser.parse_args()

    version = project_version()
    if not SEMVER.fullmatch(version):
        raise SystemExit(f"Version {version!r} is not major.minor.patch with an optional -suffix.")
    if args.tag != f"v{version}":
        raise SystemExit(f"Tag {args.tag!r} does not match the project version {version!r}; expected 'v{version}'.")

    prerelease = "-" in version
    print(f"Version {version}{' (pre-release)' if prerelease else ''} matches tag {args.tag}.")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write(f"version={version}\nprerelease={str(prerelease).lower()}\n")


if __name__ == "__main__":
    sys.exit(main())
