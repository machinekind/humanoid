# Software

The robot software is
[`roboparty_deploy`](https://github.com/Roboparty/roboto_origin/tree/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy)
from `roboto_origin`. One process, `inference_node`, runs
the [control](control.md) of the robot. Its policy is trained with
[`roboparty_train`](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_train/README.md).
It runs with ROS 2 Humble, in a container on the
[Raspberry Pi 5](operating-system.md) and directly on the original
[RDK X5](rdk-x5.md).

## Components

`roboparty_deploy` consists of drivers, the inference node and its
configuration. The motor and IMU drivers are plain C++ libraries with Python
bindings. `inference_node` combines them with the policies.

Two files configure the robot. `robot.yaml` describes the hardware: motors,
IMU, joint gains and the mapping of joints to motors, with the direction and
zero offset of each motor. Each file in `configs/` describes one policy: its
model, inputs, default pose, limits and the order of its joints.

## Threads

`inference_node` runs the two
[control loops](control.md#control-architecture) in two real-time threads. The
policy thread runs the policy with ONNX Runtime on the CPU. The command thread
runs joint control. It takes the PD gains from `robot.yaml` and sends the
commands on all four CAN buses at once. It has the higher priority of the two
threads, so a long policy step does not delay the commands. The IMU sends its
orientation and angular velocity over a serial port. A receive thread for the
IMU port and for each CAN bus keeps the latest values, so neither thread waits
for a sensor.

## Policies

`roboparty_deploy` contains seven policies. In some of them, the LB button
switches from walking to a second behaviour. Czesio has no depth camera and no
elevation map, so it can use the first five.

| Configuration | Behaviour |
| --- | --- |
| `default` | Walking on velocity commands. |
| `amp` | Walking in a style learned from human motion. |
| `interrupt` | Walking. LB hands the arms over to external targets. |
| `beyondmimic` | Walking. LB plays a recorded motion: waving or a dance. |
| `getup` | Walking. LB gets the robot up from the ground. |
| `parkour` | Walking over obstacles. Needs a depth camera. |
| `attn_enc` | Walking over terrain. Needs an elevation map. |

## Start and drive the robot

Start the robot software with a configuration name from [Policies](#policies).
On the Raspberry Pi 5, [check the hardware](operating-system.md#check-the-hardware)
first and then start the container:

```bash
cd ~/roboto-origin-runtime
make start POLICY=default
```

The terminal then stays in a shell of the container, in which the `screen`
commands below work. Leaving this shell stops the robot software, and the robot
falls if its motors are on.

On the RDK X5, run the start script directly:

```bash
~/roboparty_deploy/tools/start_robot.sh --policy default
```

Both ways run the same
[script](https://github.com/Roboparty/roboto_origin/blob/d94afba45ef029c5f77a268751ee638cc64c84d0/modules/roboparty_deploy/tools/start_robot.sh)
builds `roboparty_deploy` with colcon. It then starts `inference_node` and the
gamepad node, `joy_node`, each in its own `screen` session in the background.
To follow the log of `inference_node`, attach to its session. Ctrl+A, D
detaches again:

```bash
screen -r inference_session
```

The X, A and B buttons move the robot between its states. The usual sequence
is X, A, B. X turns the motors on, and turns them off again in any state. A
moves the joints slowly to the default pose, and B starts or pauses the policy,
whenever the motors are on. The robot falls when the motors are turned off.

![States of the robot](images/software-states.svg)

The other gamepad buttons are:

| Button | Action |
| --- | --- |
| Y | Switches the velocity command between the gamepad and `/cmd_vel`. |
| LB | Switches to the second behaviour of the policy. |
| RB | Selects the recorded motion in `beyondmimic`. |
| Right stick, LT, RT | Walking and turning. |

To stop the robot software, end both sessions:

```bash
screen -S inference_session -X quit
screen -S joy_session -X quit
```

On the Raspberry Pi 5, then leave the container with `exit`.

## Safety

The policy thread stops `inference_node` when the robot tilts too far or a
joint leaves its limits. The command thread stops it when a motor stops
replying. `inference_node` then turns the motors off, and the robot falls. The
checks run only while the policy runs. If the commands stop, the robot keeps
walking on the [last velocity command](control.md#control-architecture).
