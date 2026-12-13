"""The data that the monitor reads from origin."""

from dataclasses import dataclass, field
import re


class ReadError(Exception):
    """A read failed. Its message is safe to display in the monitor."""


def github_slug(url):
    # Only pass a GitHub origin to Git or the REST API, never a path or helper.
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
        r"([\w.-]+)/([\w.-]+?)(?:\.git)?/?",
        url, re.ASCII,
    )
    if not match or any(part in (".", "..") for part in match.groups()):
        raise ReadError("Unsupported repository URL. The origin must be on github.com.")
    return "/".join(match.groups())


@dataclass(frozen=True)
class Project:
    """A repository on origin. Only dependencies pin a revision."""
    name: str
    url: str
    revision: str | None = None

    @property
    def slug(self):
        return github_slug(self.url)


@dataclass(frozen=True)
class Refs:
    branch: str
    head: str
    branches: dict[str, str]


@dataclass
class Repository:
    """One repository of the manifest as origin shows it."""
    name: str
    url: str
    revision: str | None
    slug: str | None = None
    branch: str | None = None
    head: str | None = None
    branches: dict[str, str] = field(default_factory=dict)
    pin: str | None = None
    ahead: int = 0
    behind: int = 0
    status: str | None = None
    errors: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Snapshot:
    checked_at: str
    repos: list[Repository]
