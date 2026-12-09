# Edge Impulse model and training

## Model included with the project

This project runs data/model/gestures.eim by default through the Edge Impulse Linux SDK. The model is a Linux AArch64 executable included in the public repository; the app does not need an Edge Impulse login or a model selected in the App Lab Object Detection brick to start.

The Edge Impulse project associated with this model is [project 1178539](https://studio.edgeimpulse.com/studio/1178539/impulse/1/deployment). Use it as an optional source for training and exporting a replacement. The committed model is a specific exported artifact; selecting a newer Studio model does not update the file automatically.

## Gesture labels

The app accepts the canonical labels and maps the themed labels below to the same effects:

| Edge Impulse label | Pose | Effect |
|---|---|---|
| open_palm or Christmas classic | Open palm | Red and green |
| peace or Let it snow | Peace sign | Blue and white |
| thumbs_up or Holiday party | Thumbs up | Rainbow |
| fist or OH OH OHHH!! | Fist | Red pulse and scrolling text |
| background or unknown | Neutral / no gesture | Rearm state |

Keep the same five semantic classes when exporting an updated model. The inference worker accepts both classification scores and object-detection boxes. If using object detection, annotate each hand with a consistent box and include empty-scene examples; image-classification projects do not use bounding boxes.

## Evaluate training data

The dashboard's Teach your tree tab collects labeled photos into training and testing sessions. Its ZIP contains class labels and split/session metadata, but it does not add object-detection boxes. Keep test sessions separate from training sessions, use varied people, lighting, distance, and backgrounds, and inspect the confusion matrix on held-out examples.

The app's thresholds are configured in settings.json: 0.60 minimum confidence, 0.15 lead over the next class, and a 0.35 second hold. Review live prediction scores before changing thresholds. A detected class may still fail to trigger when the app is waiting for a confident background/neutral result after the preceding light sequence.

## Export and install an update

1. Train and evaluate the model in Edge Impulse Studio.
2. Export a Linux AArch64 deployment compatible with the UNO Q.
3. Replace data/model/gestures.eim with the exported executable.
4. On the board, run chmod +x data/model/gestures.eim.
5. Keep model_source set to eim in settings.json and restart the app with Arduino App CLI.
6. Verify /api/status, prediction scores, and each physical gesture before using the updated model.

Do not commit API keys or captured images. tools/upload_dataset.py asks for a key interactively when explicitly used.
