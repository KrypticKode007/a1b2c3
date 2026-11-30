# Commercial Strategy & Positioning: LifeBook Gen-1 (Auren v8.0.0)

## 1. Core Value Proposition
**"Turn any Android phone or Apple Silicon Mac into a sovereign, self-healing AI companion and 50Hz robotics controller—zero cloud fees, zero latency, 100% offline."**

Most AI assistants stop working the moment Wi-Fi drops, leak private camera/voice data to cloud APIs, and lack physical hardware safety interlocks. **Auren** runs entirely on edge hardware with deterministic safety cutoffs.

---

## 2. Target Buyer Segments

1. **DIY Robotics & Rover Builders (Highest Conversion):** Makers building ESP32, Arduino, STM32, or ROS 2 rovers who want to strap an Android phone onto their chassis for instant CameraX vision, GPS/IMU telemetry, voice control, and a 50Hz COBS UART deadman E-Stop.
2. **Privacy-First & Offline Field Operators:** Users who want a persistent, voice-enabled AI workstation with local memory (`SQLite WAL`) and offline LLM execution (`Ollama`) that never sends telemetry to external servers.
3. **Edge-AI & Cognitive Architecture Researchers:** Developers studying Active Inference, Global Workspace attention, and local Hebbian LoRA adaptation on constrained mobile hardware.

---

## 3. Product Tiers (LemonSqueezy Licensing)

| Tier | Price | Included Deliverables |
| :--- | :--- | :--- |
| **Community Core (Open-Source)** | **Free** | Core Python runtime (`a1b2c3`), SQLite WAL memory, and Termux setup scripts. |
| **Auren Pro — Maker Edition** | **\$49** *(One-time)* | Pre-built signed **Android Floating Overlay APK** (`CameraX + FLIP + SNAP + E-STOP`), `Termux:Boot` auto-start suite, ROS 2 UDP bridge, and priority updates. |
| **Auren Lab / Fleet License** | **\$199 / yr** | Full 10-repository organism bundle (`Golden-Agent` DAG planner, `Hidden-Robotics` StrongBox interlocks, `PatchPilot` auto-healing) + commercial deployment rights for up to 5 robots. |

---

## 4. 60-Second Demo Video Storyboard (For GitHub & Social Launch)
* **0:00–0:10 (Hook):** Show the floating Auren 3D head hovering over another Android app with zero internet connection (Airplane Mode enabled).
* **0:10–0:25 (Live Eyes & Voice):** Tap **`SNAP`** / **`FLIP`** on the overlay bar—Auren sees an object via CameraX and speaks its observation out loud via native Android TTS.
* **0:25–0:40 (Self-Coding & Somatic Awareness):** Run `python3 scripts/live_hardware_demo.py` in split-screen Termux showing live battery/thermal mood, 64D latent fusion, and Hebbian weight updates.
* **0:40–0:55 (The Kill-Switch Proof):** Tilt the phone past **35°** (or tap the red **`E-STOP`** button on the overlay) and show the 50Hz UART watchdog instantly zeroing motor velocity.
* **0:55–1:00 (Call to Action):** Link directly to the **v8.0.0 GitHub Release** and **Auren Pro** checkout.
