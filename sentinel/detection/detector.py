
from sentinel.detection.statistical import StatisticalDetector


class SentinelDetector:
    def __init__(self):
        self.cpu_detector = StatisticalDetector(
            minimum_deviation=10.0
        )

        self.memory_detector = StatisticalDetector(
            minimum_deviation=2.0
        )

    def analyze(self, snapshot: dict) -> dict:
        health = snapshot["health"]
        metrics = snapshot["metrics"]

        incidents = []

        # Health-based detection has priority.
        if not health["reachable"]:
            incidents.append({
                "type": "APPLICATION_UNREACHABLE",
                "severity": "CRITICAL",
                "evidence": health["details"]
            })

        elif not health["healthy"]:
            incidents.append({
                "type": "APPLICATION_UNHEALTHY",
                "severity": "HIGH",
                "evidence": {
                    "http_status": health["http_status"],
                    "details": health["details"]
                }
            })

        else:
            # Evaluate CPU only when application is healthy.
            cpu = metrics.get("cpu_percent")

            if cpu is not None:
                cpu_result = self.cpu_detector.detect(cpu)

                if cpu_result["anomaly"]:
                    incidents.append({
                        "type": "CPU_ANOMALY",
                        "severity": "MEDIUM",
                        "evidence": cpu_result
                    })

            # Evaluate memory only when application is healthy.
            memory = metrics.get("memory_percent")

            if memory is not None:
                memory_result = self.memory_detector.detect(memory)

                if memory_result["anomaly"]:
                    incidents.append({
                        "type": "MEMORY_ANOMALY",
                        "severity": "MEDIUM",
                        "evidence": memory_result
                    })

        return {
            "timestamp": snapshot["timestamp"],
            "application": snapshot["application"],
            "incident_detected": len(incidents) > 0,
            "incidents": incidents
        }
