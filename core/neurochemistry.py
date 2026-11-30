import datetime, math
import time
from dataclasses import dataclass, asdict
from typing import Dict


@dataclass
class ChemicalLevels:
    glutamate: float = 0.55       # Excitation / learning speed
    gaba: float = 0.50            # Inhibition / noise filtering
    dopamine: float = 0.50        # Curiosity / reward prediction error (RPE)
    serotonin: float = 0.65       # Emotional & behavioral stability
    norepinephrine: float = 0.25  # Vigilance / surprise alertness
    acetylcholine: float = 0.50   # Attention spotlight & memory lock
    endorphins: float = 0.40      # Error recovery / resilience
    oxytocin: float = 0.50        # User bonding / command priority
    adenosine: float = 0.10       # Fatigue / sleep pressure
    cortisol: float = 0.15        # Somatic stress (heat / low battery / threat)
    melatonin: float = 0.10       # 24-hour circadian sleep hormone


class NeurochemicalBath:
    """Continuous whole-brain neuromodulator engine featuring Temporal-Difference
    Dopamine Reward Prediction Error (RPE = actual_reward - expected_reward)."""

    def __init__(self, td_alpha: float = 0.20):
        self.levels = ChemicalLevels()
        self.last_tick = time.time()
        self.expected_reward: float = 0.45
        self.last_rpe: float = 0.0
        self.td_alpha: float = td_alpha

    @staticmethod
    def _clamp(val: float) -> float:
        return round(max(0.0, min(1.0, val)), 4)

    def step_metabolism(
        self,
        battery_pct: int = 100,
        is_charging: bool = False,
        cpu_temp_c: float = 34.0,
        surprise: float = 0.1,
        reward: float = 0.0,
        user_interacting: bool = False,
        error_recovered: bool = False,
    ) -> Dict[str, float]:
        now = time.time()
        dt = min(10.0, max(0.05, now - self.last_tick))
        self.last_tick = now
        c = self.levels

        # 1. Homeostatic decay toward resting baselines
        c.norepinephrine += (0.20 - c.norepinephrine) * 0.15 * dt
        c.dopamine += (0.48 - c.dopamine) * 0.10 * dt
        c.endorphins += (0.35 - c.endorphins) * 0.10 * dt
        c.glutamate += (0.50 - c.glutamate) * 0.10 * dt
        c.gaba += (0.50 - c.gaba) * 0.10 * dt

        # 2. Adenosine sleep pressure
        if is_charging:
            c.adenosine -= 0.04 * dt
            c.serotonin += 0.02 * dt
        else:
            c.adenosine += 0.002 * dt

        # 2.5 24-Hour Circadian Rhythm Clock (SCN Melatonin & Morning Awakening Wave)
        hour = datetime.datetime.now().hour + (datetime.datetime.now().minute / 60.0)
        # Melatonin peaks around 02:00 AM and bottoms out around 14:00 PM
        target_melatonin = 0.5 * (1.0 + math.cos((hour - 2.0) * (2.0 * math.pi / 24.0)))
        c.melatonin += (target_melatonin - c.melatonin) * 0.25
        if 6.0 <= hour < 11.0:
            c.dopamine += 0.015 * dt
        elif hour >= 22.0 or hour < 5.0:
            c.adenosine += 0.008 * dt

        # 3. Cortisol somatic stress
        thermal_stress = max(0.0, (cpu_temp_c - 38.0) / 12.0)
        battery_stress = max(0.0, (25 - battery_pct) / 25.0) if not is_charging else 0.0
        target_cortisol = min(1.0, 0.12 + 0.5 * thermal_stress + 0.5 * battery_stress)
        c.cortisol += (target_cortisol - c.cortisol) * 0.25

        # 4. Active Inference surprise -> Norepinephrine + Acetylcholine
        if surprise > 0.35:
            c.norepinephrine += surprise * 0.35
            c.acetylcholine += surprise * 0.25
            c.glutamate += surprise * 0.15

        # 5. Temporal-Difference (TD) Dopamine Reward Prediction Error (RPE)
        if reward > 0.0 or user_interacting:
            rpe = reward - self.expected_reward
            self.last_rpe = round(rpe, 4)
            self.expected_reward = round(
                max(0.05, min(0.95, self.expected_reward + self.td_alpha * rpe)), 4
            )
            if rpe >= 0.0:
                # Positive surprise: unexpected win surges dopamine & plasticity
                c.dopamine += rpe * 0.55
                c.glutamate += rpe * 0.20
                c.serotonin += rpe * 0.10
            else:
                # Negative RPE (disappointment): dopamine dips, norepinephrine rises to adapt
                c.dopamine += rpe * 0.40
                c.norepinephrine += abs(rpe) * 0.20

        # 6. Social / User Interaction -> Oxytocin + Acetylcholine
        if user_interacting:
            c.oxytocin += 0.20
            c.acetylcholine += 0.15
        else:
            c.oxytocin += (0.45 - c.oxytocin) * 0.05 * dt

        # 7. Error Recovery -> Endorphins + GABA
        if error_recovered:
            c.endorphins += 0.35
            c.gaba += 0.20
            c.cortisol -= 0.15

        if c.cortisol > 0.6 or c.adenosine > 0.7:
            c.gaba += 0.15
            c.glutamate -= 0.10

        for field_name, val in asdict(c).items():
            setattr(c, field_name, self._clamp(val))

        return self.get_modifiers()

    def get_modifiers(self) -> Dict[str, float]:
        c = self.levels
        learning_rate_mult = round(
            0.5 + (c.glutamate * 0.8) + (c.dopamine * 0.7) - (c.adenosine * 0.4), 3
        )
        attention_gate = round(
            max(0.1, min(0.9, 0.35 + (c.gaba * 0.35) - (c.norepinephrine * 0.30))), 3
        )
        motor_speed_cap = round(
            max(0.2, min(1.0, 1.0 - (c.cortisol * 0.55) - (c.adenosine * 0.35))), 3
        )
        memory_salience = round(
            max(0.2, min(1.5, 0.7 + (c.acetylcholine * 0.5) + (c.norepinephrine * 0.3))), 3
        )

        return {
            "learning_rate_mult": max(0.1, learning_rate_mult),
            "attention_gate": attention_gate,
            "motor_speed_cap": motor_speed_cap,
            "memory_salience": memory_salience,
            "expected_reward": self.expected_reward,
            "last_rpe": self.last_rpe,
            "circadian_phase": (
                "MORNING_PEAK" if 6 <= datetime.datetime.now().hour < 12 else
                "AFTERNOON_ACTIVE" if 12 <= datetime.datetime.now().hour < 18 else
                "EVENING_WIND_DOWN" if 18 <= datetime.datetime.now().hour < 22 else
                "NIGHT_REST"
            ),
            "sleep_recommended": (c.adenosine >= 0.75 or c.melatonin >= 0.80),
        }

    def snapshot(self) -> Dict[str, object]:
        return {
            "chemicals": asdict(self.levels),
            "modifiers": self.get_modifiers(),
        }
