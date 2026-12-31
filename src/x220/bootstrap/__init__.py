from pathlib import Path

import click
from plumbum import FG, cmd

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

        for entry in storage.no_root_subvols.items():
            subvol, mount = entry[0], entry[1]
            # print(subvol, sata_bottom / storage.root_subvol / mount.lstrip("/"))
            source = sata_bottom / subvol
            target = sata_bottom / storage.root_subvol / mount.lstrip("/")
            # click.echo(f"binding {source} {target}")
            as_root(cmd.mkdir["-p", target]) & FG
            as_root(cmd.mount["--bind", source, target]) & FG

            """
            

Create subvolume '/mnt/sata-bottom/@'
Create subvolume '/mnt/sata-bottom/@home'
Create subvolume '/mnt/sata-bottom/@var_log'
Create subvolume '/mnt/sata-bottom/@snapshots'
binding /mnt/sata-bottom/@home /mnt/sata-bottom/@/home
binding /mnt/sata-bottom/@var_log /mnt/sata-bottom/@/var/log
binding /mnt/sata-bottom/@snapshots /mnt/sata-bottom/@/.snapshots
[*] Updating repository `https://repo-default.voidlinux.org/current//x86_64-repodata' ...
            """


"""
Meanwhile I have:

Create subvolume '/mnt/sata-bottom/@root'
Create subvolume '/mnt/sata-bottom/@home'
Create subvolume '/mnt/sata-bottom/@var_log'
Create subvolume '/mnt/sata-bottom/@projects'
Create subvolume '/mnt/sata-bottom/@docker'
Create subvolume '/mnt/sata-bottom/@snapshots'
binding /mnt/sata-bottom/@home /mnt/sata-bottom/@root/home
binding /mnt/sata-bottom/@var_log /mnt/sata-bottom/@root/var/log
binding /mnt/sata-bottom/@projects /mnt/sata-bottom/@root/projects
binding /mnt/sata-bottom/@docker /mnt/sata-bottom/@root/var/lib/docker
binding /mnt/sata-bottom/@snapshots /mnt/sata-bottom/@root/.snapshots


"""
# mount --bind, base install, chroot, uefi, limine

# print(state.git["token"])
# v = as_root(cmd.cat["/etc/doas.conf"])()
# print(v)
# click.echo(state.storage["sdcard"])
