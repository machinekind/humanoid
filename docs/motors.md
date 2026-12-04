# Motors

Czesio has 23 Damiao motors. Each one combines a brushless motor, a planetary
gearbox and a driver, and closes its control loop itself. The computer sends
set points over CAN and reads back what the motor measured.
[Control](control.md) shows how the policy uses the motors. This guide explains
how a motor follows a command, what it reports and which settings it keeps.

## Models

Two models do different jobs. The DM-J10010L-2EC, with a peak torque of
120 N·m, carries the weight of the robot in the hips, the knees and the waist.
The DM-J4340P-2EC, with 27 N·m, moves the lighter ankles and arms. Both have a
second encoder on the output shaft, which gives the absolute angle within one
turn right after power-up, so the joints need no homing.
[Electronics](electronics.md#motors) shows where each motor sits on the buses.
The manuals of the
[DM-J10010L-2EC](https://f.foxtech.com/manual/DM-J10010L-2EC-V1.0.pdf) and the
[DM-J4340P-2EC](https://damiao.enactic.ai/en/products/hardware/dm-j4340p-2ec-v1.0/)
give the full specifications.

## Commands

A Damiao driver has several control modes. The robot uses only MIT mode, named
after the actuator that Benjamin Katz built at MIT for a small quadruped and
described in his [thesis](https://dspace.mit.edu/handle/1721.1/118671). Damiao
made this mode compatible with the commands of that actuator.

An MIT command does not tell the motor where to go. It describes a spring with
a damper by five values: a target angle, a target velocity, a stiffness Kp, a
damping Kd and a feed-forward torque. The driver evaluates the spring in its
own fast loop, from the angle and velocity it measures, and sets the motor
current to give the torque:

τ = Kp · (target angle − angle) + Kd · (target velocity − velocity) +
feed-forward torque

The gains decide what the command controls. With Kp and Kd above zero, it
pulls the motor towards the target angle. With both gains at zero, only the
feed-forward torque remains, and the motor gives it at any angle.
[Control](control.md#motors) shows how the robot uses both.

The target angle is where the motor is pulled, not where it is. The motor
follows it with a dynamic set by the gains, the inertia, the friction and the
load. With the zero target velocity that the robot sends, Kd brakes every
motion, so the motor lags further behind a faster target. Without an integral
term, friction stops the motor slightly short of the target.

## Enabling and errors

A motor gives torque only while it is enabled. Besides MIT commands, it takes
four commands that carry no values: enable, disable, clear error and set zero,
which stores the current angle as zero. The motor disables itself when it
detects an error: overvoltage, undervoltage, overcurrent, driver or coil
overheating, lost communication or overload. It also disables itself when the
commands stop for longer than the timeout stored in it, if one is set. Disable
the motors before your program exits, so that they do not depend on the
timeout.

## Feedback

A motor replies to every command with one feedback frame and sends nothing on
its own. A status request asks for feedback without a command, also from a
disabled motor. Feedback carries the angle and velocity of the output shaft,
the torque, the temperatures of the driver and the coil, and the state:
enabled, disabled or an error. The torque is the one the driver sets through
the motor current, as the motor has no torque sensor. Neither the supply
voltage nor the current is reported.

The angle is reported only within ±12.5 rad, about two turns each way, and
saturates beyond. The state shares a byte with the motor ID. On the arm motors
`0x10` to `0x17`, this byte looks the same whether the motor is enabled or
disabled, so read only the errors from their state.

## Stored settings

Each motor keeps its settings in numbered registers, which can be read and
written over CAN. They include the control mode, the IDs, the timeout and the
protection limits, such as the [overvoltage limit](electronics.md#power). A
written register takes effect at once but is lost at power-off unless the
registers are saved to flash. The zero is kept in the motor too, so send set
zero only to recalibrate a joint. The robot software adds the zero offset of
the motor from `robot.yaml` on top of it.

An MIT command fits its five values into eight bytes, so each value travels as
an integer scaled over a fixed range. The
[robot software](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/motors/src/drivers/dm/dm_motor_driver.cpp)
scales with the ranges of the model named in `robot.yaml`. The motor scales
with the ranges in its `PMAX`, `VMAX` and `TMAX` registers. When the two
disagree, the motor executes other values than were sent. Check these
registers before driving a new or replaced motor.

## Protocol

The motors use classic CAN at 1 Mbit/s with standard IDs. A motor takes MIT
commands, enable, disable, clear error and set zero on its own ID. It sends
feedback on a second ID, stored in the motor, which `robot.yaml` expects at
the motor ID plus `0x10`. Register reads, register writes and status requests
go to `0x7FF`, with the motor ID in the data. The [manuals](#models) give the
layout of each frame.
