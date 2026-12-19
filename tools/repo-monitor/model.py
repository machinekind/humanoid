"""The data that the monitor reads from origin and GitHub."""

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
    tags: dict[str, str]


@dataclass(frozen=True)
class Commit:
    sha: str
    parents: list[str]
    date: str
    author: str
    subject: str
    body: str
    pr: int | None


@dataclass(frozen=True)
class Changes:
    """The first-parent preview of a range and the number of changes in it."""
    commits: list[Commit]
    count: int


@dataclass(frozen=True)
class Range:
    """A history the browser can request by its id. Tips are git log revisions."""
    id: str
    label: str
    tips: list[str]
    compare: tuple[str, str] | None = None
    listed: bool = True


@dataclass(frozen=True)
class Reviewer:
    name: str
    team: bool
    url: str | None


@dataclass(frozen=True)
class Review:
    login: str | None
    state: str
    url: str | None = None


@dataclass(frozen=True)
class Link:
    """An issue or pull request in a repository of the manifest."""
    slug: str
    number: int


@dataclass
class Pull:
    number: int
    title: str
    body: str
    author: str | None
    updated: str
    draft: bool
    source: str
    head_sha: str
    target: str
    source_repo: str | None
    source_branch: str
    requested: list[Reviewer]
    reviews: list[Review] | None
    review: str
    checks: str | None
    conflict: bool | None
    closes: list[Link]


@dataclass
class Issue:
    number: int
    title: str
    body: str
    author: str | None
    updated: str
    labels: list[str]
    assignees: list[str]
    comments: int
    pulls: list[Link] = field(default_factory=list)


@dataclass
class Repository:
    """One repository of the manifest as origin and GitHub show it."""
    name: str
    url: str
    revision: str | None
    slug: str | None = None
    branch: str | None = None
    head: str | None = None
    branches: dict[str, str] = field(default_factory=dict)
    tags: dict[str, str] = field(default_factory=dict)
    pin: str | None = None
    ahead: int = 0
    behind: int = 0
    status: str | None = None
    recent: list[Commit] = field(default_factory=list)
    pinned: Commit | None = None
    unpinned: Changes | None = None
    pin_only: Changes | None = None
    manifest_change: Commit | None = None
    since_manifest: int | None = None
    ranges: list[Range] = field(default_factory=list)
    pulls: list[Pull] | None = None
    issues: list[Issue] | None = None
    errors: dict[str, str] = field(default_factory=dict)

    @property
    def project(self):
        return Project(self.name, self.url, self.revision)


@dataclass(frozen=True)
class Snapshot:
    checked_at: str
    repos: list[Repository]
    pending: bool = False
