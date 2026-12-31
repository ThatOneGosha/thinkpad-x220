import base64
from datetime import datetime
from pathlib import Path
from textwrap import dedent

import click
from plumbum import FG, cmd, local

# from plumbum import cmd
from .priv import as_root, temporary_nopass
from .state import AppState
from .storage import StorageLayout, get_parts, partition_device, setup_fs, with_mount


@click.group(invoke_without_command=True)
@click.option("-f", "--force", is_flag=True)
@click.pass_context
def cli(ctx: click.Context, force: bool) -> None:
    ctx.with_resource(temporary_nopass())
    ctx.obj = (state := AppState(force=force))

    sata = state.storage["sata"]
    storage = StorageLayout()

    if not force:
        click.confirm(f"Reconfigure {sata}? All data will be lost!", abort=True)

    partition_device(sata, layout=storage.part_layout)
    setup_fs(sata)

    with with_mount(
        mountpoint=(sata_bottom := Path("/mnt/sata-bottom")),
        args=("-o", "subvolid=5", get_parts(sata)[2]),
    ):
        for entry in storage.all_subvols.items():
            as_root(cmd.btrfs["subvolume", "create", sata_bottom / entry[0]]) & FG

        root = sata_bottom / storage.root_subvol

        for entry in storage.no_root_subvols.items():
            subvol, mount = entry[0], entry[1]
            # print(subvol, sata_bottom / storage.root_subvol / mount.lstrip("/"))
            # root = sata_bottom / storage.root_subvol
            source = sata_bottom / subvol
            target = root / mount.lstrip("/")
            # click.echo(f"binding {source} {target}")
            as_root(cmd.mkdir["-p", target]) & FG
            as_root(cmd.mount["--bind", source, target]) & FG

        as_root(cmd.mkdir["-p", root / "boot"]) & FG
        as_root(cmd.mount[get_parts(sata)[1], root / "boot"]) & FG

        as_root(cmd.mkdir["-p", root / "var/db/xbps/keys"]) & FG
        as_root(cmd.cp["-a", "/var/db/xbps/keys/.", root / "var/db/xbps/keys/"]) & FG

        # repo = "https://repo-default.voidlinux.org/current/musl"
        # pkgs = ["base-system", "btrfs-progs", "limine", "efibootmgr"]
        repo = "/mnt/external_archive/xbps_mirror/data/musl"
        pkgs = ["base-system", "btrfs-progs", "limine", "efibootmgr"]

        as_root(
            local["env"]["XBPS_ARCH=x86_64-musl"][
                cmd.xbps_install["-S", "-y", "-r", root, "-R", repo, *pkgs]
            ]
        ) & FG
        (
            as_root(cmd.install["-m", "644", "/dev/stdin", root / "etc/fstab"])
            << storage.fstab_content
        ) & FG
        # ! UNTRUSTED
        efi_fallback_dir = root / "boot/EFI/BOOT"
        efi_limine_dir = root / "boot/EFI/limine"
        limine_efi = root / "usr/share/limine/BOOTX64.EFI"

        as_root(cmd.mkdir["-p", efi_fallback_dir, efi_limine_dir]) & FG
        as_root(cmd.cp[limine_efi, efi_fallback_dir / "BOOTX64.EFI"]) & FG
        as_root(cmd.cp[limine_efi, efi_limine_dir / "BOOTX64.EFI"]) & FG
        now = datetime.now().strftime("%y_%m_%d_%H_%M_%S")

        as_root(
            cmd.efibootmgr[
                "--create",
                "--disk",
                sata,
                "--part",
                "1",
                "--label",
                f"void_linux_{now}",
                "--loader",
                "/EFI/limine/BOOTX64.EFI",
            ]
        ) & FG

        vmlinuz = next((root / "boot").glob("vmlinuz-*")).name
        initramfs = next((root / "boot").glob("initramfs-*.img")).name

        (
            as_root(cmd.install["-m", "644", "/dev/stdin", root / "boot/limine.conf"])
            << storage.limine_conf(vmlinuz, initramfs)
        ) & FG

        (
            as_root(
                cmd.xchroot[root, "install", "-m", "644", "/dev/stdin", "/etc/hostname"]
            )
            << "thinkpad-x220"
        ) & FG

        #        (as_root(cmd.xchroot[root, "chpasswd"]) << "root:void\n") & FG

        (
            as_root(
                cmd.xchroot[
                    root, "ln", "-sf", "/etc/sv/dhcpcd", "/etc/runit/runsvdir/default"
                ]
            )
        ) & FG

        (
            as_root(
                cmd.xchroot[
                    root, "ln", "-sf", "/etc/sv/sshd", "/etc/runit/runsvdir/default"
                ]
            )
        ) & FG

        (as_root(cmd.xchroot[root, "xbps-reconfigure", "-fa"])) & FG
        """
        pwd_hash = cmd.openssl["passwd", "-6", "void"]().strip()
        cmd.doas[
            cmd.sed["-i", f"s|^root:[^:]:|root:{pwd_hash}:|", root / "etc/shadow"]
        ] & FG
        """
        (as_root(cmd.xchroot[root, "pwconv"])) & FG
        (
            as_root(cmd.xchroot[root, "chpasswd", "-c", "SHA512"])
            << "root:124412441244\n"
        ) & FG

        """
        # 7. Финальная настройка в chroot
        chroot_cmd = (
            'echo "thinkpad-x220" > /etc/hostname && '
            'echo "root:void" | chpasswd && '
            "ln -sf /etc/sv/dhcpcd /etc/runit/runsvdir/default/ && "
            "ln -sf /etc/sv/sshd /etc/runit/runsvdir/default/ && "
            "xbps-reconfigure -fa"
        )

        as_root(cmd.xchroot[root, "sh", "-c", chroot_cmd]) & FG
       """
