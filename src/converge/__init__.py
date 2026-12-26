import click
from plumbum import cmd
from .leds import toggle_led


@click.group(invoke_without_command=True)
@click.option("-f", "--force", is_flag=True)
@click.pass_context
def cli(ctx: click.Context, force: bool) -> None:
    if not ctx.invoked_subcommand:
        click.echo("Starting full convergence...")

        toggle_led("thinklight", "off")
        toggle_led("power", "off")

        click.echo("Leds configured.")


@cli.command("thinklight")
@click.argument("state", type=click.Choice(["on", "off"]), default="off")
def set_thinklight(state: str) -> None:
    toggle_led("thinklight", state)
    click.echo(f"Thinklight: {state}")


@cli.command("power-led")
@click.argument("state", type=click.Choice(["on", "off"]), default="off")
def set_power_led(state: str) -> None:
    toggle_led("power", state)
    click.echo(f"Power LED: {state}")


@cli.command("git-userdata")
@click.option("--email", default="thatonegosha@gmail.com")
@click.option("--name", default="thatonegosha")
def set_git_userdata(email: str, name: str) -> None:
    cmd.git("config", "--global", "user.email", email)
    cmd.git("config", "--global", "user.name", name)
