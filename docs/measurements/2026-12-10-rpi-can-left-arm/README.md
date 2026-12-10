# Driving the motors from the Raspberry Pi, 2026-12-10

After the [RDK X5 was replaced](../../hardware-log.md#2026-12-10-replace-the-damaged-rdk-x5-with-a-raspberry-pi-5)
with a Raspberry Pi 5, the Pi read all motors and drove the left arm with a
test script, without the robot software. The arm followed slow moves, but a
waving motion stopped twice while the arm was rising.

## Reading the motors

The script sent each motor a status request and register reads, on the four
buses at 1 Mbit/s. Of the 23 motors, 22 answered on their expected IDs and
reported no error. Motor `0x17` did not answer. It is the right elbow yaw motor
that was driven on the bench on
[2026-12-01](../2026-12-01-dm-j4340p-bench/README.md), and it may not have
been reconnected after that test.

The left arm motors hold 12.5 rad, 20 rad/s and 28 N·m in their `PMAX`,
`VMAX` and `TMAX` registers, the ranges that the robot software uses.

## Driving the left arm

The script then drove the five left arm motors, `0x0E` to `0x12` on `can2`,
the way the robot software does. It sent an
[MIT command](../../motors.md#commands) every 4 ms with Kp and Kd from
[`robot.yaml`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/src/inference/robots/rpo/robot.yaml),
a target velocity of zero and no feed-forward torque. Only the target angle
moved, along an S-curve. To enable the motors without a jerk, the script sent
the measured angle as the target with zero gains and raised the gains over
3 s. A 200 ms [timeout](../../motors.md#enabling-and-errors) in each motor
disabled it if the commands stopped.

Two limits of the script shape the results. It capped the PD torque of each
motor at 4.5 N·m by moving the target closer to the measured angle. It
disabled the arm when a joint fell more than 0.22 rad behind its target.

At up to 0.15 rad/s, the arm reached its targets within 0.05 rad and held
them.

## Waving

The wave lasts 48 s. By 15 s it raises the arm sideways, to 1.35 rad at the
shoulder roll. It then turns the shoulder yaw three times by ±0.15 rad and
lowers the arm. Its first 4 s, followed by a return, completed. The whole wave
stopped twice while the arm was rising: once sped up to 24 s, and once at
48 s after 11.1 s.

When the 48 s run stopped, the shoulder roll motor `0x0F` stood still at
0.92 rad, 0.22 rad below its target. It reported 4.4 N·m, so it could not
lift the arm within the torque limit of the script. The other joints were
within 0.06 rad of their targets. The MuJoCo model of the robot predicts at
most 3.2 N·m for this joint, even for the 24 s wave.
