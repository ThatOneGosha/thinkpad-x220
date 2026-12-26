import click


@click.command()
def cli() -> None:
    click.echo("Hello from operations")
