#!/usr/bin/env bash
set -e

if [ ! -d ".git" ]; then
  echo "Error: Run this script from inside your ~/a1b2c3 repository folder."
  exit 1
fi

cat << 'PYEOF' > _gen_branch_formula.py
import sys

branch = sys.argv[1] if len(sys.argv) > 1 else "main"

FORMULAS = {
    "chapter-01": (
        "Genesis & Shannon Entropy",
        "H(X) = -sum(P(x) * log2(P(x))) | E_min = k_B * T * ln(2)",
        '''import math

def shannon_entropy(probs: list[float]) -> float:
    return -sum(p * math.log2(p) for p in probs if p > 0)

def landauer_erasure_joules(temp_kelvin: float = 300.0) -> float:
    k_b = 1.380649e-23
    return k_b * temp_kelvin * math.log(2)
'''
    ),
    "chapter-02": (
        "Nyquist-Shannon Sensory Transduction",
        "f_s >= 2 * f_max | Q = V_ref / (2 ** N)",
        '''def nyquist_min_sample_rate(max_freq_hz: float) -> float:
    return 2.0 * max_freq_hz

def adc_quantization_step(v_ref: float, bit_depth: int) -> float:
    return v_ref / (2 ** bit_depth)
'''
    ),
    "chapter-03": (
        "Closed-Loop PID Motor Equilibrium",
        "u(t) = Kp*e(t) + Ki*integral(e) + Kd*(de/dt)",
        '''def pid_step(error: float, integral: float, derivative: float,
             kp: float = 0.85, ki: float = 0.05, kd: float = 0.12) -> float:
    return (kp * error) + (ki * integral) + (kd * derivative)
'''
    ),
    "chapter-04": (
        "2D Spatial Pattern Convolution",
        "(I * K)(i, j) = sum_m sum_n I(i-m, j-n) * K(m, n)",
        '''def conv2d_point(patch: list[list[float]], kernel: list[list[float]]) -> float:
    return sum(
        patch[r][c] * kernel[r][c]
        for r in range(len(kernel))
        for c in range(len(kernel))
    )
'''
    ),
    "chapter-05": (
        "Symbolic Grounding & Scaled Attention",
        "Attention(Q, K, V) = softmax((Q @ K^T) / sqrt(d_k)) @ V",
        '''import math

def scaled_attention_weight(q_dot_k: float, d_k: int) -> float:
    return q_dot_k / math.sqrt(max(d_k, 1))
'''
    ),
    "chapter-06": (
        "Ebbinghaus Episodic Retention",
        "R(t) = exp(-t / S)",
        '''import math

def memory_retention(elapsed_days: float, strength: float = 10.0) -> float:
    return math.exp(-elapsed_days / max(strength, 1e-6))
'''
    ),
    "chapter-07": (
        "Causal Inference & Counterfactual Intervention",
        "P(Y | do(X=x)) = sum_z P(Y | X=x, Z=z) * P(Z=z)",
        '''def causal_intervention_prob(p_y_given_xz: list[float], p_z: list[float]) -> float:
    return sum(py * pz for py, pz in zip(p_y_given_xz, p_z))
'''
    ),
    "chapter-08": (
        "Homeostatic Affective Valence",
        "V = (curiosity + empathy) - stress",
        '''def homeostatic_valence(curiosity: float, empathy: float, stress: float) -> float:
    return round((curiosity + empathy) - stress, 4)
'''
    ),
    "chapter-09": (
        "Theory of Mind Bayesian Belief Update",
        "P(B | A) = (P(A | B) * P(B)) / P(A)",
        '''def bayesian_belief(p_a_given_b: float, p_b: float, p_a: float) -> float:
    return (p_a_given_b * p_b) / max(p_a, 1e-9)
'''
    ),
    "chapter-10": (
        "Deontological Ethical Constraint Filter",
        "U_ethical(a) = I(harm == 0) * sum(w_i * u_i)",
        '''def ethical_utility(causes_harm: bool, weighted_virtues: list[float]) -> float:
    if causes_harm:
        return 0.0
    return round(sum(weighted_virtues), 4)
'''
    ),
    "chapter-19": (
        "Philosophical Service Effort Output",
        "E_out = (willpower * focus * work_ethic) / max(difficulty, 0.1)",
        '''def service_effort(willpower: float, focus: float, work_ethic: float, difficulty: float) -> float:
    return round((willpower * focus * work_ethic) / max(difficulty, 0.1), 2)
'''
    ),
    "v2.1": (
        "Zero-Omission Multi-Scale Observer SNR",
        "SNR_dB = 20 * log10(A_signal / A_noise)",
        '''import math

def observer_snr_db(signal_amp: float, noise_amp: float) -> float:
    return round(20.0 * math.log10(max(signal_amp, 1e-9) / max(noise_amp, 1e-9)), 2)
'''
    ),
    "v2.4": (
        "Chronos 100-Year Horizon & Thermodynamic Entropy",
        "dS/dt >= 0 | Horizon(t) for t in [1, 100]",
        '''def normalized_lifespan_progress(age_year: int, max_age: int = 100) -> float:
    return round(min(max(age_year, 0), max_age) / max_age, 4)
'''
    ),
}

matched_key = next((k for k in FORMULAS if branch.startswith(k)), None)

if matched_key:
    title, eq, code = FORMULAS[matched_key]
    header = f'"""\nRepo: a1b2c3 | Branch: {branch}\nDomain: {title}\nFormula: {eq}\n"""\n\n'
    with open("formulas.py", "w", encoding="utf-8") as f:
        f.write(header + code)
else:
    sections = [
        f'"""\nRepo: a1b2c3 | Branch: {branch}\nComplete LifeBook Mathematical & Cognitive Formula Suite\n"""\n'
    ]
    for k, (title, eq, code) in FORMULAS.items():
        sections.append(f"# --- {title}: {eq} ---\n{code}")
    with open("formulas.py", "w", encoding="utf-8") as f:
        f.write("\n".join(sections))
PYEOF

for br in $(git branch --format='%(refname:short)'); do
  echo "Injecting formulas into a1b2c3 branch: $br"
  git checkout "$br"
  python3 _gen_branch_formula.py "$br"
  git add formulas.py
  git commit -m "feat(math): add domain-specific formulas for $br" || true
done

git checkout main
rm -f _gen_branch_formula.py

git push --all origin
echo "Done! All branches in a1b2c3 now include formulas.py and are pushed to GitHub."
