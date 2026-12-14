RDK X5 boot, 2026-12-04

An RDK X5 HW V1.0 failed to boot and is considered permanently dead (hardware fault). Its firmware hangs during RAM initialization before reaching the microSD card. Further debugging is dropped, and the board is being scrapped for parts.
Setup


The board was powered via its main power port from the USB-C 1 port of a Baseus GaN5 charger using a Power Delivery cable. Boot logs were captured over the debug port.
Result

The onboard NAND miniboot reads the RAM configuration voltage divider at 1537–1541 mV, rejects the value, and halts. Disconnecting the RTC battery did not change the reading. Flashing the current miniboot (product_20260408) over the debug port via XBurn also failed—it rejected the reading, fell back to a guessed RAM profile, and crashed before loading the next boot stage. Nothing was written to the NAND.
Root Cause & Status

<img width="4624" height="2084" alt="image" src="https://github.com/user-attachments/assets/6f0960e2-887d-4cb5-a9f2-376cf7e3ab29" />


According to the Sunrise X5 BSP documentation, this voltage comes from a configuration divider tied to the Vcore
Vcore​ rail rather than the DRAM rail itself. An out-of-spec reading points to a hardware failure in the processor's VRM, the RAM power circuitry, or the memory chip itself.

Since the goal is getting the robot running rather than doing unpaid hardware QA for D-Robotics, no further troubleshooting (such as testing with a 5 V / 5 A supply) will be performed. The board is written off and relegated to the spare parts bin.

 ### TLDR RDK X5 is fried 
