# Control

Czesio is controlled by a neural-network policy trained in simulation. The
[software](software.md) describes the process that runs it.

## Motors

The motors are Damiao drives set to MIT mode. Each command carries five
values: a target angle, a target velocity, a stiffness Kp, a damping Kd and a
feed-forward torque. The motor turns them into a torque:

τ = Kp · (target angle − angle) + Kd · (target velocity − velocity) +
feed-forward torque

The values select the behaviour of the motor. With Kp and Kd above zero, the
motor acts as a spring with a damper around the target angle. With Kp at zero,
Kd holds the target velocity. With both gains at zero, the motor gives the
feed-forward torque alone.

Each motor replies to every command with its angle, velocity and torque, the
temperatures of its driver and coil, and its state. The state is enabled,
disabled or an error: overvoltage, undervoltage, overcurrent, driver or coil
overheating, lost communication or overload. An error disables the motor.

Other commands enable the motor, disable it, set its current angle as zero and
clear an error. A disabled motor gives no torque. The motor disables itself
when no command arrives within the timeout stored in it. Besides MIT mode, the
motor offers position, velocity and position-with-torque-limit modes.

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
previous action, over the last few steps. The policy returns an offset from
the default pose for each joint, which becomes the target angle. No state
estimator runs. The policy works directly from the measurements.

## Control architecture

Control runs in two loops, shown in Figure 1. The policy turns the IMU
readings and the joint angles and velocities into target angles at 50 Hz.
Joint control converts between the joints and the motors at 250 Hz. It turns
the motor angles, velocities and torques into joint angles and velocities, and
the target angles into motor commands. The motion of the robot follows from
the joint springs, gravity and the contact with the ground.

![Control architecture](images/control-architecture.svg)

*Figure 1. Control architecture.*

The velocity command from the gamepad sets the walking velocity. The gamepad
sends commands at its own pace, unrelated to the policy steps. The last
command received is kept, and each policy step reads it. One command can
therefore serve several policy steps. When several commands arrive within one
step, the policy uses only the last.

The joint angles and velocities come from the motor replies, so they update
only while commands go out. Joint control uses each target angle five times
before the next policy step.

## Sources

- [`roboparty_deploy/src`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src):
  joints, control loops.
- [`roboparty_deploy/src/inference/robots/rpo`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo):
  gains, inputs of the walking policy.
- [Training guide](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_train/README.md):
  training of the policy.
- [`roboparty_deploy/src/motors`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/motors):
  commands used.
- Damiao DM-J4340P-2EC
  [manual](https://doc.switch-science.com/media/files/5e033168-99f1-4d2d-b758-e03192a1f071.pdf)
  (Chinese): MIT mode, reply contents, states, protections, other modes.
