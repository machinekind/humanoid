# Operating system

Czesio's [on-board computer](electronics.md), a Raspberry Pi 5, runs Raspberry
Pi OS Lite (64-bit) with its stock kernel. The
[robot software](software.md) runs in a Docker container from
[Roboto Origin Runtime](https://github.com/AntonVynohradov/Roboto-Origin-Runtime/tree/0900fafe73df4e77cf58cca8e9c419d990acdbbc),
which holds ROS 2 Humble and `roboparty_deploy`. The CAN drivers, the udev
rules and the real-time limits stay on the host.

The robot originally had an RDK X5 with RoboParty's Ubuntu image. Its
installation is described in [RDK X5](rdk-x5.md).

## Write the card and boot

Write Raspberry Pi OS Lite (64-bit, Trixie) to a microSD card of at least
32 GB with [Raspberry Pi Imager](https://www.raspberrypi.com/software/). In its
settings, choose a hostname and a user, enter the Wi-Fi network and enable SSH.

Insert the card and power the Pi from
[its own USB-C supply](electronics.md#power). Log in from a computer on the
same network:

```bash
ssh <user>@<hostname>.local
```

## Prepare the host

In `manifest.yaml`, the `revision` field of `Roboto-Origin-Runtime` is the
commit that the robot uses. On the Pi, clone the runtime and check out that
commit:

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y git make curl
git clone https://github.com/AntonVynohradov/Roboto-Origin-Runtime.git ~/roboto-origin-runtime
cd ~/roboto-origin-runtime
git checkout <revision>
cp .env.example .env
```

The setup script installs Docker, the CAN drivers and the real-time limits. It
also adds a udev rule that brings up the CAN buses and raises the current
limit of the USB ports. Run it and restart the Pi:

```bash
sudo ./host/setup_host.sh
sudo reboot
```

## Install the robot software

In `~/roboto-origin-runtime/.env`, replace the `IMAGE` line and add the
settings of the control threads:

```bash
IMAGE=ghcr.io/antonvynohradov/roboto-origin-runtime:humble-8aa41557b446467e95c1963093e7342ca0751799
ROBOT_INFERENCE_CPU=1
ROBOT_CONTROL_CPU=2
ROBOT_CAN_CPU=3
ROBOT_CONTROL_ISOLATION=affinity
```

The thread settings are needed because `roboparty_deploy` uses CPUs 4 to 6 by
default, and the Pi has only CPUs 0 to 3. The default `isolated` mode also asks
for a higher real-time priority than the container allows.

Download the image:

```bash
cd ~/roboto-origin-runtime
docker compose -f compose.robot.yml pull
```

The image contains `roboparty_deploy` at revision
[`c774a67`](https://github.com/Roboparty/roboparty_deploy/tree/c774a675bb5a65649bda98602aeb860fc9aa92f7).
It is newer than the one in `roboto_origin`, which [Software](software.md) and
[Control](control.md) describe, and differs from it in a few ways:

- The policy `ufo` replaces `attn_enc`.
- The `default` policy uses a
  [different model](reports/2026-12-14-rpi-policy-runs/README.md#software-versions).
- The PD gains are in the configuration of each policy, not in `robot.yaml`.
- B starts the policy only after A has moved the joints to the default pose.
- While the policy runs, the ankle motors get target angles with the PD gains,
  not only a feed-forward torque.

## Pair the gamepad

The gamepad connects over Bluetooth. Put it in pairing mode, run
`bluetoothctl` on the Pi and start a scan at its prompt:

```text
power on
scan on
```

When the gamepad appears, pair it by the address from the scan. Mark it as
trusted, so that it can reconnect on its own:

```text
pair <address>
trust <address>
connect <address>
scan off
quit
```

## Check the hardware

Press the emergency stop, which cuts the [motor power](electronics.md#power).
Connect the `USB2CAN` connector of the RBE_Board and the IMU to the USB ports
of the Pi, turn the gamepad on and run the check:

```bash
cd ~/roboto-origin-runtime
./host/check_host.sh
```

It should report `can0` to `can3` up at 1 Mbit/s, the IMU as `/dev/ttyUSB0`,
the gamepad as `/dev/input/js0`, at least 4.9 V on the 5 V input and
`throttled=0x0`. The warning about a kernel without `PREEMPT_RT` is expected.
[Czesio walks on the stock kernel](reports/2026-12-14-rpi-policy-runs/README.md).

The robot software expects each limb on a
[fixed CAN bus](electronics.md#motors), but the udev rule does not tie the
names to the ports of the hub. After every start of the Pi and every
reconnection of the board, check the order before turning the motors on:

```bash
for i in 0 1 2 3; do readlink -f /sys/class/net/can$i/device; done
```

The paths of `can0` to `can3` must end in `.1:1.0`, `.2:1.0`, `.3:1.0` and
`.4:1.0`, in this order. If they do not, tie the names to the ports as the
runtime's
[host setup](https://github.com/AntonVynohradov/Roboto-Origin-Runtime/blob/0900fafe73df4e77cf58cca8e9c419d990acdbbc/docs/host-setup.md#2-map-usb-ports-to-can-buses)
describes.

The robot software then starts as described in
[Software](software.md#start-and-drive-the-robot).
