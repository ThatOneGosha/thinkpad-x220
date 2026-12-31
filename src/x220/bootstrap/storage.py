from contextlib import contextmanager
from dataclasses import dataclass
from functools import cache, cached_property
from pathlib import Path
from textwrap import dedent

from plumbum import FG, cmd

from .priv import as_root


@dataclass
class StorageLayout:
    bootable_label: str = "ROOT"

    @property
    def fstab_content(self) -> str:
        return dedent(f"""\
            # <file system> <dir> <type> <options> <dump> <pass>
            LABEL={self.bootable_label} / btrfs defaults,subvol={self.root_subvol} 0 0
            LABEL={self.bootable_label} /home btrfs defaults,subvol=@home 0 0
            LABEL={self.bootable_label} /var/log btrfs defaults,subvol=@var_log 0 0
            LABEL={self.bootable_label} /.snapshots btrfs defaults,subvol=@snapshots 0 0
            LABEL=EFI /boot vfat defaults,fmask=0077,dmask=0077 0 2
            tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0
        """)

    def limine_conf(self, vmlinuz: str, initramfs: str) -> str:
        return dedent(f"""\
            timeout: 3

            /Void Linux
                protocol: linux
                kernel_path: boot():/{vmlinuz}
                cmdline: root=LABEL={self.bootable_label} rootflags=subvol={self.root_subvol} rw
                module_path: boot():/{initramfs}
         """)

    @property
    def part_layout(self) -> str:
        return dedent("""\
        label: gpt
        size=16GiB, type=uefi
        type=linux
    """)

    root_subvol: str = "@root"

    @cached_property
    def no_root_subvols(self) -> dict[str, str]:
        return {
            "@home": "/home",
            "@var_log": "/var/log",
            "@projects": "/projects",
            "@docker": "/var/lib/docker",
            "@snapshots": "/.snapshots",
        }

    @cached_property
    def all_subvols(self) -> dict[str, str]:
        return {self.root_subvol: "/"} | self.no_root_subvols


@contextmanager
def with_mount(mountpoint: Path, args: tuple[str | Path, ...]):
    as_root(cmd.mkdir["-p", mountpoint]) & FG
    as_root(cmd.mount[args, mountpoint]) & FG
    as_root(cmd.mount["--make-rprivate", mountpoint]) & FG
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
