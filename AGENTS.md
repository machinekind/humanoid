# Czesio agent guide

This is the main repository of Czesio. It brings together the project's
documentation and its dependencies, which stay in their own repositories
rather than in a monorepo.

## Repository map and boundaries

- `manifest.yaml` pins the deployed configuration; see the
  [README](README.md#dependencies) and the update rule in
  [CONTRIBUTING](CONTRIBUTING.md#update-the-manifest). It uses the west
  manifest format; this project does not use west.
- `pixi.toml` defines the Pixi workspace.
- Before committing, run the checks CI runs, defined in `.github/workflows/`.
- This repository is intended to be public. Never commit credentials or the
  identity of private infrastructure: passwords, tokens, keys; hostnames, IPs,
  logins, or port maps of private machines; personal emails or aliases. Such
  values enter at run time through an environment variable filled from the
  gitignored `.env`. The rule covers the whole tree, comments and docs
  included.
- New code is MIT by default; do not pick another licence unless the author
  explicitly asks for one. Material taken from other projects keeps its own
  licence.
