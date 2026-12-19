# Repository monitor

The repository monitor is a local web page that shows the state of Czesio's
component repositories: which of them changed since the revisions pinned in
`manifest.yaml`, and their open pull requests and issues. Start it with
`pixi run repo-monitor` and open the address it prints. It reads the manifest
from the default branch on `origin` and refreshes every ten minutes while the
page is visible.

- **Manifest** lists the components that changed since their pinned
  revisions. Select one to preview the changes on its default branch, where a
  merge counts as one change and opens to show the commits it brought in.
  Expand earlier changes in place or select the commit count to compare the
  revisions on GitHub. The project's recent activity shows how many changes
  followed the last manifest update.
- **Pull requests** and **Issues** cover all repositories, grouped by
  repository. Search or filter them. Select a title to read the description,
  check reviews or follow a linked issue. The number opens the item on GitHub.
- **Commit graph** shows all branches and loads more history as you scroll.
  The first column follows the default branch. The second is reserved for
  branches merged into it. Each line follows first parents straight down.
  Nested branches start in the next free column to the right. Unmerged
  commits start in the third column and have a hollow vertex and faded text.
  Choose a repository and branch or compare the two sides of a diverged
  history. Select a commit to see its revision, message and links to the
  branches and tags that point to it on `origin`.

Git reads public repositories over HTTPS without credentials and private
ones over SSH with the machine's key. The GitHub API also answers for public
repositories without a token, but anonymous requests soon reach its rate limit
and leave out check results and linked issues. A token from your own GitHub
account lifts both limits and needs no access to the Machinekind organization.
Run `gh auth login`, or set `GH_TOKEN` in the gitignored `.env` file at the
repository root. The monitor checks the process environment for `GH_TOKEN` or
`GITHUB_TOKEN`, then `.env`, then `gh`. A token for a private repository of the
organization needs the approval of its owners.

The page uses the terminal [style](STYLES.md) by default;
`pixi run repo-monitor --style editorial` switches to the editorial one.
`pixi run test-repo-monitor` tests the monitor against local Git repositories
and simulated GitHub responses.

## Licence

The monitor includes [WebTUI](LICENSES/WebTUI.txt) under
the MIT License.
[IBM Plex Mono](LICENSES/IBM-Plex-Mono.txt),
[IBM Plex Sans](LICENSES/IBM-Plex-Sans.txt) and
[Big Shoulders Display](LICENSES/Big-Shoulders-Display.txt)
use the SIL Open Font License 1.1. The favicon and the logo come from the
Machinekind brand kit.
