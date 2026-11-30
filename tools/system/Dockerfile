# SPDX-License-Identifier: MIT
# Ubuntu 22.04 build environment for the RDK X5 system image. Run it with
# build-rdk-image.sh.
FROM ubuntu:22.04

ARG DEBIAN_FRONTEND=noninteractive
ENV LANG=C.UTF-8

# The first block is the list that `build.sh setup` installs. The second
# block holds tools that an Ubuntu desktop has and the base image lacks.
ARG UBUNTU_MIRROR=http://archive.ubuntu.com/ubuntu
RUN sed -i -E "s#http://(archive|security)\.ubuntu\.com/ubuntu/?#${UBUNTU_MIRROR}/#" \
        /etc/apt/sources.list \
    && apt-get update && apt-get install -y \
        build-essential make cmake libpcre3 libpcre3-dev bc bison \
        flex python3-numpy python3-pip mtd-utils zlib1g-dev debootstrap \
        libdata-hexdumper-perl libncurses5-dev zip qemu-user-static \
        curl repo git liblz4-tool apt-cacher-ng libssl-dev checkpolicy autoconf \
        android-sdk-libsparse-utils mtools parted dosfstools udev rsync \
        device-tree-compiler u-boot-tools ccache \
        binfmt-support ca-certificates cpio fakeroot file gnupg kmod \
        lsb-release python-is-python3 python3-cryptography sudo tree unzip \
        wget xz-utils \
    && rm -rf /var/lib/apt/lists/*

# The cross toolchain that `build.sh setup` downloads when /opt lacks it.
ARG TOOLCHAIN=gcc-arm-11.2-2022.02-x86_64-aarch64-none-linux-gnu
RUN curl -fsSL "http://archive.d-robotics.cc/toolchain/${TOOLCHAIN}.tar.xz" \
    | tar -xJ -C /opt

# The repositories are public. HTTPS needs no SSH key in the container.
# repo asks about colours unless color.ui is set. The build runs git as root
# in repositories that belong to the builder user.
RUN git config --system url."https://github.com/".insteadOf "git@github.com:" \
    && git config --system --add url."https://github.com/".insteadOf "ssh://git@github.com/" \
    && git config --system color.ui auto \
    && git config --system user.name builder \
    && git config --system user.email builder@localhost \
    && git config --system safe.directory '*'

# The builder user owns the sources. Its IDs match the host user, so the
# host user can read the results.
ARG UID=1000
ARG GID=1000
RUN groupadd -o -g "${GID}" builder \
    && useradd -o -m -u "${UID}" -g builder builder

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
WORKDIR /work
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["all"]
