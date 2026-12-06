
from sentinel.detection.statistical import StatisticalDetector


def main():
    detector = StatisticalDetector(
        minimum_samples=8,
        minimum_deviation=2.0
    )

    print("=" * 55)
    print("SENTINEL - STATISTICAL DETECTOR TEST")
    print("=" * 55)

    # Build a stable baseline.
    baseline_values = [2.9] * 8

    for value in baseline_values:
        result = detector.detect(value)

    print("\nBaseline established.")

    # Test small fluctuations.
    print("\nTEST 1: Normal fluctuations")

    for value in [3.0, 2.8, 3.1, 3.5]:
        result = detector.detect(value)
        print(f"Memory: {value}% | Anomaly: {result['anomaly']}")

    # Test a significant deviation.
    print("\nTEST 2: Significant deviation")

    result = detector.detect(10.0)

    print(f"Memory: 10.0%")
    print(f"Anomaly: {result['anomaly']}")
    print(f"Reason: {result['reason']}")

    assert result["anomaly"] is True

    print("\nAll statistical detector tests passed!")


if __name__ == "__main__":
    main()
