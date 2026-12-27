import click

from .bootstrap import cli as bootstrap_cli
from .converge import cli as converge_cli
from .operations import cli as operations_cli
from .converge.doas import temporary_nopass


@click.group()
@click.option("-f", "--force", is_flag=True)
@click.pass_context
def cli(ctx: click.Context, force: bool) -> None:
    ctx.with_resource(temporary_nopass())
    ctx.obj = force


for name in ["bootstrap", "b"]:
    cli.add_command(bootstrap_cli, name)
for name in ["converge", "c"]:
    cli.add_command(converge_cli, name)
for name in ["operations", "o"]:
    cli.add_command(operations_cli, name)
