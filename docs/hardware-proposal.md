# Hardware proposal

Machinekind wants to adapt the stock hardware of `ROBOTO_ORIGIN` to carry a
head camera and more computing power. Its [electronics](electronics.md) consist
of the `RBE_Board`, which distributes power and connects the motors over
USB-to-CAN adapters, and an RDK X5 as the main computer. The configuration of
the `RBE_Board` is poor, and getting the RDK X5 running causes problems.

The proposal is to replace the main computer with a Raspberry Pi 5 and to add
a Jetson Orin NX 16 GB and an OAK 4 D camera in the head.

## Main computer

The Raspberry Pi 5 controls the motors in real time, runs the policy and
records the telemetry. It takes the place of the RDK X5 on the 5 V path of the
`RBE_Board`. Like the RDK X5, the Raspberry Pi 5 needs 5 A, so the budget in
[Power](electronics.md#power) stays the same. When the 5 V supply does not
negotiate USB Power Delivery, the Raspberry Pi 5 limits its USB ports to
600 mA in total. `usb_max_current_enable=1` in `config.txt` raises the limit
to 1.6 A.

A Waveshare PCIe to 4-CH Gigabit ETH Board (B) adds four Gigabit Ethernet
ports. It connects to the PCIe FFC connector of the Raspberry Pi 5 and takes
its power from it. The board holds four RTL8153 USB Ethernet controllers
behind a VL805 PCIe-to-USB bridge, so each port is a separate network
interface. The four ports share the PCIe 2.0 x1 link of the Raspberry Pi 5.

A disk on USB stores the telemetry. The `USB2CAN` connector of the
`RBE_Board`, the IMU and the gamepad receiver move from the RDK X5 to the
Raspberry Pi 5. The udev rules described in
[Communication](electronics.md#communication) match the USB path of an RDK X5
port, so the Raspberry Pi 5 needs its own rules. Table 1 lists the interfaces
of the Raspberry Pi 5 with their proposed use.

*Table 1. Raspberry Pi 5 interfaces and their proposed use.*

| Interface | Use |
| --- | --- |
| USB 3.0 Type-A ×2, USB 2.0 Type-A ×2 | `USB2CAN`, IMU, gamepad receiver, disk |
| PCIe FFC | Ethernet board |
| Gigabit Ethernet ×4 on the Ethernet board | OAK 4 D, Jetson, two free |
| Gigabit Ethernet on the Raspberry Pi 5 | Free |

## Head camera

An OAK 4 D camera in the head connects to a port of the Ethernet board. The
camera has an 8-pin X-coded M12 Ethernet connector and a 2.5 Gbit/s link,
which the Gigabit board limits to 1 Gbit/s. The camera draws up to 25 W at
peak. Over Ethernet it needs IEEE 802.3at (PoE+) power, because 802.3af does
not supply enough. It can also take 5 V over USB-C. The power supply is not
decided yet. The most likely option is a PoE injector between the Ethernet
board and the camera.

Until the OAK 4 D is available, an OAK-D IoT takes its place. The OAK-D IoT
has no Ethernet port. It connects over USB 3.1 Gen 1 Type-C or over Wi-Fi
through its ESP32 module. All USB ports of the Raspberry Pi 5 are already in
use, as Table 1 shows. The OAK-D IoT takes 5 V from USB-C or a barrel jack.

## Jetson

A Jetson Orin NX 16 GB connects to a port of the Ethernet board, in the same
network as the Raspberry Pi 5 and the camera. The ports of the Ethernet board
are separate network interfaces, so the Raspberry Pi 5 has to bridge them to
form that network. The module draws 10–25 W, or up to 40 W in the MAXN Super
mode. Its power supply is not decided yet.

## Communication

The Raspberry Pi 5 connects to the IMU, the gamepad receiver, the disk and the
`RBE_Board` over USB, and to the OAK 4 D and the Jetson through the Ethernet
board, as shown in Figure 1. A dashed outline marks a part that is not decided
yet.

![Proposed connections](images/proposal-connections.svg)

*Figure 1. Proposed connections.*

## Power

The Raspberry Pi 5 takes its power from the 5 V path of the `RBE_Board` and
powers the Ethernet board and the disk, as shown in Figure 2. The supplies of
the OAK 4 D and the Jetson are not decided yet. Open wire ends and a dashed
outline mark them.

![Proposed power supply](images/proposal-power.svg)

*Figure 2. Proposed power supply.*

## Sources

- [Raspberry Pi 5](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html)
- [PCIe to 4-CH Gigabit ETH Board (B)](https://www.waveshare.com/pcie-to-4-ch-gigabit-eth-board-b.htm)
- [OAK 4 D](https://docs.luxonis.com/hardware/products/OAK%204%20D)
- [Jetson Orin](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-orin/)
