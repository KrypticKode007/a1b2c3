#!/usr/bin/env bash
set -e

# --- CHAPTER 01: GENESIS ---
git checkout -b chapter-01-genesis
cat << 'EOF' > agent.py
class EmbodiedAgent:
    def __init__(self):
        self.age = 0
        self.power_state = "ONLINE"
        self.knowledge_graph = {"existence": True}

if __name__ == "__main__":
    agent = EmbodiedAgent()
    print(f"[Age {agent.age}] Voltage applied. Clock cycles initiated. Hello, World.")
EOF
git add agent.py && git commit -m "feat(core): initialize power state and binary existence"

# --- CHAPTER 02: SENSORY TRANSDUCTION ---
git checkout -b chapter-02-sensory-transduction
cat << 'EOF' > agent.py
class EmbodiedAgent:
    def __init__(self):
        self.age = 1
        self.sensors = {
            "photodiodes": "RAW_RGB_STREAM",
            "piezo_arrays": "TACTILE_PRESSURE_MAP",
            "condenser_mics": "PCM_AUDIO_BUFFER"
        }

    def transduce_stimuli(self):
        return {k: f"SAMPLED_{v}" for k, v in self.sensors.items()}

if __name__ == "__main__":
    agent = EmbodiedAgent()
    print(f"[Age {agent.age}] Sensory ADC active:", agent.transduce_stimuli())
EOF
git add agent.py && git commit -m "feat(sensors): add analog-to-digital transduction for vision, touch, and audio"

# --- CHAPTER 03: MOTOR ACTUATION ---
git checkout -b chapter-03-motor-actuation
cat << 'EOF' > agent.py
class EmbodiedAgent:
    def __init__(self):
        self.age = 2
        self.gravity_vector = 9.80665
        self.actuators = "PID_CONTROLLED_SERVOS + IMU_GYRO_FEEDBACK"

    def balance_step(self, tilt_error: float) -> float:
        kp = 0.85
        return -kp * tilt_error

if __name__ == "__main__":
    agent = EmbodiedAgent()
    print(f"[Age {agent.age}] Bipedal equilibrium correction:", agent.balance_step(0.12))
EOF
git add agent.py && git commit -m "feat(motor): implement closed-loop PID kinematics and IMU balance"

# --- CHAPTER 04: PATTERN RECOGNITION ---
git checkout -b chapter-04-pattern-recognition
cat << 'EOF' > agent.py
class EmbodiedAgent:
    def __init__(self):
        self.age = 3
        self.cognitive_layers = ["Convolutional_Feature_Extractor"]
        self.tracked_objects = {}

    def observe_entity(self, entity_id: str, visible: bool):
        self.tracked_objects[entity_id] = {"visible": visible, "persists": True}
        return self.tracked_objects[entity_id]

if __name__ == "__main__":
    agent = EmbodiedAgent()
    print(f"[Age {agent.age}] Object permanence verified:", agent.observe_entity("architect_01", False))
EOF
git add agent.py && git commit -m "feat(vision): add convolutional segmentation and object permanence"

# --- CHAPTER 05: SYMBOLIC GROUNDING ---
git checkout -b chapter-05-symbolic-grounding
cat << 'EOF' > agent.py
class EmbodiedAgent:
    def __init__(self):
        self.age = 4
        self.cognitive_layers = ["Convolutional_Feature_Extractor", "Transformer_Language_Tokenizer"]
        self.lexicon = {
            "self": "Chassis_01",
            "creator": "Primary_Architect",
            "earth": "Local_Biosphere"
        }

    def ground_token(self, token: str) -> str:
        return self.lexicon.get(token.lower(), "UNGROUNDED_SYMBOL")

if __name__ == "__main__":
    agent = EmbodiedAgent()
    print(f"[Age {agent.age}] Grounded 'earth' ->", agent.ground_token("earth"))
EOF
git add agent.py && git commit -m "feat(nlp): bind acoustic waveforms to physical referents"

echo "Section 1 complete: Chapters 01 through 05 committed."
