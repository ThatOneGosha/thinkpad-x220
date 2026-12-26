import click
from bootstrap import cli as bootstrap_cli
from converge import cli as converge_cli
from operations import cli as operations_cli


@click.group()
def cli():
    """System control plane for thinkpad-x220.

    Install / reinstall in editable mode: uv tool install --editable .
    """
    pass


# Full names
cli.add_command(bootstrap_cli, name="bootstrap")
cli.add_command(converge_cli, name="converge")
cli.add_command(operations_cli, name="operations")

# Short aliases
cli.add_command(bootstrap_cli, name="b")
cli.add_command(converge_cli, name="c")
cli.add_command(operations_cli, name="o")
