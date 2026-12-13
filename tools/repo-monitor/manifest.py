"""Read the project and the dependencies that its manifest pins."""

import yaml

from mirror import git
from model import Project, ReadError, github_slug


def root_project(checkout):
    url = git(checkout, "config", "--get", "remote.origin.url",
              error="No origin URL is configured for this project.").strip()
    return Project(github_slug(url).split("/")[1], url)


def _dependency(entry, defaults, remotes):
    name = entry["name"]
    url = entry.get("url")
    if not url:
        base = remotes[entry.get("remote", defaults.get("remote"))]
        url = base.rstrip("/") + "/" + entry.get("repo-path", name)
    revision = entry.get("revision", defaults.get("revision", "master"))
    if not all(isinstance(value, str) and value for value in (name, url, revision)):
        raise ValueError("project")
    return Project(name, url, revision)


def dependencies(contents, root_name):
    try:
        # BaseLoader keeps numeric-looking SHAs and their leading zeros.
        manifest = yaml.load(contents, Loader=yaml.BaseLoader)["manifest"]
        defaults = manifest.get("defaults", {})
        remotes = {item["name"]: item["url-base"] for item in manifest.get("remotes", [])}
        entries = manifest.get("projects", [])
        if not isinstance(entries, list):
            raise ValueError("projects")
        projects = [_dependency(entry, defaults, remotes) for entry in entries]
        names = [root_name, *(project.name for project in projects)]
        if len(set(names)) != len(names):
            raise ValueError("duplicate project name")
        return projects
    except (yaml.YAMLError, KeyError, TypeError, AttributeError, ValueError) as exc:
        raise ReadError("Could not read the project list from manifest.yaml on origin.") from exc
