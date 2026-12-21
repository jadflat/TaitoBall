# TaitoBall

USB adapter for the Taito Egret II mini Paddle & Trackball controller on MiSTer FPGA.

![TaitoBall with the Taito controller](docs/setup.jpg)

- Trackball as a mouse, spinner as a MiSTer spinner, buttons as a gamepad
- On a PC the spinner is also a second mouse (X axis), for MAME and other emulators
- Adjustable ball and spinner speed, saved on the adapter
- Works in any core without remapping

## Hardware

| Board | Notes |
| ----- | ----- |
| **Adafruit Feather RP2040 USB Host** (#5723) | USB-A and USB-C built in, no wiring. Build with `-DBOARD=feather`. Untested. |
| **Waveshare RP2040-Zero** + USB-A screw-terminal socket | Wired by hand, fits the printed case. Default build. |
| Raspberry Pi Pico + USB-A socket | Same wiring (VBUS for 5V). LED on = controller found, slow blink = waiting. `-DBOARD=pico`. Untested. |
| Raspberry Pi Pico W + USB-A socket | Same wiring, no status light. `-DBOARD=picow`. Untested. |

RP2040-Zero wiring:

| USB-A socket | RP2040-Zero / Pico |
| ------------ | ----------- |
| V+  | 5V (Pico: VBUS) |
| D+  | GP2 |
| D-  | GP3 |
| GND | GND |

<img src="docs/inside.jpg" width="300" alt="RP2040-Zero build inside the case">

**Avoid:** ESP32-C3/S2/S3 boards, Waveshare RP2350-USB-A and lookalikes,
unbranded Feather copies, Arduino Uno/Nano.

## Case

`case/` holds the v8 case (49.5 x 33.9 x 21.5 mm) for the RP2040-Zero as STL and
STEP, plus the FreeCAD script that generates it (`FreeCADCmd mkcase.py`). Print
the lid face down. Trim pins GP9-GP13 to short stubs so the board fits. The
`fit` STLs are the socket end only, for a quick test print.

## Build

Requires the Pico SDK, CMake and Ninja.

```
cmake -S src -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBOARD=zero   # or feather
cmake --build build
```

Hold BOOT, plug the board in and copy `build/taitoball.uf2` to the RPI-RP2 drive.
Later updates: `python tools/ctl.py boot`, then copy again.

## Controls

### Button mapping

| Taito controller | MiSTer sees | PC sees |
| ---------------- | ----------- | ------- |
| Trackball | Mouse | Mouse 1 |
| Spinner | Spinner (gamepad dial) | Mouse 2, X axis (and gamepad dial) |
| A / B | Button 1 / 2 | Button 1 / 2 |
| Credit | Select | Button 11 |
| Start | Start | Button 12 |
| Home (tap) | Mode | Button 13 |

### Speed adjustment

Hold **Home** and press:

| Button | Action | Range | Default |
| ------ | ------ | ----- | ------- |
| A | Ball faster | x1, 2, 3, 4, 5, 6, 8, 10, 12, 14, 16, 20, 24, 32 | x8 |
| B | Ball slower | | |
| Credit | Spinner faster | 25, 50, 75, 100, 150, 200, 300, 400, 600 % | 100 % |
| Start | Spinner slower | | |

Settings are saved 2 seconds after the last change and kept when unplugged.
Buttons pressed with Home are not passed to the game.

### D-pad mode

Hold **Home** and roll the ball: each short roll sends one d-pad press in that
direction. Useful for MiSTer menus and core OSDs.

### Status LED

| Colour | Meaning |
| ------ | ------- |
| Green | Controller connected |
| Blue | Waiting for the controller |
| Grey flash | Setting changed |
| Red flash | Already at the lowest or highest step |

## MiSTer tips

- **Centipede:** core trackball speed 400%, adapter ball speed at maximum.
- **Syvalion on a 15 kHz CRT:** add to `MiSTer.ini` and set Aspect Ratio to Full Screen:

```
[syvalion]
vga_scaler=1
video_mode=640,16,64,48,240,4,3,16,12096
```

## Tools

`tools/ctl.py` reads and changes settings from a PC over USB (`pip install hidapi`):

```
python tools/ctl.py              # show version, connection and settings
python tools/ctl.py ball N       # ball speed: 1 2 3 4 5 6 8 10 12 14 16 20 24 32
python tools/ctl.py spin N       # spinner speed in %: 25 50 75 100 150 200 300 400 600
python tools/ctl.py watch S      # show live input for S seconds
python tools/ctl.py boot         # restart into flash mode for an update
```

Troubleshooting:

```
python tools/ctl.py diag [S]     # USB link statistics over S seconds (default 3)
python tools/ctl.py wire N       # host pins until restart: 0-3 = 2/4/8/12 mA, +4 = fast edges, +8 = 240 MHz (default 15; the controller needs 240 MHz)
```

`wiretest/` is a test firmware for new builds: it checks the D+/D- wiring and
prints what a USB keyboard or mouse sends. `test/test_logic.c` tests the input
logic on a PC.

## Credits

Built on [Pico-PIO-USB](https://github.com/sekigon-gonnoc/Pico-PIO-USB) (MIT,
modified, in `lib/`), [TinyUSB](https://github.com/hathach/tinyusb) and the
Raspberry Pi Pico SDK.

## Licence

Non-commercial use only.

- Firmware, tools and scripts: [PolyForm Noncommercial 1.0.0](LICENSE.md)
- Case designs (`case/`) and photos (`docs/`): [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)
- `lib/Pico-PIO-USB`: MIT, see its own licence file

Required Notice: Copyright (c) 2026 jadflat (https://github.com/jadflat/TaitoBall)
