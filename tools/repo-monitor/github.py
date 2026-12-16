"""Read open pull requests, reviews, checks and issues from GitHub."""

from http.client import HTTPException
from itertools import count
import json
import os
from pathlib import Path
import subprocess
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from dotenv import dotenv_values

from model import Issue, Link, Pull, ReadError, Review, Reviewer


ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
OPEN = "&state=open&sort=updated&direction=desc"


def github_token():
    """Read the token from the environment, then .env, then the GitHub CLI."""
    # Keep .env out of the environment that Git and SSH inherit.
    try:
        project = dotenv_values(ENV_FILE, interpolate=False)
    except (OSError, UnicodeError):
        project = {}
    for source in (os.environ, project):
        if token := source.get("GH_TOKEN") or source.get("GITHUB_TOKEN"):
            return token
    try:
        result = subprocess.run(["gh", "auth", "token", "--hostname", "github.com"],
                                capture_output=True, timeout=5, check=True, text=True)
        return result.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def _http_error(error, resource):
    if error.code == 429 or (error.code == 403 and (
        error.headers.get("X-RateLimit-Remaining") == "0" or error.headers.get("Retry-After")
    )):
        return "GitHub API rate limit reached."
    if error.code in (401, 403, 404):
        return f"Cannot access {resource}. Check the GitHub token and repository permissions."
    return f"GitHub did not return {resource} (HTTP {error.code})."


def _request(url, token, resource, payload=None):
    """Return the decoded response and whether another page follows."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "humanoid-repo-monitor"}
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    try:
        with urlopen(Request(url, headers=headers, data=data), timeout=15) as response:
            return json.load(response), 'rel="next"' in response.headers.get("Link", "")
    except HTTPError as exc:
        with exc:
            raise ReadError(_http_error(exc, resource)) from exc
    except (HTTPException, URLError, OSError, ValueError) as exc:
        raise ReadError(f"Could not read {resource} from the GitHub API.") from exc


def _items(slug, path, token, resource, query=""):
    for page in count(1):
        url = f"https://api.github.com/repos/{slug}/{path}?per_page=100&page={page}{query}"
        items, more = _request(url, token, resource)
        yield from items
        if not more:
            return


def _excerpt(text):
    text = (text or "").strip()
    return text if len(text) <= 3000 else text[:3000] + "…"


def _login(user):
    return (user or {}).get("login")


def open_issues(slug, token):
    return [
        Issue(item["number"], item["title"], _excerpt(item.get("body")), _login(item["user"]),
              item["updated_at"], [label["name"] for label in item["labels"]],
              [user["login"] for user in item["assignees"]], item["comments"])
        for item in _items(slug, "issues", token, "issues", OPEN) if "pull_request" not in item
    ]


def review_state(decision, reviews, requested):
    """Summarise the reviews of a pull request in one state."""
    if reviews is None:
        return "UNKNOWN"
    if decision:
        return decision
    for state in ("CHANGES_REQUESTED", "APPROVED", "COMMENTED"):
        if any(review.state == state for review in reviews):
            return state
    return "REQUESTED" if requested else "NONE"


def open_pulls(slug, token):
    if token:
        try:
            return _graphql_pulls(slug, token)
        except ReadError:
            # Limited tokens can still have read access to the REST endpoints.
            pass
    return [_rest_pull(item, slug, token) for item in _items(slug, "pulls", token, "pull requests", OPEN)]


# One request per page includes the review state and checks for every PR.
PULL_QUERY = """
query($owner: String!, $name: String!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(states: OPEN, first: 50, after: $after, orderBy: {field: UPDATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number title bodyText updatedAt author { login } isDraft headRefName headRefOid baseRefName
        headRepository { nameWithOwner } headRepositoryOwner { login } headRef { name }
        mergeable reviewDecision
        closingIssuesReferences(first: 50) { nodes { number repository { nameWithOwner } } }
        reviewRequests(first: 50) {
          nodes { requestedReviewer { ... on User { login url } ... on Team { slug url } } }
        }
        latestReviews(first: 100) { nodes { author { login } state url } }
        commits(last: 1) { nodes { commit { statusCheckRollup { state } } } }
      }
    }
  }
}
"""


def _graphql_pulls(slug, token):
    owner, name = slug.split("/")
    variables = {"owner": owner, "name": name, "after": None}
    pulls = []
    while True:
        response, _ = _request("https://api.github.com/graphql", token, "pull requests",
                               {"query": PULL_QUERY, "variables": variables})
        repository = (response.get("data") or {}).get("repository")
        if response.get("errors") or not repository:
            raise ReadError("Could not read pull request details.")
        page = repository["pullRequests"]
        pulls += [_graphql_pull(item, slug) for item in page["nodes"]]
        if not page["pageInfo"]["hasNextPage"]:
            return pulls
        variables["after"] = page["pageInfo"]["endCursor"]


def _graphql_pull(pr, slug):
    owner = _login(pr["headRepositoryOwner"])
    source_repo = (pr["headRepository"] or {}).get("nameWithOwner")
    origin = source_repo and source_repo.casefold() == slug.casefold()
    branch = pr["headRefName"]
    requested = []
    for request in pr["reviewRequests"]["nodes"]:
        reviewer = request["requestedReviewer"] or {}
        if name := reviewer.get("login") or reviewer.get("slug"):
            requested.append(Reviewer(name, "slug" in reviewer, reviewer.get("url")))
    reviews = [Review(_login(review["author"]), review["state"], review.get("url"))
               for review in pr["latestReviews"]["nodes"]
               if review["state"] not in ("PENDING", "DISMISSED")]
    issues = (pr["closingIssuesReferences"] or {}).get("nodes", [])
    commits = pr["commits"]["nodes"]
    checks = commits[0]["commit"]["statusCheckRollup"] if commits else None
    return Pull(
        pr["number"], pr["title"], _excerpt(pr["bodyText"]), _login(pr["author"]), pr["updatedAt"],
        draft=pr["isDraft"], source=branch if origin or not owner else f"{owner}:{branch}",
        head_sha=pr["headRefOid"], target=pr["baseRefName"], source_branch=branch,
        source_repo=source_repo if pr.get("headRef") else None,
        requested=requested, reviews=reviews, review=review_state(pr["reviewDecision"], reviews, requested),
        checks=checks and checks["state"],
        conflict={"MERGEABLE": False, "CONFLICTING": True}.get(pr["mergeable"]),
        closes=[Link(issue["repository"]["nameWithOwner"], issue["number"]) for issue in issues],
    )


def _rest_pull(item, slug, token):
    head = item["head"]
    source_repo = (head.get("repo") or {}).get("full_name")
    origin = source_repo and source_repo.casefold() == slug.casefold()
    # REST retains deleted branch names. Only origin's refs are available locally.
    if source_repo and not origin:
        try:
            _request(f"https://api.github.com/repos/{source_repo}/git/ref/heads/{quote(head['ref'])}",
                     token, "fork branch")
        except ReadError:
            source_repo = None
    requested = ([Reviewer(user["login"], False, user.get("html_url")) for user in item.get("requested_reviewers", [])]
                 + [Reviewer(team["slug"], True, team.get("html_url")) for team in item.get("requested_teams", [])])
    reviews = _rest_reviews(slug, token, item["number"])
    return Pull(
        item["number"], item["title"], _excerpt(item.get("body")), _login(item["user"]), item["updated_at"],
        draft=item["draft"], source=head["ref"] if origin else head["label"], head_sha=head["sha"],
        target=item["base"]["ref"], source_repo=source_repo, source_branch=head["ref"],
        requested=requested, reviews=reviews, review=review_state(None, reviews, requested),
        checks="UNKNOWN", conflict=None, closes=[],
    )


def _rest_reviews(slug, token, number):
    # A later comment does not revoke a reviewer's approval or change request.
    reviews = {}
    try:
        for review in _items(slug, f"pulls/{number}/reviews", token, "reviews"):
            login, state = _login(review["user"]), review["state"]
            if state == "DISMISSED":
                reviews.pop(login, None)
            elif state in ("APPROVED", "CHANGES_REQUESTED") or (state == "COMMENTED" and login not in reviews):
                reviews[login] = Review(login, state, review.get("html_url"))
    except ReadError:
        return None
    return list(reviews.values())
