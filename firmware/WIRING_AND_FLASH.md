# Auren v9.2.0 Spinal Wiring & Flash Guide (ESP32 + TB6612FNG)

| ESP32 Pin | TB6612FNG Pin | Function |
| :--- | :--- | :--- |
| `GPIO 13` | `STBY` | Hardware E-Stop Enable (`LOW` = instant motor cutoff) |
| `GPIO 25` | `PWMA` | Left Motor PWM Speed |
| `GPIO 26` / `27` | `AIN1` / `AIN2` | Left Motor Direction |
| `GPIO 32` | `PWMB` | Right Motor PWM Speed |
| `GPIO 33` / `14` | `BIN1` / `BIN2` | Right Motor Direction |
| `3V3` / `GND` | `VCC` / `GND` | Logic Power (share GND with battery pack) |
| Motor Battery (`6V–12V`) | `VM` / `GND` | Motor Drive Power |

## Wireless Connection (No USB-OTG Cable Needed)
1. Flash `firmware/auren_uart_receiver.ino` to your **ESP32 Dev Module** via Arduino IDE or `arduino-cli`.
2. On your Android phone, connect Wi-Fi to **`Auren-Spinal-AP`** (password: `auren921600`).
3. Open `http://127.0.0.1:8765` and tap **Babble**—the ESP32 blue LED (`GPIO 2`) will pulse in sync with the 50Hz calibration sequence.
