"""Check that the Core assembly embeds exactly the repository's prepared resources.

Usage: python tests/verify-resources.py [ASSEMBLY]
Build first with: dotnet build ./Evercold.slnx -c Release
"""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from launcher_resources import manifest_resources  # noqa: E402

DEFAULT = ROOT / "src/Core/bin/Release/net10.0/EvercoldBenchmarkPatcher.Core.dll"
GROUPS = (
    ("launcher", "LauncherImages", 34),
    ("game/scoreboard", "GameLabels", 16),
    ("game/clan-headings", "ClanHeadings", 12),
    ("game/ratings", "Ratings", 8),
)


def expected_resources():
    resources = {
        "Catalog": ROOT / "assets/data/catalog.json",
        "AgreementEs": ROOT / "assets/agreement/agreement-es.rtf",
        "Banner": ROOT / "assets/branding/banner.png",
    }
    for folder, prefix, count in GROUPS:
        files = sorted((ROOT / "assets" / folder).glob("*.png"))
        if len(files) != count:
            raise SystemExit(f"Expected {count} PNG files in assets/{folder}, found {len(files)}.")
        resources.update({f"{prefix}.{file.name}": file for file in files})
    return resources


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("assembly", nargs="?", type=Path, default=DEFAULT)
    args = parser.parse_args()
    expected = expected_resources()
    embedded = manifest_resources(args.assembly)
    if set(embedded) != set(expected):
        raise SystemExit(f"Embedded resource names differ: {sorted(set(embedded) ^ set(expected))}.")
    for name, data in embedded.items():
        if hashlib.sha256(data).digest() != hashlib.sha256(expected[name].read_bytes()).digest():
            raise SystemExit(f"The embedded resource {name} differs from the repository file.")
    print(f"Verified {len(expected)} resources by name and SHA-256.")


if __name__ == "__main__":
    main()
