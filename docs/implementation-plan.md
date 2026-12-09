# GMS2026 Light Up the Tree — implementation and validation record

## Included in this package

- The Python app, dashboard, and settings reflect the UNO Q project snapshot captured on 2026-12-08.
- settings.json selects the bundled Linux AArch64 model at data/model/gestures.eim and leaves camera_device blank so the app automatically discovers a working V4L2 camera on each board.
- app.yaml requests the WebUI brick; it does not depend on the Edge Impulse model brick selected in App Lab.
- sketch/ contains the firmware, matrix renderer, and pinned Arduino Zephyr/library profile.
- python/requirements.txt pins edge-impulse-linux==1.2.2. The App Lab runtime provides the Arduino APIs and base Python packages.

## Work recorded in the source project

The app implements the gesture score filter, capture/session storage, model worker isolation, MCU heartbeat/watchdog, dashboard API, manual effects, and model status reporting. Local unit tests cover control, data, inference validation, camera handling, routes, and firmware frame generation. See the test files and docs/design.md.

## Hardware checks recorded previously

The project validation record in validation.json documents a prior UNO Q run with the bundled EIM model and a detected background prediction. That is not a verified four-gesture sequence. It does not establish the accuracy of the model on new users, cameras, or lighting.

## Remaining verification

- Review live model scores and neutral/re-arm behavior on the current board.
- Test open palm, peace sign, thumbs up, and fist on the physical LEDs.
- Evaluate with separate held-out images, and retrain if the gesture classes are confused.
- Recheck camera path, board runtime, and Arduino library installation after hardware changes.
