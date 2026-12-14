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

## Record work on the hardware

Record every replaced component, mechanical alteration, fault, service session
and measurement in a dated directory of its own under
[`docs/reports`](docs/reports/README.md), and add it to the top of the index
there. For a change, give what changed, why, and any problems it caused or
fixed. A dated measurement is evidence for the setup it records. It does not
become a default or a result for another unit. Link to a report from a guide
only where a statement of the guide rests on it.
