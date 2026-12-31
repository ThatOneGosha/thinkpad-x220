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
        for entry in storage.btrfs_subvols.items():
            subvol = entry[0]
            as_root(cmd.btrfs["subvolume", "create", sata_bottom / subvol]) & FG

    # mount --bind, base install, chroot, uefi, limine

    # print(state.git["token"])
    # v = as_root(cmd.cat["/etc/doas.conf"])()
    # print(v)
    # click.echo(state.storage["sdcard"])
