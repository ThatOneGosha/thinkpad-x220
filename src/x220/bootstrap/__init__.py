import click
from plumbum import cmd

from .state import AppState


@click.group(invoke_without_command=True)
@click.option("-f", "--force", is_flag=True)
@click.pass_context
def cli(ctx: click.Context, force: bool) -> None:
    ctx.obj = (state := AppState(force=force))
    # click.echo(state.storage["sdcard"])
