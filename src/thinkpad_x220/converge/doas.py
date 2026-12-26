import shlex
from plumbum import cmd, FG


def configure_doas(content: str) -> None:
    payload = shlex.quote(content.rstrip() + "\n")
    script = f"printf %s {payload} | install -m 600 /dev/stdin /etc/doas.conf"
    cmd.su["-c", script] & FG
