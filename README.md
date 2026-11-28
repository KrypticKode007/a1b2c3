[![Get Auren Pro](https://shields.io)](https://lemonsqueezy.com)

# LifeBook Gen-1: Auren Cyber-Physical Workstation (v5.4.0)

**A sovereign, self-healing, multimodal AI companion uniting 3D articulated facial/vocal synthesis, cumulative temporal-causal memory, offline Apple Silicon & Android Termux intelligence, and physical robotics control.**

Created by **KrypticKode007**.

## Unified 6-Repository Ecosystem (`core/omni_nervous_system.py`)

* **`a1b2c3` (Auren Core):** 3D WebGL depth-mapped avatar with phoneme-locked lip-sync, Third-Eye intuition pulse, human vocal/facial anatomy cortex (`core/anatomy_motor_cortex.py`), and **Before -> During -> After** causal synthesis (`core/temporal_causal_cortex.py`).
* **`Hidden-Robotics`:** Android 15+ IMU/GPS/Camera sensor gateway, 921600 bps COBS UART actuator framing, ROS 2 bridge, and StrongBox hardware E-Stop interlock.
* **`AI-Research-Lab`:** MCP multi-agent orchestration and Just-In-Time (JIT) **Capability Forge** (`core/forged_tools/`) that synthesizes and AST-verifies new Python tools on demand.
* **`KrypticKode007-Holonomic-Sentience-Core`:** Persistent holonomic memory ledger (`~/.auren/temporal_ledger.json`) and ACT-R cognitive activation ranking.
* **`-nkryptd`:** Real-time input sanitization and cyber-defense shield against prompt injections and unsafe payloads.
* **`Silent-failure-hunter-` (`core/immune_hunter.py`):** Autonomous codebase immune scanner and pre-commit AST guard preventing syntax regressions and swallowed exceptions.

## Quick Start

### macOS (Apple Silicon 8GB+)
```bash
git clone https://github.com && cd a1b2c3 && bash setup_macos_app.sh
```

### Android Termux + Floating Overlay
```bash
nohup python3 -u auren_unified.py --server --no-voice --no-vision > auren_server.log 2>&1 &
```
Install the native **`auren-overlay-v5.4.0.apk`** from GitHub Actions artifacts (or build `android_overlay/`) to float Auren's 3D head over any Android app.

## Documentation
* **Setup Guide:** `ONBOARDING.md` | **Security:** `SECURITY_WHITEPAPER.md` | **Commercial Licensing:** `PRICING.md` & `LICENSE`

---

## Unified Closed-Loop Formula Architecture (`formulas.py` & `core/omni_nervous_system.py`)

[![Auren Unified Formula & Immune CI](https://github.com)](https://github.com)

Every execution tick in **LifeBook Gen-1 (Auren)** is governed by a single closed-loop state transition:

$$\mathbf{S}_{t+1} = \mathcal{I}_{\text{AST}} \left( \mathcal{G}_{\text{E-Stop}} \cdot \arg\max_{a \in \mathcal{A} \cup \mathcal{F}_{\text{JIT}}} \Big[ U_{\text{causal}}\big(a \mid \Phi_{\text{sec}}(\mathbf{r}_t), \mathbf{M}_t\big) + \lambda \sum_{i=1}^{k} A_i(t) \Big] \right)$$

* **Threat Gate (`-nkryptd`):** $\Phi_{\text{sec}}(\mathbf{r}_t)$ drops prompt injections or unsafe payloads before cognition.
* **ACT-R & Chronos Qualia (`Holonomic-Sentience-Core`):** $A_i(t) = \ln(\sum (t - t_{ij})^{-d}) + \sum W_k S_{ki}$ ranks memories by recency and context.
* **Before $\rightarrow$ During $\rightarrow$ After Utility (`a1b2c3`):** $U_{\text{causal}}(a)$ scores historical alignment, live relevance, and predicted post-action value.
* **Ollama JIT Capability Forge (`AI-Research-Lab`):** `core/capability_forge.py` synthesizes new Python tools via local Ollama when utility falls below $\theta_{\text{gap}}$, verified via strict AST sandboxing.
* **Live Android IMU & StrongBox Interlock (`Hidden-Robotics`):** `core/termux_sensor_bridge.py` streams real accelerometer tilt (`termux-sensor`) into $\mathcal{G}_{\text{E-Stop}}$ to zero actuators if tilt exceeds $35^\circ$.
* **Autonomous Immune Rollback (`Silent-failure-hunter-`):** $\mathcal{I}_{\text{AST}}$ blocks syntax faults and swallowed exceptions (`except: pass`), rolling back to safe state $\mathbf{S}_t$.

---

## One-Command Android Termux Setup (`install_termux.sh`)

```bash
git clone https://github.com && cd a1b2c3 && bash install_termux.sh
```

* Installs `python`, `termux-api`, `ollama` (`qwen2.5:1.5b`), and `pyserial`.
* Launches the local WebView HUD & telemetry server on `http://127.0.0.1:8765`.
* Configures `Termux:Boot` auto-start (`scripts/termux_boot_auren.sh`) and downloads **`auren-overlay-v5.4.0.apk`** directly from the [v5.4.0 GitHub Release](https://github.com).
* Streams `921600 bps` COBS-framed motor packets (`core/uart_bridge.py`) over USB-OTG (`/dev/ttyUSB*`, `/dev/ttyACM*`) or Bluetooth (`/dev/rfcomm*`) with automatic E-Stop zeroing when device tilt exceeds $35^\circ$.

---

## v5.5.0 Cyber-Physical Capabilities Matrix

| Subsystem | Module | Capability |
| :--- | :--- | :--- |
| **Unified Math & Safety Gate** | `formulas.py`, `core/omni_nervous_system.py` | Closed-loop state transition with `-nkryptd` threat filtering & AST immune rollback |
| **Offline LLM & Voice I/O** | `core/voice_and_llm.py` | Local Ollama (`qwen2.5:1.5b`), WebView Mic STT, and `termux-tts-speak` synthesis |
| **Multimodal Camera Vision** | `core/vision_bridge.py` | `termux-camera-photo` capture routed to local vision models (`moondream`) |
| **Semantic & ACT-R Memory** | `core/semantic_memory.py` | Cosine-similarity + recency-decay episodic ledger (`~/.auren/temporal_ledger.json`) |
| **Robotics UART & ROS 2** | `core/uart_bridge.py`, `core/ros2_wifi_bridge.py` | `921600 bps` COBS framing (`termux-usb`), `35°` tilt E-Stop, and Wi-Fi UDP Twist stream |
| **Floating Android Overlay** | `android_overlay/`, `core/overlay_bridge.py` | Native overlay APK + live orb HUD with manual E-Stop, Mic, and Cam controls |
