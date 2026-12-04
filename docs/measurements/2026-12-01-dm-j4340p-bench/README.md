# DM-J4340P-2EC on the bench, 2026-12-01

One DM-J4340P-2EC was driven on a bench to check whether the motor that
[humanoid-twin](https://github.com/machinekind/humanoid-twin) emulates behaves
like the real one. The same runs showed the friction of the motor and how
closely it follows a moving target.

## Setup

The motor lay on a table, not fastened, with nothing on its output. A
laboratory power supply set to 48.04 V powered it. It had the ID `0x17`, which
in the robot is the right elbow yaw motor. It was connected to a Raspberry
Pi 5 through a USB CAN adapter.

The motor was first only read, with status requests and register reads. A test
script then drove it in three tests, with an
[MIT command](../../motors.md#commands) every 4 ms, as the robot does for this
motor: Kp 20 and Kd 1 from
[`robot.yaml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo/robot.yaml),
a target velocity of zero and no feed-forward torque. Only the target angle
moved, at a constant speed or along the smooth S-curve that the robot uses for
its slow move.

| Test | Motion | Speed of the target |
| --- | --- | --- |
| Slow | ±0.3 rad around the start | Up to 0.2 rad/s |
| Range | Between −1.4 and +1.4 rad | Constant 0.3 rad/s, then peaks of 0.5, 1, 2 and 3 rad/s |
| Full turn, run twice | 2π rad and back | Constant 0.5 rad/s, then a peak of 2 rad/s |

The angles, velocities and torques below are the ones that the motor reported
in its feedback.
