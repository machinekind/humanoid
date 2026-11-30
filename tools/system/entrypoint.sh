#!/bin/bash
# SPDX-License-Identifier: MIT
# Runs in the container as root. Checks out roboto_rdk at the commit that set
# the image version and runs its build.sh with the given command.
set -euo pipefail

: "${ROBOTO_ORIGIN_REVISION:?set by build-rdk-image.sh from manifest.yaml}"

version_url="https://raw.githubusercontent.com/Roboparty/roboto_origin/${ROBOTO_ORIGIN_REVISION}/modules/roboparty_firmware/x5-rdk-gen/VERSION"
version="$(curl -fsSL "${version_url}" | tr -d '[:space:]')"
echo "Image version: ${version}"

src=/work/roboto_rdk
chown builder:builder /work
if [ -d "${src}/.git" ]; then
    sudo -u builder git -C "${src}" fetch origin
else
    sudo -u builder git clone https://github.com/wentywenty/roboto_rdk.git "${src}"
fi

commit=""
for c in $(sudo -u builder git -C "${src}" log --format=%H origin/HEAD -- VERSION); do
    if [ "$(sudo -u builder git -C "${src}" show "${c}:VERSION" | tr -d '[:space:]')" = "${version}" ]; then
        commit="${c}"
        break
    fi
done
if [ -z "${commit}" ]; then
    echo "No roboto_rdk commit sets VERSION to ${version}." >&2
    exit 1
fi
sudo -u builder git -C "${src}" checkout --detach "${commit}"

# debootstrap needs arm64 binaries to run through QEMU. The registration is
# kernel-wide, so it also stays on the host until the host reboots.
mountpoint -q /proc/sys/fs/binfmt_misc \
    || mount -t binfmt_misc binfmt_misc /proc/sys/fs/binfmt_misc
[ -e /proc/sys/fs/binfmt_misc/qemu-aarch64 ] || update-binfmts --enable qemu-aarch64

# The rootfs build downloads its packages through apt-cacher-ng on port 3142.
service apt-cacher-ng start

# A desktop on the host automounts the partitions of the image's loop device.
# The host mount keeps writing to the image after the build has checksummed
# it. This udev rule on the host hides those loop devices from udisks.
rule=/run/udev/rules.d/90-czesio-rdk-build.rules
mkdir -p "$(dirname "${rule}")"
echo 'SUBSYSTEM=="block", KERNEL=="loop*", ATTRS{loop/backing_file}=="*/roboto_rdk/deploy/*", ENV{UDISKS_IGNORE}="1", ENV{UDISKS_AUTO}="0"' > "${rule}"
trap 'rm -f "${rule}"' EXIT

# build.sh runs as root and gives the sources to SUDO_USER.
cd "${src}"
export SUDO_USER=builder
./build.sh "$@"
