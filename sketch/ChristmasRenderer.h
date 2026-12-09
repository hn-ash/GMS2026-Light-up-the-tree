#pragma once
#include <stdint.h>
#include <string.h>

namespace Christmas {
struct RGB { uint8_t r, g, b; };
using Frame = uint8_t[8][13];
constexpr uint8_t MATRIX_GRAYSCALE_BITS = 3;
constexpr uint8_t MATRIX_MAX = 7;

inline bool expired(uint32_t last, uint32_t now) {
  return uint32_t(now-last) > 3000;
}

inline void rotate(const Frame &src, Frame &dst, bool upsideDown) {
  for (int y=0; y<8; ++y) for (int x=0; x<13; ++x)
    dst[upsideDown ? 7-y : y][upsideDown ? 12-x : x] = src[y][x];
}

inline RGB wheel(uint8_t p) {
  if (p < 85) return {uint8_t(255-p*3), uint8_t(p*3), 0};
  if (p < 170) { p-=85; return {0, uint8_t(255-p*3), uint8_t(p*3)}; }
  p-=170; return {uint8_t(p*3), 0, uint8_t(255-p*3)};
}

inline void pixels(int pattern, uint32_t elapsed, RGB out[8]) {
  for (int i=0; i<8; ++i) {
    switch (pattern) {
      case 1:
        out[i] = ((i + elapsed/400) % 2) ? RGB{0,255,0} : RGB{255,0,0};
        break;
      case 2: {
        uint32_t tick = elapsed/120;
        uint32_t noise = (tick+1)*2654435761u + uint32_t(i)*2246822519u;
        noise ^= noise >> 16;
        out[i] = (noise%7 < 2) ? RGB{255,255,255} : RGB{0,12,55};
        break;
      }
      case 3: out[i] = wheel(uint8_t(i*32+elapsed/12)); break;
      case 4: {
        uint32_t phase = elapsed%2000;
        uint32_t level = phase < 1000 ? phase : 2000-phase;
        out[i] = {uint8_t(35+220*level/1000),0,0};
        break;
      }
      default: out[i] = {16,6,1}; break;
    }
  }
}

inline uint8_t glyphRow(char c, int y) {
  // Three-column, five-row font. Only the requested phrase's characters.
  static const uint8_t O[5] = {2,5,5,5,2};
  static const uint8_t H[5] = {5,5,7,5,5};
  static const uint8_t EX[5] = {2,2,2,0,2};
  if (c=='O') return O[y];
  if (c=='H') return H[y];
  if (c=='!') return EX[y];
  return 0;
}

inline uint8_t bowBrightness(int pattern, uint32_t elapsed, int x, int y) {
  switch (pattern) {
    case 1: {
      // Gentle 2.4-second pulse; the bow never disappears.
      uint32_t phase = elapsed%2400;
      uint32_t rise = phase < 1200 ? phase : 2400-phase;
      return uint8_t(2 + 5*rise/1200);
    }
    case 2: {
      // Staggered glints fade in/out on individual ribbon pixels.
      uint32_t seed = uint32_t(y*13+x+1)*2654435761u;
      seed ^= seed >> 16;
      uint32_t phase = (elapsed%1800 + seed%1800)%1800;
      uint32_t glint = phase < 300 ? phase : (phase < 600 ? 600-phase : 0);
      return uint8_t(2 + 5*glint/300);
    }
    case 3: {
      // A bright shimmer travels across the bow with the rainbow effect.
      int head = int((elapsed/120)%13);
      int distance = (x+13-head)%13;
      return distance == 0 ? MATRIX_MAX : (distance == 1 ? 4 : 2);
    }
    default: return 4;
  }
}

inline void matrixFrame(int pattern, uint32_t elapsed, Frame &out) {
  memset(out, 0, sizeof(Frame));
  if (pattern == 4) {
    static const char message[] = "OH OH OHHH!!";
    constexpr int width = (sizeof(message)-1)*4;
    int offset = int((elapsed/100) % (width+26));
    for (int n=0; message[n]; ++n) for (int y=0; y<5; ++y)
      for (int c=0; c<3; ++c) {
        int x = 13+n*4+c-offset;
        if (x>=0 && x<13 && (glyphRow(message[n],y) & (1<<(2-c)))) out[y+1][x]=MATRIX_MAX;
      }
    return;
  }
  static const char bow[8][14] = {
    "0000000000000", "0111000001110", "0101100011010", "0100111110010",
    "0111111111110", "0000011100000", "0000110110000", "0001100011000"
  };
  for (int y=0; y<8; ++y) for (int x=0; x<13; ++x)
    if (bow[y][x]=='1') out[y][x]=bowBrightness(pattern, elapsed, x, y);
}
}
