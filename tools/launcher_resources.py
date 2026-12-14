"""Read embedded resources from .NET assemblies and the stock benchmark launcher."""
import hashlib
import json
import logging
from pathlib import Path

import dnfile
from dnfile.resource import ResourceSet

from paths import ASSETS

LAUNCHER = "ffxiv-evercold-bench.exe"
# A patched copy keeps the stock launcher here.
LAUNCHER_BACKUP = ".evercold-es-ES/original-launcher.exe"

# dnfile logs harmless decoding warnings for binary entries it does not need to interpret.
logging.getLogger("dnfile").setLevel(logging.ERROR)


def net_resources(pe, path):
    if pe.net is None:
        raise ValueError(f"{path} is not a .NET assembly.")
    return pe.net.resources


def manifest_resources(assembly):
    """Return the assembly's manifest resources as {name: bytes}."""
    pe = dnfile.dnPE(str(assembly))
    try:
        resources = {}
        for resource in net_resources(pe, assembly):
            # dnfile parses embedded .resources files; other resources stay as raw bytes.
            if not isinstance(resource.data, (bytes, bytearray)):
                raise ValueError(f"Resource {resource.name} is not a plain embedded file.")
            resources[str(resource.name)] = bytes(resource.data)
        return resources
    finally:
        pe.close()


def stock_launcher(copy):
    """Locate the unmodified launcher of a benchmark copy and check it against the manifest."""
    launcher = Path(copy) / LAUNCHER_BACKUP
    if not launcher.is_file():
        launcher = Path(copy) / LAUNCHER
    catalog = json.loads((ASSETS / "data/catalog.json").read_text(encoding="utf-8"))
    expected = next(entry["sha256"] for entry in catalog["manifest"] if entry["path"] == LAUNCHER)
    if hashlib.sha256(launcher.read_bytes()).hexdigest() != expected.lower():
        raise ValueError(f"{launcher} differs from the launcher in the manifest.")
    return launcher


def launcher_artwork(launcher):
    """Yield (resource path, PNG bytes) for the images in the launcher's WPF resources."""
    pe = dnfile.dnPE(str(launcher))
    try:
        graphics = [r.data for r in net_resources(pe, launcher) if str(r.name).endswith(".g.resources")]
        if len(graphics) != 1 or not isinstance(graphics[0], ResourceSet):
            raise ValueError("The launcher's graphics resource file was not found.")
        for entry in graphics[0].entries:
            if entry.type_name == "System.Stream":
                if entry.value is None:
                    raise ValueError(f"The launcher resource {entry.name} has no data.")
                yield str(entry.name), bytes(entry.value)
    finally:
        pe.close()
