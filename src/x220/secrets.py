from functools import cache
from pathlib import Path

from plumbum import cmd
from pydantic import BaseModel

SECRETS_DIR = Path(__file__).resolve().parents[2] / "secrets"


class GitSecret(BaseModel):
    name: str
    email: str
    token: str


SCHEMAS = {
    "git.yaml": GitSecret,
}


@cache
def decrypt_secret(name: str):
    raw = cmd.sops("-d", "--output-type", "json", SECRETS_DIR / name)
    return SCHEMAS[name].model_validate_json(raw)
