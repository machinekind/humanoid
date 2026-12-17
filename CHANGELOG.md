# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added

- Humanoid OS at `c17dfba`, the Ansible environment for Czesio's Raspberry Pi 5.
- Humanoid twin at `a38251c`, a virtual twin of Czesio running
  `roboparty_deploy` against a MuJoCo simulation.
- Roboto Origin Runtime at `0900faf`, a container for `roboparty_deploy` on
  control computers other than the RDK X5.

### Changed

- Humanoid construction from `f8b4a50` to `7c3a5da` for the FreeCAD assemblies
  of RoboParty V2.0 and Czesio, CNC drawings and the Blender workshop scene.
- Humanoid twin from `a38251c` to `40722bb` for runtime selection and more
  reliable gamepad input in automated walking tests.
- Humanoid OS from `c17dfba` to `8a7090a` for Ansible development guidelines.
