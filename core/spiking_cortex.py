import math
import time
from typing import Dict, List


class SpikingLIFCortex:
    """64-neuron Leaky Integrate-and-Fire (LIF) spiking layer with Theta (6 Hz)
    and Gamma (40 Hz) Phase-Amplitude Coupling (PAC) modulated by Glutamate & GABA."""

    def __init__(
        self,
        num_neurons: int = 64,
        tau_leak: float = 0.85,
        base_threshold: float = 0.45,
        refractory_ticks: int = 2,
    ):
        self.num_neurons = num_neurons
        self.tau_leak = tau_leak
        self.base_threshold = base_threshold
        self.refractory_ticks = refractory_ticks

        self.membrane_v: List[float] = [0.0] * num_neurons
        self.refractory_cd: List[int] = [0] * num_neurons
        self.total_spikes: int = 0
        self.last_metrics: Dict[str, object] = {
            "spike_count": 0,
            "firing_rate_hz": 0.0,
            "theta_phase_rad": 0.0,
            "gamma_burst_power": 0.0,
            "dominant_band": "ALPHA_IDLE",
            "total_spikes": 0,
        }

    def step(
        self,
        latent_vec: List[float],
        glutamate: float = 0.55,
        gaba: float = 0.50,
    ) -> Dict[str, object]:
        now = time.time()
        # 6 Hz Theta organizing clock + 40 Hz Gamma binding wave
        theta_phase = (2.0 * math.pi * 6.0 * now) % (2.0 * math.pi)
        theta_gate = 0.5 * (1.0 + math.sin(theta_phase))  # 0.0 at trough, 1.0 at peak
        gamma_wave = 0.5 * (1.0 + math.sin(2.0 * math.pi * 40.0 * now))

        # Phase-Amplitude Coupling: Gamma bursts ride on Theta peaks
        pac_modulation = 0.85 + (0.35 * theta_gate * gamma_wave)
        gain = (0.8 + (glutamate * 1.1)) * pac_modulation
        eff_threshold = max(0.15, self.base_threshold + (gaba - 0.5) * 0.45)

        spikes: List[int] = [0] * self.num_neurons
        fired_indices: List[int] = []

        for i in range(min(self.num_neurons, len(latent_vec))):
            if self.refractory_cd[i] > 0:
                self.refractory_cd[i] -= 1
                self.membrane_v[i] = 0.0
                continue

            current = abs(latent_vec[i]) * gain
            self.membrane_v[i] = (self.tau_leak * self.membrane_v[i]) + current

            if self.membrane_v[i] >= eff_threshold:
                spikes[i] = 1
                fired_indices.append(i)
                self.membrane_v[i] = 0.0
                self.refractory_cd[i] = self.refractory_ticks

        spike_count = len(fired_indices)
        self.total_spikes += spike_count
        firing_rate_hz = round((spike_count / self.num_neurons) * 1000.0, 1)
        gamma_power = round(theta_gate * gamma_wave * (0.4 + 0.6 * (spike_count / self.num_neurons)), 3)

        if firing_rate_hz >= 180.0:
            band = "GAMMA_BINDING (40Hz)"
        elif firing_rate_hz >= 60.0:
            band = "THETA_ENCODE (6Hz)"
        else:
            band = "ALPHA_REST (10Hz)"

        self.last_metrics = {
            "spike_count": spike_count,
            "firing_rate_hz": firing_rate_hz,
            "theta_phase_rad": round(theta_phase, 3),
            "gamma_burst_power": gamma_power,
            "dominant_band": band,
            "active_neurons": fired_indices[:12],
            "effective_threshold": round(eff_threshold, 3),
            "total_spikes": self.total_spikes,
        }
        return self.last_metrics
