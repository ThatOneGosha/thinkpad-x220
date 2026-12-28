from pathlib import Path

from plumbum import cmd

from ..priv import as_root


def toggle_led(device: str, state: str) -> None:
    leds = Path("/sys/class/leds") / device
    target = leds / "brightness"
    maximum = (leds / "max_brightness").read_text().strip()
    value = f"{maximum}\n" if state == "on" else "0\n"
    (as_root(cmd.tee[str(target)]) << value)()
