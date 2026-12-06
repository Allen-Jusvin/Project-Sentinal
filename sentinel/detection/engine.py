
import time
import json
import threading

from concurrent.futures import ThreadPoolExecutor

from sentinel.monitoring.collector import collect_snapshot
from sentinel.detection.detector import SentinelDetector
from sentinel.incidents.manager import IncidentManager
from sentinel.database.evidence_store import save_snapshot

from sentinel.intelligence.investigator import investigate_incident
from sentinel.intelligence.report_store import save_investigation


APP_URL = "http://127.0.0.1:8001"

POLL_INTERVAL = 5

MAX_AI_WORKERS = 2

# Temporarily use 10 seconds for testing.
# Increase to 60 seconds for normal operation.
INVESTIGATION_INTERVAL = 10


def run_ai_investigation(incident: dict, stage: str):
    """
    Run AI investigation in a background worker
    and save the report with its investigation stage.
    """

    print("\n" + "=" * 55)
    print("SENTINEL AI - BACKGROUND INVESTIGATION")
    print("Investigation stage:", stage.upper())
    print("=" * 55)

    try:
        print("Incident:", incident["id"])
        print("Sending evidence to Adaption Labs...")

        result = investigate_incident(incident)

        # Save investigation report with its stage.
        save_investigation(
            incident["id"],
            result,
            stage=stage
        )

        print("\nAI INVESTIGATION COMPLETED")
        print("-" * 55)

        print(json.dumps(result["report"], indent=4))

        print("\nTOKEN USAGE")
        print(json.dumps(result["usage"], indent=4))

        print("\nInvestigation saved successfully.")

    except Exception as error:

        print("\nAI INVESTIGATION FAILED")
        print("Incident:", incident.get("id"))
        print("Error:", str(error))
        print("Monitoring will continue normally.")


class InvestigationScheduler:

    def __init__(self, executor, interval: int):

        self.executor = executor
        self.interval = interval

        self.lock = threading.Lock()

        self.active_counts = {}

        self.last_submitted = {}

        self.final_submitted = set()

    def _run_tracked(self, incident: dict, stage: str):

        incident_id = incident["id"]

        try:
            run_ai_investigation(incident, stage)

        finally:

            with self.lock:

                current = self.active_counts.get(
                    incident_id,
                    0
                )

                if current <= 1:

                    self.active_counts.pop(
                        incident_id,
                        None
                    )

                else:

                    self.active_counts[incident_id] = (
                        current - 1
                    )

    def submit(self, incident: dict, stage: str) -> bool:

        incident_id = incident["id"]

        now = time.monotonic()

        with self.lock:

            active = self.active_counts.get(
                incident_id,
                0
            )

            last_time = self.last_submitted.get(
                incident_id
            )

            # Do not submit investigations after final.
            if incident_id in self.final_submitted:
                return False

            # INITIAL INVESTIGATION
            if stage == "initial":

                if last_time is not None:
                    return False

            # PERIODIC INVESTIGATION
            elif stage == "periodic":

                # Avoid overlapping investigations for one incident.
                if active > 0:
                    return False

                # Respect the configured investigation interval.
                if last_time is not None:

                    elapsed = now - last_time

                    if elapsed < self.interval:
                        return False

            # FINAL INVESTIGATION
            elif stage == "final":

                self.final_submitted.add(incident_id)

            else:

                raise ValueError(
                    f"Unknown investigation stage: {stage}"
                )

            self.active_counts[incident_id] = active + 1

            self.last_submitted[incident_id] = now

        try:

            self.executor.submit(
                self._run_tracked,
                incident.copy(),
                stage
            )

            print(
                f"{stage.capitalize()} investigation "
                "submitted to background worker."
            )

            return True

        except Exception:

            with self.lock:

                current = self.active_counts.get(
                    incident_id,
                    0
                )

                if current <= 1:

                    self.active_counts.pop(
                        incident_id,
                        None
                    )

                else:

                    self.active_counts[incident_id] = (
                        current - 1
                    )

                if stage == "final":

                    self.final_submitted.discard(
                        incident_id
                    )

            raise


def run_detection_engine():

    detector = SentinelDetector()

    incident_manager = IncidentManager()

    ai_executor = ThreadPoolExecutor(
        max_workers=MAX_AI_WORKERS,
        thread_name_prefix="sentinel-ai"
    )

    scheduler = InvestigationScheduler(
        ai_executor,
        INVESTIGATION_INTERVAL
    )

    print("=" * 55)
    print("PROJECT SENTINEL - INCIDENT MANAGEMENT")
    print("=" * 55)

    print(
        "Monitoring interval:",
        POLL_INTERVAL,
        "seconds"
    )

    print(
        "AI background workers:",
        MAX_AI_WORKERS
    )

    print(
        "Periodic investigation interval:",
        INVESTIGATION_INTERVAL,
        "seconds"
    )

    try:

        while True:

            # 1. Collect monitoring snapshot.
            snapshot = collect_snapshot(APP_URL)

            # 2. Analyze snapshot.
            detection_result = detector.analyze(snapshot)

            # 3. Process incident events.
            events = incident_manager.process(
                detection_result
            )

            # 4. Collect IDs of active incidents.
            incident_ids = {
                incident["id"]
                for incident in (
                    incident_manager.active_incidents.values()
                )
            }

            # Also include incidents from current events,
            # especially incidents that have just been resolved.
            for event in events:

                incident = event.get("incident")

                if incident and incident.get("id"):

                    incident_ids.add(
                        incident["id"]
                    )

            # 5. Save evidence before submitting AI tasks.
            save_snapshot(
                snapshot,
                incident_ids
            )

            print(
                f"\nTime: {snapshot['timestamp']}"
            )

            if not events:

                print("No new incident events.")

            # 6. Handle incident events.
            for event in events:

                incident = event["incident"]

                event_type = event["event"]

                print("\n" + "-" * 55)

                print("Incident event:", event_type)

                print("Incident ID:", incident["id"])

                print("Incident type:", incident["type"])

                print("Severity:", incident["severity"])

                print("Status:", incident["status"])

                print(
                    "Occurrences:",
                    incident["occurrences"]
                )

                print("-" * 55)

                # NEW INCIDENT
                if event_type == "INCIDENT_CREATED":

                    scheduler.submit(
                        incident,
                        stage="initial"
                    )

                # EXISTING INCIDENT
                elif event_type == "INCIDENT_UPDATED":

                    scheduler.submit(
                        incident,
                        stage="periodic"
                    )

                # RESOLVED INCIDENT
                elif event_type == "INCIDENT_RESOLVED":

                    print(
                        "Complete incident evidence collected."
                    )

                    scheduler.submit(
                        incident,
                        stage="final"
                    )

            # 7. Wait before next monitoring cycle.
            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:

        print(
            "\n\nSentinel monitoring stopped by user."
        )

    finally:

        print(
            "\nWaiting for active AI investigations to finish..."
        )

        ai_executor.shutdown(
            wait=True,
            cancel_futures=False
        )

        print("AI workers stopped.")

        print(
            "Existing incident and investigation records are preserved."
        )


if __name__ == "__main__":

    run_detection_engine()
