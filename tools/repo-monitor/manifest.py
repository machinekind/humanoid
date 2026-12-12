"""Repositories and pinned revisions declared by the project manifest."""

from dataclasses import dataclass
import re

import yaml

from errors import ReadError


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
    name: str
    url: str
    revision: str | None = None

    @property
    def slug(self):
        return github_slug(self.url)


def _project(entry, defaults, remotes):
    name = entry["name"]
    if not isinstance(name, str) or not name:
        raise ValueError("name")

    url = entry.get("url")
    if not url:
        base = remotes[entry.get("remote", defaults.get("remote"))]
        url = base.rstrip("/") + "/" + entry.get("repo-path", name)
    revision = entry.get("revision", defaults.get("revision", "master"))
    if not isinstance(url, str) or not isinstance(revision, str) or not revision:
        raise ValueError("project")
    return Project(name, url, revision)


def dependencies(contents, root_name):
    try:
        # Keep numeric-looking SHAs and their leading zeros.
        manifest = yaml.load(contents, Loader=yaml.BaseLoader)["manifest"]
        defaults = manifest.get("defaults", {})
        remotes = {item["name"]: item["url-base"] for item in manifest.get("remotes", [])}
        entries = manifest.get("projects", [])
        if not isinstance(entries, list):
            raise ValueError("projects")

        projects = [_project(entry, defaults, remotes) for entry in entries]
        names = {project.name for project in projects}
        if root_name in names or len(names) != len(projects):
            raise ValueError("duplicate project name")
        return projects
    except (yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ReadError("Could not read the project list from manifest.yaml on origin.") from exc
