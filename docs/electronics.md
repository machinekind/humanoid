# Electronics

Czesio uses the stock electronics of ROBOTO_ORIGIN V2.0, except for the
on-board computer. The robot came with an RDK X5, which was damaged and
[replaced with a Raspberry Pi 5](reports/2026-12-10-rpi-replaces-rdk-x5/README.md).

At the centre of the system is the
[RBE_Board V2.0](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_pcb),
which combines three functions on one PCB: 48 V power distribution, a 48 V to
5 V converter and a four-channel USB-to-CAN adapter. The battery, the
on-board computer and all 23 Damiao motors connect to this board. The on-board
computer also reads an IMU over USB and a gamepad over Bluetooth.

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
> recommends an `OV_Value` of at most 52 V for the 48 V
> [DM-J4340P-2EC](https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/).
> The [DM-J10010L-2EC](https://f.foxtech.com/manual/DM-J10010L-2EC-V1.0.pdf) is
> rated for 24–48 V.

The board splits the power into two paths.

The motor path goes through the emergency stop to four XT30 (2+2) connectors,
one per limb, and to a spare XT30 output. Pressing the emergency stop cuts
power to all of them. If the emergency stop is not connected, they get no
power at all. Damiao
[advises](https://wiki.aifitlab.com/damiao-docs/dm-j4340p-2ec-v11-motor-instruction-manual)
against hot-plugging the motors above 36 V.
Press the emergency stop before connecting a motor harness.

The 5 V path branches off before the emergency stop, so the on-board computer
keeps running when the motors are off. On this path, the 48 V to 5 V converter
is rated for up to 8 A, and the Raspberry Pi 5 needs a supply of 5 A. On the
backplate, the power switch turns only this supply of the on-board computer on
and off. Two GH1.25 connectors for fans sit before the switch and are unused. A
voltmeter, connected before the emergency stop, shows the battery voltage.

> [!WARNING]
> For now, power the Raspberry Pi 5 from a USB-C Power Delivery mains supply
> instead of the board. On the board's supply it reports undervoltage. Its 5 V
> input [read about 4.7 V](reports/2026-12-14-rpi-service/README.md#comparing-robot-and-external-power),
> and it
> [shut down](reports/2026-12-14-rpi-policy-runs/README.md#powering-the-pi)
> while the container with the robot software was starting. The power switch
> does not turn the mains supply off.

No switch disconnects the pack. To cut all power, unplug the XT60. The board
has no fuse. Overcurrent protection relies only on the pack's BMS, and its
limits are not documented.

![Power distribution](images/electronics-power.svg)

## Communication

The on-board computer talks to the motors over CAN, reads the IMU over USB and
the gamepad over Bluetooth.

A USB cable connects the on-board computer to the `USB2CAN` connector of the
board. On the board, a USB hub feeds four USB-to-CAN adapters, `CAN0` to
`CAN3`. Each channel leaves the board in an XT30 (2+2) connector together with
the motor supply.

The robot software finds each limb by the name of its adapter, `can0` to
`can3`. Linux gives these names in the order in which it detects the adapters,
so they depend on the on-board computer. It can detect the adapters in another
order, miss one of them, or give one of the names to a CAN interface of its
own. The commands for a limb then go out on the wrong bus, where no motor has
their [ID](#motors).

On the Raspberry Pi 5, the names
[follow the order of the hub ports](reports/2026-12-10-rpi-replaces-rdk-x5/README.md).
A udev rule brings the channels up as classic CAN at 1 Mbit/s, but does not tie
the names to the ports. After reconnecting the board or replacing the computer,
check that the motors of each limb answer on the right bus.

The IMU, a HiPNUC HI14M0-USB, plugs into a USB port of the on-board computer.
It is set to 921600 baud and 500 Hz. Its rate must stay above 200 Hz. In
[`robot.yaml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo/robot.yaml),
the baud rate must match the IMU. The robot software opens the IMU as
`/dev/ttyUSB0`, the name of the first USB serial device that Linux finds. A
second such device can take this name from the IMU.

![Communication](images/electronics-communication.svg)

## Motors

The robot has 23 Damiao motors of two models. The large DM-J10010L-2EC drives
the hips, the knees and the waist. The smaller and weaker DM-J4340P-2EC drives
the ankles and the arms. The software encodes commands differently for each
model, so `robot.yaml` names the model of every motor.

Each of Czesio's four limbs has its own tape color.

| Bus | Tape at board | Limb | DM-J10010L-2EC | DM-J4340P-2EC |
| --- | --- | --- | --- | --- |
| `CAN0` | White | Left leg | `0x01`–`0x04` | `0x05`–`0x06` |
| `CAN1` | Yellow | Right leg, waist | `0x07`–`0x0A`, `0x0D` | `0x0B`–`0x0C` |
| `CAN2` | Red | Left arm | — | `0x0E`–`0x12` |
| `CAN3` | Blue | Right arm | — | `0x13`–`0x17` |

Each limb has its own CAN bus. On each bus, the motors are connected in a
daisy chain. It starts at the board and runs outwards from the motor closest to
the torso. Only the waist motor `0x0D` breaks this order. It is connected to
the first motor of the right leg, `0x07`, and shares `CAN1` with it. Both ankle
motors of each leg are mounted on the lower leg. The RoboParty
[wiring guide](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_hardware/V2.0/roboto_origin_mechanic/00_Docs/Roboto_origin%E8%B5%B0%E7%BA%BF%E8%AF%B4%E6%98%8E.pdf),
in Chinese, shows the chain of every limb.

![Motors](images/electronics-motors.svg)

*Motors, viewed from the front. Line colors match the tape on Czesio's harnesses
at the RBE_Board.*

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
