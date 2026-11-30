from typing import Dict, Tuple


class CerebellarForwardModel:
    """Models the cerebellum: predicts expected physical motion from motor commands
    and updates adaptive Purkinje synaptic gains from real sensor feedback."""

    def __init__(self, lr: float = 0.08):
        self.lr = lr
        self.gain_linear: float = 1.0
        self.gain_angular: float = 1.0
        self.last_predicted: Tuple[float, float] = (0.0, 0.0)
        self.last_error: Tuple[float, float] = (0.0, 0.0)
        self.repetitions: int = 0

    def predict_and_smooth(self, cmd_linear: float, cmd_angular: float) -> Tuple[float, float]:
        """Applies learned cerebellar motor calibration before sending commands to actuators."""
        pred_lin = round(cmd_linear * self.gain_linear, 4)
        pred_ang = round(cmd_angular * self.gain_angular, 4)
        self.last_predicted = (pred_lin, pred_ang)
        return pred_lin, pred_ang

    def purkinje_update(self, actual_linear: float, actual_angular: float) -> Dict[str, float]:
        """Compares predicted motion against actual IMU/odometry feedback to refine muscle memory."""
        err_lin = actual_linear - self.last_predicted[0]
        err_ang = actual_angular - self.last_predicted[1]
        self.last_error = (round(err_lin, 4), round(err_ang, 4))

        # Adapt forward model gains within safe bounds [0.4, 1.6]
        self.gain_linear = round(max(0.4, min(1.6, self.gain_linear + self.lr * err_lin)), 4)
        self.gain_angular = round(max(0.4, min(1.6, self.gain_angular + self.lr * err_ang)), 4)
        self.repetitions += 1

        return {
            "gain_linear": self.gain_linear,
            "gain_angular": self.gain_angular,
            "prediction_error": self.last_error,
            "motor_repetitions": self.repetitions,
        }
