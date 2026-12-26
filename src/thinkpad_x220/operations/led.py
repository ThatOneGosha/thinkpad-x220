from pathlib import Path
from plumbum import cmd
from ..converge.doas import as_root


def toggle_led(device: str, state: str) -> None:
    current = Path(f"/sys/class/leds/{device}/brightness")
    limit = Path(f"/sys/class/leds/{device}/max_brightness").read_text().strip()
    (as_root(cmd.tee[current]) << f"{limit if state == 'on' else '0'}\n")()
