# TaitoBall

A small USB adapter that makes the Taito Paddle & Trackball controller work on a
MiSTer FPGA, and makes the ball faster than the controller does on its own.

The Taito controller was made for the Taito Egret II mini. It has a trackball,
a spinner and a row of buttons, and it speaks plain USB HID. The adapter is a
RP2040 board with two jobs. Core 1 runs a PIO USB host and talks to the
controller. Core 0 is the USB device the MiSTer sees: a mouse for the ball, a
gamepad with a dial for the buttons and the spinner, and a vendor HID page used
by the setup tool. The MiSTer reads the dial as a spinner, so the spinner works
in any core without extra mapping. Ball speed and spinner speed are set with the
controller itself or with the setup tool, and are kept in flash.

The chain:

```
Taito Paddle & Trackball controller
        |
   USB-A socket
        |
   RP2040 board (Feather USB Host, or RP2040-Zero)
        |
   USB-C cable
        |
      MiSTer
```

![Case v7](case/taitocase-v7.png)

Firmware version: 0.5. Case version: v7.

## Which board to get

**Get: Adafruit Feather RP2040 with USB Type A Host (product 5723).**
Everything is on the board: the USB-A socket for the Taito controller and the
USB-C port for the MiSTer. No wiring, no soldering. Buy it from Adafruit or a
listed reseller (for example Core Electronics, Pimoroni, The Pi Hut).

Build the firmware for it with `-DBOARD=feather` (see Build and flash). That
build uses the board's own pins: host D+ GP16, D- GP17, the 5V switch for the
USB-A port on GP18, and the NeoPixel on GP21 (power GP20).

Not yet tried on hardware: the Feather build compiles, but it has not been run
with the Taito controller. The v7 case is made for the RP2040-Zero and does not
fit the Feather.

**Or: Waveshare RP2040-Zero, and add the USB socket yourself.**
This is the tested setup and the one the v7 case is made for (the default
build, `-DBOARD=zero`). Get the version with pre-soldered header pins, and the
genuine Waveshare board.

You also need:

- A USB-A female socket breakout with screw terminals.
- Four male-to-female jumper wires.

Wiring:

| USB-A socket | RP2040-Zero |
| ------------ | ----------- |
| V+           | 5V          |
| D+           | GP2         |
| D-           | GP3         |
| GND (-)      | GND         |

Optional: a 15 kOhm pull-down from D+ to GND and from D- to GND, if the
controller is not detected reliably.

**Also works, with changes:** Raspberry Pi Pico, Pico W and Pico 2, wired like
the RP2040-Zero: VBUS (pin 40), GND (pin 38), GP2 (pin 4) and GP3 (pin 5). The
status light and the case differ.

**Avoid:**

- Any ESP32-C3 board. Its USB cannot act as a host.
- ESP32-S2 or S3. They have one USB controller, so they cannot read the
  controller and talk to the MiSTer at the same time.
- Waveshare RP2350-USB-A and its Amazon lookalikes (for example "Cryfokt
  RP2350"). Resistor R13 stops many devices working on its USB-A host port
  unless the board is modified.
- AliExpress "Feather RP2040 USB Host" copies with the wrong branding. Buy the
  real Adafruit board.
- A plain Arduino Uno or Nano.
- Bluetooth setups. They need extra power and add lag.

## Wiring and case (RP2040-Zero)

The case is v7: 49.5 x 33.9 x 21.5 mm, two half shells that snap together, with
press tabs for BOOT and RESET. The RP2040-Zero stands on its long edge, with the
5V row up and its buttons facing the side wall. Its 5 end pins (GP9 to GP13) are
cut to 1.2 mm stubs so the board fits.

The case is made by `case/mkcase.py` with `FreeCADCmd mkcase.py`. STL and STEP
files are in `case/`. Older case versions are in `case/v1` to `case/v6`.

## Build and flash

You need the Pico SDK, CMake and Ninja.

```
cmake -S src -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBOARD=feather
cmake --build build
```

Use `-DBOARD=feather` for the Feather RP2040 USB Host and `-DBOARD=zero` (the
default) for the RP2040-Zero. If you change board, delete `build` first.

To install:

1. Hold BOOT on the board and plug it in. It appears as a drive called RPI-RP2.
2. Copy `build/taitoball.uf2` to that drive.

`flash.sh` does the build and the load for you. It needs picotool: set
`PICOTOOL` to its path if it is not on the PATH, and `PICO_ENV` to a script that
sets `PICO_SDK_PATH` and the compiler PATH, if your shell does not already.
Set `BOARD=feather` for the Feather (default `zero`).

After the first install, `python tools/ctl.py boot` puts the board back into
flash mode without touching the buttons.

## MiSTer settings

The adapter shows up as a mouse, a gamepad and a vendor page. The product name
contains "MiSTer-A1", which is what the MiSTer looks for.

- Centipede: set the core trackball speed to 400%, and the adapter ball speed to
  its maximum.
- Spinner: the spinner works in the MiSTer's own spinner mode, so no per-core
  setup is needed.
- Syvalion on a 15 kHz CRT needs a section in the ini file:

```
[syvalion]
vga_scaler=1
video_mode=640,16,64,48,240,4,3,16,12096
```

Set Aspect Ratio to Full Screen for that core.

## Settings

Ball speed has 14 steps (x1 to x32) and spinner speed has 9 steps (25% to
600%). The defaults are x8 and 100%.

With the controller plugged in, hold Home and press:

| Home + | Effect        |
| ------ | ------------- |
| A      | ball faster   |
| B      | ball slower   |
| Credit | spinner faster|
| Start  | spinner slower|

The light is green when the controller is found and blue while it waits for
it. It flashes grey when a setting changes, and red when you hit the end of
the range. A short tap of Home sends the Mode button. Holding Home turns the
ball into a d-pad. Settings are saved to flash 2 seconds after the last change.

## Tools

`tools/ctl.py` talks to the vendor HID page:

```
python tools/ctl.py                # status (the default)
python tools/ctl.py watch SECONDS  # print status while it changes
python tools/ctl.py ball N         # ball speed, N is the multiplier
python tools/ctl.py spin N         # spinner speed, N is the percent
python tools/ctl.py boot           # restart into flash mode
python tools/ctl.py wire N         # host pad drive: 0-3 = 2/4/8/12 mA, +4 = fast edges
python tools/ctl.py diag           # wire diagnostics
```

`test/test_logic.c` is a host test for the input logic. It builds and runs on
the PC, with no board. `wiretest/` is a bare wiring test firmware: it checks the
two data wires for shorts and then prints what a plugged-in keyboard or mouse
sends.

## Credits

- Pico-PIO-USB 0.7.2 by sekigon-gonnoc (MIT licence, in `lib/`), lightly
  changed so the firmware can set the pad drive strength and edge speed.
- TinyUSB.
- Raspberry Pi Pico SDK.

No licence yet. All rights reserved.
