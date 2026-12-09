# GMS2026 Light Up the Tree — implementation and validation record

## Included in this package

- The Python app, dashboard, and settings use the App Lab Edge Impulse Object Detection brick.
- settings.json sets model_source to app_brick_object_detection and leaves camera_device blank so the app automatically discovers a working V4L2 camera on each board.
- app.yaml requests the WebUI and Object Detection bricks; select the Edge Impulse model through App Lab.
- sketch/ contains the firmware, matrix renderer, and pinned Arduino Zephyr/library profile.
- Inference is provided by the App Lab Object Detection brick; no bundled `.eim` artifact or Edge Impulse Linux SDK dependency is used.

## Work recorded in the source project

The app implements the gesture score filter, capture/session storage, model worker isolation, MCU heartbeat/watchdog, dashboard API, manual effects, and model status reporting. Local unit tests cover control, data, inference validation, camera handling, routes, and firmware frame generation. See the test files and docs/design.md.

## Hardware checks recorded previously

The project validation record in validation.json documents prior hardware observations. A ready model or camera does not establish the accuracy of the selected model on new users, cameras, or lighting.

## Remaining verification

- Review live model scores and neutral/re-arm behavior on the current board.
- Test open palm, peace sign, thumbs up, and fist on the physical LEDs.
- Evaluate with separate held-out images, and retrain if the gesture classes are confused.
- Recheck camera path, board runtime, and Arduino library installation after hardware changes.
