import click
from plumbum import cmd

from .priv import temporary_nopass
from .state import AppState
from .storage import delete_me_later_please


@click.group(invoke_without_command=True)
@click.option("-f", "--force", is_flag=True)
@click.pass_context
def cli(ctx: click.Context, force: bool) -> None:
    ctx.with_resource(temporary_nopass())
    ctx.obj = (state := AppState(force=force))

    delete_me_later_please(state.storage["sata"])

    # print(state.git["token"])
    # v = as_root(cmd.cat["/etc/doas.conf"])()
    # print(v)
    # click.echo(state.storage["sdcard"])
