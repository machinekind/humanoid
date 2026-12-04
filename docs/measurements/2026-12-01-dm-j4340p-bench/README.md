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

## The twin and the motor

The twin emulates the motor in
[`motor.py`](https://github.com/machinekind/humanoid-twin/blob/a38251c33ddeee5d5d37ab02478810b5cc4fd5a7/src/humanoid_twin/devices/damiao/motor.py)
and answers its frames in
[`protocol.py`](https://github.com/machinekind/humanoid-twin/blob/a38251c33ddeee5d5d37ab02478810b5cc4fd5a7/src/humanoid_twin/devices/damiao/protocol.py).
The table sets what the twin assumes against what the motor did. They differ
in the last two rows.

| The twin assumes | The motor |
| --- | --- |
| The frame fields have the ranges that the robot software uses | Holds these ranges in its `PMAX`, `VMAX` and `TMAX` registers |
| Feedback comes on the motor ID plus `0x10` | Sent it on `0x27` |
| Every command gets one feedback frame, and so does a status request to a disabled motor | Replied to every command, and to status requests while disabled |
| Angles are those of the output shaft, in radians | Turned the output once for a target of 2π |
| The torque follows the MIT law | Reported a torque that agrees with the law |
| A disabled motor `0x17` reports `0x07` in the state byte | Reported `0x17` |
| The arm joints have the friction and damping of `rpo.xml` | Has about 70 and 30 times more |

## Reading the motor

The motor answered status requests with feedback on `0x27`, the ID that
`robot.yaml` expects, also while it was disabled. Its `PMAX`, `VMAX` and
`TMAX` registers held 12.5 rad, 20 rad/s and 28 N·m, the ranges that the robot
software and the twin use for this model.

Two other registers matter for work with this unit. Its timeout register held
0, so no [timeout](../../motors.md#enabling-and-errors) is set in it. Its
overvoltage limit was 60 V, above the 52 V that Damiao recommends, as
[Electronics](../../electronics.md#power) explains.

Register replies arrive on the same ID as feedback. A first attempt at the
slow test stopped early because the script told the two apart by the third
data byte, which in feedback is the low byte of the angle.

## Driving the motor

To enable the motor without a jerk, the script followed the enable command at
once with MIT commands whose target was the measured angle, and raised Kp from
zero to 20 over two seconds. The output did not move. The
[robot software](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/src/robot_interface.cpp)
enables the motors without an MIT command and sends the first one when the
slow move begins.

The motor then followed its target through every test and reported no error.
It replied to each of about 44 000 commands, within about 0.25 ms.

The torque in the feedback agreed with the MIT law that the twin applies. In
95% of the replies, it was within 0.15 N·m of the torque that the law gives
for the target and the reported angle and velocity, while the torques reached
1.6 N·m.

A target of 2π turned the output by one full turn, confirmed by eye, and the
feedback then read 6.28 rad. The angles in commands and feedback are therefore
those of the output shaft, in radians, with the gearbox accounted for by the
motor.

![Angle, torque and temperatures during the full turn](turn.svg)

After the disable command, the first byte of the feedback stayed at `0x17`, as
it was while the motor was enabled. This is the observation behind the advice
in [Motors](../../motors.md#feedback) to read only the errors from the state.
The twin reports `0x07` for this motor when it is disabled. The difference
stays invisible to the robot software, which reads only the errors from the
byte.

## Friction

Turning the unloaded output at a constant 0.3 rad/s took 0.69 N·m, the same
within ±7% between −1.4 and +1.4 rad. At 0.5 rad/s it took 0.73–0.79 N·m, in
both directions and over the whole turn, so the motor has no tight spots.
Friction grew by about 0.3 N·m for each rad/s. This slope comes from the lag
at the peak of the faster moves, where the acceleration is zero, and it agrees
between 1 and 3 rad/s. The two full-turn runs differed by at most 0.02 N·m.

The robot model
[`rpo.xml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/rpo_description/mjcf/rpo.xml),
which the twin simulates, gives the arm joints a friction of 0.01 N·m and a
damping of 0.01 N·m·s/rad, about 70 and 30 times less than measured here.

## Following a moving target

The motor followed the target with a lag that grew with speed, and it never
overshot.

![Angle, torque and temperatures during the range test](range.svg)

The table covers the moves across the 2.8 rad of the range test:

| Peak speed | Move time | Largest lag | Largest torque |
| --- | --- | --- | --- |
| 0.5 rad/s | 8.4 s | 0.07 rad | 0.95 N·m |
| 1 rad/s | 4.2 s | 0.10 rad | 1.1 N·m |
| 2 rad/s | 2.1 s | 0.17 rad | 1.5 N·m |
| 3 rad/s | 1.4 s | 0.23 rad | 1.6 N·m |

Most of the lag comes from Kd, which brakes every motion while the target
velocity is zero. Friction adds the rest. The full turn at 2 rad/s gave the
same lag and torque as the shorter move, and its two runs differed by
0.001 rad.

After every move, the motor stopped 0.02–0.04 rad (1.3–2.1°) short of the
target and held there with 0.6–0.8 N·m, a spring torque too small to overcome
the friction. The side on which it stops depends on the direction of the
approach. Over the two full-turn runs, the start angle crept from 0.025 to
0.084 rad for this reason.
