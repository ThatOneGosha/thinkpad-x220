import shlex
from plumbum import cmd, FG
from contextlib import contextmanager

DOAS_NOPASS = "permit nopass :wheel"
DOAS_PERSIST = "permit persist :wheel"


def configure_doas(content: str, via_doas: bool) -> None:
    payload = shlex.quote(content.rstrip() + "\n")
    script = f"printf %s {payload} | install -m 600 /dev/stdin /etc/doas.conf"
    if via_doas:
        cmd.doas["sh", "-c", script] & FG
    else:
        cmd.su["-c", script] & FG


@contextmanager
def temporary_nopass():
    """Temporarily grant passwordless doas access to :wheel for automated steps.

    Prompts once for the root password via `su` to write a `nopass` rule to
    `/etc/doas.conf`, allowing subsequent `doas` calls within the context
    to run non-interactively. Restores `permit persist :wheel` on exit.
    """
    configure_doas(DOAS_NOPASS, via_doas=False)
    try:
        yield
    finally:
        configure_doas(DOAS_PERSIST, via_doas=True)
