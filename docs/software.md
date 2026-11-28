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
