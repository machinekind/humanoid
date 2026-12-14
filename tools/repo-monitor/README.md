# Repository monitor

Run `pixi run repo-monitor` and open the local address it prints. The monitor
reads `manifest.yaml` from the default branch on `origin`. It refreshes every
ten minutes while the page is visible.

- **Manifest** shows which dependencies have changed since their pinned
  revisions. Select one to preview changes on its default branch. The preview
  follows the first parent so a merge counts as one change. Open a merge to
  inspect the commits it brought in, or select the commit count for the full
  difference. The count beside the last manifest update opens the graph of
  subsequent changes on the project's default branch, including merged work.
- **Pull requests** and **Issues** cover all repositories. Search, filter
  or group by repository. Select a title to read the description, check
  reviews or follow a linked issue. The number opens the item on GitHub.
- **Commit graph** loads more history as you scroll. Choose a repository
  and branch or compare the two sides of a diverged history. Select a
  commit to see its revision and message.

Git reads public repositories over HTTPS without credentials and private
ones over SSH with the machine's key. The GitHub API also answers for public
repositories without a token, but anonymous requests soon reach its rate limit
and leave out check results and linked issues. A token from your own GitHub
account lifts both limits and needs no access to the Machinekind organization.
Run `gh auth login`, or set `GH_TOKEN` in the gitignored `.env` file at the
repository root. The monitor checks the process environment for `GH_TOKEN` or
`GITHUB_TOKEN`, then `.env`, then `gh`. A token for a private repository of the
organization needs the approval of its owners.

The monitor has two [styles](STYLES.md) built on WebTUI.
The default terminal style sets the page on a character grid. Run
`pixi run repo-monitor --style editorial` for the editorial style with
display titles. The monitor serves its styles and fonts locally.
Run `pixi run test-repo-monitor` to test the monitor with local Git
repositories and simulated GitHub responses.

## Licence

The monitor includes [WebTUI](LICENSES/WebTUI.txt) under
the MIT License.
[IBM Plex Mono](LICENSES/IBM-Plex-Mono.txt),
[IBM Plex Sans](LICENSES/IBM-Plex-Sans.txt) and
[Big Shoulders Display](LICENSES/Big-Shoulders-Display.txt)
use the SIL Open Font License 1.1. The favicon and the logo come from the
Machinekind brand kit.
