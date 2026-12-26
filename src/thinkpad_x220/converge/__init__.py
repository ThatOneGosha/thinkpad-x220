import click
from plumbum import cmd


from .git import set_git_userdata, git_auth
from .doas import configure_doas


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx: click.Context) -> None:
    force: bool = ctx.obj

    if not ctx.invoked_subcommand:
        click.echo("Starting full convergence...")

        configure_doas("permit nopass :wheel")


@cli.command("git-userdata")
@click.option("--email", default="thatonegosha@gmail.com")
@click.option("--name", default="thatonegosha")
def _set_git_userdata(email: str, name: str) -> None:
    set_git_userdata(email, name)


@cli.command("git-auth")
@click.argument("token")
def _git_auth(token: str) -> None:
    git_auth(token)


@cli.command("configure-doas")
@click.option("--content", default="permit nopass :wheel")
def _configure_doas(content: str) -> None:
    configure_doas(content)
