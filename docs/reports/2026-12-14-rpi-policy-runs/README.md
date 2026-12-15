# Walking tests without a real-time kernel, 2026-12-14

Czesio took several steps under gamepad control in the first test of the
walking policy on the Raspberry Pi 5. The Pi ran the policy on its stock
kernel while reading the IMU and controlling all 23 motors.

The robot wore a harness throughout the walking tests. It responded to
commands as it did in simulation, but its gait was unsteady. It lost its
balance easily when walking backwards.

When the [Pi replaced the RDK X5](../2026-12-10-rpi-replaces-rdk-x5/README.md),
a real-time kernel was assumed to be necessary for walking. With
[real-time kernel testing on hold](../2026-12-14-rpi-service/README.md#retrying-the-real-time-kernel-on-usb-c-power),
the question was whether the Pi could run the full controller on its stock
kernel.

## Initial hardware checks

Before the walking trials on 14 December, the Pi ran a series of checks on
the IMU and motors. The battery powered both the Pi and the motors through
the RBE_Board. As in the [earlier IMU test](../2026-12-14-imu/README.md),
the Pi read the IMU at 500 Hz without gaps or checksum errors. All 23
motors answered on the four CAN buses.

To check the motor feedback without moving the robot, a script enabled
the motors for 3 s. It sent MIT commands at 100 Hz with zero stiffness,
damping and feed-forward torque. Each motor returned all 301 feedback
frames. No angle changed by more than 0.001 rad.

## Right elbow yaw motor

The right elbow yaw motor (`0x17`) was the only motor that had failed to
respond during the
[checks on 10 December](../2026-12-10-rpi-can-left-arm/README.md#reading-the-motors).
It had been connected incorrectly. Correcting the wiring restored
communication.

The motor's reply on 14 December revealed a separate problem. It reported
+3.04 rad, well outside the joint limits of ±1.57 rad. To reach the default
angle of 0 rad, the controller would have turned the forearm nearly 180°.

The last link of the right arm was mounted half a turn out of position.
This was corrected before the walking tests. When the arm was moved by
hand close to its default pose, the reported angle matched the orientation
of the forearm. In the final check of the day, motor `0x17` read −0.01 rad.

## Powering the Pi

The scripts for the hardware checks ran directly on the Pi. To run the
walking controller and gamepad driver, the Pi needed the ROS 2 environment
in the Roboto Origin Runtime Docker container. The Pi repeatedly shut down
as the container started, before the controller could run.

The Pi had already reported undervoltage during the hardware checks. Its
5 V input read 4.69–4.76 V. An external supply set to about 48 V replaced
the battery. The Pi still drew power through the same 5 V converter on the
RBE_Board and continued to report undervoltage.

The container started once the Pi had its own power supply. A Baseus
USB-C Power Delivery charger fed the Pi directly, and the lowest reading
at its 5 V input during startup was 4.84 V. The external supply continued
to power the motors through the RBE_Board, first at about 48 V and later
at about 55 V.

## CAN communication

The motors had replied to every command at 100 Hz, but the walking
controller was configured to send commands at 250 Hz. To check whether
all 23 motors could keep up, a script sent status requests over CAN at
close to that rate. This let the robot stay still during the test.

With the motor supply off, no motor answered and all four CAN buses
entered the `ERROR-PASSIVE` state. The buses recovered on their own when
the motors had power again. The script then sent 1000 requests per motor
in 4.05 s. All 23 000 replies arrived, the slowest after 2.3 ms.

## Controller startup

The container was running, but the controller failed to start. The Pi had
four cores, numbered 0 to 3. The controller's default configuration assigned
its threads to CPUs 4, 5 and 6.

Moving the threads to cores 1 to 3 exposed a second problem. In
`isolated` mode the launcher requested a real-time priority limit of 99.
The container allowed only 98. Switching to `affinity` mode let the
controller use the chosen cores without raising that limit.

The container was recreated with these settings in the runtime's `.env`
file.

```bash
ROBOT_INFERENCE_CPU=1
ROBOT_CONTROL_CPU=2
ROBOT_CAN_CPU=3
ROBOT_CONTROL_ISOLATION=affinity
```

In a trial with motor power off,
`start_robot.sh --robot rpo --policy default` started both the controller
(`inference_node`) and the gamepad driver (`joy_node`). The control threads
ran on the assigned cores. While waiting for gamepad input, the controller
sent no CAN frames.

After 10 minutes without input, the gamepad switched itself off and its
receiver disappeared from the list of joysticks. Before the walking tests,
`joy_node` read the gamepad's axis and button states.
