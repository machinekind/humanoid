# Czesio

Czesio is a humanoid robot based on the open-source
[ROBOTO_ORIGIN](https://github.com/Roboparty/roboto_origin) hardware, extended
with custom modifications and components. The project is in an early stage of
development.

| Task | Guide |
| --- | --- |
| Track component replacements, mechanical alterations and faults | [Hardware log](docs/hardware-log.md) |

## Manifest

[`manifest.yaml`](manifest.yaml) pins the revision of each repository Czesio is
built from. Together, the pinned revisions form the configuration in which the
robot is deployed, so they must be consistent with one another. The
[changelog](CHANGELOG.md) keeps the history of these configurations, so the last
working one can be found when an update causes problems.

## Licence

This repository is licensed under the [MIT License](LICENSE).

Czesio is built on components that carry their own licences, which are not
changed by this repository's licence. Each project listed in
[`manifest.yaml`](manifest.yaml) is covered by the licence in its own
repository.
