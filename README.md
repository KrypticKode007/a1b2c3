# Auren (Gen-1): A Embodied Cognitive Organism (v8.6.0)

[![Release](https://shields.io)](https://github.com)
[![CI Status](https://shields.io)](https://github.com)
[![License](https://shields.io)](LICENSE)

**A sovereign, self-healing, cyber-physical cognitive organism uniting a 64D multimodal latent space, live Hebbian LoRA neuroplasticity, hardware interoception, parallel multi-agent DAG planning, and 50Hz robotics control.**

Created by **KrypticKode007**.

---

## 10-Repository Unified Organism Architecture (`core/omni_ecosystem_v8.py`)

| Biological Role | Repositories | v8.0.0 Capability |
| :--- | :--- | :--- |
| **Conscious Core & Senses** | `a1b2c3`, `Holonomic-Sentience-Core` | 64D unified latent space (`core/latent_space.py`), Global Workspace spotlight, hardware interoception (`core/cognitive_organism.py`), and SQLite WAL ACT-R memory (`~/.auren/holonomic_ledger.db`) |
| **Live Neuroplasticity** | `a1b2c3`, `Advanced-Ai-Model` | Real-time rank-4 LoRA fast weights (`core/online_neuroplasticity.py`) updating `~/.auren/live_weights.json` and exporting adaptive Ollama Modelfiles |
| **Frontal Cortex (DAG)** | `Golden-Agent`, `AI-Research-Lab` | Parallel `coder`, `researcher`, and `ops` multi-agent DAG planning (`core/golden_bridge.py`) dynamically throttled by battery & CPU temperature |
| **Spinal Cord & Actuators** | `Hidden-Robotics` | 50Hz COBS UART deadman watchdog (`core/uart_watchdog.py`), ROS 2 UDP `Twist` streams (`core/hidden_robotics_bridge.py`), >35° tilt E-Stop, and StrongBox interlocks |
| **Immune & Cyber Shield** | `Silent-failure-hunter-`, `PatchPilot`, `Bug-away`, `-nkryptd` | Input threat sanitization, `rlimit` process-isolated JIT sandbox (`core/capability_forge.py`), and autonomous AST/traceback self-healing |

---

## Quick Start (Android Termux + Floating Overlay)

```bash
git clone https://github.com && cd a1b2c3 && bash install_termux.sh
nohup python3 -u auren_unified.py --server --no-voice --no-vision > auren_server.log 2>&1 &
```

* **HUD Server:** `http://127.0.0.1:8765`
* **Zero-Spawn Multimodal WebSocket Bridge:** `ws://127.0.0.1:8766` (CameraX JPEG frames, 50Hz IMU, TTS, and native **E-STOP** / **FLIP** / **SNAP** overlay controls)

## Bio-Inspired Cognitive & Motor Modules (v8.6.0)
* **10-Channel Neurochemical Bath (`core/neurochemistry.py`):** Continuous metabolic waves for **Glutamate, GABA, Dopamine (TD-Learning RPE), Serotonin, Norepinephrine, Acetylcholine, Endorphins, Oxytocin, Adenosine, and Cortisol**, plus a **24-Hour Circadian Melatonin Clock**.
* **64-Neuron Theta-Gamma Spiking Cortex (`core/spiking_cortex.py`):** Leaky Integrate-and-Fire (LIF) action potentials with 6 Hz Theta / 40 Hz Gamma Phase-Amplitude Coupling.
* **Cerebellar Forward-Dynamics Model (`core/cerebellum.py`):** Purkinje error-driven motor gain calibration and trajectory smoothing.
* **Mirror Neuron System (`core/mirror_system.py`):** Projects observed user speech/actions into Auren's 64D latent motor space to infer intent.
* **Hippocampal Spatial Map (`core/hippocampus_map.py`):** Entorhinal Grid Cells and Hippocampal Place Cells for spatial room/GPS memory.
* **3-Axis Bayesian Kalman Filter (`core/latent_space.py`):** Vestibular IMU tremor filtering mounted from `Holonomic-Sentience-Core`.

## Autonomic v9.0 Subsystems (`core/v9_autonomic_loop.py`)
* **Circadian Dreaming & Replay Consolidator (`core/dream_consolidator.py`):** Prunes rank-4 LoRA drift during charging/high-Adenosine sleep cycles, replays high-Dopamine/Cortisol episodes from SQLite WAL inside an `rlimit` sandbox, and exports `Modelfile.dream` to Ollama.
* **Zero-URDF Motor Babbling (`core/motor_babbler.py`):** 5-second 50Hz COBS UART micro-pulse self-calibration measuring real-world IMU acceleration/yaw gains inside a 25° tilt safety envelope.
* **Metabolic-Gated Self-Healing Governor (`core/metabolic_governor.py`):** Modulates synthetic Cortisol/GABA throttling from Android CPU thermals and battery vitals to gate multi-agent DAG spawns and AST-verified JIT patches.
* **Parasitic Spatial & Mirror SLAM (`core/parasitic_slam.py`):** Fuses dead-reckoning pose with CameraX visual hashes into Hippocampal Place Cells and projects user speech/motion into 64D mirror-neuron intent vectors.

## Verified On-Device Benchmarks (`v9.3.0` — Android Termux)

| Subsystem | Measured Metric | Result |
| :--- | :--- | :--- |
| **Metabolic Governor (`/v9`)** | CPU Thermal & Mode Check | `HOMEOSTATIC_OPTIMAL` (`38.9°C`) |
| **50Hz Motor Babbling (`/v9/babble`)** | Full COBS `<BBff` Calibration | `calibrated` (`3312.72 ms`) |
| **Optical-Looming Reflex (`/tick`)** | Visual Collision Cutoff | `triggered=True` (`delta=1.0`) |
| **Circadian Dream Cycle (`/v9/dream`)** | Sandboxed SQLite Replay + Ollama Export | `cycle #18` (`1741.56 ms`) |

## Swarm Mesh & Curiosity Exploration (`v10.0.0` — `core/v10_swarm_curiosity.py`)
* **Multi-Organism Place-Cell Fusion (`/v10/swarm`):** Exchanges Hippocampal Place Cell visual signatures and poses across peer Auren nodes so newly booted organisms inherit spatial maps instantly.
* **Intrinsic Curiosity Frontier Planner (`/v10`):** Computes novelty gradients across adjacent Entorhinal grid cells and outputs safe `Twist` exploration vectors when idle.

### v10.1.0 Upgrades
* **UDP Broadcast Auto-Discovery (`UDP 8767`):** Background `SO_BROADCAST` mesh automatically discovers peer Auren phones on Wi-Fi and fuses Hippocampal Place Cell maps.
* **HUD Explore Button (`POST /v10/explore`):** Dispatches curiosity frontier `Twist` exploration bursts over 50Hz COBS while honoring E-Stop interlocks.

## Autonomous Patrol & Visual Target Tracking (`v11.0.0` — `core/v11_patrol_tracker.py`)
* **Multi-Waypoint SLAM Patrol (`POST /v11/patrol`):** Closed-loop waypoint navigation using Hippocampal/Entorhinal dead-reckoning pose with automatic lap tracking and 50Hz COBS dispatch.
* **CameraX Visual Target Tracker (`POST /v11/track`):** Steers differential-drive actuators toward visual targets using frame-sector energy or centroid coordinates inside the optical-looming E-Stop envelope.
* **One-Command ESP32 Flasher (`scripts/flash_esp32.sh`):** Compiles and uploads `firmware/auren_uart_receiver.ino` to ESP32-WROOM-32 + TB6612FNG hardware.

* **Hands-Free Autopilot Loop (`POST /v11/autopilot`):** Continuously chains SLAM Patrol, Thermal Gating, E-Stop Interlocks, and Charging Dream Consolidation.

## Voice Embodiment Router & Live CameraX Stream (`v12.0.0` — `core/voice_intent_router.py`)
* **Natural-Language Voice Command Routing (`POST /tick`):** Intercepts spoken or typed commands (*"start patrol"*, *"follow me"*, *"explore room"*, *"dream now"*, *"engage autopilot"*, *"emergency stop"*) for low-latency actuator execution without waiting on LLM generation.
* **Continuous Live CameraX Vision Loop (`HUD Live Cam`):** Streams periodic environment camera frames into `POST /v11/track` and the optical-looming E-Stop reflex.

### v12.1.0 Upgrades
* **2D Live Spatial Map Canvas (`HUD_HTML` `#slamMap`):** Real-time HTML5 radar canvas plotting visited Hippocampal Place Cells, numbered Patrol Waypoints, and live `(x, y, yaw)` heading.
* **Interactive ESP32 Bench Test Wizard (`scripts/bench_test_esp32.sh`):** Detects USB-OTG or Wi-Fi SoftAP (`192.168.4.1:8888`), flashes firmware, and verifies 50Hz COBS drive + `STBY` E-Stop cutoff.

## Closed-Loop Wheel Encoder Odometry (`v13.0.0` — `core/v13_odometry.py`)
* **Bidirectional 20Hz ESP32 Telemetry (`0xAB` `<BBffH` COBS):** Streams real wheel-encoder linear and angular velocity from `GPIO 34`/`35` over USB Serial and `UDP 8889` into the 2D Hippocampal Place-Cell SLAM map.
* **Live Odometry Mode Reporting (`GET /v11` & `POST /v13/odometry`):** Automatically switches `odometry_source` between `CLOSED_LOOP_ENCODER` and `OPEN_LOOP_DEAD_RECKONING`.
