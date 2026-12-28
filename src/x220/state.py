from dataclasses import dataclass

import click


@dataclass(frozen=True)
class AppState:
    force: bool = False
