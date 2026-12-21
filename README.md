# TaitoBall

USB adapter for the Taito Egret II mini Paddle & Trackball controller on MiSTer FPGA.

![TaitoBall with the Taito controller](docs/setup.jpg)

- Trackball as a mouse, spinner as a MiSTer spinner, buttons as a gamepad
- Adjustable ball and spinner speed, saved on the adapter
- Works in any core without remapping

## Hardware

| Board | Notes |
| ----- | ----- |
| **Adafruit Feather RP2040 USB Host** (#5723) | USB-A and USB-C built in, no wiring. Build with `-DBOARD=feather`. Untested. |
| **Waveshare RP2040-Zero** + USB-A screw-terminal socket | Wired by hand, fits the printed case. Default build. |

RP2040-Zero wiring:

| USB-A socket | RP2040-Zero |
| ------------ | ----------- |
| V+  | 5V  |
| D+  | GP2 |
| D-  | GP3 |
| GND | GND |

<img src="docs/inside.jpg" width="300" alt="RP2040-Zero build inside the case">

**Avoid:** ESP32-C3/S2/S3 boards, Waveshare RP2350-USB-A and lookalikes,
unbranded Feather copies, Arduino Uno/Nano.

## Case

`case/` holds the v7 case (49.5 x 33.9 x 21.5 mm) for the RP2040-Zero as STL and
STEP, plus the FreeCAD script that generates it. Trim pins GP9-GP13 to short
stubs so the board fits.

## Build

Requires the Pico SDK, CMake and Ninja.

```
cmake -S src -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBOARD=zero   # or feather
cmake --build build
```

Hold BOOT, plug the board in and copy `build/taitoball.uf2` to the RPI-RP2 drive.
Later updates: `python tools/ctl.py boot`, then copy again.

## Controls

Hold **Home** and press:

| Button | Action |
| ------ | ------ |
| A / B | Ball speed up / down (x1-x32, default x8) |
| Credit / Start | Spinner speed up / down (25-600%, default 100%) |

Tap Home for Mode. Hold Home to use the ball as a d-pad.

LED: green = connected, blue = waiting, grey flash = setting changed, red = limit reached.

## MiSTer tips

- **Centipede:** core trackball speed 400%, adapter ball speed at maximum.
- **Syvalion on a 15 kHz CRT:** add to `MiSTer.ini` and set Aspect Ratio to Full Screen:

```
[syvalion]
vga_scaler=1
video_mode=640,16,64,48,240,4,3,16,12096
```

## Tools

```
python tools/ctl.py              # status
python tools/ctl.py ball N       # ball speed multiplier
python tools/ctl.py spin N       # spinner speed in percent
python tools/ctl.py boot         # enter flash mode
```

## Credits

Built on [Pico-PIO-USB](https://github.com/sekigon-gonnoc/Pico-PIO-USB) (MIT,
modified, in `lib/`), [TinyUSB](https://github.com/hathach/tinyusb) and the
Raspberry Pi Pico SDK.

© jadflat. All rights reserved.
