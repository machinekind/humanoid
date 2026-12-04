# Control

Czesio is controlled by a neural-network policy trained in simulation. The
[software](software.md) describes the process that runs it.

## Motors

Each motor closes its own control loop. Its driver measures the angle and the
velocity and sets the torque by itself, so the computer only sends commands.
Every command carries a target angle, a target velocity, a stiffness Kp, a
damping Kd and a feed-forward torque, which the motor turns into a torque by
the [formula of MIT mode](motors.md#commands).

The robot uses this command in two ways. In the first, it sends a target angle
with Kp and Kd above zero. The motor then acts as a spring with a damper that
pulls it towards the target angle, with Kp as the stiffness and Kd as the
damping. It follows the target with a lag, as [Motors](motors.md#commands)
explains, and the policy reads back the resulting joint angles and velocities.

In the second, it sends a feed-forward torque with Kp and Kd at zero. The
motor then gives this torque whatever its angle, and working out the torque is
left to the computer. [Joints](#joints) shows which motors are driven in which
way.

Each motor replies to every command with its angle, velocity and torque, the
temperatures of its driver and coil, and its state. The state is enabled,
disabled or an error: overvoltage, undervoltage, overcurrent, driver or coil
overheating, lost communication or overload. An error disables the motor.

Other commands enable the motor, disable it, set its current angle as zero and
clear an error. A disabled motor gives no torque. When no command arrives
within the timeout stored in the motor, it disables itself. Besides MIT mode,
the motor offers position, velocity and position-with-torque-limit modes.

## Joints

The policy sets the target angles of 23 joints, moved by 23 motors. Each joint
acts as a spring with a damper that pulls it towards its target angle. The PD
gains of the joint set the stiffness of the spring and the damping. The hips,
knees and waist are stiffer than the ankles and arms. The ankle joints are
driven through rods, all other joints directly.

Each joint of the hips, knees, waist and arms has its own motor. The motor
angle is the joint angle. The motor gets the target angle and the PD gains of
the joint, with zero target velocity and zero feed-forward torque, and
computes the spring torque itself.

Each ankle has two joints, pitch and roll, driven together by two motors
through rods. The motor angles are therefore not the joint angles. A model of
the linkage converts the two motor angles into the pitch and roll angles. The
spring torques of both ankle joints are computed outside the motors and
converted into the torques of the two motors. While the policy runs, the ankle
motors get only the feed-forward torque, with both gains at zero. During the
slow move to the default pose, they get target angles like the other motors.

## Policy

A walking policy sees the angular velocity and the direction of gravity from
the IMU, the velocity command, the joint angles and velocities, and its own
previous action, over the last few steps. For each joint, the policy returns
an offset from the default pose, which becomes the target angle. Without a
state estimator, the policy works directly from the measurements.

## Control architecture

Control runs in two loops. At 50 Hz, the policy turns the IMU readings and the
joint angles and velocities into target angles. At 250 Hz, joint control
converts between the joints and the motors. It turns the motor angles,
velocities and torques into joint angles and velocities, and the target angles
into motor commands. The motion of the robot follows from the joint springs,
gravity and the contact with the ground.

![Control architecture](images/control-architecture.svg)

The velocity command from the gamepad sets the walking velocity. The gamepad
sends commands at its own pace, unrelated to the policy steps. The last
command received is kept, and each policy step reads it. One command can
therefore serve several policy steps. When several commands arrive within one
step, the policy uses only the last.

The joint angles and velocities come from the motor replies, so they update
only while commands go out. Joint control uses each target angle five times
before the next policy step.
