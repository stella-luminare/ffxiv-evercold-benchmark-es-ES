"""Extract the launcher artwork of a benchmark copy into a directory per language.

Usage: python tools/extract-artwork.py COPY OUTPUT_DIRECTORY
COPY may be a clean or patched copy; OUTPUT_DIRECTORY must be empty or missing.
"""
import argparse
import re

from launcher_resources import launcher_artwork, stock_launcher
from paths import independent_path

ASSET = re.compile(r"^resources/asset/(en|fr|de|ja|ko|chs)/([a-z0-9_]+\.png)$")


def main():
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("copy", type=independent_path)
    parser.add_argument("output", type=independent_path)
    args = parser.parse_args()
    if args.output.exists() and any(args.output.iterdir()):
        parser.error("choose an empty output directory")
    count = 0
    for name, png in launcher_artwork(stock_launcher(args.copy)):
        match = ASSET.match(name)
        if not match:
            continue
        folder = args.output / match[1]
        folder.mkdir(parents=True, exist_ok=True)
        with open(folder / match[2], "xb") as output:
            output.write(png)
        count += 1
    print(f"Extracted {count} images to {args.output}.")


if __name__ == "__main__":
    main()
