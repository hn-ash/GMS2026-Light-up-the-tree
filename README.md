# GMS2026 - Light up the tree

A gesture-controlled holiday lighting project for Arduino UNO Q, a USB webcam, and Modulino Pixels. The dashboard lets you test the lights, capture labeled photos, and run gesture recognition.

The project uses the Edge Impulse model selected for the Arduino App Lab Object Detection brick. Select the model in App Lab before running gesture recognition. There is no bundled `.eim` model or Linux inference SDK in this app. The firmware source and dependency manifests are included too.

## Hardware and software

- Arduino UNO Q running the Arduino App Lab runtime and Arduino App CLI.
- Modulino Pixels connected to the UNO Q Qwiic connector.
- USB webcam connected to the UNO Q, directly or through the powered USB-C hub.
- The browser dashboard and board must be reachable on the same local network.
- Select and authorize an Edge Impulse model for the App Lab Object Detection brick before starting gesture recognition. Internet access may be needed when App Lab resolves brick dependencies.

Leave camera_device blank for automatic discovery. The app checks stable /dev/v4l/by-id paths first, then /dev/video nodes, and selects the first device that opens and returns a valid frame. Codec and metadata nodes are skipped, and discovery retries while no usable camera is available. Set an explicit path to choose a particular camera.

## Download and run on UNO Q

Run these commands in an SSH session on the UNO Q. The repository is public, so cloning does not require a GitHub token.

    mkdir -p "$HOME/ArduinoApps"
    cd "$HOME/ArduinoApps"
    git clone https://github.com/hn-ash/GMS2026-Light-up-the-tree.git "$HOME/ArduinoApps/light-up-the-tree-auto-detect"
    cd "$HOME/ArduinoApps/light-up-the-tree-auto-detect"


Connect the webcam; automatic mode needs no camera path edit. If the camera is not found, run ./tools/discover.sh for diagnostics, then start the app:

    arduino-app-cli app start "$HOME/ArduinoApps/light-up-the-tree-auto-detect"

The app CLI builds and uploads the included UNO Q sketch, resolves the declared dependencies, and starts the Python app. Starting it can replace the sketch currently running on the board. Open the dashboard at http://<board-hostname>.local:7000 or use the board's current IP address.

For a webcam attached directly to the board, leave camera_device blank or set a verified path to choose one explicitly. To use a webcam attached to a laptop instead, set camera_device to browser, forward board port 7000 to local port 8767 with ADB, open http://localhost:8767 in Chrome or Edge, and select Use this laptop's camera. Keep that tab open while using the camera.

## Included dependencies

| Project file | Purpose |
|---|---|
| app.yaml | Requests the WebUI and Edge Impulse Object Detection bricks. |
| python/requirements.txt | Documents Python packages supplied by the App Lab runtime; model inference is provided by the Object Detection brick. |
| sketch/sketch.yaml | Pins Arduino Zephyr 0.90.0, Modulino 0.10.0, and the Arduino libraries used by the UNO Q sketch. |
| python/, assets/, sketch/ | App runtime, dashboard, and firmware source. |

The App Lab runtime supplies the Arduino App and Bridge APIs, WebUI, OpenCV, NumPy, FastAPI, and related runtime packages. The dashboard uses local JavaScript and CSS with no CDN dependency. No training photos or API keys are included. Captured photos are written only after the user presses Capture and are ignored by Git.

## Gestures and model behavior

The four supported poses map to four light effects: open palm, peace sign, thumbs up, and fist. Background is the neutral/re-arm class. Current settings use 0.60 minimum confidence, a 0.15 lead over the next class, and a 0.35 second hold. The app pauses gesture input during a light sequence and waits for a confident background result before accepting another gesture.

The model is selected in the App Lab brick rather than bundled in the repository. Recognition accuracy depends on lighting, camera framing, and training examples. The previous hardware record did not verify a full physical sequence of all four gestures; use dashboard scores and a separate test set to evaluate a deployment.

## Train or update the model

See docs/edge-impulse-training.md. The Edge Impulse project is selected through the App Lab brick. Keep the class labels compatible when updating the model. Do not commit API keys or captured datasets.

## Repository contents

- assets/: dashboard HTML, CSS, and JavaScript.
- docs/: setup, design, training, and validation records.
- python/: camera, model inference, dataset, control, and API code.
- sketch/: UNO Q firmware and pinned Arduino library profile.
- tests/: Python and C++ behavior checks.
- tools/: read-only board discovery, local preview, and explicit dataset upload utility.

For local checks, use a Python environment with packages provided by Arduino App Lab:

    python -m unittest discover -s tests -v
    c++ -std=c++17 -Wall -Wextra -Werror tests/test_firmware.cpp -o test-firmware
    ./test-firmware
