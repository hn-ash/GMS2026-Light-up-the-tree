# Edge Impulse model and training

## Model selected in App Lab

Inference uses the Arduino App Lab Object Detection brick. Select the Edge Impulse model for that brick in App Lab; this project does not bundle an `.eim` executable or run the Edge Impulse Linux SDK directly.

The Edge Impulse project associated with the original gesture model is [project 1178539](https://studio.edgeimpulse.com/studio/1178539/impulse/1/deployment). The model selected for the App Lab brick determines which model the app runs.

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

## Update the model

1. Train and evaluate the model in Edge Impulse Studio.
2. Make the updated model available to App Lab's Object Detection brick.
3. Select the intended Edge Impulse model for the brick in App Lab.
4. Restart or reload the app with Arduino App CLI so the selected brick model is loaded.
5. Check `/api/status` and prediction scores, then try each physical gesture.

Do not commit API keys or captured images. tools/upload_dataset.py asks for a key interactively when explicitly used.
