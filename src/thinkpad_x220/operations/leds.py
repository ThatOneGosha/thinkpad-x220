from pathlib import Path
from plumbum import cmd


def toggle_led(device: str, state: str) -> None:
    current = Path(f"/sys/class/leds/{device}/brightness")
    limit = Path(f"/sys/class/leds/{device}/max_brightness").read_text().strip()
    (cmd.doas[cmd.tee[current]] << f"{limit if state == 'on' else '0'}\n")()
