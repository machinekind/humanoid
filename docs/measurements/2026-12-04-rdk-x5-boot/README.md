# RDK X5 boot, 2026-12-04

An RDK X5 HW V1.0 did not boot. Its firmware stops while it sets up the RAM,
before it reads the microSD card.

## Setup

The board took power on its power port from a USB-C supply with Power
Delivery. The debug port recorded the boot log.

## Result

The miniboot in the onboard NAND reads the voltage that identifies the RAM as
1537–1541 mV, rejects it and stops. The reading stayed the same without the RTC
battery. The current miniboot, `product_20260408`, loaded over the debug port
with XBurn, also rejected the reading. It guessed a RAM profile and then failed
to load the next boot stage. Nothing was written to the NAND.

## Open

The likely cause is a hardware fault of the board, with about 90% certainty.
The supply was not confirmed to deliver 5 V at 5 A. Repeat the boot with a
supply that does before returning the board.
