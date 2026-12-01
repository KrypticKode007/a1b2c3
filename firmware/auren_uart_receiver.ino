// Auren v13.0.0: Bidirectional 921600 bps USB-OTG + Wi-Fi SoftAP UDP COBS Controller
// Hardware: ESP32-WROOM-32 + TB6612FNG Driver + Hall/Optical Wheel Encoders
// RX Frame (10B): [0xAA, flags (0x01=ESTOP), float32 linear_x, float32 angular_z]
// TX Frame (12B): [0xAB, flags (0x01=ESTOP), float32 meas_lin_x, float32 meas_ang_z, uint16 uptime_s]

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include <math.h>
#include <string.h>

// TB6612FNG Motor Driver Pins
const int LED_PIN   = 2;
const int STBY_PIN  = 13;
const int L_PWM_PIN = 25;
const int L_IN1_PIN = 26;
const int L_IN2_PIN = 27;
const int R_PWM_PIN = 32;
const int R_IN1_PIN = 33;
const int R_IN2_PIN = 14;

// Wheel Encoder Interrupt Pins (ESP32 input-only GPIOs)
const int L_ENC_PIN = 34;
const int R_ENC_PIN = 35;
const float METERS_PER_TICK = 0.0025f;   // 2.5mm per encoder pulse
const float TRACK_WIDTH_M   = 0.25f;

const char* AP_SSID = "Auren-Spinal-AP";
const char* AP_PASS = "auren921600";
const uint16_t UDP_RX_PORT = 8888;
const uint16_t UDP_TX_PORT = 8889;

const int MIN_PWM = 35;
const unsigned long DEADMAN_TIMEOUT_MS = 100;
const unsigned long ODOM_INTERVAL_MS   = 50; // 20Hz closed-loop odometry

WiFiUDP udp;
uint8_t rxBuf[64];
uint8_t udpBuf[64];
size_t rxIdx = 0;
unsigned long lastValidPacketMs = 0;
unsigned long lastOdomMs = 0;
bool estopEngaged = true;

volatile long leftTicks = 0;
volatile long rightTicks = 0;
int lastLeftDir = 1;
int lastRightDir = 1;

void IRAM_ATTR onLeftTick()  { leftTicks  += lastLeftDir; }
void IRAM_ATTR onRightTick() { rightTicks += lastRightDir; }

size_t cobsEncode(const uint8_t* input, size_t len, uint8_t* output) {
  size_t readIdx = 0, writeIdx = 1, codeIdx = 0;
  uint8_t code = 1;
  while (readIdx < len) {
    if (input[readIdx] == 0) {
      output[codeIdx] = code;
      code = 1;
      codeIdx = writeIdx++;
      readIdx++;
    } else {
      output[writeIdx++] = input[readIdx++];
      code++;
      if (code == 0xFF) {
        output[codeIdx] = code;
        code = 1;
        codeIdx = writeIdx++;
      }
    }
  }
  output[codeIdx] = code;
  output[writeIdx++] = 0x00;
  return writeIdx;
}

void driveChannel(int pwmPin, int in1Pin, int in2Pin, float normCmd, int* dirOut) {
  float mag = fabs(normCmd);
  if (mag < 0.01f) {
    digitalWrite(in1Pin, LOW);
    digitalWrite(in2Pin, LOW);
    analogWrite(pwmPin, 0);
    return;
  }
  *dirOut = normCmd > 0.0f ? 1 : -1;
  digitalWrite(in1Pin, normCmd > 0.0f ? HIGH : LOW);
  digitalWrite(in2Pin, normCmd > 0.0f ? LOW : HIGH);
  float clamped = mag > 1.0f ? 1.0f : mag;
  analogWrite(pwmPin, MIN_PWM + (int)(clamped * (255 - MIN_PWM)));
}

void applyActuators(bool estop, float linear_x, float angular_z) {
  estopEngaged = estop;
  if (estop || (fabs(linear_x) < 0.005f && fabs(angular_z) < 0.005f)) {
    digitalWrite(STBY_PIN, LOW);
    driveChannel(L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, 0.0f, &lastLeftDir);
    driveChannel(R_PWM_PIN, R_IN1_PIN, R_IN2_PIN, 0.0f, &lastRightDir);
    digitalWrite(LED_PIN, LOW);
    return;
  }

  digitalWrite(STBY_PIN, HIGH);
  float halfTrack = TRACK_WIDTH_M * 0.5f;
  float leftCmd  = linear_x - (angular_z * halfTrack);
  float rightCmd = linear_x + (angular_z * halfTrack);
  float maxMag = fmax(fabs(leftCmd), fabs(rightCmd));
  if (maxMag > 1.0f) {
    leftCmd  /= maxMag;
    rightCmd /= maxMag;
  }

  driveChannel(L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, leftCmd, &lastLeftDir);
  driveChannel(R_PWM_PIN, R_IN1_PIN, R_IN2_PIN, rightCmd, &lastRightDir);
  digitalWrite(LED_PIN, HIGH);
}

void decodeAndApply(const uint8_t* enc, size_t len) {
  if (len > 0 && enc[len - 1] == 0x00) len--;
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

void publishOdometry(float dtSec) {
  noInterrupts();
  long dL = leftTicks;  leftTicks = 0;
  long dR = rightTicks; rightTicks = 0;
  interrupts();

  float vL = (dL * METERS_PER_TICK) / dtSec;
  float vR = (dR * METERS_PER_TICK) / dtSec;
  float measLin = 0.5f * (vL + vR);
  float measAng = (vR - vL) / TRACK_WIDTH_M;
  uint16_t upSec = (uint16_t)((millis() / 1000UL) & 0xFFFF);

  uint8_t raw[12];
  raw[0] = 0xAB;
  raw[1] = estopEngaged ? 0x01 : 0x00;
  memcpy(&raw[2], &measLin, sizeof(float));
  memcpy(&raw[6], &measAng, sizeof(float));
  memcpy(&raw[10], &upSec, sizeof(uint16_t));

  uint8_t enc[16];
  size_t encLen = cobsEncode(raw, sizeof(raw), enc);
  Serial.write(enc, encLen);
  udp.beginPacket(IPAddress(192, 168, 4, 255), UDP_TX_PORT);
  udp.write(enc, encLen);
  udp.endPacket();
}

void setup() {
  int outPins[] = {LED_PIN, STBY_PIN, L_PWM_PIN, L_IN1_PIN, L_IN2_PIN, R_PWM_PIN, R_IN1_PIN, R_IN2_PIN};
  for (int p : outPins) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  pinMode(L_ENC_PIN, INPUT);
  pinMode(R_ENC_PIN, INPUT);
  attachInterrupt(digitalPinToInterrupt(L_ENC_PIN), onLeftTick, RISING);
  attachInterrupt(digitalPinToInterrupt(R_ENC_PIN), onRightTick, RISING);

  Serial.begin(921600);
  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID, AP_PASS);
  udp.begin(UDP_RX_PORT);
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

  int pktLen = udp.parsePacket();
  if (pktLen > 0 && pktLen <= (int)sizeof(udpBuf)) {
    int n = udp.read(udpBuf, sizeof(udpBuf));
    if (n > 0) decodeAndApply(udpBuf, (size_t)n);
  }

  unsigned long now = millis();
  if (!estopEngaged && (now - lastValidPacketMs > DEADMAN_TIMEOUT_MS)) {
    applyActuators(true, 0.0f, 0.0f);
  }
  if (now - lastOdomMs >= ODOM_INTERVAL_MS) {
    float dt = (now - lastOdomMs) / 1000.0f;
    lastOdomMs = now;
    publishOdometry(dt > 0.001f ? dt : 0.05f);
  }
}
