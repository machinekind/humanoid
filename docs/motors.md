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
