
from sentinel.detection.detector import SentinelDetector

detector = SentinelDetector()

# Simulated normal observations
for cpu in [5, 6, 5, 7, 6, 5, 6, 7]:
    result = detector.cpu_detector.detect(cpu)
    print("Normal observation:", result)

# Unusual observation
result = detector.cpu_detector.detect(95)

print("\nAnomaly test:")
print(result)

assert result["anomaly"] is True

print("\nAnomaly detection test passed!")
