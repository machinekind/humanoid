# Contributing to Czesio

Start with the [documentation home](docs/README.md). Read
[AGENTS.md](AGENTS.md) before changing the repository. Do not commit
credentials or private machine identities.

## Write for a reader with a task

Keep one current reference for shared facts; link it instead of copying it into
several guides.

Distinguish implemented, measured, unsupported and unvalidated behaviour.

## Update the manifest

Update `manifest.yaml` on `master` when a set of revisions is known to work
together, for example after it has run on the robot. Record each update in
[`CHANGELOG.md`](CHANGELOG.md).

## Record hardware changes

Record every replaced component and mechanical alteration in the
[hardware log](docs/hardware-log.md): the date, what changed, why, and any
problems it caused or fixed.
