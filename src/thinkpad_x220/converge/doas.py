import os
from pathlib import Path

import click
from plumbum.commands.base import BaseCommand, BoundCommand
from plumbum import cmd


def configure_doas(config: str) -> None:
    if os.geteuid() != 0:
        raise click.ClickException("Root required to configure doas.")

    path = Path("/etc/doas.conf")
    path.write_text(config.rstrip() + "\n")
    path.chmod(0o600)


def as_root(command: BaseCommand) -> BoundCommand:
    return cmd.doas[command]
