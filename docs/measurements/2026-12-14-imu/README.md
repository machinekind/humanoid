# Reading the IMU from the Raspberry Pi, 2026-12-14

The Raspberry Pi 5 read the robot's HiPNUC HI14M0-USB IMU through USB. A
ten-second capture confirmed that the sensor sends orientation, angular
velocity and acceleration at 500 Hz. The readings are consistent with the
robot upright and nearly stationary in its harness.

## Setup

The IMU appeared as `/dev/ttyUSB0` through a Silicon Labs CP2102N USB-to-UART
bridge, USB ID `10c4:ea60`. A Python script on the Pi opened the port at
921600 baud, 8N1, in raw mode with hardware flow control disabled. It read
the incoming bytes without sending commands to the sensor and restored the
previous serial-port settings after the capture.

The user confirmed that the robot was upright and suspended in its harness.
No robot motion was commanded during the measurement.

## Results

The capture contains 5000 complete HI91 frames with valid CRC-16/XMODEM
checksums. Device timestamps increase by exactly 2 ms: 500 Hz with no sample
gaps over 9.998 s between the first and last complete samples.

Mean acceleration is about 1.001 g and mean angular velocity is near zero.
The quaternion gives a roll of +1.53° and a pitch of −0.31°, consistent with
the measured gravity direction.

The plots compare the recorded Z-axis signals with an ideal static sensor
at the measured orientation. Each point averages 20 ms of data. Acceleration
uses the robot driver's conversion of 9.8 m/s² per g. The measured variation
may include physical vibration as well as sensor noise.

![Z-axis acceleration compared with the ideal static model](acceleration-z.svg)

![Z-axis angular velocity compared with the ideal static model](angular-velocity-z.svg)

The raw frame reports 16 °C, zero pressure and magnetic field, and a
reserved/status value of `0x2323` whose meaning was not established here.
Replaying a frame through the pinned RoboParty serial driver produced the
expected orientation, angular velocity and acceleration. Its temperature
getter returns zero because the serial callback does not copy that field.

This verifies serial telemetry and consistency in a nearly static pose.
It does not establish gyro signs during motion, sensor-to-body mounting
alignment, dynamic response or absolute calibration accuracy.

## Recorded data

- [serial.bin](serial.bin): the exact 410112-byte serial stream. It begins
  with 67 bytes from a partial frame and ends with 45 bytes from another;
  these are excluded from the complete-frame count.
- [telemetry.csv](telemetry.csv): the 5000 decoded samples, with units in the
  column names. Acceleration is in g, angular velocity in degrees/s and
  device time in milliseconds. Quaternion columns use `[w, x, y, z]` order.

The three Euler-angle fields keep their wire order as `euler_field_1_deg`
through `euler_field_3_deg`. In this capture, their first two values differ
in order from roll and pitch calculated from the quaternion. Their exact
convention requires a separate rotation test; the current robot driver
reads the quaternion instead.
