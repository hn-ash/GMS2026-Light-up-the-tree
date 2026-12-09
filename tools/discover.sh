#!/bin/sh
# Read-only board discovery. Does not install, flash or stop anything.
printf '\nBOARD\n'
uname -a
cat /etc/os-release
if [ -r /proc/device-tree/model ]; then tr '\000' '\n' < /proc/device-tree/model; fi
id
printf '\nTOOLS\n'
for name in arduino-app-cli arduino-cli python3 docker v4l2-ctl; do command -v "$name" || true; done
if command -v arduino-app-cli >/dev/null; then
  arduino-app-cli version
  arduino-app-cli app list
fi
printf '\nCAMERA\n'
ls -l /dev/v4l/by-id/ /dev/v4l/by-path/ 2>/dev/null || true
if command -v v4l2-ctl >/dev/null; then v4l2-ctl --list-devices; fi
printf '\nHOST PYTHON (APP CONTAINERS CAN DIFFER)\n'
python3 --version
printf '\nUSB\n'
if command -v lsusb >/dev/null; then lsusb; fi
printf '\nDISK AND MEMORY\n'
df -h "$HOME"
free -h
