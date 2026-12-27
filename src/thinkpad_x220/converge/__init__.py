import click
from plumbum import cmd


from .git import set_git_userdata, git_auth
from .doas import configure_doas
from ..secrets import decrypt_secret

DOAS_PERMITTIVE_CONFIG = "permit nopass :wheel"


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx: click.Context) -> None:
    force: bool = ctx.obj

    if not ctx.invoked_subcommand:
        click.echo("Starting full convergence...")
        configure_doas(DOAS_PERMITTIVE_CONFIG)

        git_secret = decrypt_secret("git.yaml")
        set_git_userdata(git_secret.email, git_secret.name)
        git_auth(git_secret.token)


@cli.command("git-userdata")
@click.option("--email", default=lambda: decrypt_secret("git.yaml").email)
@click.option("--name", default=lambda: decrypt_secret("git.yaml").name)
def _set_git_userdata(email: str, name: str) -> None:
    set_git_userdata(email, name)


@cli.command("git-auth")
@click.option("--token", default=lambda: decrypt_secret("git.yaml").token)
def _git_auth(token: str) -> None:
    git_auth(token)


@cli.command("configure-doas")
@click.option("--content", default=DOAS_PERMITTIVE_CONFIG)
def _configure_doas(content: str) -> None:
    configure_doas(content)
