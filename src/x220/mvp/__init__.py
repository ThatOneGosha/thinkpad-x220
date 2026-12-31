from contextlib import contextmanager
from functools import cache
import json
import os
from pathlib import Path
import shlex
from textwrap import dedent

from plumbum import FG, cmd, local
from plumbum.commands.base import BaseCommand

SECRETS_DIR = Path(__file__).resolve().parents[3] / "secrets"


@cache
def decrypt_secret(name: str) -> dict:
    raw = cmd.sops("-d", "--output-type", "json", SECRETS_DIR / name)
    return json.loads(raw)


DOAS_NOPASS = "permit nopass :wheel"
DOAS_PERSIST = "permit persist :wheel"


def as_root(command: BaseCommand, tool: str = "doas") -> BaseCommand:
    return command if os.geteuid() == 0 else local[tool][command]


def configure_doas(content: str, via_doas: bool) -> None:
    payload = shlex.quote(content.rstrip() + "\n")
    script = f"printf %s {payload} | install -m 600 /dev/stdin /etc/doas.conf"
    if via_doas:
        cmd.doas["sh", "-c", script] & FG
    else:
        cmd.su["-c", script] & FG


@contextmanager
def temporary_nopass():
    """Temporarily grant passwordless doas access to :wheel for automated steps.

    Prompts once for the root password via `su` to write a `nopass` rule to
    `/etc/doas.conf`, allowing subsequent `doas` calls within the context
    to run non-interactively. Restores `permit persist :wheel` on exit.
    """
    configure_doas(DOAS_NOPASS, via_doas=False)
    try:
        yield
    finally:
        configure_doas(DOAS_PERSIST, via_doas=True)


'''
@temporary_nopass()
def main():
    """
    root_whoami = as_root(cmd.whoami)().strip()
    assert root_whoami == "root"
    as_root(cmd.cat["/etc/doas.conf"]) & FG
    git = decrypt_secret("git.yaml")
    print(git["name"])
    """
    storage = decrypt_secret("storage.yaml")
    sata = Path(storage["sata"]).resolve()

    print(f"Configuring {sata}...")

    as_root(cmd.wipefs["-af", sata]) & FG

    layout = dedent("""\
        label: gpt
        size=16GiB, type=uefi
        type=linux    
    """)
    sfdisk_args = ["--lock", "-w", "always", "-W", "always", sata]
    (as_root(cmd.sfdisk[*sfdisk_args]) << layout) & FG
    as_root(cmd.udevadm["settle"]) & FG

    as_root(cmd.mkfs["-t", "vfat", "-F", "32", "-n", "EFI", f"{sata}1"]) & FG
    as_root(cmd.mkfs["-t", "btrfs", "-F", "-L", "void-root", f"{sata}2"]) & FG

        as_root(cmd.mkfs["-t", "vfat", "-F", "32", "-n", "EFI", f"{sata}1"]) & FG
    as_root(cmd.mkfs["-t", "btrfs", "-F", "-L", "void-root", f"{sata}2"]) & FG

    top = Path("/mnt/sata-bottom")
    root = top / "@"

    # 1. Mount top-level Btrfs volume (subvolid=5) once & create subvolumes
    as_root(cmd.mkdir["-p", top]) & FG
    as_root(cmd.mount["-o", "subvolid=5", f"{sata}2", top]) & FG

    for subvol in ("@", "@home", "@var_log", "@snapshots"):
        as_root(cmd.btrfs["subvolume", "create", top / subvol]) & FG

    # 2. Mount subvolumes and EFI inside @ so chroot/xbps sees the final layout
    for subvol, target in [
        ("@home", root / "home"),
        ("@var_log", root / "var/log"),
        ("@snapshots", root / ".snapshots"),
    ]:
        as_root(cmd.mkdir["-p", target]) & FG
        as_root(cmd.mount["--bind", top / subvol, target]) & FG

    as_root(cmd.mkdir["-p", root / "boot"]) & FG
    as_root(cmd.mount[f"{sata}1", root / "boot"]) & FG

    # 3. Bootstrap base Void system into /mnt/sata-bottom/@
    repo = "https://voidlinux.org"
    pkgs = ["base-system", "btrfs-progs", "limine", "efibootmgr"]

    as_root(cmd.mkdir["-p", root / "var/db/xbps/keys"]) & FG
    as_root(cmd.cp["-a", "/var/db/xbps/keys/.", root / "var/db/xbps/keys/"]) & FG
    as_root(
        local["env"]["XBPS_ARCH=x86_64"][
            cmd.xbps_install["-S", "-y", "-r", root, "-R", repo, *pkgs]
        ]
    ) & FG

    # 4. Write minimal fstab
    fstab_content = dedent("""\
        # <file system> <dir> <type> <options> <dump> <pass>
        LABEL=void-root / btrfs defaults,subvol=@ 0 0
        LABEL=void-root /home btrfs defaults,subvol=@home 0 0
        LABEL=void-root /var/log btrfs defaults,subvol=@var_log 0 0
        LABEL=void-root /.snapshots btrfs defaults,subvol=@snapshots 0 0
        LABEL=EFI /boot vfat defaults,fmask=0077,dmask=0077 0 2
        tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0
    """)
    as_root(cmd.sh["-c", f"printf %s {shlex.quote(fstab_content)} > {root}/etc/fstab"]) & FG
        # 5. Deploy Limine EFI binary
    efi_boot_dir = root / "boot/EFI/BOOT"
    as_root(cmd.mkdir["-p", efi_boot_dir]) & FG
    as_root(cmd.cp[root / "usr/share/limine/BOOTX64.EFI", efi_boot_dir / "BOOTX64.EFI"]) & FG

    # Register UEFI boot entry (optional if relying on fallback EFI/BOOT/BOOTX64.EFI, but recommended)
    as_root(
        cmd.efibootmgr[
            "--create",
            "--disk", sata,
            "--part", "1",
            "--label", "Void Linux (Limine)",
            "--loader", r"\\EFI\\BOOT\\BOOTX64.EFI",
        ]
    ) & FG

    # 6. Write limine.conf (pointing to the installed kernel & initramfs)
    vmlinuz = next((root / "boot").glob("vmlinuz-*")).name
    initramfs = next((root / "boot").glob("initramfs-*.img")).name

    limine_conf = dedent(f"""\
        timeout: 3

        /Void Linux
            protocol: linux
            kernel_path: boot():/{vmlinuz}
            cmdline: root=LABEL=void-root rootflags=subvol=@ rw
            module_path: boot():/{initramfs}
    """)
    as_root(cmd.sh["-c", f"printf %s {shlex.quote(limine_conf)} > {root}/boot/limine.conf"]) & FG

    # 7. Finalize inside xchroot (set root password, hostname, services, initramfs)
    chroot_script = dedent("""\
        set -e
        echo "thinkpad-x220" > /etc/hostname
        echo "root:void" | chpasswd
        ln -sf /etc/sv/dhcpcd /etc/runit/runsvdir/default/
        ln -sf /etc/sv/sshd /etc/runit/runsvdir/default/
        xbps-reconfigure -fa
    """)
    as_root(cmd.xchroot[root, "sh", "-c", chroot_script]) & FG
'''


def write_root_file(path: Path, content: str, mode: str = "644") -> None:
    (as_root(cmd.install["-m", mode, "/dev/stdin", path]) << content) & FG


def cleanup_mounts(top: Path) -> None:
    if top.exists():
        # Размонтируем всё рекурсивно (-R), игнорируя ошибку, если ничего не смонтировано
        as_root(cmd.umount["-R", top])(retcode=None)


@temporary_nopass()
def main():
    storage = decrypt_secret("storage.yaml")
    sata = Path(storage["sata"]).resolve()
    top = Path("/mnt/sata-bottom")
    root = top / "@"

    print(f"Configuring {sata}...")
    cleanup_mounts(top)

    as_root(cmd.wipefs["-af", sata]) & FG

    layout = dedent("""\
        label: gpt
        size=16GiB, type=uefi
        type=linux
    """)
    sfdisk_args = ["--lock", "-w", "always", "-W", "always", sata]
    (as_root(cmd.sfdisk[*sfdisk_args]) << layout) & FG
    as_root(cmd.udevadm["settle"]) & FG

    # Обработка имен разделов для NVMe/MMC (p1, p2) и SATA (1, 2)
    part_prefix = f"{sata}p" if sata.name[-1].isdigit() else f"{sata}"
    efi_part = f"{part_prefix}1"
    root_part = f"{part_prefix}2"

    as_root(cmd.mkfs["-t", "vfat", "-F", "32", "-n", "EFI", efi_part]) & FG
    as_root(cmd.mkfs["-t", "btrfs", "-f", "-L", "void-root", root_part]) & FG

    # 1. Монтирование верхнего уровня Btrfs и создание сабволюмов
    as_root(cmd.mkdir["-p", top]) & FG
    as_root(cmd.mount["-o", "subvolid=5", root_part, top]) & FG

    try:
        for subvol in ("@", "@home", "@var_log", "@snapshots"):
            as_root(cmd.btrfs["subvolume", "create", top / subvol]) & FG

        # 2. Монтирование сабволюмов и EFI внутрь @
        for subvol, target in [
            ("@home", root / "home"),
            ("@var_log", root / "var/log"),
            ("@snapshots", root / ".snapshots"),
        ]:
            as_root(cmd.mkdir["-p", target]) & FG
            print(f"binding {top / subvol} {target}")
            as_root(cmd.mount["--bind", top / subvol, target]) & FG

        as_root(cmd.mkdir["-p", root / "boot"]) & FG
        as_root(cmd.mount[efi_part, root / "boot"]) & FG

        # 3. Установка базовой системы Void
        repo = "https://repo-default.voidlinux.org/current/"
        pkgs = ["base-system", "btrfs-progs", "limine", "efibootmgr"]

        as_root(cmd.mkdir["-p", root / "var/db/xbps/keys"]) & FG
        as_root(cmd.cp["-a", "/var/db/xbps/keys/.", root / "var/db/xbps/keys/"]) & FG
        as_root(
            local["env"]["XBPS_ARCH=x86_64"][
                cmd.xbps_install["-S", "-y", "-r", root, "-R", repo, *pkgs]
            ]
        ) & FG

        # 4. Запись fstab
        fstab_content = dedent("""\
            # <file system> <dir> <type> <options> <dump> <pass>
            LABEL=void-root / btrfs defaults,subvol=@ 0 0
            LABEL=void-root /home btrfs defaults,subvol=@home 0 0
            LABEL=void-root /var/log btrfs defaults,subvol=@var_log 0 0
            LABEL=void-root /.snapshots btrfs defaults,subvol=@snapshots 0 0
            LABEL=EFI /boot vfat defaults,fmask=0077,dmask=0077 0 2
            tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0
        """)
        write_root_file(root / "etc/fstab", fstab_content)

        # 5. Установка загрузчика Limine и регистрация в UEFI
        efi_fallback_dir = root / "boot/EFI/BOOT"
        efi_limine_dir = root / "boot/EFI/limine"
        limine_efi = root / "usr/share/limine/BOOTX64.EFI"

        as_root(cmd.mkdir["-p", efi_fallback_dir, efi_limine_dir]) & FG
        as_root(cmd.cp[limine_efi, efi_fallback_dir / "BOOTX64.EFI"]) & FG
        as_root(cmd.cp[limine_efi, efi_limine_dir / "BOOTX64.EFI"]) & FG

        # Регистрация записи в UEFI
        as_root(
            cmd.efibootmgr[
                "--create",
                "--disk",
                sata,
                "--part",
                "1",
                "--label",
                "Void",
                "--loader",
                "/EFI/limine/BOOTX64.EFI",
            ]
        ) & FG

        # 6. Конфигурация limine.conf
        vmlinuz = next((root / "boot").glob("vmlinuz-*")).name
        initramfs = next((root / "boot").glob("initramfs-*.img")).name

        limine_conf = dedent(f"""\
            timeout: 3

            /Void Linux
                protocol: linux
                kernel_path: boot():/{vmlinuz}
                cmdline: root=LABEL=void-root rootflags=subvol=@ rw
                module_path: boot():/{initramfs}
        """)
        write_root_file(root / "boot/limine.conf", limine_conf)

        # 7. Финальная настройка в chroot
        chroot_script = dedent("""\
            set -e
            echo "thinkpad-x220" > /etc/hostname
            echo "root:void" | chpasswd
            ln -sf /etc/sv/dhcpcd /etc/runit/runsvdir/default/
            ln -sf /etc/sv/sshd /etc/runit/runsvdir/default/
            xbps-reconfigure -fa
        """)
        (as_root(cmd.xchroot[root, "sh"]) << chroot_script) & FG

    finally:
        cleanup_mounts(top)
