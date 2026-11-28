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
