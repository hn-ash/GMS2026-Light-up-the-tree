# Arduino UNO Q setup

## Hardware and prerequisites

Use an Arduino UNO Q running Arduino App Lab, Modulino Pixels on Qwiic, and a USB webcam attached to the board. A powered hub can provide USB ports and power for the camera. The app manifest requests the WebUI brick. The sketch manifest pins Arduino Zephyr 0.90.0 and its Arduino libraries; python/requirements.txt pins edge-impulse-linux 1.2.2.

The bundled data/model/gestures.eim is the default inference model. It is a Linux AArch64 executable and is marked executable in Git. After extracting a ZIP on the board, run chmod +x data/model/gestures.eim to restore that permission.

## 1. Connect and inspect the board

Join the computer and UNO Q to the same network, or use the existing USB/ADB setup. Discover the board hostname or current IP; do not assume a fixed address. On the board, run:

    ./tools/discover.sh

This script only reads board, CLI, camera, disk, and memory information. It does not install, flash, or stop applications.

## 2. Verify the camera

The camera_device setting is blank by default to enable automatic discovery. The app checks stable /dev/v4l/by-id paths first, then /dev/video nodes, and keeps the first device that opens and returns a valid frame. This skips codec and metadata nodes, including UNO Q video codec devices. If no camera is found, discovery retries every two seconds. Set camera_device to a verified path only when you want to select one camera explicitly.

For laptop camera mode, set camera_device to browser, forward board TCP port 7000 to localhost:8767 with ADB, and open http://localhost:8767 in Chrome or Edge. Choose Use this laptop's camera, grant permission, and keep the tab open while recognizing gestures. Only explicit Capture actions save images.

## 3. Clone, configure, and start

On the UNO Q:

    mkdir -p "$HOME/ArduinoApps"
    cd "$HOME/ArduinoApps"
    git clone https://github.com/hn-ash/GMS2026-Light-up-the-tree.git
    cd GMS2026-Light-up-the-tree
    chmod +x data/model/gestures.eim
    arduino-app-cli app start "$HOME/ArduinoApps/GMS2026-Light-up-the-tree"

Use Arduino App Lab to import the repository ZIP if you prefer its graphical workflow. The app uses the WebUI brick and the model stored in this repository; it does not need an Edge Impulse model selected in App Lab. First launch may need network access to resolve or install pinned Arduino and Python dependencies.

Open http://<board-hostname>.local:7000 from a computer on the same local network. If mDNS is blocked, use the board's current IP address.

Starting the app compiles and uploads the sketch. Save the path of any existing app first; only one app should own the camera and tree RPC at a time.

## 4. Test before gesture recognition

1. Confirm the camera, model, and hardware status chips report ready.
2. Press each manual light button. The firmware animates the tree LEDs and the UNO Q matrix.
3. Select Start gesture recognition and check the displayed live prediction scores.
4. Hold a pose in the square camera frame. Lower your hand to a confident background/neutral view between gestures; the app waits for this reading before re-arming.
5. Observe that the physical Modulino Pixels and matrix match the selected effect.

The model uses 0.60 minimum confidence, a 0.15 score lead, and a 0.35 second hold. Do not reduce these limits until live scores have been inspected.

## Dependency map

- app.yaml requests arduino:web_ui. Arduino App Lab provides the app, bridge, and WebUI runtime modules used by python/main.py.
- python/requirements.txt pins edge-impulse-linux==1.2.2.
- sketch/sketch.yaml pins the Arduino Zephyr platform and Arduino libraries, including Arduino_Modulino and Arduino_RouterBridge.
- data/model/gestures.eim is the offline Linux AArch64 model used by default.
- Python runtime packages including OpenCV, NumPy, FastAPI, Pydantic, and Pillow are supplied by the App Lab runtime; a plain desktop Python install is not a substitute for that hardware runtime.

## Troubleshooting

| Symptom | Check |
|---|---|
| Camera unavailable | Check that lsusb and v4l2-ctl --list-devices show the webcam. The app retries discovery; if multiple cameras are connected, set camera_device to the desired verified path. |
| Model missing or timeout | Confirm data/model/gestures.eim exists, is executable, and targets Linux AArch64. Inspect the app log. |
| Model runs but gestures are not accepted | Inspect live scores, framing, labels, confidence lead, hold time, and neutral/re-arm state. |
| Pixels not detected | Check the Qwiic connection and board power; the sketch reports hardware readiness. |
| Matrix orientation is wrong | The sketch rotates its rendered frames 180 degrees for the documented mounting direction. |
| App CLI fails to compile | Compare its installed board core with sketch/sketch.yaml and inspect the compiler log. |

## Physical validation boundary

Local tests verify software behavior only. Recheck the camera, Qwiic hardware, model confidence, and all four gestures on the actual board after changing the model, webcam, board runtime, or wiring. The latest recorded full physical gesture sequence is not confirmed.
