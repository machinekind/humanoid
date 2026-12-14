# roboto_usb2can firmware 2.0.0, 2026-12-10

`roboto_usb2can_v2.0.0_20260209.bin` is the stock firmware of the
[roboto_usb2can](https://github.com/wentywenty/roboto_usb2can) USB-to-CAN
adapter. It is kept here to restore the adapter to a known state, so that work
done with it can be repeated.

## Source

The firmware comes from the download described in the
[project manual](https://github.com/wentywenty/roboto_usb2can#-firmware-download),
as the `.bin` attachment of the
[v2.0.0 release](https://github.com/wentywenty/roboto_usb2can/releases/tag/2.0.0)
of 2026-02-09. It was not built in this repository.

The project publishes a raw Cortex-M image, not an ELF, even though such
images are often called firmware ELFs. It starts at `0x08000000` in the flash
of the STM32G431CBT6. The copy here is 52 752 bytes, with SHA-256
`b5905ace0c76450f0bae4a84aaa75e4559a84ee1351dbbd603919e001b6a7aa8`.

## The adapter

The adapter has one CAN 2.0 channel and is compatible with the open-source
`gs_usb` (candleLight) protocol, so Linux binds it with its built-in driver and
offers a `can0` interface. It is a USB 2.0 Full Speed device with the USB ID
`1d50:606f`. Three LEDs show the USB status, the CAN status and CAN traffic.

## Flashing

The board has a separate programming header for the adapter, marked `USB2CAN`
on the board layout.

![Where to program the board](Where_to_program_board.png)

A single-row 1.27 mm pogo pin probe fixture presses onto its pads, so the
adapter does not need a soldered connector.

![1.27 mm single-row pogo pin probe](1.27mm_single_row_pogo_pin_adapter.png)

To flash the firmware:

1. Open STM32CubeProgrammer and connect it to the board through the pogo pins.
2. Read the board. If the programmer reads the internal memory, the connection
   is correct.
3. Open the firmware file and write it to `0x08000000`, the default flash
   address of the STM32.

The manual instead flashes the firmware built from source with `west flash`
and lists these runners:

| Debugger | Command |
| --- | --- |
| STLINK-V3MINIE | `west flash --runner stm32cubeprogrammer` |
| probe-rs | `west flash --runner probe-rs` |
| J-Link | `west flash --runner jlink` |
| PyOCD | `west flash --runner pyocd` |
| OpenOCD | `west flash --runner openocd` |

The manual recommends STM32CubeProgrammer with an STLINK-V3MINIE. This file is
a raw image without an ELF header, so a programmer that accepts only ELF needs
the load address `0x08000000` given explicitly.

## Checking the adapter

After flashing, plug the adapter into a Linux host and confirm that the driver
binds to its single channel:

```bash
dmesg | grep gs_usb
# gs_usb 1-1:1.0: Configuring for 1 channels
lsusb
```

Then bring the interface up and pass a frame:

```bash
sudo ip link set can0 up type can bitrate 1000000
candump can0 &
cansend can0 123#DEADBEEF
```

The manual gives the udev rules for access without root and the host tool for
Windows in the project repository.

## State of the boards

Only the board with ID 1 has been flashed successfully so far. It is labelled
1 and carries an `OK` mark. Use only boards that carry an `OK` or a QC-pass
mark.
