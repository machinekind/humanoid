#!/bin/bash
# SPDX-License-Identifier: MIT
# Builds the RDK X5 system image in a Docker container, so the host needs
# Docker instead of Ubuntu 22.04.
#
# Usage: tools/system/build-rdk-image.sh [<build-command>]
#
# <build-command> is a command of build.sh in roboto_rdk. The default, all,
# runs the whole build. The image version is the one roboto_origin needs at
# the revision in manifest.yaml. The build directory is RDK_BUILD_DIR, by
# default tools/system/build, and needs 50 GB of free space. The image
# appears in roboto_rdk/deploy/ inside the build directory.
#
# UBUNTU_MIRROR replaces archive.ubuntu.com in the container, for example
# with http://mirrors.edge.kernel.org/ubuntu when archive.ubuntu.com does not
# respond.
#
# The container runs privileged with the host /dev and /run/udev. The build
# mounts loop devices, registers QEMU for arm64 binaries and hides its loop
# devices from desktop automount with a udev rule that lasts until the
# container stops. When Docker needs root, run the script with sudo.
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
build_dir="${RDK_BUILD_DIR:-${here}/build}"

revision="$(awk '$2 == "name:" { name = $3 }
    name == "roboto_origin" && $1 == "revision:" { print $2; exit }' \
    "${here}/../../manifest.yaml")"
: "${revision:?no roboto_origin revision in manifest.yaml}"

image=czesio-rdk-build
mirror=()
[ -n "${UBUNTU_MIRROR:-}" ] && mirror=(--build-arg UBUNTU_MIRROR="${UBUNTU_MIRROR}")
docker build -t "${image}" "${mirror[@]}" \
    --build-arg UID="${SUDO_UID:-$(id -u)}" \
    --build-arg GID="${SUDO_GID:-$(id -g)}" \
    "${here}"

mkdir -p "${build_dir}"
tty=()
[ -t 0 ] && tty=(-it)
docker run --rm "${tty[@]}" --privileged \
    -v /dev:/dev \
    -v /run/udev:/run/udev \
    -v "$(realpath "${build_dir}"):/work" \
    -e ROBOTO_ORIGIN_REVISION="${revision}" \
    "${image}" "${@:-all}"
