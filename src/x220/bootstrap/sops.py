from functools import cache
import json
from pathlib import Path

from plumbum import cmd


@cache
def sops_decrypt(secret_path: Path) -> dict:
    raw = cmd.sops("-d", "--output-type", "json", secret_path)
    return json.loads(raw)
