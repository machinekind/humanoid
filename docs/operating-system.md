# Operating system

The RDK X5 is the robot's main computer. It runs RoboParty's Ubuntu 22.04
image: the D-Robotics image plus a real-time kernel and ROS 2 Humble. The
robot software needs both.

## Installation

In `manifest.yaml`, the `revision` field of `roboto_origin` is the commit that
the robot uses. Clone `roboto_origin` and check out that commit:

```bash
git clone https://github.com/Roboparty/roboto_origin.git
git -C roboto_origin checkout <revision>
```

The checked-out commit contains the file
`roboto_origin/modules/roboparty_firmware/x5-rdk-gen/VERSION`. The `VERSION`
file gives the image version: the version number of the image that the robot
needs.

There are two ways to get the image: download it or build it. No release
has the image version yet, so the image has to be built.

To download the image, open the
[releases page](https://github.com/wentywenty/roboto_rdk/releases), find the
release whose notes mention the image version and use its Google Drive link.

To build the image, use an x86_64 computer with Ubuntu 22.04 and 50 GB of free
disk space. `x5-rdk-gen` inside `roboto_origin` is a copy of the
[`roboto_rdk`](https://github.com/wentywenty/roboto_rdk) repository. Do not
build in the copy, because the build overwrites RoboParty's files with the
D-Robotics ones. Clone `roboto_rdk` and check out the commit that set its
`VERSION` file to the image version. Then run the build:

```bash
sudo ./build.sh all
```

The image appears in `deploy/`.
