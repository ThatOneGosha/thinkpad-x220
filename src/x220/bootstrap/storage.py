from pathlib import Path

import click
from plumbum import cmd

from ..priv import as_root


def partition_disk(device: str, layout: str) -> None:
    """Wipe existing signatures on `device` and apply an `sfdisk` partition layout."""
    as_root(cmd.wipefs["-a", "-f", device])()
    (as_root(cmd.sfdisk["-w", "always", "-W", "always", device]) << layout)()
    as_root(cmd.partprobe[device])()
    cmd.udevadm("settle")
