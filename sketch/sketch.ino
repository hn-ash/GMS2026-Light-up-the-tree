#include <Arduino_RouterBridge.h>
#include <Arduino_LED_Matrix.h>
#include <Modulino.h>
#include <atomic>
#include "ChristmasRenderer.h"

Arduino_LED_Matrix matrix;
ModulinoPixels lights;
std::atomic<int> desiredPattern{0};
std::atomic<uint32_t> lastHeartbeat{0};
std::atomic<bool> pixelsReady{false};
std::atomic<int> pixelsProbe{-1};
constexpr bool ROTATE_MATRIX_180 = true;
constexpr uint8_t PIXEL_BRIGHTNESS_PERCENT = 25;

// Return value verifies that the MCU received the command and found Pixels.
int tree_set_pattern(int pattern) {
  if (pattern < 0 || pattern > 4) return -1;
  desiredPattern.store(pattern);
  lastHeartbeat.store(millis());
  return pixelsReady.load() ? 1 : -2;
}

// Read-only diagnostics for the standard Pixels address on the Qwiic bus.
void probe_pixels() {
  Wire1.beginTransmission(0x36);
  int writeCode=Wire1.endTransmission();
  int bytes=Wire1.requestFrom(uint8_t(0x36), size_t(1));
  int first=Wire1.available() ? Wire1.read() : 0;
  while (Wire1.available()) Wire1.read();
  pixelsProbe.store(writeCode | (bytes<<8) | (first<<16));
}

int tree_pixels_probe() { return pixelsProbe.load(); }

void setup() {
  matrix.begin();
  matrix.clear();
  matrix.setGrayscaleBits(Christmas::MATRIX_GRAYSCALE_BITS);
  Modulino.begin(); // UNO Q's Qwiic connector uses Wire1 in the official library.
  pixelsReady.store(lights.begin());
  probe_pixels();
  Bridge.begin();
  Bridge.provide("tree_set_pattern", tree_set_pattern);
  Bridge.provide("tree_pixels_probe", tree_pixels_probe);
}

void loop() {
  static uint32_t lastRender=0, lastProbe=0, effectStart=0;
  static int current=-1;
  uint32_t now=millis();
  if (!pixelsReady.load() && uint32_t(now-lastProbe)>=3000) {
    lastProbe=now;
    pixelsReady.store(lights.begin());
    probe_pixels();
  }
  int next = Christmas::expired(lastHeartbeat.load(), now) ? 0 : desiredPattern.load();
  if (next != current) { current=next; effectStart=now; }
  if (uint32_t(now-lastRender)>=40) {
    lastRender=now;
    uint32_t elapsed=now-effectStart;
    Christmas::Frame logical={}, physical={};
    Christmas::matrixFrame(current, elapsed, logical);
    Christmas::rotate(logical, physical, ROTATE_MATRIX_180);
    matrix.draw(&physical[0][0]);
    if (pixelsReady.load()) {
      Christmas::RGB colors[8];
      Christmas::pixels(current, elapsed, colors);
      for (int i=0; i<8; ++i)
        lights.set(i, colors[i].r, colors[i].g, colors[i].b, PIXEL_BRIGHTNESS_PERCENT);
      lights.show();
    }
  }
  delay(1);
}
