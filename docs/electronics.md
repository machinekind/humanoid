# Electronics

Czesio uses the stock electronics of `ROBOTO_ORIGIN` V2.0 with an RDK X5 as the
main computer. At the centre of the system is the `RBE_Board` V2.0, which
combines three functions on one PCB: 48 V power distribution, a 48 V to 5 V
converter and a four-channel USB-to-CAN adapter. Figure 1 shows its
connectors. The battery, the RDK X5 and all 23 Damiao motors connect to this
board. The RDK X5 also reads an IMU and a gamepad receiver over USB.

![RBE_Board V2.0 top view](https://raw.githubusercontent.com/Roboparty/roboto_origin/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb/00_Docs/Images/RBE_Board_v2.0_interface_top.PNG)

*Figure 1. `RBE_Board` V2.0 connectors. Image: RoboParty.*

## Power

The robot is powered by a 48 V, 15 Ah (720 Wh) lithium-ion pack in the torso.
The pack connects to the `RBE_Board` with an XT60 connector. It is charged
through a socket on the backplate, which is wired directly to the pack.
Recharge the pack when it drops below 50 V. Below that, the undervoltage
protection can make the robot behave erratically.

> [!WARNING]
> A fully charged pack can exceed the voltage limit of the motors.
> `ROBOTO_ORIGIN` does not document the cell configuration or the charge
> voltage of the pack. A typical 48 V lithium-ion pack has 13 cells in series
> and charges to 54.6 V. Braking motors push the voltage even higher. Damiao
> recommends setting the overvoltage protection (`OV_Value`) of the 48 V
> DM-J4340P-2EC to at most 52 V (manual V1.0). The DM-J10010L-2EC is rated
> for 24–48 V (manual V1.0). Check the charger voltage and the `OV_Value` of
> every motor before charging the pack fully. Damiao also advises against
> hot-plugging above 36 V (DM-J4340P-2EC manual V1.1). Press the emergency
> stop before connecting a motor harness.

The board splits the power into two paths, shown in Figure 2.

The motor path goes through the emergency stop to four XT30 (2+2) connectors,
one per limb, and to a spare XT30 output. Pressing the emergency stop cuts
power to all of them. If the emergency stop is not connected, they get no
power at all.

The 5 V path branches off before the emergency stop, so the RDK X5 keeps
running when the motors are off. The 48 V to 5 V converter delivers up to
8 A. The RDK X5 needs 5 A, which leaves about 3 A for other devices. The power
switch on the backplate turns only the RDK X5 on and off. Two GH1.25
connectors for fans sit before the switch and are unused. A voltmeter,
connected before the emergency stop, shows the battery voltage.

No switch disconnects the pack. To cut all power, unplug the XT60. The board
has no fuse. Overcurrent protection relies only on the pack's BMS, and its
limits are not documented.

![Power distribution](images/electronics-power.svg)

*Figure 2. Power distribution.*

## Communication

The RDK X5 talks to the motors over CAN and reads the IMU and the gamepad over
USB, as shown in Figure 3.

A USB cable connects the RDK X5 to the `USB2CAN` connector of the
`RBE_Board`. A USB hub on the board feeds four USB-to-CAN adapters, `CAN0` to
`CAN3`. Each channel leaves the board in an XT30 (2+2) connector together with
the motor supply.

The udev rules in
[`99-auto-up-devs-sunrise.rules`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/assets/99-auto-up-devs-sunrise.rules)
of `roboparty_deploy` name the adapters `can0` to `can3` by hub port. They
bring the channels up as classic CAN at 1 Mbit/s. The rules match only the
RDK X5 port with the USB path `1-1.2`. In any other port, the channels stay
down. The rules rename the CAN FD interface of the RDK X5 to `can4`.

The IMU and the gamepad receiver plug into USB ports of the RDK X5. The IMU, a
HiPNUC `HI14M0-USB`, is set to 921600 baud and 500 Hz. Its rate must stay
above 200 Hz. The baud rate in
[`robot.yaml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo/robot.yaml)
must match the IMU. The udev rules name the IMU `/dev/ttyUSB0`. They match any
CP210x USB-to-UART bridge, the chip the IMU uses. A second CP210x device
conflicts with the IMU.

![Communication](images/electronics-communication.svg)

*Figure 3. Communication.*

## Motors

The robot has 23 Damiao motors of two models. Table 1 lists them by bus.

*Table 1. Motors by bus.*

| Bus | Limb | DM-J10010L-2EC | DM-J4340P-2EC |
| --- | --- | --- | --- |
| `CAN0` | Left leg | `0x01`–`0x04` | `0x05`–`0x06` |
| `CAN1` | Right leg, waist | `0x07`–`0x0A`, `0x0D` | `0x0B`–`0x0C` |
| `CAN2` | Left arm | — | `0x0E`–`0x12` |
| `CAN3` | Right arm | — | `0x13`–`0x17` |

Each limb has its own CAN bus, as shown in Figure 4. The motors on a bus are
connected in a daisy chain. The chain starts at the board and runs outwards
from the motor closest to the torso. The waist motor `0x0D` is the exception.
It is connected to the first motor of the right leg, `0x07`, and shares `CAN1`
with it. The two ankle motors of each leg are mounted on the lower leg.

![Motors](images/electronics-motors.svg)

*Figure 4. Motors, viewed from behind.*

## Free interfaces

Table 2 lists the interfaces of the RDK X5 and the `RBE_Board` with their
current use. The GH1.25 connectors draw from the 5 V budget described in
[Power](#power).

*Table 2. Interfaces and their use.*

| Interface | Board | Use |
| --- | --- | --- |
| USB 3.0 Type-A ×4 | RDK X5 | `USB2CAN`, IMU, gamepad receiver, one free |
| USB 2.0 Type-C | RDK X5 | Free, device mode by default, host with a jumper |
| MIPI CSI, 4-lane ×2 | RDK X5 | Free |
| Gigabit Ethernet with PoE | RDK X5 | Free |
| Wi-Fi, Bluetooth | RDK X5 | Free |
| 40-pin GPIO | RDK X5 | Free |
| HDMI, MIPI DSI | RDK X5 | Free |
| Audio jack, input and output | RDK X5 | Free |
| CAN FD | RDK X5 | Free, named `can4` by the udev rules |
| XT30 48 V | `RBE_Board` | Free, behind the emergency stop |
| GH1.25 5 V ×2 | `RBE_Board` | Free, intended for fans |

## Sources

- [Wiring guide](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/Roboto_origin%E8%B5%B0%E7%BA%BF%E8%AF%B4%E6%98%8E.pdf)
  (Chinese): chain order, waist connection, CAN assignment.
- [`RBE_Board` V2.0](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb):
  specifications, schematic, interface drawings.
- [RDK X5 hardware](https://d-robotics.github.io/rdk_doc/en/Quick_start/hardware_introduction/rdk_x5):
  interfaces and power requirements.
- [`robot.yaml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo/robot.yaml):
  motor IDs, buses and models, IMU settings.
- [`rpo_description`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_description):
  URDF and render, motor locations.
- [Deployment guide](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/README.md)
  and [udev rules](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/assets/99-auto-up-devs-sunrise.rules):
  IMU settings, CAN channel names and bitrate.
- [DM-J4340P-2EC manual V1.0](https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/),
  [V1.1](https://wiki.aifitlab.com/damiao-docs/dm-j4340p-2ec-v11-motor-instruction-manual)
  and [DM-J10010L-2EC manual V1.0](https://f.foxtech.com/manual/DM-J10010L-2EC-V1.0.pdf):
  motor supply voltage and protection limits.
