// Auren v9.1.0: 921600 bps COBS UART Differential-Drive Motor Controller (ESP32 / Arduino)
// Frame: [0xAA, flags (0x01=ESTOP), float32 linear_x (-1..1), float32 angular_z (-2..2)]

#include <Arduino.h>
#include <math.h>
#include <string.h>

const int LED_PIN   = 2;
const int L_PWM_PIN = 25;
const int L_IN1_PIN = 26;
const int L_IN2_PIN = 27;
const int R_PWM_PIN = 32;
const int R_IN1_PIN = 33;
const int R_IN2_PIN = 14;

const int MIN_PWM = 35;
const float TRACK_HALF_WIDTH = 0.25f;
const unsigned long DEADMAN_TIMEOUT_MS = 100;

uint8_t rxBuf[64];
size_t rxIdx = 0;
unsigned long lastValidPacketMs = 0;
bool estopEngaged = true;

void driveChannel(int pwmPin, int in1Pin, int in2Pin, float normCmd) {
  float mag = fabs(normCmd);
  if (mag < 0.01f) {
    digitalWrite(in1Pin, LOW);
    digitalWrite(in2Pin, LOW);
    analogWrite(pwmPin, 0);
    return;
  }
  digitalWrite(in1Pin, normCmd > 0.0f ? HIGH : LOW);
  digitalWrite(in2Pin, normCmd > 0.0f ? LOW : HIGH);
  float clamped = mag > 1.0f ? 1.0f : mag;
  analogWrite(pwmPin, MIN_PWM + (int)(clamped * (255 - MIN_PWM)));
}

void applyActuators(bool estop, float linear_x, float angular_z) {
  estopEngaged = estop;
  if (estop || (fabs(linear_x) < 0.005f && fabs(angular_z) < 0.005f)) {
    driveChannel(L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, 0.0f);
    driveChannel(R_PWM_PIN, R_IN1_PIN, R_IN2_PIN, 0.0f);
    digitalWrite(LED_PIN, LOW);
    return;
  }
  float leftCmd  = linear_x - (angular_z * TRACK_HALF_WIDTH);
  float rightCmd = linear_x + (angular_z * TRACK_HALF_WIDTH);
  float maxMag = fmax(fabs(leftCmd), fabs(rightCmd));
  if (maxMag > 1.0f) {
    leftCmd  /= maxMag;
    rightCmd /= maxMag;
  }
  driveChannel(L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, leftCmd);
  driveChannel(R_PWM_PIN, R_IN1_PIN, R_IN2_PIN, rightCmd);
  digitalWrite(LED_PIN, HIGH);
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
  if (outIdx >= 10 && dec[0] == 0xAA) {
    bool estop = (dec[1] & 0x01) != 0;
    float lin = 0.0f, ang = 0.0f;
    memcpy(&lin, &dec[2], sizeof(float));
    memcpy(&ang, &dec[6], sizeof(float));
    lastValidPacketMs = millis();
    applyActuators(estop, lin, ang);
  }
}

void setup() {
  int pins[] = {LED_PIN, L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, R_PWM_PIN, R_IN1_PIN, R_IN2_PIN};
  for (int p : pins) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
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
  if (!estopEngaged && (millis() - lastValidPacketMs > DEADMAN_TIMEOUT_MS)) {
    applyActuators(true, 0.0f, 0.0f);
  }
}
