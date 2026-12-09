# Current project status

This project snapshot was copied from the UNO Q application directory on 2026-12-08.

- The app manifest requests the Arduino App Lab WebUI brick.
- The default inference source is the bundled Linux AArch64 model at data/model/gestures.eim.
- camera_device is blank in the public package to enable automatic V4L2 camera discovery. The package capture did not have a USB webcam connected; the later SSH check found its video-index0 capture node and read three V4L2 frames. App-level auto-detection has not yet been deployed and tested on the board.
- The model artifact was present on the board, executable, and matched the bundled model SHA-256 recorded in validation.json.
- The public package leaves out the App Lab runtime cache and captured photo dataset.
- Prior board checks covered app startup and a background prediction. A complete physical sequence for all four gestures and model accuracy on held-out images remain to be verified.

Board addresses, device serials, Wi-Fi/VPN details, and Edge Impulse account data are installation-specific and are intentionally not recorded here.
