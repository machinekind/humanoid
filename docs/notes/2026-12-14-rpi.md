# Raspberry Pi 5 service notes, 2026-12-14

## Restoring Wi-Fi and VPN access

The Pi did not connect to Wi-Fi at boot because its Wi-Fi profile in
`/etc/netplan/` was empty. A temporary DHCP server on the laptop gave the
Pi an Ethernet address, so SSH worked over the cable. The Wi-Fi profile
was restored from `/boot/firmware/network-config`. After NetworkManager
reloaded it, the Pi connected to Wi-Fi on its own and SSH worked again.

Tailscale could not reach its coordination server because the Pi sent
internet traffic through the laptop. For the rest of the session, the Pi
used Ethernet only for local traffic and Wi-Fi for internet access and
DNS. After a restart of `tailscaled`, the VPN worked without a new login.
This lasts only until the next boot. The saved Ethernet profile still
takes routes and DNS from DHCP.

## Comparing robot and external power

With the RBE_Board powering the Pi, the kernel reported undervoltage
8 s after boot. `vcgencmd pmic_read_adc EXT5V_V` read only
4.71–4.72 V on the 5 V input. `vcgencmd get_throttled` returned
`0x50005`, which means both undervoltage and throttling.

On a Baseus GaN5 charger, the Pi ran normally and read 5.02–5.05 V.
After 15 minutes it reported no faults (`0x0`). Back on the RBE_Board,
the voltage fell to 4.69–4.71 V and both faults came back. Why the robot's
power circuit drops the voltage is not yet known.

## Installing and testing the real-time kernel

The RBE_Board powered the Pi during installation and the first trial boot.
The `humanoid-os` Ansible playbook `playbooks/kernel.yml` installed the
real-time kernel `6.18.60+rpt-rpi-v8-rt` next to the stock kernel. During
installation, the input voltage dropped to 4.64 V. The playbook then set
`kernel8_rt.img` in `/boot/firmware/tryboot.txt` for a single trial boot.

The Pi booted the new kernel with `PREEMPT_RT` but shut down after 9 s.
The last journal entry was an undervoltage warning. Ansible timed out
before it could check the running kernel over SSH and make it the
default in `config.txt`.

After a manual restart of the robot, the Pi came back on the stock kernel
(`6.18.60+rpt-rpi-2712`) and SSH worked again. The RT kernel is still
installed and `tryboot.txt` is still on the boot partition.

## Retrying the real-time kernel on USB-C power

For the second trial, a 100 W PD Power Adapter (model `010-100W-2C2A`)
powered the Pi. On USB-C1 the Pi initially read only 4.69–4.73 V and
reported both faults (`0x50005`). On USB-C2 it read 5.06–5.10 V and
reported no faults (`0x0`) before the restart.

The second trial failed as well. After more than three minutes, the Pi
still did not answer over SSH or Tailscale. No logs show how far the boot
got.

The Pi came back online and now runs normally on USB-C1. RT
kernel testing is on hold. The next step is to try the robot software on
the stock kernel.
