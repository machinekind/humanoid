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
