from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache, cached_property
from pathlib import Path
from textwrap import dedent

import click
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

    @cached_property
    def btrfs_subvols(self) -> dict[str, str]:
        return {
            "@root": "/",
            "@home": "/home",
            "@var_log": "/var/log",
            "@projects": "/projects",
            "@docker": "/var/lib/docker",
            "@snapshots": "/.snapshots",
        }


@contextmanager
def with_mount(mountpoint: Path, args: tuple[str | Path, ...]):
    as_root(cmd.mkdir["-p", mountpoint]) & FG
    as_root(cmd.mount[args, mountpoint]) & FG
    try:
        yield
    finally:
        if mountpoint.exists():
            as_root(cmd.umount["-R", mountpoint]) & FG


def get_part(device: Path, part_number: int) -> Path:
    return Path(f"{device}-part{part_number}")


@cache
def get_parts(device: Path, count: int = 2) -> dict[int, Path]:
    return {i: get_part(device, i) for i in range(1, count + 1)}


def partition_device(device: Path, layout: str) -> None:
    sfdisk_cmd = cmd.sfdisk["--lock", "-w", "always", "-W", "always", device]
    (as_root(sfdisk_cmd) << layout) & FG
    as_root(cmd.udevadm["settle"]) & FG


def setup_fs(device: Path) -> None:
    vfat_args = ("-t", "vfat", "-F", "32", "-n", "EFI", get_parts(device)[1])
    btrfs_args = ("-t", "btrfs", "-f", "-L", "ROOT", get_parts(device)[2])
    as_root(cmd.mkfs[*vfat_args]) & FG
    as_root(cmd.mkfs[*btrfs_args]) & FG


def setup_storage(device: Path, force: bool) -> None:
    storage = StorageLayout()

    if not force:
        click.confirm(f"Reconfigure {device}? All data will be lost!", abort=True)

    partition_device(device, layout=storage.part_layout)
    setup_fs(device)

    with with_mount(
        mountpoint=Path("/mnt/sata-bottom"),
        args=("-o", "subvolid=5", get_parts(device)[2]),
    ):
        as_root(cmd.lsblk) & FG
