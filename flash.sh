#!/bin/sh
# Build, put the board in BOOTSEL over USB, load, show status.
# PICO_ENV: optional script that sets PICO_SDK_PATH and the toolchain PATH.
# BOARD: zero (default), feather, pico or picow.
# PICOTOOL: picotool to use (default: picotool on the PATH).
cd "$(dirname "$0")"
[ -n "$PICO_ENV" ] && . "$PICO_ENV"
PICOTOOL=${PICOTOOL:-picotool}
cmake -S src -B build -G Ninja -DCMAKE_BUILD_TYPE=Release -DBOARD=${BOARD:-zero} > cmake.log 2>&1 || { tail cmake.log; exit 1; }
cmake --build build > build.log 2>&1 || { grep -n "error" build.log; exit 1; }
python tools/ctl.py boot; sleep 3
"$PICOTOOL" load -v -x build/taitoball.uf2 | tail -2
sleep 5; python tools/ctl.py status
