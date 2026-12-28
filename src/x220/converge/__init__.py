import click
from plumbum import cmd

from ..secrets import decrypt_secret
from ..state import AppState
from .git import git_auth, set_git_userdata


@click.group(invoke_without_command=True)
@click.pass_context
def cli(ctx: click.Context) -> None:
    state: AppState = ctx.obj
    if not ctx.invoked_subcommand:
        click.echo("Starting full convergence...")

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
