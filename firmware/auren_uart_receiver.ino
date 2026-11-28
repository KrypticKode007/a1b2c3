// LifeBook Gen-1: Auren 921600 bps COBS UART Receiver (ESP32 / Arduino)
const int LED_PIN = 2; // Onboard LED on most ESP32 / ESP8266 boards (use 13 for Uno)
uint8_t rxBuf[64];
size_t rxIdx = 0;

void decodeAndApply(uint8_t* enc, size_t len) {
  if (len < 20) return; // 1 COBS overhead + 2 ('AU') + 1 (estop) + 16 (4x float32)
  uint8_t dec[64];
  size_t outIdx = 0, i = 0;
  while (i < len) {
    uint8_t code = enc[i++];
    if (code == 0) break;
    for (uint8_t j = 1; j < code && i < len; j++) {
      dec[outIdx++] = enc[i++];
    }
    if (code < 0xFF && i < len) dec[outIdx++] = 0;
  }
  if (outIdx >= 19 && dec == 'A' && dec == 'U') {
    uint8_t estop = dec;
    float m0 = 0.0f;
    memcpy(&m0, &dec, sizeof(float));
    if (estop == 1 || fabs(m0) < 0.01f) {
      digitalWrite(LED_PIN, LOW);  // Hardware E-Stop engaged -> motors zeroed
    } else {
      digitalWrite(LED_PIN, HIGH); // Safe active command received
    }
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
}
