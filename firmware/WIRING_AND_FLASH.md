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

## Physical Bench Test Checklist (Wheels Off Ground First!)
1. **Elevate Chassis:** Prop the robot so both drive wheels spin freely in mid-air.
2. **Power & E-Stop Check:** Power the ESP32 + TB6612FNG. Confirm `GPIO 13` (`STBY`) reads `0V` and the blue LED (`GPIO 2`) is `OFF` (hardware deadman locked).
3. **Connect Phone:** Connect Android Wi-Fi to **`Auren-Spinal-AP`** (`auren921600`) or plug in USB-OTG.
4. **Test 50Hz Babble:** Open `http://127.0.0.1:8765` and tap **Babble**—wheels should pulse forward, reverse, yaw left, and yaw right for 3.3s, then lock back to `0V` on `STBY`.
5. **Test Optical E-Stop:** Tap **Track** or **Patrol**, then wave your hand across the phone camera—`STBY` drops to `0V` immediately.

## Wheel Encoder Wiring (`v13.0.0` Closed-Loop Odometry)

| ESP32 Pin | Encoder Pin | Function |
| :--- | :--- | :--- |
| `GPIO 34` | `LEFT_ENC_OUT` | Left wheel pulse interrupt (`RISING`) |
| `GPIO 35` | `RIGHT_ENC_OUT` | Right wheel pulse interrupt (`RISING`) |
| `3V3` / `GND` | `VCC` / `GND` | Encoder sensor power (do not feed 5V into GPIO 34/35) |

## Pre-Flight Multimeter & Power Safety Check (Before First Battery Plug-In)
1. **Common Ground:** Verify continuity (`0 Ω`) between ESP32 `GND`, TB6612FNG `GND`, encoder `GND`, and motor battery `-`.
2. **Voltage Isolation:** Confirm motor battery (`6V–12V`) connects **only** to TB6612FNG `VM`—never to ESP32 `3V3` or `GPIO 34`/`35` encoder pins.
3. **Run Physical Verification:** Execute `bash scripts/hil_physical_run.sh` in Termux to verify 50Hz `0xAA` drive + 20Hz `0xAB` encoder feedback end-to-end.
