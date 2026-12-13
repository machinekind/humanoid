# Czesio

Czesio is a humanoid robot based on the open-source
[ROBOTO_ORIGIN](https://github.com/Roboparty/roboto_origin) hardware, extended
with custom modifications and components. The project is in an early stage of
development.

This repository holds the project's documentation and a manifest of its
component repositories.

**[Start with the documentation](docs/README.md).**

## Manifest

[`manifest.yaml`](manifest.yaml) lists the component repositories for hardware,
robot software, policy training and simulation, and pins their revisions.
Together, the pinned revisions form the configuration in which the robot is
deployed, so they must be consistent with one another. The
[changelog](CHANGELOG.md) keeps the history of these configurations, so the last
working one can be found when an update causes problems.

## Repository monitor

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

Git uses the machine's Git credentials. For private repositories, the
GitHub API also needs read access to pull requests and issues. Check results
and issue links depend on the token's access to those details.
Set `GH_TOKEN` in the gitignored `.env` file at the repository root.
The monitor checks the process environment for `GH_TOKEN`
or `GITHUB_TOKEN`, then looks for the same variables in `.env`. If neither
source provides a token, it tries `gh` before making anonymous requests.

The monitor has two [styles](tools/repo-monitor/STYLES.md) built on WebTUI.
The default terminal style sets the page on a character grid. Run
`pixi run repo-monitor --style editorial` for the editorial style with
display titles. The monitor serves its styles and fonts locally.
Run `pixi run test-repo-monitor` to test the monitor with local Git
repositories and simulated GitHub responses.

## Licence

This repository uses the [MIT License](LICENSE), subject to the component
licences below.

`scripts/check_docs.py` comes from
[Wojtek](https://github.com/machinekind/w01-tek) and is licensed under the
[Apache License 2.0](LICENSES/Apache-2.0.txt).

The monitor includes [WebTUI](tools/repo-monitor/LICENSES/WebTUI.txt) under
the MIT License.
[IBM Plex Mono](tools/repo-monitor/LICENSES/IBM-Plex-Mono.txt),
[IBM Plex Sans](tools/repo-monitor/LICENSES/IBM-Plex-Sans.txt) and
[Big Shoulders Display](tools/repo-monitor/LICENSES/Big-Shoulders-Display.txt)
use the SIL Open Font License 1.1. The favicon and the logo come from the
Machinekind brand kit.

Czesio is built on components that carry their own licences, which are not
changed by this repository's licence. Each project listed in
[`manifest.yaml`](manifest.yaml) is covered by the licence in its own
repository.
