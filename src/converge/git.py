from plumbum import cmd


def set_git_userdata(email: str, name: str) -> None:
    cmd.git("config", "--global", "user.email", email)
    cmd.git("config", "--global", "user.name", name)


def git_auth(token: str) -> None:
    (cmd.gh["auth", "login", "--with-token"] << token).run()
    cmd.gh("auth", "setup-git")
