# Electronics

Czesio uses the stock electronics of ROBOTO_ORIGIN V2.0 with an RDK X5 as the
main computer. At the centre of the system is the RBE_Board V2.0, which
combines three functions on one PCB: 48 V power distribution, a 48 V to 5 V
converter and a four-channel USB-to-CAN adapter. The battery, the RDK X5 and all
23 Damiao motors connect to this board. The RDK X5 also reads an IMU and a
gamepad receiver over USB.

![RBE_Board V2.0 top view](https://raw.githubusercontent.com/Roboparty/roboto_origin/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb/00_Docs/Images/RBE_Board_v2.0_interface_top.PNG)

*RBE_Board V2.0 connectors. Image: RoboParty.*

## Power

The robot is powered by a 48 V, 15 Ah (720 Wh) lithium-ion pack in the torso.
It connects to the board with an XT60 connector. Charging goes through a
socket on the backplate, which is wired directly to the pack.
Recharge the pack when it drops below 50 V. Below that, the undervoltage
protection can make the robot behave erratically.

> [!WARNING]
> A fully charged pack can exceed the voltage limit of the motors. Before
> charging the pack fully, check the charger voltage and the overvoltage
> protection (`OV_Value`) of every motor.
>
> ROBOTO_ORIGIN does not document the cell configuration or the charge
> voltage of the pack. A typical 48 V lithium-ion pack has 13 cells in series
> and charges to 54.6 V. Braking motors push the voltage even higher. Damiao
> recommends an `OV_Value` of at most 52 V for the 48 V DM-J4340P-2EC. The
> DM-J10010L-2EC is rated for 24–48 V.

The board splits the power into two paths.

The motor path goes through the emergency stop to four XT30 (2+2) connectors,
one per limb, and to a spare XT30 output. Pressing the emergency stop cuts
power to all of them. If the emergency stop is not connected, they get no
power at all. Damiao advises against hot-plugging the motors above 36 V.
Press the emergency stop before connecting a motor harness.

The 5 V path branches off before the emergency stop, so the RDK X5 keeps
running when the motors are off. On this path, the 48 V to 5 V converter
delivers up to 8 A. Of that, the RDK X5 needs 5 A, which leaves about 3 A for
other devices. On the backplate, the power switch turns only the RDK X5 on and
off. Two GH1.25 connectors for fans sit before the switch and are unused. A
voltmeter, connected before the emergency stop, shows the battery voltage.

No switch disconnects the pack. To cut all power, unplug the XT60. The board
has no fuse. Overcurrent protection relies only on the pack's BMS, and its
limits are not documented.

![Power distribution](images/electronics-power.svg)

## Communication

The RDK X5 talks to the motors over CAN and reads the IMU and the gamepad over
USB.

A USB cable connects the RDK X5 to the `USB2CAN` connector of the
board. On the board, a USB hub feeds four USB-to-CAN adapters, `CAN0` to
`CAN3`. Each channel leaves the board in an XT30 (2+2) connector together with
the motor supply.

The udev rules in
[`99-auto-up-devs-sunrise.rules`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/assets/99-auto-up-devs-sunrise.rules)
of `roboparty_deploy` name the adapters `can0` to `can3` by hub port. They
bring the channels up as classic CAN at 1 Mbit/s. They match only the RDK X5
port with the USB path `1-1.2`. In any other port, the channels stay down.
They also rename the CAN FD interface of the RDK X5 to `can4`.

The IMU and the gamepad receiver plug into USB ports of the RDK X5. The IMU, a
HiPNUC HI14M0-USB, is set to 921600 baud and 500 Hz. Its rate must stay
above 200 Hz. In
[`robot.yaml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo/robot.yaml),
the baud rate must match the IMU. The udev rules name the IMU `/dev/ttyUSB0`.
They match any CP210x USB-to-UART bridge, the chip the IMU uses. A second
CP210x device conflicts with the IMU.

![Communication](images/electronics-communication.svg)

## Motors

The robot has 23 Damiao motors of two models. The large DM-J10010L-2EC drives
the hips, the knees and the waist. The smaller and weaker DM-J4340P-2EC drives
the ankles and the arms. The software encodes commands differently for each
model, so `robot.yaml` names the model of every motor.

| Bus | Limb | DM-J10010L-2EC | DM-J4340P-2EC |
| --- | --- | --- | --- |
| `CAN0` | Left leg | `0x01`–`0x04` | `0x05`–`0x06` |
| `CAN1` | Right leg, waist | `0x07`–`0x0A`, `0x0D` | `0x0B`–`0x0C` |
| `CAN2` | Left arm | — | `0x0E`–`0x12` |
| `CAN3` | Right arm | — | `0x13`–`0x17` |

Each limb has its own CAN bus. On each bus, the motors are connected in a
daisy chain. It starts at the board and runs outwards from the motor closest to
the torso. Only the waist motor `0x0D` breaks this order. It is connected to
the first motor of the right leg, `0x07`, and shares `CAN1` with it. Both ankle
motors of each leg are mounted on the lower leg.

![Motors](images/electronics-motors.svg)

*Motors, viewed from behind.*

## Free interfaces

The GH1.25 connectors draw from the 5 V budget described in [Power](#power).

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
| XT30 48 V | RBE_Board | Free, behind the emergency stop |
| GH1.25 5 V ×2 | RBE_Board | Free, intended for fans |

## Sources

- [Wiring guide](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/Roboto_origin%E8%B5%B0%E7%BA%BF%E8%AF%B4%E6%98%8E.pdf)
  (Chinese): chain order, waist connection, CAN assignment.
- [RBE_Board V2.0](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb):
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
