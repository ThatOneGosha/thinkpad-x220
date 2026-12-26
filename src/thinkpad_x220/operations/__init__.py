import click
from .leds import toggle_led


@click.group()
def cli() -> None:
    pass


@cli.command("led")
@click.argument("device", type=str)
@click.argument("state", type=click.Choice(["on", "off"]), default="on")
def set_led(device: str, state: str) -> None:
    if device in ["thinklight", "thinkvantage", "power", "standby"]:
        device = f"tpacpi::{device}"
    toggle_led(device, state)
