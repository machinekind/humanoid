# Operating system

The RDK X5 is the robot's [main computer](electronics.md). It runs
RoboParty's Ubuntu 22.04 image: the D-Robotics image plus a real-time kernel
and ROS 2 Humble. The [robot software](software.md) needs both.

## Get the image

In `manifest.yaml`, the `revision` field of `roboto_origin` is the commit that
the robot uses. Clone `roboto_origin` and check out that commit:

```bash
git clone https://github.com/Roboparty/roboto_origin.git
git -C roboto_origin checkout <revision>
```

The checked-out commit contains the file
[`roboparty_firmware/x5-rdk-gen/VERSION`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_firmware/x5-rdk-gen/VERSION).
The `VERSION` file gives the image version that the robot needs, written
`<image-version>` in the commands below.

There are two ways to get the image: download it or build it. No release
has the image version yet, so the image has to be built.

To download the image, open the
[releases page](https://github.com/wentywenty/roboto_rdk/releases), find the
release whose notes mention the image version and use its Google Drive link.

To build the image, use an x86_64 computer with Ubuntu 22.04 and 50 GB of free
disk space.
[`x5-rdk-gen`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_firmware/x5-rdk-gen)
inside `roboto_origin` is a copy of the
[`roboto_rdk`](https://github.com/wentywenty/roboto_rdk) repository. Do not
build in the copy, because the build overwrites RoboParty's files with the
D-Robotics ones. Clone `roboto_rdk` and check out the commit that set its
`VERSION` file to the image version. Then run the build:

```bash
sudo ./build.sh all
```

The image appears in `deploy/`.

## Write the card and boot

Write the image to a microSD card of at least 16 GB:

```bash
unzip rdk-x5-ubuntu22-preinstalled-desktop-<image-version>-arm64.zip
sudo dd if=rdk-x5-ubuntu22-preinstalled-desktop-<image-version>-arm64.img \
  of=/dev/<card-device> bs=4M status=progress conv=fsync
```

The card can also be written in the RDK X5. Connect the USB 2.0 Type-C port
to a computer and hold the Sleep button while turning the RDK X5 on. The card
then appears as a USB disk. After writing, turn the RDK X5 off.

Insert the card, press the emergency stop and turn the RDK X5 on with the
switch on the backplate. The emergency stop cuts only the
[motor power](electronics.md#power). The green LED is on during boot and turns
off or blinks when the system is ready.

## Log in

Connect a computer to the Ethernet port of the RDK X5 and set the computer's
address to `192.168.127.1/24`. The RDK X5 is at `192.168.127.10`. The default
passwords for `sunrise` and `root` are in
[`hobot_customize_rootfs.sh`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_firmware/x5-rdk-gen/hobot_customize_rootfs.sh).
Log in as `sunrise`:

```bash
ssh sunrise@192.168.127.10
```

`sunrise` and `root` accept SSH logins, and their passwords are public. Change
both passwords:

```bash
passwd
sudo passwd root
```

Installing the robot software needs internet access. Connect the RDK X5 to
Wi-Fi and note its new address for later logins:

```bash
sudo wifi_connect "<ssid>" "<password>"
ip -4 addr show wlan0
```

## Install the robot software

Install the robot software following the
[`roboparty_deploy` README](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/README.md).
The README says to clone
the latest `roboparty_deploy`. Copy `roboparty_deploy` from `roboto_origin`
instead:

```bash
scp -r roboto_origin/modules/roboparty_deploy sunrise@192.168.127.10:
```

Skip the ROS 2 Humble installation and the `limits.conf` step. The image
already has ROS 2 Humble and the real-time limits.

Once installed, the robot software starts as described in
[Software](software.md#start-and-drive-the-robot).

## Use another control computer

[Roboto Origin Runtime](https://github.com/AntonVynohradov/Roboto-Origin-Runtime/tree/0900fafe73df4e77cf58cca8e9c419d990acdbbc)
runs `roboparty_deploy` with ROS 2 Humble in a Docker container. With it, a
Raspberry Pi 5, an Orange Pi 5 Plus or a Linux laptop can replace the RDK X5.
Its setup script installs Docker, the CAN drivers and the real-time limits on
the host. Walking still needs a real-time kernel on the host. The udev rules
that name the CAN buses must be adapted to the USB ports of the host, as
described in [Communication](electronics.md#communication). The container
builds `roboparty_deploy` from its own repository at `DEPLOY_REF` in `.env`,
which defaults to the latest revision. The project is unofficial and has not
yet been tested on the robot.

## Sources

- [`roboparty_firmware/x5-rdk-gen`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_firmware/x5-rdk-gen):
  image contents, default accounts, real-time limits.
- D-Robotics RDK X5
  [flashing](https://d-robotics.github.io/rdk_doc/en/Quick_start/install_os/rdk_x5/system_burn)
  and [first boot](https://d-robotics.github.io/rdk_doc/en/Quick_start/install_os/rdk_x5/boot_system)
  guides: card size, writing the card in the RDK X5, boot LED.
- D-Robotics
  [remote login guide](https://d-robotics.github.io/rdk_doc/en/Quick_start/remote_login):
  Ethernet address, Wi-Fi connection.
- [RoboParty RDK X5 guide](https://roboparty.com/documents/roboto-origin?doc=feishu-article-%E8%90%9D%E5%8D%9A%E5%A4%B4%E5%8E%9F%E5%9E%8B%E6%9C%BAroboparty-roboto-originrdkx5%E7%83%A7%E5%BD%95%E5%8F%8A%E6%9C%BA%E5%99%A8%E4%BA%BA%E9%9B%B6%E7%82%B9%E6%A0%87%E5%AE%9A%E4%B8%8E%E5%90%AF%E5%8A%A8&lang=zh)
  (Chinese): Ethernet addresses, the card as a USB disk.
