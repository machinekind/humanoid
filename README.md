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

`pixi run repo-monitor` opens a local page that shows what has changed in the
component repositories since their pinned revisions, together with their pull
requests and issues. Its [README](tools/repo-monitor/README.md) describes the
views and the setup.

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
