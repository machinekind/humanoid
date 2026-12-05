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

## Record measurements

Record a measurement on the hardware in a dated directory of its own under
[`docs/measurements`](docs/measurements/README.md). A dated measurement is
evidence for the setup it records. It does not become a default or a result
for another unit. Link to it from a guide only where a statement of the guide
rests on it.
