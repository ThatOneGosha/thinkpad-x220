from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from .sops import sops_decrypt


@dataclass
class AppState:
    force: bool

    @property
    def project_root(self) -> Path:
        return Path(__file__).parents[3].resolve()

    @property
    def secrets_dir(self) -> Path:
        return self.project_root / "secrets"

    @cached_property
    def storage(self) -> dict:
        return sops_decrypt(self.secrets_dir / "storage.yaml")

    @cached_property
    def git(self) -> dict:
        return sops_decrypt(self.secrets_dir / "git.yaml")
