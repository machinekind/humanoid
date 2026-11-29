# Czesio

Czesio is a humanoid robot based on the open-source
[ROBOTO_ORIGIN](https://github.com/Roboparty/roboto_origin) hardware, extended
with custom modifications and components. The project is in an early stage of
development.

**[Start with the documentation](docs/README.md).**

## Manifest

[`manifest.yaml`](manifest.yaml) pins the revision of each repository Czesio is
built from. Together, the pinned revisions form the configuration in which the
robot is deployed, so they must be consistent with one another. The
[changelog](CHANGELOG.md) keeps the history of these configurations, so the last
working one can be found when an update causes problems.

| Repository | Contents |
| --- | --- |
| [`roboto_origin`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0) | ROBOTO_ORIGIN mechanics, electronics, system image, robot software and policy training |
| [`humanoid-lab`](https://github.com/machinekind/humanoid-lab/tree/cc3f923be2cc41b5bdcc085ea94cd84079f70f91) | Locomotion policy training in MuJoCo MJX with Brax PPO |

## Licence

This repository is licensed under the [MIT License](LICENSE), except
`scripts/check_docs.py`, which comes from
[Wojtek](https://github.com/machinekind/w01-tek) and is licensed under the
[Apache License 2.0](LICENSES/Apache-2.0.txt).

Czesio is built on components that carry their own licences, which are not
changed by this repository's licence. Each project listed in
[`manifest.yaml`](manifest.yaml) is covered by the licence in its own
repository.
