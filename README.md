# Czesio

Czesio is a humanoid robot based on the open-source
[ROBOTO_ORIGIN](https://github.com/Roboparty/roboto_origin) hardware, extended
with custom modifications and components. The project is in an early stage of
development.

This repository holds the project's documentation and a manifest of its
component repositories.

**[Start with the documentation](docs/README.md).**

## Dependencies

| Repository | Role |
| --- | --- |
| [roboto_origin](https://github.com/Roboparty/roboto_origin) | RoboParty's hardware designs, robot models and control software |
| [humanoid-lab](https://github.com/machinekind/humanoid-lab) | Training, evaluation and export of walking policies |
| [humanoid-construction](https://github.com/machinekind/humanoid-construction) | FreeCAD assemblies of Czesio and RoboParty V2.0, parts and CNC drawings |
| [Roboto-Origin-Runtime](https://github.com/AntonVynohradov/Roboto-Origin-Runtime) | Docker image for running `roboparty_deploy` on the robot computer |
| [humanoid-twin](https://github.com/machinekind/humanoid-twin) | MuJoCo simulation for testing the robot software with emulated hardware |
| [humanoid-os](https://github.com/machinekind/humanoid-os) | Ansible environment for Czesio's Raspberry Pi 5 |

[`manifest.yaml`](manifest.yaml) lists these projects and pins their revisions.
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

The repository monitor bundles assets under their own licences, listed in
[its README](tools/repo-monitor/README.md#licence).

Czesio is built on components that carry their own licences, which are not
changed by this repository's licence. Each project listed in
[`manifest.yaml`](manifest.yaml) is covered by the licence in its own
repository.
