# Hardware log

## 2026-12-10: replace the damaged RDK X5 with a Raspberry Pi 5

The RDK X5 was damaged and a Raspberry Pi 5 took its place. The Pi runs
Debian 13 with the
[Roboto Origin Runtime](operating-system.md#use-another-control-computer)
container. Its kernel is not real-time, so the robot cannot walk yet.

The Pi sees the four USB-to-CAN adapters of the board as `can0` to `can3`, in
the order of the hub ports, as on the RDK X5. The udev rule
`/etc/udev/rules.d/90-roboto-can-up.rules` on the Pi brings every new CAN
interface up at 1 Mbit/s. Unlike the rules of the RDK X5, it does not name the
interfaces by hub port, so check the bus of each name after reconnecting the
board. The IMU appears as `/dev/ttyUSB0` next to the gamepad receiver, but
neither has been read yet.

## 2026-12-10: make a green RBE_Board the robot's board

The robot uses a green RBE_Board V2.0 in place of the original black one.
Five green boards were ordered. Board 1 was brought up, flashed with the
[roboto_usb2can firmware 2.0.0](measurements/2026-12-10-roboto-usb2can-firmware/README.md)
and chosen as the robot's board. The other four are not flashed yet.
