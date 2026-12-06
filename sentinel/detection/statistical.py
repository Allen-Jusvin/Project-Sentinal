
from collections import deque
from statistics import mean, pstdev


class StatisticalDetector:
    def __init__(
        self,
        window_size: int = 20,
        minimum_samples: int = 8,
        z_threshold: float = 3.0,
        minimum_deviation: float = 2.0
    ):
        self.history = deque(maxlen=window_size)
        self.minimum_samples = minimum_samples
        self.z_threshold = z_threshold
        self.minimum_deviation = minimum_deviation

    def detect(self, value: float) -> dict:

        if value is None:
            return {
                "anomaly": False,
                "reason": "Metric unavailable"
            }

        # Build the initial baseline.
        if len(self.history) < self.minimum_samples:
            self.history.append(value)

            return {
                "anomaly": False,
                "reason": "Building baseline",
                "samples": len(self.history)
            }

        baseline_mean = mean(self.history)
        baseline_std = pstdev(self.history)

        difference = abs(value - baseline_mean)

        # Ignore insignificant fluctuations.
        if difference < self.minimum_deviation:
            is_anomaly = False
            z_score = None
            reason = "Within normal deviation threshold"

        # Handle a zero-variance baseline safely.
        elif baseline_std == 0:
            is_anomaly = True
            z_score = None
            reason = "Significant deviation from stable baseline"

        else:
            z_score = difference / baseline_std
            is_anomaly = z_score >= self.z_threshold

            reason = (
                "Statistical anomaly detected"
                if is_anomaly
                else "Within normal statistical range"
            )

        result = {
            "anomaly": is_anomaly,
            "reason": reason,
            "current_value": value,
            "baseline_mean": round(baseline_mean, 2),
            "baseline_std": round(baseline_std, 2),
            "difference": round(difference, 2),
            "z_score": (
                round(z_score, 2)
                if z_score is not None else None
            )
        }

        # Only normal observations update the baseline.
        if not is_anomaly:
            self.history.append(value)

        return result
