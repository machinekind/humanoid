"""Read open pull requests using the GitHub REST API."""

from http.client import HTTPException
from itertools import count
import json
import os
import subprocess
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from errors import ReadError


def github_token():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        result = subprocess.run(
            ["gh", "auth", "token", "--hostname", "github.com"],
            capture_output=True, timeout=5, check=True, text=True,
        )
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _http_error(error):
    if error.code == 429 or (error.code == 403 and (
        error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After")
    )):
        return "GitHub API rate limit reached."
    if error.code in (401, 404):
        return ("Cannot access pull requests through the GitHub API. "
                "Authenticate gh or set GH_TOKEN on the server.")
    if error.code == 403:
        return "GitHub denied access to pull requests (HTTP 403)."
    return f"GitHub did not return pull requests (HTTP {error.code})."


def _pull_page(slug, page, headers):
    url = (f"https://api.github.com/repos/{slug}/pulls?state=open&per_page=100"
           f"&sort=updated&direction=desc&page={page}")
    try:
        with urlopen(Request(url, headers=headers), timeout=15) as response:
            return json.load(response), 'rel="next"' in response.headers.get("Link", "")
    except HTTPError as exc:
        raise ReadError(_http_error(exc)) from exc
    except (HTTPException, URLError, OSError, ValueError) as exc:
        raise ReadError("Could not read pull requests from the GitHub API.") from exc


def _pull_summary(item, slug):
    head = item["head"]
    source_repo = (head.get("repo") or {}).get("full_name", "")
    return {
        "number": item["number"],
        "title": item["title"],
        "draft": item["draft"],
        "author": (item["user"] or {}).get("login"),
        "updated": item["updated_at"],
        "source": head["label"],
        "headSha": head["sha"],
        "target": item["base"]["ref"],
        "originBranch": head["ref"] if source_repo.casefold() == slug.casefold() else None,
    }


def open_pulls(slug, token):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "humanoid-repo-monitor"}
    if token:
        headers["Authorization"] = "Bearer " + token

    pulls = []
    for page in count(1):
        items, more = _pull_page(slug, page, headers)
        pulls.extend(_pull_summary(item, slug) for item in items)
        if not more:
            return pulls
