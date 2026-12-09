# Light Up the Tree — design

Build requested 2026-11-28 for the 9 December GMS Christmas workshop. The current package uses the UNO Q device app snapshot captured 2026-12-08.

## Experience

One person holds a static hand pose inside the camera's square preview:

| Training label | Gesture | Pixels | Matrix |
|---|---|---|---|
| open_palm | Open palm | Alternating red and green chase | Gently pulsing blue bow |
| peace | Two-finger peace sign | Blue and white snow sparkle | Twinkling blue bow |
| thumbs_up | Thumbs up | Moving rainbow | Traveling shimmer on blue bow |
| fist | Closed fist | Smooth red pulse | OH OH OHHH!! scrolling |
| background | No hand / other poses | Dim warm idle after the sequence | Bow |

The fifth class is a rejection/re-arm class, not a fifth gesture. All matrix frames rotate 180 degrees. The fixed-blue matrix uses its three-bit grayscale API; lit bow pixels remain at least level 2 so the ribbon stays recognizable throughout each theme's animation. Idle uses a steady level-4 bow; scrolling text uses level 7.

## Architecture

Arduino App Lab hosts the WebUI and Python runtime. Python captures the verified USB camera through OpenCV, or accepts JPEG frames from a user-selected computer camera in the dashboard. Browser frames remain in memory unless the user explicitly captures photos. The preview is mirrored for a selfie-style view; capture and inference retain the original square camera frame.

The inference source is the Edge Impulse model configured in the Arduino App Lab Object Detection brick. The brick returns detection boxes to the Python gesture mapper; this app does not bundle an `.eim` artifact or run the Edge Impulse Linux SDK directly. No accelerator claim is made.

The MCU sketch uses Arduino_RouterBridge, Arduino_LED_Matrix, and Modulino. Python sends a pattern number and heartbeat. The MCU independently animates at 25 fps and returns to idle if heartbeats stop for 3 seconds. Animations do not block RPC. Lighting remains at a conservative 25% default brightness. Inference pauses for one full effect cycle, then waits for a confident background result before accepting another pose.

A WebUI dashboard offers manual light tests, labeled image capture, dataset download, model status, and a deliberate live-inference switch. A missing model never becomes simulated inference. Manual tests are clearly labeled.

## Data and reliability

Capture distinct training and test sessions; do not randomly split neighboring frames from one burst across both sets. Store session and label metadata. Upload only explicitly captured images to the user's own Edge Impulse project. The uploader prompts for a key without logging or saving it. No account keys belong in source or browser assets.

The checked-in settings require confidence >= 0.60, a lead >= 0.15 over the next class, and a hold of 0.35 seconds. A missed ambiguous frame reduces candidate progress; a run of misses clears the candidate. Background and stale input return to idle after a sequence. Camera loss, model failure, and bridge errors are visible.

## Verification boundary

Local tests verify filtering, data split integrity, invalid input, image color order, rotation, animation timing, runtime expiry, and HTTP contracts. They do not verify hardware or gesture accuracy. Actual validation requires compiling the sketch on the UNO Q, testing every light effect, and evaluating all four gestures with held-out photos and venue-like lighting.

Board hostnames, IP addresses, device serials, and network policies belong to each installation. Configure them locally and keep them out of published project files.
