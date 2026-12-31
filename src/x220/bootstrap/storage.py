from dataclasses import dataclass
from pathlib import Path
from textwrap import dedent

from plumbum import FG, cmd

from .priv import as_root


@dataclass
class StorageLayout:
    @property
    def part_layout(self) -> str:
        return dedent("""\
        label: gpt
        size=16GiB, type=uefi
        type=linux
    """)

    @property
    def btrfs_subvols(self) -> dict[str, str]:
        return {
            "@root": "/",
            "@home": "/home",
            "@var_log": "/var/log",
            "@projects": "/projects",
            "@docker": "/var/lib/docker",
            "@snapshots": "/.snapshots",
        }


def get_partition(device: Path, part_number: int) -> Path:
    return Path(f"{device}-part{part_number}")


def partition_device(device: Path, layout: str) -> None:
    sfdisk_cmd = cmd.sfdisk["--lock", "-w", "always", "-W", "always", device]
    (as_root(sfdisk_cmd) << layout) & FG
    as_root(cmd.udevadm["settle"]) & FG


def setup_fs(device: Path) -> None:
    parts = {
        1: get_partition(device, 1),
        2: get_partition(device, 2),
    }
    setup_vfat = cmd.mkfs["-t", "vfat", "-F", "32", "-n", "EFI", parts[1]]
    setup_btrfs = cmd.mkfs["-t", "btrfs", "-f", "-L", "ROOT", parts[2]]
    as_root(setup_vfat) & FG
    as_root(setup_btrfs) & FG
