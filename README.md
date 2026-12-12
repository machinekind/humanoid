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

The monitor reads `manifest.yaml` from the default branch on `origin` and
compares each pin with the dependency's remote default branch. You can also
browse the dependency graph, commit graphs and open pull requests across
repositories.

Start the monitor with `pixi run repo-monitor`.
To list pull requests from private repositories, authenticate `gh` on the
server or set `GH_TOKEN` there with read access to pull requests.

## Licence

This repository is licensed under the [MIT License](LICENSE), except
`scripts/check_docs.py`, which comes from
[Wojtek](https://github.com/machinekind/w01-tek) and is licensed under the
[Apache License 2.0](LICENSES/Apache-2.0.txt).

Czesio is built on components that carry their own licences, which are not
changed by this repository's licence. Each project listed in
[`manifest.yaml`](manifest.yaml) is covered by the licence in its own
repository.
