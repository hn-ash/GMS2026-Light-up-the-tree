#include <cassert>
#include <cstdint>
#include <iostream>
#include "../sketch/ChristmasRenderer.h"

int main() {
    using namespace Christmas;
    uint8_t raw[8][13] = {};
    uint8_t turned[8][13] = {};
    raw[0][1] = 1;
    rotate(raw, turned, true);
    assert(turned[7][11] == 1);
    assert(turned[0][1] == 0);
    rotate(raw, turned, false);
    assert(turned[0][1] == 1);
    raw[0][1] = 3;
    raw[2][4] = 7;
    rotate(raw, turned, true);
    assert(turned[7][11] == 3 && turned[5][8] == 7);
    rotate(turned, raw, true);
    assert(raw[0][1] == 3 && raw[2][4] == 7);
    uint8_t f[8][13] = {};
    matrixFrame(0, 0, f);
    int count = 0;
    for (auto &row : f) for (auto v : row) count += (v > 0);
    assert(count > 12);
    Frame idle = {}, initial = {}, later = {};
    matrixFrame(0, 0, idle);
    matrixFrame(0, 4800, later);
    assert(memcmp(idle, later, sizeof(Frame)) == 0);
    for (int theme=1; theme<=3; ++theme) {
        matrixFrame(theme, 0, initial);
        matrixFrame(theme, 360, later);
        assert(memcmp(initial, later, sizeof(Frame)) != 0);
        for (uint32_t time=0; time<6000; time+=40) {
            matrixFrame(theme, time, f);
            // The full bow remains visible and all background pixels stay off.
            for (int y=0; y<8; ++y) for (int x=0; x<13; ++x) {
                assert(f[y][x] <= 7);
                assert(idle[y][x] ? f[y][x] >= 2 : f[y][x] == 0);
            }
        }
        matrixFrame(theme, UINT32_MAX, f);
        for (auto &row : f) for (auto v : row) assert(v <= 7);
    }
    matrixFrame(1, 0, initial);
    matrixFrame(1, 1200, later);
    for (int y=0; y<8; ++y) for (int x=0; x<13; ++x)
        if (idle[y][x]) assert(initial[y][x] == 2 && later[y][x] == 7);
    matrixFrame(1, 2400, f);
    assert(memcmp(initial, f, sizeof(Frame)) == 0);
    // Snow and party animations must not collapse to the same brightness pattern.
    matrixFrame(2, 360, initial);
    matrixFrame(3, 360, later);
    assert(memcmp(initial, later, sizeof(Frame)) != 0);
    matrixFrame(4, 0, f);
    for (auto &row : f) for (auto v : row) assert(v == 0);
    matrixFrame(4, 13*100, f);
    // First O has now scrolled fully into view at x=0, vertically centered.
    assert(f[1][1] == 7 && f[2][0] == 7 && f[3][1] == 0);
    rotate(f, turned, true);
    assert(turned[6][11] == 7 && turned[5][12] == 7 && turned[4][11] == 0);
    for (uint32_t time=0; time<7000; time+=100) {
        matrixFrame(4, time, f);
        for (auto &row : f) for (auto v : row) assert(v == 0 || v == 7);
    }
    RGB leds[8];
    pixels(1, 0, leds);
    assert(leds[0].r == 255 && leds[0].g == 0);
    assert(leds[1].r == 0 && leds[1].g == 255);
    pixels(1, 400, leds);
    assert(leds[0].g == 255);
    pixels(4, 0, leds);
    assert(leds[0].r == 35 && leds[0].g == 0);
    assert(expired(100, 3101));
    assert(!expired(100, 3000));
    // millis() rollover: 48 ms elapsed.
    assert(!expired(UINT32_MAX-15, 32));
    std::cout << "Firmware behavior checks passed\n";
}
