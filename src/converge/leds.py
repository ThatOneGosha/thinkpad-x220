from pathlib import Path


def toggle_led(device: str, state: str) -> None:
    current = Path(f"/sys/class/leds/tpacpi::{device}/brightness")
    limit = Path(f"/sys/class/leds/tpacpi::{device}/max_brightness").read_text()
    current.write_text(f"{limit.strip() if state == 'on' else '0'}\n")
