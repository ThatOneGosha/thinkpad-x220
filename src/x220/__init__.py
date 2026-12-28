from dataclasses import dataclass

import click

from .bootstrap import cli as bootstrap_cli
from .converge import cli as converge_cli
from .operations import cli as operations_cli
from .priv import temporary_nopass


@dataclass(frozen=True)
class AppState:
    force: bool = False


@click.group()
@click.option("-f", "--force", is_flag=True)
@click.pass_context
def cli(ctx: click.Context, force: bool) -> None:
    ctx.with_resource(temporary_nopass())
    ctx.obj = AppState(force=force)


cli.add_command(bootstrap_cli, "bootstrap")
cli.add_command(converge_cli, "converge")
cli.add_command(operations_cli, "operations")
