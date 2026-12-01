// Auren v9.2.0: Dual USB-OTG (921600 bps) + Wi-Fi SoftAP UDP (192.168.4.1:8888) COBS Receiver
// Hardware: ESP32-WROOM-32 + TB6612FNG Dual MOSFET Driver
// Frame: [0xAA, flags (0x01=ESTOP), float32 linear_x (-1..1), float32 angular_z (-2..2)]

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <math.h>
#include <string.h>

// ESP32 -> TB6612FNG Pinout
const int LED_PIN   = 2;   // Onboard status LED
const int STBY_PIN  = 13;  // Hardware H-Bridge Standby (LOW = instant motor disconnect)
const int L_PWM_PIN = 25;  // PWMA
const int L_IN1_PIN = 26;  // AIN1
const int L_IN2_PIN = 27;  // AIN2
const int R_PWM_PIN = 32;  // PWMB
const int R_IN1_PIN = 33;  // BIN1
const int R_IN2_PIN = 14;  // BIN2

// Wireless SoftAP Config (matches DualSpinalLink default 192.168.4.1:8888)
const char* AP_SSID = "Auren-Spinal-AP";
const char* AP_PASS = "auren921600";
const uint16_t UDP_PORT = 8888;

const int MIN_PWM = 35;
const float TRACK_HALF_WIDTH = 0.25f;
const unsigned long DEADMAN_TIMEOUT_MS = 100;

WiFiUDP udp;
uint8_t rxBuf[64];
uint8_t udpBuf[64];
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
    digitalWrite(STBY_PIN, LOW);  // Hardware cutoff on TB6612FNG
    driveChannel(L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, 0.0f);
    driveChannel(R_PWM_PIN, R_IN1_PIN, R_IN2_PIN, 0.0f);
    digitalWrite(LED_PIN, LOW);
    return;
  }

  digitalWrite(STBY_PIN, HIGH);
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

void decodeAndApply(const uint8_t* enc, size_t len) {
  if (len > 0 && enc[len - 1] == 0x00) len--;  // Strip trailing COBS delimiter if present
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
  int pins[] = {LED_PIN, STBY_PIN, L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, R_PWM_PIN, R_IN1_PIN, R_IN2_PIN};
  for (int p : pins) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  Serial.begin(921600);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  udp.begin(UDP_PORT);
}

void loop() {
  // 1. USB-OTG High-Speed UART Input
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

  // 2. Wireless Wi-Fi UDP Input (192.168.4.1:8888)
  int pktLen = udp.parsePacket();
  if (pktLen > 0 && pktLen <= (int)sizeof(udpBuf)) {
    int n = udp.read(udpBuf, sizeof(udpBuf));
    if (n > 0) decodeAndApply(udpBuf, (size_t)n);
  }

  // 3. Hardware 100ms Deadman Interlock
  if (!estopEngaged && (millis() - lastValidPacketMs > DEADMAN_TIMEOUT_MS)) {
    applyActuators(true, 0.0f, 0.0f);
  }
}
