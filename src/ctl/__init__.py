import click
from bootstrap import cli as bs
from converge import cli as cv
from operations import cli as ops


# To install: uv tool install --editable .
@click.group()
def cli():
    pass


ENTRIES = {
    bs: ("bootstrap", "b"),
    cv: ("converge", "c"),
    ops: ("operations", "o"),
}
for cmd, aliases in ENTRIES.items():
    for alias in aliases:
        cli.add_command(cmd, name=alias)
