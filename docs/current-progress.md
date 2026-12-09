# Current project status

The Auto-Detect app package uses the App Lab Edge Impulse Object Detection brick.

- app.yaml requests the WebUI and Object Detection bricks; the Edge Impulse model is selected through App Lab.
- settings.json selects app_brick_object_detection and leaves camera_device blank for automatic V4L2 camera discovery.
- The bundled `.eim` artifact and edge-impulse-linux dependency are not included.
- The separate Auto-Detect app is the deployment target. Its Edge Impulse model is selected through App Lab.
- The December 9 board check reported the app running with camera, model, and hardware ready.
- The original Light Up the Tree app remains a separate app and is not modified.
- A complete physical sequence for all four gestures and model accuracy on held-out images remain to be verified.

Board addresses, device serials, Wi-Fi/VPN details, and Edge Impulse account data are installation-specific and are intentionally not recorded here.
