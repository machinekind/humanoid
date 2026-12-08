"""Run Git commands for the monitor's isolated repositories."""

import os
import subprocess

from errors import ReadError


# A Git hook can pass its working repository to a child process.
REPOSITORY_ENV = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_SHALLOW_FILE", "GIT_NAMESPACE", "GIT_CONFIG",
}


def git(directory, *args, error):
    env = {key: value for key, value in os.environ.items() if key not in REPOSITORY_ENV}
    env.update(GIT_TERMINAL_PROMPT="0", GIT_NO_REPLACE_OBJECTS="1")
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), *args], capture_output=True,
            env=env, stdin=subprocess.DEVNULL, start_new_session=True, timeout=90, check=True,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ReadError(error) from exc
    return result.stdout.decode("utf-8", errors="replace")


def read_origin(directory, project, *args, error):
    def run(url, *options):
        # Lazy fetches in a partial clone inherit the same origin as the parent command.
        return git(directory, "-c", f"remote.origin.url={url}", *options, *args, error=error)

    try:
        return run(project.url)
    except ReadError:
        if project.url.startswith("https://"):
            raise

    try:
        return run(f"https://github.com/{project.slug}.git")
    except ReadError:
        # Private origins can still use the configured SSH identity when port 22 is blocked.
        return run(project.url, "-c", "core.sshCommand=ssh -o Hostname=ssh.github.com -p 443 "
                   "-o HostKeyAlias=github.com -o BatchMode=yes -o ConnectTimeout=10")
