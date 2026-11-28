# Software

The robot software is `roboparty_deploy` in
`roboto_origin/modules/roboparty_deploy`. One process, `inference_node`, runs
the [control](control.md) of the robot. Its policy is a neural network trained
in simulation with `roboparty_train`. `roboparty_deploy` needs a real-time
kernel and ROS 2 Humble, which the [operating system](operating-system.md)
provides.

## Components

`roboparty_deploy` consists of drivers, the inference node and its
configuration. The motor and IMU drivers are plain C++ libraries with Python
bindings. `inference_node` combines them with the policies.

Two files configure the robot. `robot.yaml` describes the hardware: motors,
IMU, joint gains and the mapping of joints to motors, with the direction and
zero offset of each motor. Each file in `configs/` describes one policy: its
model, inputs, default pose, limits and the order of its joints.

## Threads

`inference_node` runs the two control loops in two real-time threads. The
policy thread runs the policy at 50 Hz with ONNX Runtime on the CPU. The
command thread runs joint control at 250 Hz. It takes the PD gains from
`robot.yaml` and sends the commands on all four CAN buses at once. It has the
higher priority of the two threads, so a long policy step does not delay the
commands. The IMU sends its orientation and angular velocity over a serial port
at 500 Hz. A receive thread for the IMU port and for each CAN bus keeps the
latest values, so neither thread waits for a sensor.

## Policies

`roboparty_deploy` contains the policies listed in Table 1. In some of them,
the LB button switches from walking to a second behaviour. Czesio has no depth
camera and no elevation map, so it can use the first five.

*Table 1. Policies.*

| Configuration | Behaviour |
| --- | --- |
| `default` | Walking on velocity commands. |
| `amp` | Walking in a style learned from human motion. |
| `interrupt` | Walking. LB hands the arms over to external targets. |
| `beyondmimic` | Walking. LB plays a recorded motion: waving or a dance. |
| `getup` | Walking. LB gets the robot up from the ground. |
| `parkour` | Walking over obstacles. Needs a depth camera. |
| `attn_enc` | Walking over terrain. Needs an elevation map. |

## Operation

`roboparty_deploy/tools/start_robot.sh` starts `inference_node` with the
selected policy and the gamepad node. The X, A and B buttons move the robot
between the states in Figure 1. The usual sequence is X, A, B. X turns the
motors off in any state. A moves the joints slowly to the default pose, and B
starts or pauses the policy, whenever the motors are on. The robot falls when
the motors are turned off.

![States of the robot](software-states.svg)

*Figure 1. States of the robot.*

Table 2 lists the other gamepad buttons.

*Table 2. Other gamepad buttons.*

| Button | Action |
| --- | --- |
| Y | Switches the velocity command between the gamepad and `/cmd_vel`. |
| LB | Switches to the second behaviour of the policy. |
| RB | Selects the recorded motion in `beyondmimic`. |
| Right stick, LT, RT | Walking and turning. |

## Safety

The policy thread stops `inference_node` when the robot tilts too far or a
joint leaves its limits. The command thread stops it when a motor stops
replying. `inference_node` then turns the motors off, and the robot falls. The
checks run only while the policy runs. `inference_node` keeps the last
velocity command until a new one arrives, so the robot keeps walking if the
commands stop.

## Sources

- `roboto_origin/modules/roboparty_deploy/README.md`: components, start script,
  gamepad buttons, policies.
- `roboto_origin/modules/roboparty_deploy/src`: threads, states, safety checks.
- `roboto_origin/modules/roboparty_train/README.md`: training of the policies.
