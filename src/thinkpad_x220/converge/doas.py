import os
from pathlib import Path

import click


def configure_doas(config: str) -> None:
    if os.geteuid() != 0:
        raise click.ClickException("Root required to configure doas.")

    path = Path("/etc/doas.conf")
    path.write_text(config.rstrip() + "\n")
    path.chmod(0o600)
