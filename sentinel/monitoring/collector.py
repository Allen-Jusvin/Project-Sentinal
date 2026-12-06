
import time
from datetime import datetime, timezone

import httpx
from prometheus_client.parser import text_string_to_metric_families

from sentinel.monitoring.health import check_health


APP_URL = "http://127.0.0.1:8001"


def collect_metrics(base_url: str) -> dict:
    metrics_url = f"{base_url.rstrip('/')}/metrics"

    result = {
        "cpu_percent": None,
        "memory_percent": None,
        "process_cpu_percent": None,
        "failure_active": None,
        "average_request_latency": None
    }

    try:
        response = httpx.get(metrics_url, timeout=5)
        response.raise_for_status()

        values = {}

        for family in text_string_to_metric_families(response.text):
            for sample in family.samples:
                values[sample.name] = sample.value

        result["cpu_percent"] = values.get(
            "sentinel_cpu_usage_percent"
        )

        result["memory_percent"] = values.get(
            "sentinel_memory_usage_percent"
        )

        result["process_cpu_percent"] = values.get(
            "sentinel_process_cpu_percent"
        )

        result["failure_active"] = values.get(
            "sentinel_failure_active"
        )

        latency_sum = values.get(
            "sentinel_request_latency_seconds_sum"
        )

        latency_count = values.get(
            "sentinel_request_latency_seconds_count"
        )

        if latency_sum is not None and latency_count:
            result["average_request_latency"] = (
                latency_sum / latency_count
            )

    except (httpx.HTTPError, ValueError) as error:
        result["metrics_error"] = str(error)

    return result


def collect_snapshot(base_url: str) -> dict:
    health = check_health(base_url)
    metrics = collect_metrics(base_url)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "application": base_url,
        "health": health,
        "metrics": metrics
    }


def monitor(base_url: str = APP_URL, interval: int = 5):
    print("PROJECT SENTINEL - MONITORING STARTED")
    print(f"Monitoring: {base_url}")
    print(f"Polling interval: {interval} seconds")
    print("-" * 55)

    while True:
        snapshot = collect_snapshot(base_url)

        health = snapshot["health"]
        metrics = snapshot["metrics"]

        print(f"\nTime: {snapshot['timestamp']}")
        print(f"Application healthy: {health['healthy']}")
        print(f"HTTP status: {health['http_status']}")
        print(f"CPU usage: {metrics['cpu_percent']}")
        print(f"Memory usage: {metrics['memory_percent']}")
        print(f"Process CPU: {metrics['process_cpu_percent']}")

        if not health["healthy"]:
            print("ALERT: APPLICATION FAILURE DETECTED!")

        time.sleep(interval)


if __name__ == "__main__":
    monitor()
