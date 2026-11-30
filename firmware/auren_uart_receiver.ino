// LifeBook Gen-1: Auren v8.0.0 921600 bps COBS UART Receiver (ESP32 / Arduino)
// Supports both v8.0.0 10-byte <BBff (0xAA) Watchdog packets and legacy 19-byte 'AU' packets
// Includes a 100ms hardware deadman timeout if serial packets stop arriving.

#include <Arduino.h>
#include <math.h>
#include <string.h>

const int LED_PIN = 2; // Onboard LED on ESP32 / ESP8266 (use 13 for Arduino Uno)
const unsigned long DEADMAN_TIMEOUT_MS = 100;

uint8_t rxBuf[64];
size_t rxIdx = 0;
unsigned long lastValidPacketMs = 0;
bool estopEngaged = true;

void applyActuators(bool estop, float linear_x, float angular_z) {
  estopEngaged = estop;
  if (estop || (fabs(linear_x) < 0.005f && fabs(angular_z) < 0.005f)) {
    digitalWrite(LED_PIN, LOW);  // Motors zeroed / safe idle
  } else {
    digitalWrite(LED_PIN, HIGH); // Active verified drive command
  }
}

void decodeAndApply(uint8_t* enc, size_t len) {
  if (len < 10) return;
  uint8_t dec[64];
  size_t outIdx = 0, i = 0;

  while (i < len && outIdx < sizeof(dec)) {
    uint8_t code = enc[i++];
    if (code == 0) break;
    for (uint8_t j = 1; j < code && i < len && outIdx < sizeof(dec); j++) {
      dec[outIdx++] = enc[i++];
    }
    if (code < 0xFF && i < len && outIdx < sizeof(dec)) {
      dec[outIdx++] = 0;
    }
  }

  // 1. v8.0.0 50Hz Watchdog Frame: [0xAA, flags, float32 linear, float32 angular]
  if (outIdx >= 10 && dec == 0xAA) {
    bool estop = (dec & 0x01) != 0;
    float lin = 0.0f, ang = 0.0f;
    memcpy(&lin, &dec, sizeof(float));
    memcpy(&ang, &dec, sizeof(float));
    lastValidPacketMs = millis();
    applyActuators(estop, lin, ang);
    return;
  }

  // 2. Legacy v5.x Frame: ['A', 'U', estop, 4x float32]
  if (outIdx >= 19 && dec == 'A' && dec == 'U') {
    bool estop = (dec == 1);
    float m0 = 0.0f;
    memcpy(&m0, &dec, sizeof(float));
    lastValidPacketMs = millis();
    applyActuators(estop, m0, 0.0f);
  }
}

void setup() {
  pinMode(LED_PIN, OUTPUT);
  digitalWrite(LED_PIN, LOW);
  Serial.begin(921600);
}

void loop() {
  while (Serial.available()) {
    uint8_t b = Serial.read();
    if (b == 0x00) {
      decodeAndApply(rxBuf, rxIdx);
      rxIdx = 0;
    } else if (rxIdx < sizeof(rxBuf)) {
      rxBuf[rxIdx++] = b;
    } else {
      rxIdx = 0;
    }
  }

  // Hardware-level deadman cutoff if USB/UART link drops for >100ms
  if (!estopEngaged && (millis() - lastValidPacketMs > DEADMAN_TIMEOUT_MS)) {
    applyActuators(true, 0.0f, 0.0f);
  }
}
