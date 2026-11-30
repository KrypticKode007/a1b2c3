from typing import Dict, List


class SpikingLIFCortex:
    """64-neuron Leaky Integrate-and-Fire (LIF) biological spiking layer.
    Converts continuous 64D latent sensory vectors into discrete electrical
    action potentials (spikes) modulated by Glutamate (excitation) and GABA (inhibition)."""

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

    def step(
        self,
        latent_vec: List[float],
        glutamate: float = 0.55,
        gaba: float = 0.50,
    ) -> Dict[str, object]:
        """Advances membrane voltages by 1ms tick and emits binary spike train."""
        # Glutamate amplifies incoming current; GABA raises firing threshold
        gain = 0.8 + (glutamate * 1.1)
        eff_threshold = max(0.15, self.base_threshold + (gaba - 0.5) * 0.45)

        spikes: List[int] = [0] * self.num_neurons
        fired_indices: List[int] = []

        for i in range(min(self.num_neurons, len(latent_vec))):
            if self.refractory_cd[i] > 0:
                self.refractory_cd[i] -= 1
                self.membrane_v[i] = 0.0
                continue

            # Leaky membrane integration: V(t) = tau * V(t-1) + I_synaptic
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

        return {
            "spike_count": spike_count,
            "firing_rate_hz": firing_rate_hz,
            "active_neurons": fired_indices[:12],
            "effective_threshold": round(eff_threshold, 3),
            "total_spikes": self.total_spikes,
        }
